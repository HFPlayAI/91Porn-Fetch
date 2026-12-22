# 91Fetch 项目移交报告

> 交接时间：2026-12-22 23:30　|　交接版本：**1.1.15**　|　仓库：`https://github.com/HFPlayAI/91Porn-Fetch.git`（分支 `main`）

## 1. 一句话说清这个项目

91porn 系视频站的 **采集 + 浏览 + 下载** 桌面小工具：Python 3.11+ 后端（FastAPI）+ 原生 JS 前端（无构建步骤），下载走 yt-dlp，请求走 httpx + BeautifulSoup。双击 `启动.cmd` → `launcher.py` 自动建 `.venv`、装依赖、跑 `uvicorn`（默认 `127.0.0.1:8765`）并打开浏览器。

当前同时支持两套站点规则：
- `classic`：91porn 系（`/view_video.php?viewkey=xxx`，直链内联在页面 `strencode2(...)` 里）
- `pinse`：91pinse 系（`/v/<id>`，页面里没有媒体地址，必须 `POST /api/videos/<id>/playback` 取 m3u8，HLS 分片是 MPEG-TS 伪装 `.jpg`）

## 2. 当前冻结点（接手时的事实）

| 项 | 值 |
|---|---|
| HEAD | `3abea8e chore: __version__ 同步到 1.1.15`，与 `origin/main` 一致 |
| 上一提交 | `453367b feat: 全局下载调度器、多站点抓取规则模板，修复下载永久卡 0%（1.1.10-1.1.15）` |
| 版本号 | `pyproject.toml` = 1.1.15，`src/viewkey_batch/__init__.py` = 1.1.15 |
| 测试 | `143 passed`（`.venv/Scripts/python.exe -m pytest tests -q`） |
| 已发布 | Release `v1.1.15`（`91Fetch v1.1.15`），资产 `91Fetch-v1.1.15.zip`，tag 指向 `3abea8e` |
| 本地包 | `dist/91Fetch-v1.1.15.zip`（140,607 B，`git archive` 从 HEAD 生成，已被 `.gitignore` 忽略） |
| 工作区 | 干净（本报告除外） |
| 运行中的服务 | **没有**。8765 未监听，`tasklist` 无 python 进程 |
| 代理 | Clash 监听 `127.0.0.1:7897`（进程 PID 会变），本机访问 GitHub API / 站点都依赖它 |
| 数据 | `downloads/` 约 **6.0 GB**，84 个视频文件；`state.json` 98 条任务：83 completed / 13 failed / 2 queued；残留 1 个 `.part` |
| 当前站点 | `sites.json` 激活 `91porn-com`（classic）；`91pinse-com`（pinse）已添加但未激活 |
| Python | `.venv` 用 Python 3.13.14；`pyproject` 要求 `>=3.11` |
| 主要依赖 | fastapi、uvicorn[standard]、httpx、beautifulsoup4、yt-dlp（当前 **2026.10.21**）、imageio-ffmpeg、pydantic |

## 3. 快速上手

```bash
cd C:/Users/baiba/Desktop/91Fetch-v1.1.6-Windows
.venv/Scripts/python.exe -m pytest tests -q          # 全量测试
VIEWKEY_PORT=8765 VIEWKEY_NO_BROWSER=1 .venv/Scripts/python.exe -m viewkey_batch.web   # 起服务（后台）
# 或者直接双击 启动.cmd（会打开浏览器）
```

环境变量（`web.py`）：`VIEWKEY_PORT`（默认 8765）、`VIEWKEY_HOST`（默认 127.0.0.1）、`VIEWKEY_NO_BROWSER=1`、`VIEWKEY_DATA_DIR`（默认 `downloads/`）、`VIEWKEY_DEFAULT_DOWNLOAD_DIR`、`VIEWKEY_WORKERS`（默认 2）、`VIEWKEY_FRAGMENTS`（默认 4）、`VIEWKEY_PROXY`。
**配置里的 `ROOT = Path.cwd()`**，所以必须在项目根目录启动，否则找不到 `site.json`。

窗口/进程管理注意：后台启动的服务随会话结束可能被回收；重启前先 `netstat -ano | grep :8765` 找 PID 再 `taskkill //PID <pid> //F`，端口占用会让新进程直接 exit 1。

## 4. 代码地图（`src/viewkey_batch/`，约 4,200 行 Python + 1,950 行前端）

| 文件 | 行数 | 职责 |
|---|---:|---|
| `web.py` | 2131 | FastAPI 路由（35 条）、设置存储、`DownloadScheduler`、`download_one()`、`refresh_job()`、`collect_downloads()`、日志、错误翻译。**核心都在这里** |
| `sites.py` | 391 | 站点列表 `SiteBook`：`sites.json` 读写、增删切换、整份替换 `site.json`、Cookie 域名迁移、代理格式化 |
| `downloader.py` | 345 | `BatchDownloader`（包装 yt-dlp）、`_attempt`（单次尝试，返回 error+kind `stall`/`drop`）、`is_stalled_error` / `is_drop_error`、`finalize_media`（TS→MP4 或改 `.ts`）、`validate_media_file`、`ffmpeg_exe` |
| `parser.py` | 308 | 列表页/详情页解析，选择器全部来自 `SiteConfig`；`viewkey_from_url` 支持 query 与路径正则；播放量解析（跳过「7小时前」、认「2.1万」） |
| `cache.py` | 222 | 列表页快照缓存（10 分钟 TTL）、`PrefetchQueue` |
| `cli.py` | 220 | 命令行采集/下载（不走 web） |
| `http.py` | 180 | `RateLimitedClient`（限速+抖动+429/5xx 退避+挑战页检测）、`build_client`（带预热，预热路径可配 `warmup_path`）、`load_cookies` |
| `profiles.py` | 162 | `classic` / `pinse` 两套规则模板 `CLASSIC_RULES` / `PINSE_RULES`，`rules_for()`、`detect_profile()`、`HOST_HINTS` |
| `models.py` | 152 | `VideoItem`（含 `stream_url/stream_expires/duration/downloaded_bytes`）、`SiteConfig`（所有解析字段带默认值） |
| `crawler.py` | 129 | `Crawler.crawl()` 翻页、`resolve()`（详情页取流）、`resolve_stream()`（播放接口取流，非 api 站点为 no-op） |
| `__init__.py` | 3 | `__version__` |
| `static/app.js` | 1340 | 全部前端逻辑（无框架，`api()` 封装、状态 `state`、各页面 render 函数） |
| `static/index.html` | 250 | 单页骨架，静态资源查询串当前 **`?v=38`**（改 JS/CSS 后记得 +1 防浏览器缓存） |
| `static/styles.css` | 367 | 样式 |

测试：`tests/` 10 个文件，143 例。`test_web.py` 最大（约 1100 行），覆盖调度器并发/补位/暂停清队列、启动不下载、job 进度推导、`download_one` 快路径/断线让位/熔断/死链作废；`test_profiles.py` 覆盖两套规则、路径型 viewkey、播放接口取流、`SiteBook` 切换；`test_downloader.py` 覆盖 TS 收尾与校验。

## 5. 关键流程（接手前务必读）

### 5.1 采集/浏览
`/api/browse` / `/api/search` → `Crawler.crawl()` 或站内搜索；列表页先查 `ListingCache`（10 分钟快照，避免请求风暴），未命中才发请求并写入缓存。`/api/crawl` 起后台 job 把条目写进 `catalog.jsonl`。

### 5.2 取流
- `classic`：`parse_video_page` 解 `strencode2(...)` 里的签名直链，同时从签名 `e=` 算 `stream_expires`。
- `pinse`：`Crawler.resolve()` 先抓详情页（拿标题作者等），`resolve_stream()` 再 `POST {base_url}/api/videos/{id}/playback`（头：`X-Requested-With: XMLHttpRequest` + 同源 Referer），按 `url` → `fallback_url` 取值；接口地址无签名，按 `stream_ttl`（默认 30 分钟）设 `stream_expires`。

### 5.3 下载调度（1.1.10–1.1.11 重写的核心，最容易踩）
三个入口（**下载所选** `POST /api/downloads`、**下载全部未完成** `POST /api/downloads/resume`、**继续下载** 同 resume）**全部**经由 `DownloadScheduler.enqueue(keys)`，不存在旁路。

- 全局单 FIFO 队列 + 单一并发上限 `settings.workers`；`_fill()` 每完成一个补一个，起 `threading.Thread` 跑 `download_one`（daemon）。
- **启动不自动下载**：`reconcile_download_state()` 只把上次残留的 `downloading/queued` 改成 `paused`。
- `deferred` 队列：`requeue(key, delay)` 让任务冷却后再回队尾（`_fill` 先捞到期的）。
- `should_stop(key)`：暂停/删除后协作式中断（进度回调里抛异常，保留 `.part` 可续传）。
- 熔断：`_note_drop()` 在 90 秒窗口内记到 2 次断线就 `cool_down(60)`，期间 `_fill` 不启动新任务。
- 调参常量（`web.py` 914–921 行）：`YIELD_LIMITS={"stall":6,"drop":4}`、`YIELD_BASE_SECONDS={"stall":20,"drop":30}`、`YIELD_MAX_SECONDS=180`、`BREAKER_WINDOW_SECONDS=90`、`BREAKER_COOLDOWN_SECONDS=60`；停滞看门狗 `STALL_WINDOW_SECONDS=40` / `STALL_MIN_BPS=8KB`；`STREAM_FAIL_LIMIT=3`。

### 5.4 `download_one(key, item)`（`web.py` 975 行起）
1. `item_stream_fresh(item)` → 直链新鲜（`stream_expires` 或签名 `e=` 余量 > 300s）则**零页面请求**直接下。
2. 否则 `build_client` → `refresh_page_url` → `_resolve_with_cooldown` 重新取流；校验封面 id 与媒体 id 一致（会话过期检查）；查 `_failed_streams[(key)] == (host_path, times>=3)` 则直接报「出口 IP 被限制，换节点」。
3. `BatchDownloader(workers=1, fragments=settings.fragments, stall_retries=0, socket_timeout=10, buffersize=1MB, retries=2)`；进度回调里做停滞看门狗 + 写 `store.download_status`（`state/percent/downloaded_bytes/total_bytes/speed/speed_bps/speed_at`）。
4. 失败分类：`stall`/`drop` → `_yield_task()` 让出并发位、按次数加冷却回队尾，超限才判失败；`drop` 同时 `mark_stream_dead` 清空 `stream_url`（下次必须重新取流）。
5. 成功：`finalize_media`（MPEG-TS→ffmpeg `-c copy` 转 MP4，无 ffmpeg 改名 `.ts`）→ `validate_media_file` → `finish_download` 按磁盘真实大小回填。

### 5.5 多站点规则
- `sites.json` 每个站点存 `{id,name,base_url,profile,rules}`；切换站点调 `SiteBook.set_active()` → **整份替换** `site.json`（上一套独有的键会被清掉，不残留 pinse 配置）→ `_rebind_cookies` 迁移 Cookie 域名 → 清空列表缓存。
- 旧版 `sites.json`（只有域名）在 `_load` 自动补规则；`site.json` 被手改过的选择器以 `site.json` 为准。
- 设置页「站点列表」有抓取规则下拉（自动识别 / classic / pinse）。后端 `/api/config` 返回 `categories`，当前站点没有的栏目前端置灰。

### 5.6 配置与数据文件
- `site.json`（gitignored，首次由 `site.example.json` 复制）：当前生效站点的地址 + 全部解析规则。
- `downloads/sites.json`：站点列表 + 激活项。
- `downloads/settings.json`：`workers/fragments/proxy/folder_mode/prefer_hd` 等。
- `downloads/state.json`：`download_status`（98 条）、`dismissed_downloads` 等；写入用带 pid+tid 的临时文件 + 全局锁（防 `WinError 32`）。
- `downloads/catalog.jsonl`：采集结果，一行一条 `VideoItem` JSON。**注意**：已完成任务很多 `stream_url` 为空（下完/失效后会清），属正常。
- `downloads/videos/*.mp4`、`downloads/thumbs/`、`downloads/cache/`、`downloads/app.log`（2MB×3 轮转）。

## 6. 已知问题与待办（接手后优先看）

### P0 · yt-dlp 2026.10.21 把 `91porn.com` 拉进 KnownPiracyIE 黑名单
- **实锤**：`.venv/Lib/site-packages/yt_dlp/extractor/unsupported.py:300` 的 `KnownPiracyIE.URLS` 里有 `r'91porn\.com'`；今天 22:58、23:14 两条失败任务报 `ERROR: [Piracy] This website is no longer supported since it has been determined to be primarily used for piracy.`，耗时 0.0s。
- **触发条件**：`downloader._attempt` 用 `url = item.stream_url or item.page_url`。当详情页解析不出 `stream_url` 时（目录里 4716 条 `stream_url` 为空），回退成页面 URL 交给 yt-dlp → 撞黑名单。下载器里那行 `"skip_download": False` 上方的注释「禁用 yt-dlp 的某些站点检查」是无效的，只是遗留注释。
- **建议方向**（按性价比排序）：
  1. `download_one` 在取流后若 `fresh.stream_url` 为空，**直接抛明确错误**（「页面未解析出直链」），不要让 yt-dlp 去碰页面 URL；
  2. 根治：classic 站点本就有直链，**绕开 yt-dlp，用 httpx 流式下载 + `Range` 续传**（`downloader.py` 里已经有 `.part` 语义、校验、TS 收尾，替换 `_attempt` 的下载内核即可）；pinse 是 m3u8，可保留 yt-dlp 但只传 m3u8 地址；
  3. 临时兜底：固定旧版 yt-dlp（黑名单加入前的版本），但不建议长期依赖。

### P1 · CDN 对当前出口 IP 的 SSL 中断（11 条失败）
- 错误：`[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol`。11-15 的排查结论：不是并发实现问题，是站点 CDN 对出口 IP 的带宽/连接策略（突发几 MB/s 后被压速或直接掐断；同 IP 第二路基本饿死）。已做的应对是让位、短退避、熔断、死链作废；**如果还频繁出现，换 Clash 节点**，不要继续加并发。
- 另有 11-16 10:40、11-21 14:00 三条「Downloaded X bytes, expected Y bytes. Giving up」——同样是 CDN 中断，不是代码 bug。

### P2 · 其他
- 接手时 **无服务在跑**；13 条 failed 任务、2 条 queued、1 个 `.part`（`91porn [c78b9a7afe3675d5575d].mp4.part`）都还在 `downloads/state.json`，要不要清理由老板决定，**不要擅自删 downloads/**。
- `downloads/catalog.jsonl.bak`（2.9MB，11-15 手工清理直链前的备份）可以留作对照。
- 前端静态资源版本 `index.html` 里是 `?v=38`，改 `app.js`/`styles.css` 后要改成 `?v=39`，同时 `tests/test_web.py` 有一条断言 `app.js?v=38` 要一起改。
- 没装 ffmpeg 系统命令也能跑：`imageio-ffmpeg` 自带二进制（`ffmpeg_exe()` 找它）。

## 7. 踩过的坑（不要再踩一遍）

1. **不要把 ffmpeg 路径交给 yt-dlp**：`imageio-ffmpeg` 只带 ffmpeg 不带 ffprobe，yt-dlp 探不到时长会改用 ffmpeg 直接拉 HLS，实测 4.85MB 的片子只落 3.06MB 就报成功。保持原生 HLS 下载 + `finalize_media` 自己转封装。
2. **`retry_sleep_functions` 回调签名必须 `lambda *_, **__`**：yt-dlp 的 RetryManager 调用点参数不统一，写成固定参数会 `TypeError`，被当下载失败（表现为十几秒就失败）。
3. **`state.json.tmp` 多线程写冲突**：临时文件名必须带 pid+tid，并加 `_atomic_write_lock`，否则 Windows 报 `PermissionError(32)`。
4. **签名没过期 ≠ 链接能用**：1.1.15 之前的「永远卡 0%」就是死链在两小时有效期内被反复复用。现在 `drop` 会清 `stream_url`；手动重试会重置 `_failed_streams` 计数。
5. **下载状态与界面不一致**：任务异常分支必须 `save_state()`，否则刷新后回到「等待中」。
6. **`?viewkey=` 不在 query 里**：pinse 的 ID 在路径 `/v/475058`，`viewkey_from_url` 要按 `SiteConfig.viewkey_path_regex` 兜底。
7. **切换站点不要 merge 规则**：必须整份替换并过滤掉 `SiteConfig` 不认识的键，否则切回 classic 会残留 pinse 的 `stream_mode`。
8. **播放接口要按浏览器顺序**：先 GET 详情页拿 Cookie，再 POST playback（带 `X-Requested-With` + 同源 `Referer`/`Origin`），连点太快会被 Cloudflare 403/1106 临时拦。
9. **`ROOT = Path.cwd()`**：不在项目根目录启动就找不到 `site.json`。
10. **测试文件出现重复定义**：之前用脚本批量编辑时留下过同名 `def test_...`，后一个覆盖前一个，自查一下 `grep -c "def test_"`。

## 8. 发布流程（本机没有 `gh` CLI）

```bash
# 1) 改版本：pyproject.toml + src/viewkey_batch/__init__.py（两处必须一致）
# 2) 测试通过后提交（本地）
git add -A && git commit -m "feat: ..."
# 3) 推送（需用户明确许可；GCM 凭据失效时先 `git credential reject` 再 push，走浏览器 OAuth 重新授权，不要用 GIT_TERMINAL_PROMPT=0）
git push origin main
# 4) 打包（天然排除 .venv/downloads/site.json/.git）
git archive --format=zip --prefix="91Fetch-1.1.16/" -o dist/91Fetch-1.1.16.zip HEAD
# 5) 建 Release + 传资产（api.github.com 与 uploads.github.com 都必须走 http://127.0.0.1:7897 代理，直连 000）
#    token 从 `git credential fill`（protocol=https host=github.com）取，别打印出来
```
- 资产上传接口是 `POST https://uploads.github.com/repos/HFPlayAI/91Porn-Fetch/releases/{release_id}/assets?name=...`，`Content-Type: application/zip`，`--data-binary @file`。
- 命名沿用：标题 `91Fetch v1.1.x`、tag `v1.1.x`、资产 `91Fetch-v1.1.x.zip`。
- 改 tag 指向：`PATCH /git/refs/tags/{tag}` + `{"sha":..., "force":true}`；换资产：先 `DELETE /releases/assets/{id}` 再重传。
- 本机长期规则：**只本地 commit，未经用户明确许可不 push**。

## 9. 交接前已核对的清单

- [x] `git status` 干净，`HEAD == origin/main == 3abea8e`
- [x] `pytest tests -q` → 143 passed
- [x] `.venv` 可用（Python 3.13.14），依赖已装
- [x] `sites.json` / `site.json` / `downloads/` 都在原位（均被 gitignore，不进仓库）
- [x] Release `v1.1.15` 存在且资产可下载（sha256 `4920140d…6e42a6` 与本地 `dist/91Fetch-v1.1.15.zip` 一致）
- [ ] 无运行中的服务（需要时用 `启动.cmd` 或上面的后台命令启动）

## 10. 更多上下文

- 每版改动细节：`CHANGELOG.md`（含 1.1.6 → 1.1.15 全部说明与实测数据）。
- 11-15 / 11-16 的排查记录与实测结论：`.workbuddy/memory/2026-11-15.md`、`.workbuddy/memory/2026-11-16.md`（gitignored，本机可见）。
- 使用说明：`README.md` / `README_EN.md`。
