+++
title = "AI 午报｜父子俩用一台电脑，能从零训练 AI 吗？"
description = "父子俩公开训练笔记，语音遥控器能听懂改口，按摩机械臂先画背部地图。1 月 2 日 AI 午报，八条资讯附原始出处。"
date = 2027-01-02
weight = 2

[extra]
edition_label = "午报"
archive_anchors = ["2027-01-02-noon"]
+++

如果和孩子一起做个 AI，你会从哪儿开始？今天这对父子把训练过程写成了笔记。最有意思的地方，是他们存下十个训练版本，又回头挑了第七个。午休时间，一起来看八条新消息。

### 父子俩练了十个版本，为什么选第七个？

一位爸爸和读高中的儿子在 Hugging Face 社区公开了训练笔记。他们用一台配有 128 GB 统一内存的英伟达 DGX Spark，先在小模型上试方法，再逐步扩大规模。训练过程中，他们存下十个版本，回头一比，第七个的综合评测表现最好。父子俩也公开了基础模型 Tots-97M-Base。

[Hugging Face Blog](https://huggingface.co/blog/TOTS-SLM/tots-97m-from-scratch)

### 说到一半改口，语音遥控器能跟上吗？

据 IT之家报道，Relay 推出了带实体按键的 Relay Q。按住说话，松手后，配套应用把口述整理成可放进邮件或文档的文字。按厂商的说法，用户可以中途改口，比如把「周三开会」改为「周四」，还可以让它把语气调得更客气。

[IT之家](https://www.ithome.com/1/050/864.htm)

### 两个人身高不同，按摩机械臂怎么找位置？

36氪报道了做机器人按摩的「非常解压」。据企业介绍，摄像头先扫描背部，生成三维图。按摩头接触背部后，系统再结合受力反馈规划路径。这家公司除了造机器，还自己开店，直接面对每一位来体验的顾客。

[36氪](https://36kr.com/p/4137839154292482?f=rss)

### 给 AI 换套编程工具，排名也会换吗？

Alex G 在 Hugging Face 社区发表了一份分析，比较了 7 个模型搭配 21 套编程工具的结果。在 DeepSWE 测试中，Hermes 的综合排名是第四，搭配其中一个模型时却排到第十九。读这类榜单时，值得多看一眼自己用的模型对应哪一列。

[Hugging Face Blog](https://huggingface.co/blog/AlElG/agent-performance-varies-drastically-by-harness)

### 机器人迈一步，眼前的画面怎么处理？

据 36氪转述，马斯克在讨论 Optimus 的技术路线时，谈到了机器人怎样从海量视频里提取控制动作所需的信息。按他举的例子，大约每 50 毫秒就要处理一次。要在这么短的时间里协调身体动作，还得兼顾功耗。

[36氪](https://36kr.com/newsflashes/4138271014577664?f=rss)

### AI 答对一次，测试就能打勾吗？

InfoQ 中文报道了 Dominique Mühlbauer 的测试建议。面对同一问题可能给出不同回答的系统，可以先设定一批任务和可接受的通过比例，再重复评估。比如测试订票助手，除了看它怎么回答，还得检查最后订到的是哪一天的票。

[InfoQ 中文](https://www.infoq.cn/article/6lJ1DQD6AAVZlWpoCf6S)

### 同一份应用代码，到了手机上用谁的按钮？

据 InfoQ 中文介绍，Expo 背后团队打造的 Exact 框架面向 AI 编程，允许开发者用一份源码描述界面和数据。在 iPhone 上，界面可以使用 UIKit，在 Android 上则使用系统原生控件。应用逻辑可用 TypeScript 编写，对性能要求高的部分还能交给 Rust。

[InfoQ 中文](https://www.infoq.cn/article/gmJL3rYjeTjzGHulm9qf)

### 什么叫「氛围编程」？

IT之家整理了英国《卫报》收录的 40 个 AI 时代常用词。拿「氛围编程」来说，你先用日常语言描述想做的东西，让 AI 写代码，跑起来看效果，再告诉它哪里要改。比如先做个小游戏，试玩后再提一句「让这个角色在空中多跳一次」。

[IT之家](https://www.ithome.com/1/050/871.htm)
