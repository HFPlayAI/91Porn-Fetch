"""91Fetch 桌面窗口入口：内置 FastAPI 服务 + 原生 WebView2 窗口（无浏览器、无命令行窗口）。"""
from __future__ import annotations

import os
import shutil
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path


def project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def resource_root() -> Path:
    """PyInstaller 打包后数据文件在 _MEIPASS，源码运行时就是项目根目录。"""
    return Path(getattr(sys, "_MEIPASS", project_root()))


def _ensure_console_streams() -> None:
    # 窗口模式（pythonw / --noconsole）下 stdout/stderr 是 None，日志和 print 会炸
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def ensure_site_config(root: Path) -> None:
    target = root / "site.json"
    if target.exists():
        return
    source = resource_root() / "site.example.json"
    if not source.exists():
        source = root / "site.example.json"
    if source.exists():
        shutil.copyfile(source, target)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_server(port: int, timeout: float = 25.0) -> bool:
    url = f"http://127.0.0.1:{port}/api/config"
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return True
        except OSError:
            time.sleep(0.15)
    return False


def _write_smoke_result(payload: str) -> None:
    target = os.getenv("VIEWKEY_DESKTOP_SMOKE_OUT", "")
    if target:
        Path(target).write_text(payload, encoding="utf-8")


def main() -> int:
    _ensure_console_streams()
    root = project_root()
    # web.py 在导入时按当前工作目录确定 ROOT，必须先切到项目根目录
    os.chdir(root)
    ensure_site_config(root)
    os.environ["VIEWKEY_NO_BROWSER"] = "1"
    port = int(os.getenv("VIEWKEY_PORT", "") or _free_port())
    os.environ["VIEWKEY_PORT"] = str(port)

    import uvicorn

    from viewkey_batch.web import app, setup_logging

    setup_logging()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True, name="91fetch-api").start()
    if not _wait_server(port):
        return 1

    import webview

    window = webview.create_window(
        "91Fetch",
        f"http://127.0.0.1:{port}/",
        width=1280,
        height=880,
        min_size=(980, 640),
        background_color="#171a18",
    )
    smoke = os.getenv("VIEWKEY_DESKTOP_SMOKE") == "1"
    icon_path = resource_root() / "assets" / "91fetch.ico"
    if not icon_path.exists():
        icon_path = root / "assets" / "91fetch.ico"
    start_args = {"icon": str(icon_path)} if icon_path.exists() else {}

    def _smoke_close() -> None:
        time.sleep(4.5)
        try:
            title = window.evaluate_js("document.title") or ""
            url = window.get_current_url() or ""
            nav = window.evaluate_js("document.querySelectorAll('.side-nav-item').length") or 0
            _write_smoke_result(f"title={title}\nurl={url}\nnav={nav}\n")
        except Exception as exc:  # pragma: no cover - 仅冒烟测试使用
            _write_smoke_result(f"error={type(exc).__name__}: {exc}\n")
        finally:
            window.destroy()

    if smoke:
        webview.start(_smoke_close, **start_args)
    else:
        webview.start(**start_args)
    server.should_exit = True
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
