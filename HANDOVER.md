# 91Fetch 项目移交报告

> 交接时间：2026-12-23 21:45　|　交接版本：**1.9.0**　|　仓库：`https://github.com/HFPlayAI/91Porn-Fetch.git`（分支 `main`）

## 1. 一句话说清这个项目

91porn 系视频站的桌面工具（采集 + 浏览 + 在线播放 + 下载）：Python 3.11+ 后端（FastAPI）+ 原生 JS 前端（无构建步骤）+ **pywebview/WebView2 桌面窗口**，打包成单个 `91Fetch.exe`。

- 直链 mp4（classic，`/view_video.php?viewkey=xxx`）：页面内联 `strencode2(...)`，**下载用 httpx 流式 + Range 续传**（不走 yt-dlp），在线播放走 `/api/stream` 代理。
- HLS（pinse，`/v/<id>`）：先 `POST /api/videos/<id>/playback` 取 m3u8；**下载仍交给 yt-dlp**（TS 分片转封装另做），在线播放把 m3u8 改写成 `/api/hls` 代理 + 前端 hls.js。
- 不再需要浏览器标签页或常驻 cmd：双击 `91Fetch.exe` 即开原生窗口。

## 2. 接手时的事实（冻结点）

| 项 | 值 |
|---|---|
| HEAD | `6f92cc2 feat: 圆角 91 图标、顶栏使用说明按钮与说明弹窗（1.9.0）`（本报告另有 docs 提交，以 `git log -1` 为准） |
| 与远端 | `main` 比 `origin/main` **领先 21 个本地提交**（未 push；按用户约定，push 必须单独确认） |
| 版本号 | `pyproject.toml` = `1.9.0`，`src/viewkey_batch/__init__.py` = `1.9.0` |
| 测试 | `173 passed`（`.venv/Scripts/python.exe -m pytest tests -q`，10 个测试文件） |
| 已发布 | 最新 Release 仍是 `v1.1.15`；1.1.16–1.9.0 只做了本地提交，**没有** push / tag / Release |
| exe | 根目录 `91Fetch.exe` = `dist/91Fetch.exe` = 1.9.0 构建（71,104,026 B，2026-12-23 21:44；已带**圆角 91** `assets/91fetch.ico` exe 图标）；`91Fetch.spec` 已提交（`icon='assets/91fetch.ico'`） |
| 旧文件 | 根目录 `91Fetch-1.3.0-old.exe`（71,044,638 B）、`91Fetch-1.6.0-old.exe`（71,053,489 B）、`91Fetch-1.7.0-old.exe`（71,055,660 B），被 `.gitignore` 的 `/*.exe` 忽略，可删 |
| 数据 | `downloads/`：98 completed / 0 paused / 0 failed / 0 queued；`videos/` 100 个文件（98 mp4 + 2 `.part` 残留），约 7,551 MB；`catalog.jsonl` 6,188 行 |
| 登录态 | **`downloads/cookies.txt` 存在**（2,066 B，mtime 21:31，用户手动从浏览器复制）；实测有效：带它访问 `/index.php` 能看到用户名 `baibaishow` 与「退出」 |
| 失败任务 | 0 failed；2 个 `.part` 是完成任务的残留，可删可留（不影响列表） |
| 设置 | `workers=1`、`fragments=5`、`ui_refresh_seconds=1`、`proxy=http://127.0.0.1:7897`、`folder_mode=flat`、**`prefer_hd=true`**、`download_dir` 为绝对路径 `…\downloads\videos` |
| 站点 | `sites.json` 激活 **`91pinse-com`**（pinse，`site.json` base_url=`https://91pinse.com`）；`91porn-com`（classic）也在列表里（用户 21:30 后又切到了 91pinse） |
| 运行状态 | 交接时没有 `91Fetch` 进程（用户已关窗口）；8765 / 8799 无监听；根目录 exe 已是 1.8.1 |
| 环境 | `.venv` Python 3.13.14；yt-dlp 2026.10.21；pywebview 6.2.1；pythonnet 3.2.1；PyInstaller 6.22.3；WebView2 Runtime 133.0.3065.69（`C:\Program Files (x86)\Microsoft\EdgeWebView\Application`） |
| 代理 | Clash 在 `http://127.0.0.1:7897`（进程 PID 会变） |
| 工作区 | 干净（本报告除外，已提交） |

## 3. 快速上手

### 直接使用
双击项目根目录的 `91Fetch.exe` → 原生窗口。**数据目录 = exe 所在目录**：根目录 exe 沿用现有 `site.json` 与 `downloads/`；把 exe 单独拷到空目录会首次生成 `site.json` + `downloads/`（单文件可移植，但目录/历史/登录态不会打进 exe）。

### 重新打包 exe
```powershell
cd C:\Users\baiba\Desktop\91Fetch-v1.1.6-Windows
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean 91Fetch.spec
Copy-Item dist\91Fetch.exe .\91Fetch.exe -Force     # 程序正在运行会失败：先关窗口，或把旧 exe 改名让位再复制
```
等价的手工命令（spec 就是这么生成的）：`--onefile --windowed --name 91Fetch --paths src --add-data "src/viewkey_batch/static;viewkey_batch/static" --add-data "site.example.json;." --collect-all webview --collect-all yt_dlp --collect-all imageio_ffmpeg --collect-submodules uvicorn src/viewkey_batch/desktop.py`

### 开发 / 测试
```powershell
.venv\Scripts\python.exe -m pytest tests -q                     # 173 passed
.venv\Scripts\python.exe -m viewkey_batch.desktop               # 桌面窗口（dev）
.venv\Scripts\python.exe -m viewkey_batch.web                   # 网页模式（默认 127.0.0.1:8765，调试用）
node --check src\viewkey_batch\static\app.js
```
桌面冒烟钩子（自动开窗 4.5 秒、回读页面标题后退出）：
`$env:VIEWKEY_DESKTOP_SMOKE='1'; $env:VIEWKEY_DESKTOP_SMOKE_OUT='...\out.txt'; $env:VIEWKEY_DATA_DIR='...临时数据...'; .\91Fetch.exe`

主要环境变量（`web.py`）：`VIEWKEY_PORT`、`VIEWKEY_HOST`、`VIEWKEY_NO_BROWSER=1`、`VIEWKEY_DATA_DIR`（默认 `<exe目录>/downloads`）、`VIEWKEY_WORKERS`、`VIEWKEY_FRAGMENTS`、`VIEWKEY_PROXY`。
`web.py` 的 `ROOT = Path.cwd()`：`desktop.py` 在 import `web` 之前先 `os.chdir(exe 所在目录)`；源码直接跑 `-m viewkey_batch.web` 必须在项目根目录。

## 4. 代码地图（`src/viewkey_batch/`，约 4,900 行 Python + 2,400 行前端）

| 文件 | 行数 | 职责 |
|---|---:|---|
| `web.py` | 2780 | FastAPI（36 条路由 + 1 中间件）、Store/状态读写、DownloadScheduler、`download_one`/`finish_download`、在线播放（`/api/play`、`/api/stream`、`/api/hls`，解析走「无预热 + 放宽限速」快路径）、媒体路由 `/api/media`、`POST /api/open-file`（1.8.0）、**任务站点归属**（`site_entry_for_item` / `site_config_for_item`，下载/解析按条目自己的站点配置）、**登录固定走 91porn**（`auth_site_config` 1.8.1；校验改看 `/index.php`）、文件名修复、账号登录（滑块验证）、HLS 改写与主机白名单、日志 |
| `downloader.py` | 455 | `BatchDownloader`：直链 mp4 走 `_attempt_direct`（httpx 流式 + Range 续传 + progress 回调，`downloader.py:357`），m3u8 走 yt-dlp；`_attempt`（:256）、`_target_dir`（:332）、`_finish_media_file`（:345）、`is_stalled_error`/`is_drop_error`（:168，含 SSL EOF/握手超时/`bytes, expected`）、`finalize_media`/`validate_media_file`/`ffmpeg_exe` |
| `parser.py` | 385 | 列表/详情解析；标题清洗与过滤（`is_generic_page_title` :98、`parse_added_date` :123、`requires_login` :134、`parse_video_page` :311，跳过站名 `<h1>91porn</h1>`/验证页标题、支持 `h4.login_register_header` 去「标题:」前缀） |
| `desktop.py` | 122 | pywebview 桌面入口：随机端口起 uvicorn 线程 → WebView2 窗口 1280×880；`project_root()`（frozen=exe 目录）、`resource_root()`（`_MEIPASS`）、`ensure_site_config()`、冒烟钩子 |
| `crawler.py` | 146 | 翻页、`resolve()`（详情页取流，先判 `requires_login` 再解析；登录墙提示会附带「添加时间 + 游客可看日期」）、`resolve_stream()`（pinse 播放接口）；`LOGIN_REQUIRED_HINT` :18 |
| `sites.py` | 392 | `SiteBook`：`sites.json` 读写、增删切换、整份替换 `site.json`、Cookie 域名迁移、代理格式化 |
| `http.py` | 180 | `make_httpx_client`、`RateLimitedClient`（限速/退避/挑战页检测）、`load_cookies`、`DEFAULT_HEADERS` |
| `models.py` | 152 | `VideoItem`（`filename` = `标题 [identity]`；identity=viewkey）、`SiteConfig` |
| `cache.py` | 222 | 列表快照缓存（10 分钟）+ `PrefetchQueue` |
| `cli.py` | 220 | 命令行采集/下载（不走桌面壳） |
| `profiles.py` | 162 | `classic` / `pinse` 规则模板（classic `title_selectors` 已加 `h4.login_register_header`） |
| `static/app.js` | 1891 | 全部前端：`render()` :181、`openPlayer()` :337（本地/在线自动切换 + hls.js）、`openVideoContextMenu()` :390（封面右键 播放/下载）、`openDownloadContextMenu()` :427（下载任务右键：已完成 播放/打开本地文件，未完成 在线播放/继续下载）、`uiConfirm()` :458（居中确认弹窗）、`openHelpModal()` :495（使用说明弹窗）、`refreshCaptcha()` / `bindSlider()`（滑块登录）、键盘分工（原生空格/音量 + 自管 ±5 秒）、悬停预解析、下载汇总筛选（全部可点）、下载浏览徽标、下载轮询与完成 Toast、状态徽标 |
| `static/index.html` | 322 | 单页骨架；圆角 LOGO（`<link rel="icon">` + 品牌 `<img>`）、顶栏「使用说明」按钮 + 搜索框 + 站点切换、下载汇总筛选按钮、滑块验证 UI、播放器弹窗（含快捷键说明）、封面右键菜单、下载任务右键菜单、居中确认弹窗、使用说明弹窗；资源版本 `?v=46`（改 JS/CSS 后 +1 并同步 `tests/test_web.py` 断言 `app.js?v=46`） |
| `static/styles.css` | 438 | 样式（圆角 LOGO 品牌位、使用说明按钮/弹窗、播放器、两个右键菜单、居中确认弹窗、滑块、下载中徽标、下载站点徽标、可点汇总筛选、sticky 侧栏、顶栏搜索布局） |
| `static/logo.png` + `assets/91fetch.ico` | — | **圆角版**白底红「91」LOGO（1.9.0）：透明圆角外沿 + 白色圆角底板 + 浅灰描边 + 红色霓虹「91」；logo.png 256×256 用于页面品牌位/favicon；91fetch.ico 多尺寸（16…256）用于 exe 图标与窗口图标（`desktop.py` 传 `webview.start(icon=...)`） |
| `static/vendor/hls.min.js` | — | 内置 hls.js 1.5.20（Apache-2.0，`hls.LICENSE.txt` 同目录），415 KB |
| `91Fetch.spec` | — | PyInstaller 配置（收集 `webview`/`yt_dlp`/`imageio_ffmpeg`、`uvicorn` 子模块、静态资源、`site.example.json`） |

测试：`tests/` 10 个文件 164 例。重点：`test_web.py`（58 例，路由/调度/媒体/流代理/HLS 改写/滑块登录/文件名修复/状态自愈）、`test_downloader.py`（直链 httpx 下载与 Range 续传、不完整重试）、`test_parser.py`（标题过滤）、`test_crawler.py`（登录限制页）、`test_profiles.py`、`test_sites.py`。

关键函数行号（`web.py`）：`current_site_id` :216、`site_entry_for_item` :222、`site_config_for_item` :252、`auth_site_config` :263、`reconcile_download_state` :803、`download_one` :1085、`finish_download` :1233、`collect_downloads` :1684、`media` :1833、`open_local_file` :1847、`resolve_playable_stream` :1871、`play_info` :1921、`stream_media` :1937、`hls_resource` :1963、`scan_media_files` :2055、`valid_media_for_key` :2084、`repair_misnamed_media` :2100、`_rewrite_hls_playlist` :2172、`_proxy_media_request` :2217、`account_captcha` :2550、`account_slider_check` :2601、`account_login` :2636、`verify_login` :2720。

## 5. 关键流程

### 5.1 桌面壳（`desktop.py`）
1. `project_root()` = exe 目录（frozen）或项目根；`os.chdir(root)`；缺 `site.json` 时从 `_MEIPASS/site.example.json` 复制。
2. 选空闲随机端口，`uvicorn.Server` 跑在后台线程（`VIEWKEY_NO_BROWSER=1`），轮询 `/api/config` 就绪。
3. `webview.create_window("91Fetch", "http://127.0.0.1:<port>/", 1280×880)` → `webview.start()`；关窗后 `server.should_exit = True`。
4. 窗口模式（`--windowed`）stdout/stderr 为 None：`_ensure_console_streams()` 重定向到 devnull。
5. 冒烟：`VIEWKEY_DESKTOP_SMOKE=1` 时 4.5 秒后写 `{title,url,nav}` 到 `VIEWKEY_DESKTOP_SMOKE_OUT` 并关窗（退出码 0）。

### 5.2 浏览 / 标题
`/api/browse`、`/api/search` → `Crawler.crawl()` / 列表缓存（10 min）→ `_listing_response` 返回 `videos`、`download_status`、`downloaded_keys`。
`parse_video_page`：遍历 `config.title_selectors` + `h4.login_register_header` + og/twitter title，清洗「标题:」前缀和「- 91porn」尾巴，**跳过站名/Cloudflare 验证页类标题**（`is_generic_page_title`），全部无效时保留列表标题。历史上被写成 `91porn [viewkey].mp4` 的文件由 `repair_misnamed_media()`（启动 + `collect_downloads` 每次扫描）改回真实标题（只动「站名/video」这类空壳名，正常文件名不碰）。

### 5.3 在线播放 / 客户端交互
- `app.js openPlayer(key)`：已下载（`downloadedKeys` 或 `state=completed`）→ `video.src=/api/media?key=`（本地 FileResponse，Range）；未下载 → `GET /api/play?key=` 拿 `{kind: local|mp4|hls, src}` → `playInPlayer()`：mp4 直接 `<video src="/api/stream?key=...">`（`preload="auto"`）；hls 用内置 `Hls.js`（`loadSource("/api/stream?key=...")`，`maxBufferLength:120 / maxMaxBufferLength:600`）；打开后自动 `video.focus()`。弹窗内有 `#playerHint`（「正在解析在线播放地址…」/ 错误原因）。
- 解析快路径（1.7.0）：`resolve_playable_stream()` 用 `replace(config, request_interval≤0.2, request_jitter≤0.1)` + `build_client(..., warmup=False)`，不再调 `refresh_page_url`（classic 只 1 次详情页请求，pinse 是详情页 + playback 2 次）；仅 404/410 回退列表页校正慢路径；卡片 `pointerenter` 220ms 后预调用 `/api/play`（`state.prefetched` 每卡一次）→ 点击时地址已就绪。
- `/api/stream`（`web.py:1803`）：`resolve_playable_stream()`（新鲜直链复用，否则 `Crawler.resolve()` 并写回 store/catalog；空直链报 502；登录限制由 `Crawler.resolve` 抛带提示的 RuntimeError）；mp4 → `_proxy_media_request()` 透传 Range/206（上游 `application/octet-stream` 时兜底 `video/mp4`）；m3u8 → 拉取后 `_rewrite_hls_playlist()` 改写；流式分块 1MB。
- `/api/hls?key=&u=`：用 `_hls_hosts[key]` 做**每视频域名白名单**（只允许该视频流/播放列表出现过的域名），透传分片/子列表/AES 密钥（Range 照传）；其它域名 403。
- 中间件 `disable_local_cache` 对 `/api/media`、`/api/stream`、`/api/hls` 不加 `no-store`（否则浏览器不能缓存/拖动进度条）。
- 键盘分工（1.7.0，修复空格「暂停又播放」）：Chromium 原生 `<video controls>` 聚焦时空格=播放/暂停、↑/↓=音量 ±5%，这两类直接交给原生（不再绑定）；我们的 document keydown 只处理 `←/→` ±5 秒（`preventDefault` 压掉原生 1% 的微小跳转），并在视频未聚焦时兜底空格与 ↑/↓（0.05 步进）；`Esc` 仍关闭播放器/右键菜单/居中弹窗；焦点在 input/textarea/select/button/a 上不拦截。
- 封面右键菜单（`openVideoContextMenu`）：`播放` / `下载`；已下载显示「重新下载」，排队/下载中禁用并显示「已在下载队列」；`Esc`/点空白/滚动/切视图收起。
- 封面徽标：已下载（绿）/ 下载中 xx%（蓝、loader 转圈）/ 等待下载 / 已暂停；`loadDownloads` 发现新 completed 时 `toast("下载完成：标题")`（首次加载不提示）。
- 顶栏（1.7.0）：搜索框 `#searchBox` 与站点切换 `.site-switcher` 移到 `.topbar-center`（所有页面可见）；搜索（回车或 ≥2 字自动）会 `setView("catalog")` 显示结果。左侧栏 `.sidebar` 为 sticky（top 64px、`height: calc(100vh - 64px)`、`overflow-y: auto`），窄屏恢复静态。
- 确认弹窗（1.7.0）：`uiConfirm(message, {title, okText, cancelText})` 用 `#confirmModal` 在屏幕正中显示（Esc 取消 / Enter 确定，文字里没有 127.0.0.1），替换了全部 `window.confirm`（删除单个任务、退出登录、切换站点、移除站点、批量删除/续传、移出目录）；`window.confirm` 只在 `#confirmModal` 不存在时兜底。

### 5.4 下载（两条路）
`download_one(key, item)`（`web.py:1009`）：
1. `item_stream_fresh(item)` 为真 → 不建页面客户端直接下；否则 `build_client` → `refresh_page_url` → `_resolve_with_cooldown` → 校验封面/媒体 id 一致 → 同主机失败 3 次熔断提示 → `store.add(fresh)`。
2. 空直链直接报「未解析出视频直链…」；登录限制页在 `Crawler.resolve` 里提前抛「该视频仅限登录用户观看…请先登录账号或粘贴 Cookie」。
3. `BatchDownloader(workers=1, fragments=settings.fragments, stall_retries=0, …)`：`_attempt` 判断 URL 含 `.m3u8`？**不含 → `_attempt_direct`（httpx）**：`Accept-Encoding: identity`、`Referer: page_url`、`Range: bytes=<part大小>-` 续传 `.part`（与 yt-dlp 命名一致）、0.5s 级 progress（downloading/finished，含 speed/total）、`Content-Range` 校验没下满就按 `drop` 返回（`incomplete read: 已下载 X / 共 Y 字节`）、服务器忽略 Range 回 200 时从头写、416 且已满则收尾、结束后 `finalize_media`（TS→MP4/改 .ts）+ `validate_media_file`；**含 `.m3u8` → 原 yt-dlp 路径**（HLS 分片并发、重试、TS 收尾不变）。
4. 失败分类：`stall`/`drop` → `_yield_task` 让位冷却（`YIELD_LIMITS`、`_note_drop` 90 秒 2 次熔断 60 秒；`drop` 会 `mark_stream_dead` 清空直链）；超限才 `finish_download` 判失败。

### 5.5 状态自愈（磁盘为准）
- `valid_media_for_key(key, error)`：`scan_media_files()` 按文件名末尾 `[identity].ext` 取最新媒体文件（不再用第一个方括号，标题含 `[原创]` 也不会认错），`validate_media_file` 通过才算；若 error 含 `expected N bytes` 且文件更小则不算完整。
- `finish_download`、调度器 `_run` 的 `except`、`download_one` 收到下载器 error 后：磁盘文件完整 → 直接记 completed（清 error，写回 total/downloaded 字节数），并 `invalidate_downloaded_keys_cache()`；否则才 failed（异常会经 `describe_download_error(describe_site_error(exc))` 变成人话）。
- `collect_downloads()`：每次 `/api/downloads` 轮询时，若 state=failed 但磁盘媒体完整 → 当场改 completed 并写回 state.json（不用等重启）；`_EXPECTED_BYTES_RE` 命中的未下满文件不会误判。
- `downloaded_keys()` 有 5 秒缓存（完成/异常时清除）；`/api/browse` 的 `downloaded_keys` 与 `/api/downloads` 的 state 都来自磁盘校验。

### 5.6 账号登录（1.6.0 新增滑块）
91porn 的 10 天内新视频对游客不返回播放源（页面提示「最新视频仅限登录用户观看…游客可以观看 10 天前的视频」）；旧版图片验证码登录页已改成**滑块拼图验证**。
1. `GET /api/account/captcha`：**`auth_site_config()`（1.8.1：固定优先 91porn.com 的 classic 配置，与当前启用站点无关；91pinse 没有登录接口）** → `build_client` 新会话 → GET `/login.php` → GET `/slider_captcha.php?a=new&_=<ms>`（Referer=login.php）→ 返回 `{sid, mode:"slider", w,h,p,y,bg,piece}`（bg/piece 是 data URL）。拿不到滑块则回退 `captcha.php`（`mode:"image"`）。`_login_sessions[sid] = LoginSession(created, client, slider, verified)`（TTL 600s）。
2. 前端 `bindSlider()`：拖 `#sliderKnob`，记录 `track=[[ms,x,dy],…]`，松手 POST `/api/account/slider/check` `{sid,x,track,dv}`；`dv` 由 `sliderDeviceToken()` 用浏览器 `screen/webgl/timezone/navigator.webdriver` 生成（btoa → base64url）。失败 `again` 时 600ms 后自动 `refreshCaptcha()`。
3. `/api/account/slider/check` 把 `x`、`track` JSON、`dv` POST 到站点 `slider_captcha.php?a=check`（同一会话）；`ok` 时置 `entry.verified=True`。
4. `/api/account/login`：`slider` 会话必须 `verified`；POST `login.php` 字段 `username/password/fingerprint/fingerprint2/action_login=Log In/submit=提交`（旧图片验证码额外带 `captcha_input`）；随后同会话 GET **`/index.php`**（会跟随 302，可能是 `email_verify.php`），出现 `logout` 或「退出」才认为登录成功 → `save_session_cookies()` 写 Netscape `downloads/cookies.txt`（**1.8.1 修复：之前 GET `/` 是 18 岁提示页，永远判失败**）；失败则根据返回 HTML 的「滑块/人机验证/验证码」「密码错误…」给出原因（**不能用登录页是否含 password/captcha 判断**，登录页本身就有这些词）。
5. 设置中心还保留「粘贴浏览器导出的 Cookie」入口（`POST /api/account/cookies`），可直接绕过内置登录。
6. 其它接口：`/api/account`（有无 cookie）、`/api/account/verify`（1.8.1：用 `auth_site_config()` GET `/index.php` 看 logout/退出）、`DELETE /api/account/cookies`。
7. **每日观看上限**：页面出现「注册未满 7 天的账号每天最多观看 10 个最新视频，您今天已达上限。5 天前的视频不受限制。」时没有播放源；`parser.view_limit_reached()` + `crawler.VIEW_LIMIT_HINT` 给出明确提示（等明天 / 换老账号 / 5 天前的视频不受限）。
8. 实测（1.8.1，临时数据目录，用户账号 `baibaishow`）：滑块相关匹配 x=197 → check「验证通过」→ login 成功（11 条 Cookie）→ `/api/account/verify`「已登录」。用户浏览器手动复制的 `downloads/cookies.txt` 也有效（`/index.php` 有用户名+退出）。

### 5.7 调度 / 多站点 / 配置
- 全局单 FIFO 队列 `DownloadScheduler`（单并发上限=settings.workers）：3 个入口全走 `enqueue`；`deferred` 冷却回队尾；`should_stop` 暂停/删除协作中断；启动不自动下载（`Store._load` 把 queued/downloading 改 paused；`reconcile_download_state` 把完整文件标 completed 并先跑 `repair_misnamed_media()`）。
- 多站点：切换站点整份替换 `site.json`（profile+rules）、Cookie 域名迁移、清缓存；旧版 `sites.json` 规则不全会从模板补齐；`site.example.json` 与 `CLASSIC_RULES` 必须一致（有测试）。
- 配置/数据文件：`site.json`、`downloads/sites.json`、`downloads/settings.json`、`downloads/state.json`（原子写：临时文件名带 pid+tid + 全局锁）、`downloads/catalog.jsonl`、`downloads/cookies.txt`、`downloads/videos/`、`downloads/thumbs/`、`downloads/cache/`、`downloads/app.log`（2MB×3 轮转）。

### 5.8 任务站点归属 / 下载管理页 / LOGO（1.8.0）
- `VideoItem.site_id`：采集（`_listing_response`、`crawl_worker`）时写入 `current_site_id()`；入队（`queue_download`）时对旧条目按 `page_url` 域名补写（`site_entry_for_item(item, snapshot)`）；`Store.add` 会保留/合并 `site_id`。
- `site_entry_for_item(item)`：依次按 `site_id` → `page_url` 域名匹配 `sites.json` 条目 → 都不中则回退当前启用站点（兼容镜像换域名/旧数据）。`site_config_for_item(item)` 用该条目的 `base_url + rules` 构造 `SiteConfig.from_dict`（站点已删/无规则才回退 `CONFIG_PATH`）。
- **下载/在线播放与启用站点解绑**：`download_one`、`resolve_playable_stream`（`/api/play`、`/api/stream`）、`collect_downloads`（缩略图对齐）、`_item_payload`（目录页地址对齐）全部按条目自己的站点配置走；切站点不会再拿 91pinse 的规则去解析 91porn 的老任务。
- `/api/downloads` 每条新增 `site_id` / `site_name`；前端下载行显示徽标 `.download-site-badge`（`91porn.com` / `91pinse`）；行模板签名用 `viewkey:site_id`。
- 下载汇总条 6 个数字变成 `button.summary-filter[data-filter=all|downloading|queued|paused|completed|failed]`，点击设置 `state.downloadFilter` 并重渲染；**默认筛选改为 `all`**（不再默认只看「未完成」，避免 98 条已完成看不见）。侧栏「未完成 / 已下载 / 下载失败」照旧。
- 下载任务右键菜单 `#downloadContextMenu`（`openDownloadContextMenu`）：已完成 →「播放」（`openPlayer` 本地 `/api/media`）、「打开本地文件」（`POST /api/open-file` → `os.startfile` / `open` / `xdg-open`）；未完成 →「在线播放」（`openPlayer` 自动走在线）、「继续下载」（`POST /api/downloads` 单条入队；排队/下载中禁用并显示「已在下载队列」）。Esc / 点空白 / 滚动 / 切视图关闭。
- LOGO（1.9.0 圆角版）：`static/logo.png`（白底红「91」+ 白色圆角底板 + 浅灰描边，透明圆角外沿，256px）用于 favicon 与左上 `.brand-mark img`；`assets/91fetch.ico`（16/24/32/48/64/128/256）用于 PyInstaller EXE 图标（spec `icon='assets/91fetch.ico'` + 数据打包）与 `webview.start(icon=...)` 窗口图标。`.brand-mark` 本身不加边框（圆角/描边在图里）。
- **使用说明**（1.9.0）：顶栏 `.help-button#helpButton`（品牌与搜索框之间）→ `openHelpModal()` 打开居中 `#helpModal`（`.confirm-modal` 同款样式），标题「软件使用说明」+ 两条：① 须挂梯子并在设置中心配置本地代理；② 91PORN 对账号有要求，推荐无登录需求的 91PINSE 站点。按钮「我知道了」/`Esc`/点遮罩关闭。

## 6. 已知问题与待办（接手后先看）

### P0 · 已解决（1.8.1）：登录界面「登录不上」+ 新账号每日观看上限
- 用户反馈与排查结论：① 内置登录一直用「当前启用站点」配置——当时启用的是 91pinse（没有 login.php/captcha.php/slider_captcha.php，404），所以拿不到滑块题；② 登录成功判定与 `/api/account/verify` 都去检查 `/`，但 91porn 的 `/` 是 18 岁提示页（2724 字节，没有退出/登录链接），永远判「未登录」且不保存 Cookie。1.8.1 新增 `auth_site_config()`（固定优先 91porn.com，与启用站点无关）并改为 GET `/index.php` 判定；`/api/account/verify` 同理。
- 已用用户提供的账号 `baibaishow` 在临时数据目录实测通过：滑块题（相关匹配定位 x=197）→ `slider_captcha.php?a=check` 返回「验证通过」→ `POST login.php` 成功（11 条 Cookie）→ `/api/account/verify` 返回「已登录」。
- 用户手动从浏览器复制的 `downloads/cookies.txt` 实测有效（`/index.php` 显示用户名 + 退出）——不必重新登录。
- **在线播放 9196c585185ef7d9b1f1 失败的真实原因**：该视频是今天（2026-12-23）添加的，页面提示「注册未满 7 天的账号每天最多观看 10 个最新视频，您今天已达上限。5 天前的视频不受限制。」旧代码没识别这句，误报「未解析出视频直链：站点页面结构可能已变化」。1.8.1 新增 `view_limit_reached()` + `Crawler.resolve` 的明确提示 `VIEW_LIMIT_HINT`；等明天额度重置 / 换一个注册超过 7 天的老账号 / 看 5 天前（或更早）的视频即可。这不是解析规则坏了。

### P1 · 待验证 / 说明
- 91pinse 的 HLS 在线预览（m3u8 改写 + `/api/hls` 代理 + hls.js）仍没有专门做 pinse 实站实测。
- 登录后的首页可能被站点重定向到 `email_verify.php`（本次新登录的临时会话就跳到了邮件验证页）；`account_login` 现在看 `/index.php`（跟随重定向）里的「退出」判定，已实测 OK；若站点以后调整验证流程需再看。
- 「打开本地文件」的后端 `POST /api/open-file` 用 mock 的 `os.startfile` 单测过（`test_open_file_endpoint_uses_system_default_player`），没有在真机上实际点开（点一下会启动系统默认播放器窗口）；可让用户试一下。
- 新 exe 图标：PyInstaller 日志有 `Copying icon to EXE`、`desktop.py` 启动无报错（冒烟通过）；可右键 exe → 属性 → 图标核对视觉效果。

### P2 · 其它
- 根目录有三个旧 exe 可删：`91Fetch-1.3.0-old.exe`（71,044,638 B）、`91Fetch-1.6.0-old.exe`（71,053,489 B）、`91Fetch-1.7.0-old.exe`（71,055,660 B）（都被 `.gitignore` 的 `/*.exe` 忽略）。
- 发布相关：1.1.16–1.8.0 都**没有 push**（`main` ahead 17，本报告提交后 +1），也没有新 tag/Release；`dist/91Fetch-v1.1.15.zip` 是旧包。push / 发布需用户明确许可。
- 桌面 exe 需要 64 位 Win10/11 + WebView2 Runtime（本机 133.x 已装）；exe 未签名，SmartScreen 首次可能拦；单文件 exe 只包含程序，**不包含 downloads/ 与登录 Cookie**。
- 系统托盘 / 安装包（Inno Setup）还没做；当前是带「91」图标的绿色单文件 exe。
- `app.js` 的界面图标用 `https://unpkg.com/lucide@0.468.0/...` 远程加载（断网只是没图标）；hls.js 已本地化在 `static/vendor/`。
- 历史 `91porn [viewkey].mp4` 坏名已全部修复；`repair_misnamed_media()` 仍会在启动/轮询时自动改名（前提是 catalog 标题是真实的）。

## 7. 踩过的坑（不要再踩）

1. **91porn 详情页 `<h1>` 是站名 `91porn`**：不能覆盖列表标题，否则文件变 `91porn [viewkey].mp4`；`parse_video_page` 已过滤站名/验证页标题并支持 `h4.login_register_header`（「标题: …」）。`site.json` 老规则没有该 selector 时 parser 里也会兜底。
2. **91porn 登录页现在是滑块验证码**（`slider_captcha.php?a=new/check`；POST `x`、`track`、`dv`）；旧 `captcha.php` + `captcha_input` 流程已失效。滑块 check 必须与 login 用**同一个 httpx 会话**（cookie 要带上）；登录成功判定用首页「退出/logout」，不要用登录页文本猜（登录页自带 password/captcha 字样）。
3. **`Error -3 while decompressing data: incorrect header check`**：yt-dlp 的 urllib 会按 `Accept-Encoding: gzip, deflate, br` 自行 zlib 解压；CDN 偶发把 mp4 当压缩内容标记就会 0.0 秒报这个错。同 URL 用 httpx 完全正常。**直链 mp4 不再交给 yt-dlp**，强制 `Accept-Encoding: identity`；m3u8 仍用 yt-dlp。
4. **CDN 对 `.mp4` 可能回 `application/octet-stream`**：代理/流式输出时要按用途兜底 `video/mp4`，否则 `<video>` 不播。
5. **不要把 ffmpeg 路径交给 yt-dlp**：imageio-ffmpeg 只有 ffmpeg 没有 ffprobe，yt-dlp 会改用 ffmpeg 拉 HLS，分片只下一半就报成功。HLS 收尾仍由 `finalize_media` 做。
6. **`retry_sleep_functions` 回调必须 `lambda *_, **__`**：yt-dlp RetryManager 调用参数不统一。
7. **`state.json` 写冲突**：临时文件名必须带 pid+tid 并加 `_atomic_write_lock`，否则 Windows `PermissionError(32)`。
8. **签名没过期 ≠ 链接能用**：`drop` 要清 `stream_url`；手动重试要重置 `_failed_streams` / `_yield_counts`。
9. **异常分支必须 `save_state()`**（暂停早退分支 1.2.0 也补了）；否则刷新后状态回滚。
10. **pinse 的 viewkey 在路径里**（`/v/475058`）；`viewkey_path_regex` 兜底。
11. **切站点不能 merge 规则**：整份替换并过滤未知键。
12. **播放接口顺序**：先 GET 详情页拿 Cookie 再 POST playback（带 `X-Requested-With` + 同源 Referer/Origin）。
13. **`web.py` 的 `ROOT = Path.cwd()`**：不在项目根启动找不到 `site.json`；`desktop.py` 已经 chdir；冻结 exe 的根是 exe 目录。`web.py` 里 `time` 是从 `time` 模块导入的**函数**，没有 `time.time_ns()`（用 `int(time()*1000)`）。
14. **PyInstaller**：`--windowed` 下 `sys.stdout/stderr` 为 None（desktop 已重定向 devnull）；必须 `collect_all('webview'/'yt_dlp'/'imageio_ffmpeg')` + `collect_submodules('uvicorn')` + 静态资源与 `site.example.json`；用 `91Fetch.spec` 重打最省事。运行中的 exe 不能被覆盖（可改名让位后复制新 exe）。
15. **数据目录跟着 exe**：`dist/91Fetch.exe` 单独运行会在 `dist/` 下新建 `downloads`；要给用户用根目录 `91Fetch.exe`（沿用现有数据）。
16. **HLS 代理安全**：`/api/hls?u=` 只允许该 key 播放列表/直链出现过的域名（`_hls_hosts`），不要放开成任意 URL 代理。
17. **前端缓存串**：改 `app.js`/`styles.css` 后把 `index.html` 的 `?v=46` +1，并同步 `tests/test_web.py` 的断言（当前断言 `app.js?v=46`）。
18. **不要让两个实例共用同一 downloads/**：网页模式 8765 与桌面 exe 同时跑会抢 `state.json`；交付时用桌面 exe 即可。
19. **播放器键盘不要重复绑定**：Chromium 的 `<video controls>` 原生就处理空格（播放/暂停）与 ↑/↓（音量 ±5%）；再绑就会「按一下切两次」。原生 ←/→ 只跳 1%（6 秒视频跳 0.06 秒），所以 ←/→ 由页面统一改成 ±5 秒（`preventDefault` 压掉原生微小跳转）；视频失焦（点过弹窗空白）时空格/↑/↓ 由页面兜底 0.05 步进；打开播放器后 `video.focus()`。
20. **WebView2 原生 `confirm()` 的标题会带 `127.0.0.1:端口 显示` 且贴页顶**：所有确认都改用页面内 `uiConfirm()`（`#confirmModal`，屏幕居中，Esc 取消/Enter 确定），不要再用 `window.confirm`。
21. **91pinse 没有登录接口**：`/login.php`、`/captcha.php`、`/slider_captcha.php` 都 404；滑块登录只对 91porn.com 有用。切站点时 `site.json` 会被整份替换（`site_book`），当前 `site.json` 是 pinse 配置；`prefer_hd=true`。
22. **91porn 的 `/` 是 18 岁提示页**（2724 字节，无「退出/登录」）：判断登录状态/登录成功必须 GET `/index.php`（会跟随重定向，可能到 `email_verify.php`）；只看 `/` 会永远「未登录」，登录成功后也不保存 Cookie（1.8.1 已修）。
23. **内置账号登录固定用 91porn.com（`auth_site_config()`）**，不能用当前启用站点：启用站点是 91pinse 时没有 login.php/captcha.php/slider_captcha.php（404），登录界面拿不到滑块题（1.8.1 已修）。
24. **新账号每日观看上限**：页面文案「注册未满 7 天的账号每天最多观看 10 个最新视频，您今天已达上限。5 天前的视频不受限制。」→ 页面没有播放源；`view_limit_reached` / `VIEW_LIMIT_HINT` 已明确提示，别误判成页面结构变化（1.8.1）。

## 8. 构建 / 提交 / 发布流程

```powershell
# 1) 改版本：pyproject.toml + src/viewkey_batch/__init__.py 两处一致
#    规则：修 bug 第三位 +1（1.6.0→1.6.1）；新增功能第二位 +0.1.0（1.6.0→1.7.0）
# 2) 测试
.venv\Scripts\python.exe -m pytest tests -q
node --check src\viewkey_batch\static\app.js
# 3) 本地提交（每次只做一件事；用户规则：未明确许可不得 push）
git add -A; git commit -m "fix/feat/docs: ..."
# 4) 打包桌面 exe（必要：改过 Python 源码 / static / 依赖后都要重打）
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean 91Fetch.spec
Copy-Item dist\91Fetch.exe .\91Fetch.exe -Force
# 5) 冒烟（可选，自动开窗 4.5s 关闭）
$env:VIEWKEY_DESKTOP_SMOKE='1'; $env:VIEWKEY_DESKTOP_SMOKE_OUT="$env:TEMP\91fetch-smoke.txt"
$env:VIEWKEY_DATA_DIR='...临时数据目录...'; .\91Fetch.exe; Get-Content $env:VIEWKEY_DESKTOP_SMOKE_OUT
```
发布（push / tag / Release）沿用旧版流程（本机无 `gh`，GitHub API 必须走 `http://127.0.0.1:7897` 代理，token 从 `git credential fill` 取、不要打印）：**只有用户明确同意才做**。命名：标题 `91Fetch vX.Y.Z`、tag `vX.Y.Z`、资产 `91Fetch-vX.Y.Z.zip`。

## 9. 交接前已核对的清单

- [x] `git status` 干净，`HEAD = 6f92cc2`（本报告提交后 +1），`main` 领先 `origin/main` 21 个本地提交（未推送）
- [x] `pyproject.toml` / `__init__.py` 版本 = `1.9.0`
- [x] `.venv/Scripts/python.exe -m pytest tests -q` → `173 passed`
- [x] `node --check src/viewkey_batch/static/app.js` 通过
- [x] 根目录 `91Fetch.exe` = `dist/91Fetch.exe`（1.9.0 构建，71,104,026 B，21:44；PyInstaller 日志 `Copying icon to EXE`，圆角 91 图标）；冒烟通过（title=91Fetch、nav=3、exit 0）
- [x] ego-browser 实测 1.9.0：品牌位/ favicon 用圆角 logo.png（加载成功）、顶栏「使用说明」按钮在品牌与搜索之间（brandRight 170 < helpLeft 188 < helpRight 283 < searchLeft 397）、点击弹居中说明弹窗（两条文案、无 127.0.0.1）、「我知道了」/Esc/点遮罩均可关闭
- [x] 真实登录实测 1.8.1（临时数据目录，用户账号 `baibaishow`）：滑块相关匹配 → check「验证通过」→ login 成功（11 条 Cookie）→ `/api/account/verify`「已登录」；用户手动复制的 `downloads/cookies.txt` 也实测有效（`/index.php` 有用户名+退出）
- [x] 在线播放 9196c585… 失败原因已定位：今日新增视频 + 新账号每日 10 个最新视频上限已到（页面提示），1.8.1 已给出明确提示
- [x] 未 push、未打新 tag、未发新 Release（最后一次发布仍是 v1.1.15）
- [ ] 当前激活站点 91pinse 的 HLS 在线预览未做专门实测（分片 / 拖动 / AES）
- [ ] 「打开本地文件」真机实际弹窗未测（后端用 mock 单测）；exe 图标视觉效果未逐像素核对

## 10. 更多上下文

- 每版改动细节：`CHANGELOG.md`（1.1.6 → 1.6.0 全部记录与实测数据）
- 使用说明：`README.md` / `README_EN.md`（桌面版、构建命令、快捷键、右键菜单、滑块登录）
- 旧交接报告（1.1.15 状态与更早的踩坑）：`git show 6a48c7e:HANDOVER.md`
- 运行日志：`downloads/app.log`（登录、滑块、下载、状态修复都会写 INFo/WARNING/ERROR）
- 11-15 / 11-16 的早期排查记录：`.workbuddy/memory/2026-11-15.md`、`.workbuddy/memory/2026-11-16.md`（gitignored）
- 用户长期规则：中文沟通、目标明确就直接推进、项目开发每次可验证节点都本地 commit、**未经明确许可不 push**、不删 `downloads/`、版本号规则（bug +0.0.1 / 新功能 +0.1.0）
