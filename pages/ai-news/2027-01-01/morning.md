+++
title = "AI 早报｜只换一个词，AI 检测就改判了？"
description = "改一个词，AI 检测结果翻转。Excel 生成的财务模型差在哪儿？Mem 和 Anything 的用户也有两个日期值得记下。"
date = 2027-01-01
weight = 1

[extra]
edition_label = "早报"
archive_anchors = ["2027-01-01-morning"]
+++

新年好！一段话里，两处 Claude 换成 Chrome，检测工具就把「全是 AI 写的」改判为「全是人写的」。今天从这次对照说起，再看一张算偏了的表、两款要关停的工具和几条服务更新。

### 同一段话，Pangram 给出两个相反的结论

The Decoder 报道，用户 alice 把帖子中两处 Claude 换成 Chrome，Pangram 的判断从 100% AI 生成变成 100% 人工撰写。单个样本算不出整体误判率。真要判断一篇文章是谁写的，先看看草稿和修改记录。

[The Decoder](https://the-decoder.com/changing-one-word-flips-ai-detector-pangrams-verdict-from-100-percent-ai-to-fully-human/)

### Excel 生成的表格很像样，结果却差了 22.7 万美元

据 IT 之家报道，微软 Office 负责人回顾了早期 Copilot 处理复杂表格的局限。在播客主持人 Aakash Gupta 此前的一次模拟测试中，Copilot 预测的第 24 个月现金余额与标准答案相差 22.7 万美元。复核这类表格时，先看年薪和年流失率是怎样换算到每个月的。

[IT之家](https://www.ithome.com/1/050/681.htm)

### 用过 Anything 或 Mem？记下两个停服日期

TechCrunch 更新了 AI 产品停运清单。Anything 的应用搭建工具和该公司现版 Skydive 计划于 1 月 4 日下线，AI 笔记工具 Mem 计划于 1 月 15 日关闭。手里还有项目或笔记的话，趁能登录时导出一份，打开看看附件和正文是否齐全。

[TechCrunch AI](https://techcrunch.com/2026/12/31/the-ai-graveyard-a-running-list-of-projects-and-startups-that-didnt-make-it/)

### Claude 在 iPhone 上扣了款，订阅却没到账

Claude 状态页北京时间凌晨 3 点 32 分更新，iOS 端购买失败的问题已经停止，仍有少量订阅延迟生效。官方提醒，已经扣款的用户先别重复购买，可以在设置里的账单页面点「恢复购买」，未生效可隔几分钟再试。

[Claude 服务状态](https://status.claude.com/incidents/69zc2j27fhhf)

### ChatGPT 部分消息发送失败，服务已恢复

OpenAI 通报，北京时间今天凌晨 3 点 51 分至 4 点 09 分左右，部分用户在手机和网页上给 ChatGPT Work 发消息时遇到报错，部分付费用户在 Projects 中也遇到了同样的问题。官方已确认受影响的服务全部恢复。

[OpenAI 服务状态](https://status.openai.com/incidents/01MB7AAGHASVXSPJ2ZP2PPWX8S)

### llama.cpp 新版能把提示词缓存留到下次

本地运行大模型的工具 llama.cpp 发布 v1.3.0，新增对 GLM-5.4 和 MiniCPM-o 5.5 等模型的支持。服务端还加入了持久化提示词缓存。反复用同一份长文档提问时，可以对照测试复用相同开头后，等第一个字的时间缩短了多少。

[llama.cpp Releases](https://github.com/ggml-org/llama.cpp/releases/tag/v1.3.0)

### 每秒 5,078 个词元，单个用户能看到多快？

IT 之家援引华为测试，昇腾 Atlas 650E 运行 DeepSeek-V4.1-Flash 时，在 128K 输入、1K 输出、缓存全命中的条件下，单卡纯解码吞吐达到每秒 5,078 个词元。这个数字算的是整张卡的工作量。另一组缓存复用率为 90% 的测试里，单用户输出超过每秒 120 个词元。

[IT之家](https://www.ithome.com/1/050/668.htm)

### 一座 AI 数据中心扩建，供电计划也跟着变

The Verge 的年度报道追踪了 Meta 在美国路易斯安那州的 AI 数据中心。随着项目规模扩大，当地电力公司 Entergy 计划新建的燃气电厂从 3 座增加到 10 座。电厂还在规划中，当地居民已经开始关心新增供电成本会不会算到自家电费里。

[The Verge](https://www.theverge.com/report/1057753/ai-tech-data-center-influence-energy-electricity-grids)
