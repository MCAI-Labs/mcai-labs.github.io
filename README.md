# 沐宸AI · MCAI Labs

[沐宸AI 技术网站](https://www.mcai-labs.com/) · [GitHub 组织主页](https://github.com/MCAI-Labs) · [学习导航](https://github.com/MCAI-Labs/roadmap) · [部署记录](https://github.com/MCAI-Labs/mcai-labs.github.io/actions/workflows/pages.yml)

教程以四个公开仓库的 `main` 为准。Rust 读取编号课时，转换相对链接并生成 Zola 内容。站点不执行教程代码。页面署名与源码入口保留，发布版本见 [revisions.txt](https://www.mcai-labs.com/revisions.txt)。

| 栏目 | 课时目录示例 | 站内地址 |
| --- | --- | --- |
| [AI 编程实战](https://github.com/MCAI-Labs/ai-coding) | ai-001-agents-md | [AI-001 在线阅读](https://www.mcai-labs.com/ai-coding/ai-001/) |
| [Rust 100 讲](https://github.com/MCAI-Labs/rust-course) | rs-001-hello-display | [RS-001 在线阅读](https://www.mcai-labs.com/rust-course/rs-001/) |
| [Rust 嵌入式](https://github.com/MCAI-Labs/embedded-rust) | er-001-screen-refresh | [ER-001 在线阅读](https://www.mcai-labs.com/embedded-rust/er-001/) |
| [开源工坊](https://github.com/MCAI-Labs/open-source-lab) | os-001-topic-name | [OS-001 在线阅读](https://www.mcai-labs.com/open-source-lab/os-001/) |

## 同步公众号文章

[创刊篇 OS-000](https://github.com/MCAI-Labs/open-source-lab/tree/main/essays/os-000-opening) 的正文在开源工坊维护。网站从该目录的 README 取正文，保留信纸模板、独立网址、FAQ 和英文摘要。[AI-001](https://github.com/MCAI-Labs/ai-coding/tree/main/03-context-engineering/ai-001-agents-md) 在同一份 README 中先放文章，再放配套实验。

配图与正文一起提交，单独一行写 `![图片说明](images/1.jpg)`。编号 0 用于封面，创刊篇由信纸模板显示封面。构建时从同一提交复制图片，生成两种宽度的 WebP。更改公众号原稿后需先更新对应 README，网站构建不会读写微信草稿。

## 新增一课

在对应仓库的章节下添加小写编号目录，放入按[课程模板](https://github.com/MCAI-Labs/roadmap/blob/main/templates/lesson.md)撰写的 README.md。首行示例为 `# AI-002 · 课名`，接着提供中文摘要、English summary、实验表格、FAQ 与折叠参考解法。正文使用可信的 Markdown 和仓库内相对路径。栏目页自动列出新编号，首页展示最近六篇。可在首个二级标题前单列 `**发布日期** 2026-12-17`，使用真实发布日期。首批四篇采用首次公开提交日期，缺日期的后续课程排在有日期的课程之后。

网站仓库推送到 main 或手动运行工作流时立即构建。定时任务在每小时第 17 分钟检查四个来源，GitHub 可能延迟启动。若课程提交号和公开项目数据均与线上一致则跳过发布。同步、构建或链接检查失败时保留上一次成功部署。修复来源后可以手动运行。发布权限仅交给部署作业，无需额外个人令牌。

## 本地运行

使用 Bash、GitHub CLI、Rust stable、Zola 0.23.6 和 Python 3。先让 gh 可以读取公开仓库。

```sh
rustup target add wasm32-unknown-unknown
bash scripts/sync.sh
bash scripts/build.sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

`sources/`、`content/`、`static/revisions.txt`、`public/` 为生成目录或文件，构建会替换其中的内容。手写专题放在 `pages/`，页面模板在 `templates/`。切勿将本地凭据提交到仓库。

原创教程由沐宸AI · 皮哥及贡献者按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供。站内教程按网页版式处理了路径和标题。各项目代码与引用材料遵循来源仓库许可，人物插画与标识不在教程授权范围内。

工作流使用 Chrome 在 360 px、390 px 和 1440 px 宽度检查产物，测试搜索、跳转、目录与折叠答案。安装 Chrome 和 Node.js 后可在构建目录运行 `npm ci --ignore-scripts` 与 `npm test`。

## 搜索与引用

完整构建在 Zola 输出后运行 `scripts/metadata.py`，从同一份页面元数据生成 JSON-LD 和[文本索引](https://www.mcai-labs.com/llms.txt)。单独执行 `zola serve` 仅供预览模板。教程引用页展示对应仓库快照，提交号来自[同步清单](https://www.mcai-labs.com/revisions.txt)，不代表教程的首次发表时间。

新增教程后，检查正文摘要、作者、常见问题和源码路径。执行 `bash scripts/build.sh` 核对规范网址、[站点地图](https://www.mcai-labs.com/sitemap.xml)、面包屑、分享图、来源版本和文本索引。文本索引是可选阅读入口，不保证搜索收录或 AI 引用。

## 阅读功能与域名配置

- [RSS 订阅](https://www.mcai-labs.com/rss.xml) 提供全部正式课时的标题、摘要和原文链接。按发布日期与课号倒序排列，使用稳定的课程编号作为 GUID。仓库没有统一发布日期，订阅源不填推测日期。
- 按 `/` 搜索正文、示例代码、FAQ 与专题，多个词用空格分隔，回车打开首项。全文索引首次打开搜索时才下载，查询在浏览器内完成。
- 教程按首页栏目顺序、栏内编号排列。文末提供相邻课时链接。窄屏可展开本课目录，进度条以正文为准。复制失败时选中代码供手动复制。
- 网站构建、robots.txt、RSS、定时检查和测试从 `zola.toml` 的 `base_url` 获取 HTTPS 根地址。`bash scripts/preview-domain.sh` 在完整构建后用临时目录测试备用地址，不发布。正式迁移还需单独配置 DNS、GitHub Pages、站长平台和外部 README 链接。
- 发布前使用隔离的 Chrome 检查构建产物。发布后运行 `npm test -- --live` 检查实际站点，剪贴板测试限于 CI 的临时浏览器。

## 第七期 · 学习与实践

- [学习路线](https://www.mcai-labs.com/roadmap/) 按栏目列出已上线的教程，课程难度、先修知识和实验映射见 `scripts/learning.py`。各栏目页的章节和计划课时来自同次同步的仓库首页 README 表格（末两列为「已上线课时」和「计划课时」）。官网以实际生成的课时页面判断上线状态，完整规划维护在 [roadmap](https://github.com/MCAI-Labs/roadmap/blob/main/series/content-roadmap.md)。项目数据来自四个公开 GitHub 仓库，每次同步仅保存 Stars、Forks 和最近推送的 UTC 日期。
- [在线实验](https://www.mcai-labs.com/labs/) 使用独立 Rust 模块 `labs/lib.rs`。先运行 `rustup target add wasm32-unknown-unknown`，再运行完整构建。AGENTS.md 仅做本地启发式检查，输入不保存。刷屏为按行模拟，不包含硬件时序。MQTT 采用 OS-001 版本的具体主题名规则。
- [我的学习](https://www.mcai-labs.com/me/) 支持标记完成、收藏、继续阅读、导入和导出。课程与实验记录保存在当前站点的 localStorage，退出或隐藏页面时记录滚动位置。阅读设置单独保存，不包含在备份中。公众号入口提供搜索指引，未嵌入第三方统计。
- 部署后 Chrome 验证三个宽度下的搜索、阅读、实验与本地数据恢复。质量检查使用 `python3 scripts/monitor.py` 检查 HTTPS、路径与 301，额外跳转发出警告，终点或状态异常会失败。发布后用 Lighthouse 12.8.2 检查首页和实验室，分数写入 Actions 摘要。没有内容变化的定时检查只执行跳转监测。

## IndexNow 文章推送

主分支部署前，工作流比较四个栏目中编号文章的标题、摘要、分享图和正文，包含创刊篇。首次建立清单时推送全部文章。后续仅推送新增或变化的文章，导航、源码版本号和项目统计单独变化时跳过。删除文章不在本次推送范围内。

Pages 部署和线上浏览器检查通过后，`indexnow` 任务回读线上清单、公开验证文件和目标文章，内容一致才向 Bing 批量提交。根目录的 `indexnow.json` 和验证文本均为公开文件，无需 Bing 账号密钥。HTTP 200 表示收到，202 表示等待验证，均不代表已收录。

清单记录部署版本。推送失败时在原 Actions 运行中重跑失败任务，复用原构建的变更列表。重新部署相同内容会跳过推送。本地可运行 `python3 -m unittest discover -s scripts -p 'test_indexnow.py'`，测试使用模拟响应。

## Google 与 Bing 每日 SEO 报告

站点地图按文章内容指纹维护 `lastmod`。迁移时沿用已发布文章的发布日期作基线，之后新增和实质更新记录 UTC 构建时间，普通重建沿用上次时间。线上地图与构建摘要一致时，地图有变化才调用 [Sitemaps API](https://developers.google.com/webmaster-tools/v1/sitemaps/submit)。提交地图不等于请求单个网址编入索引。

[双平台 SEO 工作流](https://github.com/MCAI-Labs/mcai-labs.github.io/actions/workflows/search-console.yml) 每天北京时间 09:37 计划运行，也可从 main 手动运行。默认只读，勾选 Resubmit 可补交地图。Google 摘要列出每篇文章的收录判断、覆盖情况、上次抓取时间。未收录会生成警告，接口错误会使任务失败。未配置授权时只校验公开地图，摘要显示未查询。提交失败请重跑原任务或手动补交。

### 查看 AI 快讯的收录记录

在上述工作流选择一次定时运行，或从 main 保留默认选项运行一次只读检查。打开运行摘要，在 Google 和 Bing 表格中查找日期和期次。每次只读检查还会在 Artifacts 中按平台保留两份 JSON 快照，保留期设为 90 天。快照只含公开网址、时间、状态及简要原因。重跑按尝试编号分开保存。

1. 从已上线的站点地图和文章清单核对正式网址。优先检查北京时间今天和前六天的快讯，同一天按晚报、午报、早报倒序，只检查存在的期次。归档和微信、抖音渠道入口不参与逐页查询。
2. 继续检查全部教程和品牌故事，再轮查最多两个较早日期的快讯。日期取自网址，修订旧文不会改变所属期次。Bing 逐页间隔 7 秒，遇到限流即停，剩余行标记未查询。
3. [Google 网址检查](https://developers.google.com/webmaster-tools/v1/urlInspection.index/UrlInspectionResult) 根据覆盖原因、抓取和收录证据判断是否发现，没有首次发现时间。Bing 的发现和抓取日期来自 [UrlInfo](https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.urlinfo?view=bing-webmaster-dotnet)，缺少单页收录结论时标记为「待确认」。时间使用 UTC，空值表示未提供。站点更新时间和 IndexNow 回执都不能用作抓取时间。

Pages 发布时的地图提交与逐页检查维持原有范围。手动补交地图、只查首批 40 篇教程和只查指定课号均不扩展到快讯。只读监控不会触发部署或重复提交网址。

### Bing 监控

在仓库的 Actions Secrets 中配置 `BING_WEBMASTER_API_KEY`。该密钥来自 Bing Webmaster Tools 的 API access，与 IndexNow 公开验证文件用途不同。只在 Bing 查询步骤中注入，调用范围限定在 www 站点。请勿输出请求地址、密钥或原始错误响应。

工作流先用 GetFeeds 核对本站地图的处理状态与网址数量。地图网址数和收录数分开显示。

同一份运行摘要中，[GetCrawlStats](https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.getcrawlstats?view=bing-webmaster-dotnet) 提供最近一期全站索引量，范围包含首页和栏目等非文章页面。[GetUrlInfo](https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.geturlinfo?view=bing-webmaster-dotnet) 逐篇读取发现时间、最近抓取时间和 HTTP 状态。抓取成功不能证明单页已收录，准确结论以 [Bing URL Inspection](https://www.bing.com/webmasters/urlinspection) 为准。空数据、未配置与查询错误分别标记。两个步骤各自写入摘要，查询失败会使运行失败。监控不会发起索引请求。

### 搜索效果统计

独立工作流 `search-performance.yml` 按北京时间每日 11:23 或手动运行，先测试，再分开查询两家平台。Google 通过下方已授权的可复用工作流执行，只允许读取 Search Analytics。专用参数 `read_performance` 默认关闭，启用时只读统计，跳过站点验证、地图提交和逐页检查。Bing 只查询全站流量和热门词。该工作流不触发 Pages，也不写入官网。

Google 按太平洋时间统计七天已定稿的网页搜索，全站汇总与关键词独立查询。Bing 以接口的日期汇总最近七日，另列按周更新的热门词及平均展示位置。缺少日期、匿名查询和未提供的全站排名均不以零代替。两家各保留返回结果中按展示量排序的前 100 个词。

运行日志不打印统计内容。仅上传使用 `.github/search-recipient.pem` 公共证书加密的 CMS 文件，保留七天。私钥由接收端离线管理，不提交至仓库。轮换时应先验证新证书收发，保留旧私钥直至旧报告处理完毕。离线测试依赖 Python 3.11 及以上和 OpenSSL 3。

### Google 无私钥授权

使用独立 Google Cloud 项目，启用 Search Console API、Site Verification API、IAM、IAM Credentials 和 Security Token Service。专用服务账号仅验证 `https://www.mcai-labs.com/` 网址前缀的所有权，不验证根域名，不改 DNS。

使用 [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)，单独建立身份池和 GitHub OIDC 提供方，issuer 为 `https://token.actions.githubusercontent.com`。映射 `google.subject=assertion.sub,attribute.repository_id=assertion.repository_id`，提供方限定以下条件。

```text
assertion.repository_owner_id == '370265926' &&
assertion.repository_id == '1500655568' &&
assertion.ref == 'refs/heads/main' &&
assertion.job_workflow_ref == 'MCAI-Labs/mcai-labs.github.io/.github/workflows/search-console.yml@refs/heads/main' &&
assertion.event_name in ['push', 'schedule', 'workflow_dispatch']
```

仅在专用服务账号上向该池的 `attribute.repository_id/1500655568` 主体集授予 `roles/iam.workloadIdentityUser`。将提供方完整资源名和服务账号邮箱分别写入仓库 Actions 变量 `GSC_PROVIDER`、`GSC_ACCOUNT`。不保存 JSON 私钥。

首次接入时，在 main 手动运行收录工作流，仅勾选 prepare_file。将 www-verification 产物中的文件名通过标准输入交给 `gh secret set GSC_PUBLIC_FILE`。每次生产部署都用该配置生成 Google 公开验证文件，需持续保留。只在首次验证或修复时将仓库变量 `GSC_SETUP` 设为 `true`，触发 Pages 部署。工作流回读验证文件、确认网址前缀所有权并注册站点，随后提交地图和检查文章。成功后删除 `GSC_SETUP`，再手动运行默认只读检查。后续仅在地图变化或明确勾选补交时提交。定时任务使用只读范围。

停用时撤销服务账号绑定，移除部署验证文件的步骤并重新部署，在 Search Console 取消该服务账号的验证，最后清除相关仓库配置。

本地回归使用 `python3 -m unittest discover -s scripts`，不调用 Google 或 Bing。
