from viewkey_batch import downloader
from viewkey_batch.downloader import (
    MIN_MEDIA_BYTES,
    finalize_media,
    is_mpeg_ts,
    is_mpeg_ts_head,
    validate_media_file,
)
from viewkey_batch.models import VideoItem


def test_rejects_tiny_mp4_shell(tmp_path):
    path = tmp_path / "empty.mp4"
    path.write_bytes(b"\x00\x00\x00 ftypisom\x00\x00\x00\x00mdat")

    valid, reason = validate_media_file(path)

    assert not valid
    assert "CDN 空响应" in reason


def test_accepts_sized_mp4_with_valid_header(tmp_path):
    path = tmp_path / "video.mp4"
    path.write_bytes(b"\x00\x00\x00 ftypisom" + b"\x00" * MIN_MEDIA_BYTES)

    valid, reason = validate_media_file(path)

    assert valid
    assert reason == ""


def ts_bytes(packets: int = 400) -> bytes:
    """构造一段带 TS 同步字节的假数据，够触发格式判定。"""
    packet = b"\x47" + b"\x00" * 187
    return packet * packets


def test_detects_mpeg_ts_payload():
    head = ts_bytes(3)
    assert is_mpeg_ts_head(head)
    assert not is_mpeg_ts_head(b"\x00\x00\x00 ftypisom")
    assert not is_mpeg_ts_head(b"")


def test_accepts_mpeg_ts_even_when_named_mp4(tmp_path):
    """HLS 分片直接拼出来的流是 MPEG-TS，不能被当成坏文件删掉。"""
    path = tmp_path / "hls.mp4"
    path.write_bytes(ts_bytes(500))

    assert is_mpeg_ts(path)
    valid, reason = validate_media_file(path)
    assert valid, reason


def test_finalize_renames_ts_payload_to_ts_suffix(tmp_path, monkeypatch):
    monkeypatch.setattr(downloader, "ffmpeg_exe", lambda: "")
    path = tmp_path / "hls.mp4"
    path.write_bytes(ts_bytes(500))

    result = finalize_media(path)

    assert result.suffix == ".ts"
    assert result.exists()
    assert not path.exists()


def test_finalize_leaves_real_mp4_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(downloader, "ffmpeg_exe", lambda: "")
    path = tmp_path / "video.mp4"
    path.write_bytes(b"\x00\x00\x00 ftypisom" + b"\x00" * MIN_MEDIA_BYTES)

    assert finalize_media(path) == path
    assert path.exists()


def test_attempt_refuses_page_url_without_stream(tmp_path, monkeypatch):
    """没有直链时不能把页面地址交给 yt-dlp：91porn.com 在它的 Piracy 黑名单里。"""
    from viewkey_batch.models import VideoItem

    constructed: list[int] = []

    class FakeYDL:
        def __init__(self, *args, **kwargs):
            constructed.append(1)

    monkeypatch.setattr(downloader, "YoutubeDL", FakeYDL)
    item = VideoItem("https://example.test/view_video.php?viewkey=abc", "abc", title="abc")

    result = downloader.BatchDownloader(tmp_path, workers=1).download([item])

    assert constructed == []
    assert result[0][1] and "stream_url" in result[0][1]


def test_ssl_eof_and_short_download_are_retryable_drops():
    assert downloader.is_drop_error(
        "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)"
    )
    assert downloader.is_drop_error("ERROR: Downloaded 24362195 bytes, expected 151142581 bytes. Giving up")


class _DirectResponse:
    def __init__(self, status_code, headers, chunks):
        self.status_code = status_code
        self.headers = downloader.httpx.Headers(headers)
        self._chunks = chunks

    def iter_bytes(self, chunk_size=0):
        yield from self._chunks

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _install_direct_client(monkeypatch, response):
    created = []

    class FakeClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            created.append(self)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, method, url):
            return response

    monkeypatch.setattr(downloader.httpx, "Client", FakeClient)
    return created


def test_direct_mp4_uses_httpx_and_resumes_from_part(tmp_path, monkeypatch):
    """直链 mp4 用 httpx + Range 续传；不再经过 yt-dlp（避开解压/Piracy 问题）。"""
    payload = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * (100 * 1024)
    item = VideoItem(
        "https://example.test/watch?viewkey=abc", "abc", title="标题",
        stream_url="https://cdn.test/mp4/a.mp4?token=x",
    )
    part = tmp_path / "标题 [abc].mp4.part"
    part.write_bytes(payload[:30000])
    response = _DirectResponse(
        206,
        {
            "content-type": "video/mp4",
            "content-range": f"bytes 30000-{len(payload) - 1}/{len(payload)}",
            "content-length": str(len(payload) - 30000),
        },
        [payload[30000:70000], payload[70000:]],
    )
    created = _install_direct_client(monkeypatch, response)

    def _no_ytdlp(*args, **kwargs):
        raise AssertionError("直链 mp4 不应再走 yt-dlp")

    monkeypatch.setattr(downloader, "YoutubeDL", _no_ytdlp)

    result = downloader.BatchDownloader(tmp_path, workers=1).download([item])

    assert result[0][1] is None
    assert (tmp_path / "标题 [abc].mp4").read_bytes() == payload
    assert not part.exists()
    headers = created[0].kwargs["headers"]
    assert headers["Range"] == "bytes=30000-"
    assert headers["Accept-Encoding"] == "identity"
    assert headers["Referer"] == item.page_url


def test_direct_mp4_incomplete_keeps_part_and_retries_as_drop(tmp_path, monkeypatch):
    payload = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * (100 * 1024)
    item = VideoItem(
        "https://example.test/watch?viewkey=abc", "abc", title="标题",
        stream_url="https://cdn.test/a.mp4",
    )
    response = _DirectResponse(
        200,
        {"content-type": "video/mp4", "content-length": str(len(payload))},
        [payload[:40000]],
    )
    _install_direct_client(monkeypatch, response)

    batch = downloader.BatchDownloader(tmp_path, workers=1, stall_retries=0, drop_retries=0)
    result = batch.download([item])

    error = result[0][1]
    assert error and "incomplete read" in error
    assert downloader.is_drop_error(error)
    assert (tmp_path / "标题 [abc].mp4.part").exists()
    assert not (tmp_path / "标题 [abc].mp4").exists()
