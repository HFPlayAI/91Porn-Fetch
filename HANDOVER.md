# 91Fetch 项目移交报告

> 交接时间：2026-12-23 01:05　|　交接版本：**1.6.0**　|　仓库：`https://github.com/HFPlayAI/91Porn-Fetch.git`（分支 `main`）

## 1. 一句话说清这个项目

91porn 系视频站的桌面工具（采集 + 浏览 + 在线播放 + 下载）：Python 3.11+ 后端（FastAPI）+ 原生 JS 前端（无构建步骤）+ **pywebview/WebView2 桌面窗口**，打包成单个 `91Fetch.exe`。

- 直链 mp4（classic，`/view_video.php?viewkey=xxx`）：页面内联 `strencode2(...)`，**下载用 httpx 流式 + Range 续传**（不走 yt-dlp），在线播放走 `/api/stream` 代理。
- HLS（pinse，`/v/<id>`）：先 `POST /api/videos/<id>/playback` 取 m3u8；**下载仍交给 yt-dlp**（TS 分片转封装另做），在线播放把 m3u8 改写成 `/api/hls` 代理 + 前端 hls.js。
- 不再需要浏览器标签页或常驻 cmd：双击 `91Fetch.exe` 即开原生窗口。

## 2. 接手时的事实（冻结点）

| 项 | 值 |
|---|---|
| HEAD | `97949d1 fix: 账号登录接入新版滑块验证码，修复最新视频无法播放/下载（1.6.0）` |
| 与远端 | `main` 比 `origin/main` **领先 9 个本地提交**（未 push；按用户约定，push 必须单独确认） |
| 版本号 | `pyproject.toml` = `1.6.0`，`src/viewkey_batch/__init__.py` = `1.6.0` |
| 测试 | `164 passed`（`.venv/Scripts/python.exe -m pytest tests -q`，10 个测试文件） |
| 已发布 | 最新 Release 仍是 `v1.1.15`；1.1.16–1.6.0 只做了本地提交，**没有** push / tag / Release |
| exe | 根目录 `91Fetch.exe` = `dist/91Fetch.exe` = 1.6.0 构建（71,053,489 B，2026-12-23 01:02）；`91Fetch.spec` 已提交 |
| 旧文件 | 根目录 `91Fetch-1.3.0-old.exe`（71,044,638 B，被 `.gitignore` 的 `/*.exe` 忽略），可删 |
| 数据 | `downloads/`：91 completed / 9 failed / 0 queued / 0 downloading；`videos/` 92 个文件（91 mp4 + 1 `.part`），约 6,869 MB；`catalog.jsonl` 5,140 行 |
| 登录态 | **没有 `downloads/cookies.txt`** → 当前未登录（设置中心滑块登录刚做好，用户还没完成登录） |
| 失败任务 | 7 条「仅限登录用户观看」+ 2 条旧版 yt-dlp 的 `Error -3 while decompressing data: incorrect header check`（`4afe7d63…`、`e478ba…`，重试应可成功） |
| 设置 | `workers=1`、`fragments=5`、`ui_refresh_seconds=1`、`proxy=http://127.0.0.1:7897`、`folder_mode=flat`、`download_dir` 为绝对路径 `…\downloads\videos` |
| 站点 | `sites.json` 激活 `91porn-com`（classic）；`91pinse`（pinse）已添加但未激活 |
| 运行状态 | 没有 `91Fetch.exe` 进程；8765 / 8799 无监听 |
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
.venv\Scripts\python.exe -m pytest tests -q                     # 164 passed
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
| `web.py` | 2628 | FastAPI（35 条路由 + 1 中间件）、Store/状态读写、DownloadScheduler、`download_one`/`finish_download`、在线播放（`/api/play`、`/api/stream`、`/api/hls`）、媒体路由 `/api/media`、文件名修复、账号登录（滑块验证）、HLS 改写与主机白名单、日志 |
| `downloader.py` | 455 | `BatchDownloader`：直链 mp4 走 `_attempt_direct`（httpx 流式 + Range 续传 + progress 回调，`downloader.py:357`），m3u8 走 yt-dlp；`_attempt`（:256）、`_target_dir`（:332）、`_finish_media_file`（:345）、`is_stalled_error`/`is_drop_error`（:168，含 SSL EOF/握手超时/`bytes, expected`）、`finalize_media`/`validate_media_file`/`ffmpeg_exe` |
| `parser.py` | 371 | 列表/详情解析；标题清洗与过滤（`is_generic_page_title` :98、`requires_login` :120、`parse_video_page` :297，跳过站名 `<h1>91porn</h1>`/验证页标题、支持 `h4.login_register_header` 去「标题:」前缀） |
| `desktop.py` | 122 | pywebview 桌面入口：随机端口起 uvicorn 线程 → WebView2 窗口 1280×880；`project_root()`（frozen=exe 目录）、`resource_root()`（`_MEIPASS`）、`ensure_site_config()`、冒烟钩子 |
| `crawler.py` | 136 | 翻页、`resolve()`（详情页取流，先判 `requires_login` 再解析）、`resolve_stream()`（pinse 播放接口）；`LOGIN_REQUIRED_HINT` :18 |
| `sites.py` | 392 | `SiteBook`：`sites.json` 读写、增删切换、整份替换 `site.json`、Cookie 域名迁移、代理格式化 |
| `http.py` | 180 | `make_httpx_client`、`RateLimitedClient`（限速/退避/挑战页检测）、`load_cookies`、`DEFAULT_HEADERS` |
| `models.py` | 152 | `VideoItem`（`filename` = `标题 [identity]`；identity=viewkey）、`SiteConfig` |
| `cache.py` | 222 | 列表快照缓存（10 分钟）+ `PrefetchQueue` |
| `cli.py` | 220 | 命令行采集/下载（不走桌面壳） |
| `profiles.py` | 162 | `classic` / `pinse` 规则模板（classic `title_selectors` 已加 `h4.login_register_header`） |
| `static/app.js` | 1729 | 全部前端：`render()` :179、`openPlayer()` :328（本地/在线自动切换 + hls.js）、`openVideoContextMenu()` :381（右键 播放/下载）、`refreshCaptcha()` :815 / `bindSlider()` :852（滑块登录）、键盘控制、下载轮询与完成 Toast、状态徽标 |
| `static/index.html` | 283 | 单页骨架；滑块验证 UI、播放器弹窗（含快捷键说明）、右键菜单；资源版本 `?v=43`（改 JS/CSS 后 +1 并同步 `tests/test_web.py` 断言 `app.js?v=43`） |
| `static/styles.css` | 408 | 样式（新增播放器、右键菜单、滑块、下载中徽标） |
| `static/vendor/hls.min.js` | — | 内置 hls.js 1.5.20（Apache-2.0，`hls.LICENSE.txt` 同目录），415 KB |
| `91Fetch.spec` | — | PyInstaller 配置（收集 `webview`/`yt_dlp`/`imageio_ffmpeg`、`uvicorn` 子模块、静态资源、`site.example.json`） |

测试：`tests/` 10 个文件 164 例。重点：`test_web.py`（58 例，路由/调度/媒体/流代理/HLS 改写/滑块登录/文件名修复/状态自愈）、`test_downloader.py`（直链 httpx 下载与 Range 续传、不完整重试）、`test_parser.py`（标题过滤）、`test_crawler.py`（登录限制页）、`test_profiles.py`、`test_sites.py`。

关键函数行号（`web.py`）：`reconcile_download_state` :730、`download_one` :1009、`finish_download` :1156、`collect_downloads` :1578、`media` :1721、`resolve_playable_stream` :1738、`play_info` :1769、`stream_media` :1785、`hls_resource` :1811、`scan_media_files` :1903、`valid_media_for_key` :1932、`repair_misnamed_media` :1948、`_rewrite_hls_playlist` :2020、`_proxy_media_request` :2065、`account_captcha` :2398、`account_slider_check` :2449、`account_login` :2484。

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
- `app.js openPlayer(key)`：已下载（`downloadedKeys` 或 `state=completed`）→ `video.src=/api/media?key=`（本地 FileResponse，Range）；未下载 → `GET /api/play?key=` 拿 `{kind: local|mp4|hls, src}` → `playInPlayer()`：mp4 直接 `<video src="/api/stream?key=...">`；hls 用内置 `Hls.js`（`loadSource("/api/stream?key=...")`）。弹窗内有 `#playerHint`（「正在解析在线播放地址…」/ 错误原因）。
- `/api/stream`（`web.py:1785`）：`resolve_playable_stream()`（新鲜直链复用，否则 `Crawler.resolve()` 并写回 store/catalog；空直链报 502；登录限制由 `Crawler.resolve` 抛带提示的 RuntimeError）；mp4 → `_proxy_media_request()` 透传 Range/206（上游 `application/octet-stream` 时兜底 `video/mp4`）；m3u8 → 拉取后 `_rewrite_hls_playlist()` 改写。
- `/api/hls?key=&u=`：用 `_hls_hosts[key]` 做**每视频域名白名单**（只允许该视频流/播放列表出现过的域名），透传分片/子列表/AES 密钥（Range 照传）；其它域名 403。
- 中间件 `disable_local_cache` 对 `/api/media`、`/api/stream`、`/api/hls` 不加 `no-store`（否则浏览器不能缓存/拖动进度条）。
- 键盘控制（弹窗打开且焦点不在 input/textarea/select/button/a 上时）：`空格` 播放/暂停、`←/→` ±5 秒、`↑/↓` 音量 ±10%（静音时按上取消静音）、`Esc` 关闭；按键在 `#playerHint` 闪一下提示（`flashPlayerHint`）。
- 封面右键菜单（`openVideoContextMenu`）：`播放` / `下载`；已下载显示「重新下载」，排队/下载中禁用并显示「已在下载队列」；`Esc`/点空白/滚动/切视图收起。
- 封面徽标：已下载（绿）/ 下载中 xx%（蓝、loader 转圈）/ 等待下载 / 已暂停；`loadDownloads` 发现新 completed 时 `toast("下载完成：标题")`（首次加载不提示）。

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
1. `GET /api/account/captcha`：`build_client` 新会话 → GET `/login.php` → GET `/slider_captcha.php?a=new&_=<ms>`（Referer=login.php）→ 返回 `{sid, mode:"slider", w,h,p,y,bg,piece}`（bg/piece 是 data URL）。拿不到滑块则回退 `captcha.php`（`mode:"image"`）。`_login_sessions[sid] = LoginSession(created, client, slider, verified)`（TTL 600s）。
2. 前端 `bindSlider()`：拖 `#sliderKnob`，记录 `track=[[ms,x,dy],…]`，松手 POST `/api/account/slider/check` `{sid,x,track,dv}`；`dv` 由 `sliderDeviceToken()` 用浏览器 `screen/webgl/timezone/navigator.webdriver` 生成（btoa → base64url）。失败 `again` 时 600ms 后自动 `refreshCaptcha()`。
3. `/api/account/slider/check` 把 `x`、`track` JSON、`dv` POST 到站点 `slider_captcha.php?a=check`（同一会话）；`ok` 时置 `entry.verified=True`。
4. `/api/account/login`：`slider` 会话必须 `verified`；POST `login.php` 字段 `username/password/fingerprint/fingerprint2/action_login=Log In/submit=提交`（旧图片验证码额外带 `captcha_input`）；随后同会话 GET `/`，出现 `logout` 或「退出」才认为登录成功 → `save_session_cookies()` 写 Netscape `downloads/cookies.txt`；失败则根据返回 HTML 的「滑块/人机验证/验证码」「密码错误…」给出原因（**不能用登录页是否含 password/captcha 判断**，登录页本身就有这些词）。
5. 设置中心还保留「粘贴浏览器导出的 Cookie」入口（`POST /api/account/cookies`），可直接绕过内置登录。
6. 其它接口：`/api/account`（有无 cookie）、`/api/account/verify`（GET 首页看 logout/退出）、`DELETE /api/account/cookies`。

### 5.7 调度 / 多站点 / 配置
- 全局单 FIFO 队列 `DownloadScheduler`（单并发上限=settings.workers）：3 个入口全走 `enqueue`；`deferred` 冷却回队尾；`should_stop` 暂停/删除协作中断；启动不自动下载（`Store._load` 把 queued/downloading 改 paused；`reconcile_download_state` 把完整文件标 completed 并先跑 `repair_misnamed_media()`）。
- 多站点：切换站点整份替换 `site.json`（profile+rules）、Cookie 域名迁移、清缓存；旧版 `sites.json` 规则不全会从模板补齐；`site.example.json` 与 `CLASSIC_RULES` 必须一致（有测试）。
- 配置/数据文件：`site.json`、`downloads/sites.json`、`downloads/settings.json`、`downloads/state.json`（原子写：临时文件名带 pid+tid + 全局锁）、`downloads/catalog.jsonl`、`downloads/cookies.txt`、`downloads/videos/`、`downloads/thumbs/`、`downloads/cache/`、`downloads/app.log`（2MB×3 轮转）。

## 6. 已知问题与待办（接手后先看）

### P0 · 用户尚未登录（`downloads/cookies.txt` 不存在）
- 9 条 failed 中 7 条是「该视频仅限登录用户观看…」，需要用户登录后才会成功。1.6.0 已把设置中心登录改成**滑块验证码**并实测界面/接口链路：滑块题能加载、未拖动点登录会被拦（「请先拖动滑块完成验证」）、拖动后真实请求 91porn 返回校验结果（随机位置 →「验证失败，请再试一次」）。
- **没有实测过真实账号凭据的登录成功**（没有账号密码）。用户登录时让他把拼图准确拖到缺口；成功后状态应显示「已登录（N 条 Cookie）」，`downloads/cookies.txt` 出现。若仍失败：看 `downloads/app.log` 的 `login.php` / `slider_captcha.php` 记录；可让用户用浏览器登录后把 Cookie 头粘贴进设置（最稳）。
- 登录后：点「重试失败」/「下载全部未完成」，7 条登录限制 + 2 条旧解压错误应都能下（第 2 条已验证直链本身可下）。

### P1 · 2 条旧 `incorrect header check` 失败（可用新下载器重试）
- `4afe7d631e04d47bdf43`、`e478ba1b8e7a7b245b90` 的 state 还是旧错误字符串。1.5.0 起直链 mp4 改走 httpx（强制 `identity`），已实测其中一条 42,439,442 B 用 `BatchDownloader` 7 秒下完、进度事件正常。让用户重试即可（或新代码启动后不需要手动清 state）。

### P2 · 其它
- **HLS 在线预览只做了单测，没做过 pinse 实站直播**：`/api/stream` 改写、`/api/hls` 白名单/透传、hls.js 集成均在；切到 `91pinse` 时需实测（m3u8 分片、AES 密钥、子列表）。`91pinse` 目前未激活。
- 桌面 exe 需要 64 位 Win10/11 + WebView2 Runtime（本机 133.x 已装）；exe 未签名，SmartScreen 首次可能拦；单文件 exe 只包含程序，**不包含 downloads/目录与登录 Cookie**。
- 根目录遗留 `91Fetch-1.3.0-old.exe`（71 MB）可删；`/*.exe` 已 gitignore。
- 用户当前开着的窗口如果还是旧版：重新双击 `91Fetch.exe`（1.6.0）才生效；新 exe 覆盖根目录 `91Fetch.exe` 时若报「被占用」，先关程序或改名让位。
- 发布相关：1.1.16–1.6.0 都**没有 push**（`main` ahead 9），也没有新 tag/Release；`dist/91Fetch-v1.1.15.zip` 是旧包。发布需用户明确许可。
- 图标/系统托盘/安装包（Inno Setup）还没做；当前是绿色单文件 exe。
- 在设置中心登录后如果需要 VIP 高清（`prefer_hd`）或 91pinse 登录，仍受站点账号权限限制。
- `state.json` 里那 9 条 failed 的旧错误文案不会自动清（重试后才会更新）。
- `app.js` 用 `https://unpkg.com/lucide@0.468.0/...` 远程加载图标（断网只是没图标）；hls.js 已本地化在 `static/vendor/`。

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
17. **前端缓存串**：改 `app.js`/`styles.css` 后把 `index.html` 的 `?v=43` +1，并同步 `tests/test_web.py` 的断言（当前断言 `app.js?v=43`）。
18. **不要让两个实例共用同一 downloads/**：网页模式 8765 与桌面 exe 同时跑会抢 `state.json`；交付时用桌面 exe 即可。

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

- [x] `git status` 干净，`HEAD = 97949d1`，`main` 领先 `origin/main` 9 个本地提交（未推送）
- [x] `pyproject.toml` / `__init__.py` 版本 = `1.6.0`
- [x] `.venv/Scripts/python.exe -m pytest tests -q` → `164 passed`
- [x] `node --check src/viewkey_batch/static/app.js` 通过
- [x] 根目录 `91Fetch.exe` = `dist/91Fetch.exe`（1.6.0 构建，71,053,489 B）；冒烟通过（title=91Fetch、nav=3、exit 0）
- [x] 真实浏览器（ego-browser）实测过：本地播放器/在线 mp4 播放/键盘控制/右键菜单/下载中徽标/滑块登录界面与校验请求
- [x] 真实站点：直链 mp4 用新 httpx 下载器成功（42,439,442 B，7s）；滑块 `a=new` 返回题目、`a=check` 能返回校验结果；未登录时登录限制提示准确
- [x] `downloads/` 未清理：91 completed / 9 failed，92 个视频文件（1 个 `.part`），未动用户文件
- [x] 未 push、未打新 tag、未发新 Release（最后一次发布仍是 v1.1.15）
- [ ] 用户尚未完成真实账号登录（无 `cookies.txt`）——下一个 agent 接手后请引导用户完成「设置中心 → 账号登录（拖滑块）」后重试失败任务

## 10. 更多上下文

- 每版改动细节：`CHANGELOG.md`（1.1.6 → 1.6.0 全部记录与实测数据）
- 使用说明：`README.md` / `README_EN.md`（桌面版、构建命令、快捷键、右键菜单、滑块登录）
- 旧交接报告（1.1.15 状态与更早的踩坑）：`git show 6a48c7e:HANDOVER.md`
- 运行日志：`downloads/app.log`（登录、滑块、下载、状态修复都会写 INFo/WARNING/ERROR）
- 11-15 / 11-16 的早期排查记录：`.workbuddy/memory/2026-11-15.md`、`.workbuddy/memory/2026-11-16.md`（gitignored）
- 用户长期规则：中文沟通、目标明确就直接推进、项目开发每次可验证节点都本地 commit、**未经明确许可不 push**、不删 `downloads/`、版本号规则（bug +0.0.1 / 新功能 +0.1.0）
