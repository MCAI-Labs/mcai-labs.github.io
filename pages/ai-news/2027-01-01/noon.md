+++
title = "AI 午报｜两台机器人，能一起抬沙发吗？"
description = "两台机器人合抬一张沙发，离线语音包缩到约 62 MiB，AI 客服换一批题再测试。元旦午报，八条资讯附原文。"
date = 2027-01-01
weight = 2

[extra]
edition_label = "午报"
archive_anchors = ["2027-01-01-noon"]
+++

新年好，我是皮哥。两台机器人合力把三人沙发抬了起来。我反倒想把镜头往后多留几秒，看它们碰到门框时，谁先侧身。今天午报从这段演示说起。

### 两台机器人一起抬沙发，东西掉了也会捡

特斯拉公布了第三代 Optimus 的演示。两台机器人抬起一张三人沙发，画面还拍到机器人在货架旁把掉落的物品捡回来。特斯拉称演示由机载系统自主完成。换个客厅、换张沙发，能成功几次？视频没有给出连续测试结果。

[IT之家](https://www.ithome.com/1/050/713.htm)

### 离线转写语音，一个语言包能省多少空间？

开发者 Ridlo Abelian 把 Telegram 的 TinyASR 导出成电脑可离线运行的 ONNX 格式，提供印尼语和马来语合用的语言包，以及阿拉伯语包。按作者列出的文件大小，改用 8 位量化后，每个包从 226.10 MiB 缩到 61.56 MiB。这里量的是磁盘占用。

[Hugging Face Blog](https://huggingface.co/blog/ridloabelian/tinyasr-id-ms-ar-onnx-zipformer-tdt-cpu)

### Claude 隐私事件后，哪些数据还会保留？

据 36氪转引财联社，Anthropic 首席技术官 Rahul Patil 就两起用户隐私事件致歉，承认公司通知用户太慢。公司承诺审查供应商关系和数据收集方式，删除不必要的数据。哪些数据已经删除，仍要等后续公布。

[36氪](https://36kr.com/newsflashes/4136994610832905?f=rss)

### 让 AI 客服少绕弯，先拿一批新工单考它

InfoQ 中文介绍了 AWS 的一项实验。研究人员让 Strands Evals 尝试不同的指令和对话摘要设置，选好方案，再用没有参与调优的题目复测。在电信客服这组测试中，通过率从 60% 升至 99%，处理的词元减少了 16%。换成自家的工单，还要重新测。

[InfoQ 中文](https://www.infoq.cn/article/XUJczZGryHpMICzoBc2d)

### 2.5 升的迷你主机，装了 192GB 内存

据 IT之家报道，天钡 NEX S 开启预售，配备 192GB 内存和 2TB 存储，预售价 39,999 元。想用它在本地跑大模型，先看模型能否装进内存，再看实际生成速度。光看容量，推不出每秒能生成多少字。

[IT之家](https://www.ithome.com/1/050/732.htm)

### 模型眼里，哪两类文字差别最大？

Bill Brothers 在 Hugging Face 社区分享了一次小模型实验。他们让模型读马克·吐温的小说、工程教材等五类文字。在前两次训练中发现规律后，团队又跑了三次。三次训练到第 2000 步时，模型内部表示相距最远的都是工程教材和小说。

[Hugging Face Blog](https://huggingface.co/blog/SaccadicAI/the-engineer-and-twain)

### 华为乾崑智驾披露云端训练投入

据 36氪转引界面新闻，华为乾崑智驾 2026 年研发投入接近 200 亿元，其中 80 亿元投向云端训练算力。这笔钱用于在云端训练模型，和每辆车上安装多少算力是两个不同的问题。

[36氪](https://36kr.com/newsflashes/4136901824669440?f=rss)

### 系统停了，多久能重新接单？

雷峰网整理了数据恢复厂商 Rubrik 首席执行官 Bipul Sinha 的年终观点。他担心 AI 让安全事件发展得更快，建议企业把业务恢复时间列入日常考核。换成一家网店，问题就很直观了。系统中断后，多久能让顾客再次下单？

[雷峰网](https://www.leiphone.com/category/yanxishe/xCLWSl9tH5DnIWxl.html)
