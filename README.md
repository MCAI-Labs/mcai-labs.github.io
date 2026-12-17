# 沐宸AI · MCAI Labs

[沐宸AI 技术网站](https://mcai-labs.github.io/) · [GitHub 组织主页](https://github.com/MCAI-Labs) · [学习导航](https://github.com/MCAI-Labs/roadmap) · [部署记录](https://github.com/MCAI-Labs/mcai-labs.github.io/actions/workflows/pages.yml)

教程以四个公开仓库的 `main` 为准。Rust 读取编号课时，转换相对链接并生成 Zola 内容。站点不执行教程代码。页面署名与源码入口保留，发布版本见 [revisions.txt](https://mcai-labs.github.io/revisions.txt)。

| 栏目 | 课时目录示例 | 站内地址 |
| --- | --- | --- |
| [AI 编程实战](https://github.com/MCAI-Labs/ai-coding) | ai-001-agents-md | [AI-001 在线阅读](https://mcai-labs.github.io/ai-coding/ai-001/) |
| [Rust 100 讲](https://github.com/MCAI-Labs/rust-course) | rs-001-hello-display | [RS-001 在线阅读](https://mcai-labs.github.io/rust-course/rs-001/) |
| [Rust 嵌入式](https://github.com/MCAI-Labs/embedded-rust) | er-001-screen-refresh | [ER-001 在线阅读](https://mcai-labs.github.io/embedded-rust/er-001/) |
| [开源工坊](https://github.com/MCAI-Labs/open-source-lab) | os-001-topic-name | [OS-001 在线阅读](https://mcai-labs.github.io/open-source-lab/os-001/) |

## 新增一课

在对应仓库的章节下添加小写编号目录，放入按[课程模板](https://github.com/MCAI-Labs/roadmap/blob/main/templates/lesson.md)撰写的 README.md。首行示例为 `# AI-002 · 课名`，接着提供中文摘要、English summary、实验表格、FAQ 与折叠参考解法。正文使用可信的 Markdown 和仓库内相对路径。栏目页自动列出新编号，首页保持每栏第一课。

网站仓库推送到 main 或手动运行工作流时立即构建。定时任务在每小时第 17 分钟检查四个来源，GitHub 可能延迟启动。若四个提交号与线上一致则跳过发布。同步、构建或链接检查失败时保留上一次成功部署。修复来源后可以手动运行。发布权限仅交给部署作业，无需额外个人令牌。

## 本地运行

使用 Bash、GitHub CLI、Rust stable、Zola 0.23.6 和 Python 3。先让 gh 可以读取公开仓库。

```sh
bash scripts/sync.sh
bash scripts/build.sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

`sources/`、`content/`、`static/revisions.txt`、`public/` 为生成目录或文件，构建会替换其中的内容。手写专题放在 `pages/`，页面模板在 `templates/`。切勿将本地凭据提交到仓库。

原创教程由沐宸AI · 皮哥及贡献者按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提供。站内教程按网页版式处理了路径和标题。各项目代码与引用材料遵循来源仓库许可，人物插画与标识不在教程授权范围内。

工作流使用 Chrome 在 390 px 和 1440 px 宽度检查产物，测试搜索、跳转、目录与折叠答案。安装 Chrome 和 Node.js 后可在构建目录运行 `npm ci --ignore-scripts` 与 `npm test`。

## 搜索与引用

完整构建在 Zola 输出后运行 `scripts/metadata.py`，从同一份页面元数据生成 JSON-LD 和[文本索引](https://mcai-labs.github.io/llms.txt)。单独执行 `zola serve` 仅供预览模板。教程引用页展示对应仓库快照，提交号来自[同步清单](https://mcai-labs.github.io/revisions.txt)，不代表教程的首次发表时间。

新增教程后，检查正文摘要、作者、常见问题和源码路径。执行 `bash scripts/build.sh` 核对规范网址、[站点地图](https://mcai-labs.github.io/sitemap.xml)、面包屑、分享图、来源版本和文本索引。文本索引是可选阅读入口，不保证搜索收录或 AI 引用。
