+++
title = "AI 晚报｜三组 AI 写代码，谁补上了声音？"
description = "三组 AI 都发现了漏项，只有一组做出了有声视频。另有 BitNet、DeepSeek、手机写应用、洗衣和除雪机器人。"
date = 2026-12-29
weight = 3

[extra]
edition_label = "晚报"
archive_anchors = ["2026-12-29-evening"]
+++

让三组 AI 各写一个视频工具。验收时只问一句，用默认设置导出的视频，能看也能听吗？今晚先看六条消息，最后一起翻翻它们的分工记录。

### 三组 AI 写视频工具，只有一组做出了有声视频

The Decoder 今天报道了微软研究人员参与的一项实验。三组 AI 都发现程序缺了编码器，只有一组把画面和声音都做出来了。差别出在哪一步？文末拆给你看。

[The Decoder](https://the-decoder.com/ai-coding-agents-work-better-and-cheaper-when-you-fire-their-boss-microsoft-tests-suggest/)

### llama.cpp 新增微软 BitNet 模型支持

开源推理工具 llama.cpp 在 b13795 版本中加入对微软 BitNet b1.58 2B4T 的支持。想在本机试这个模型，可以先核对版本，再用同一段提示词测内存占用和生成速度。

[llama.cpp Releases](https://github.com/ggml-org/llama.cpp/releases/tag/b13795)

### DeepSeek 更新了服务恢复记录

北京时间 17:09，DeepSeek 在状态页将一次性能下降事件标记为已解决。涉及对话服务、V4 Pro 和 V4.1 Flash 的 API。下午遇到响应变慢，可以拿请求时间和这条记录对照。

[DeepSeek 服务状态](https://status.deepseek.com/incidents/7449690973320)

### 在 iPhone 上改应用，能走到哪一步？

量子位用 Codex 做了一个习惯打卡应用，在手机上就能试点按钮、提出修改。按 OpenAI 的说明，云端预览支持 iPhone 和 iPad。要把原生应用编译、签名并安装到真机，仍需装有 Xcode 的 Mac。

[量子位](https://www.qbitai.com/2026/12/520014.html)

### 从洗衣机到叠衣台，机器人自己走过去

雷峰网今天报道了求之科技 12 月 26 日在厦门的演示。机器人把衣物放进洗衣机、启动程序，再从烘干机取衣，换个地方铺开、叠好。换一间屋子，换一堆衣服，能连续做对几次？这次演示还没给出答案。

[雷峰网](https://www.leiphone.com/category/industrynews/j5wqGwMAhL6ClKcG.html)

### 两台除雪机器人上了首尔的人行道

据 IT之家援引韩媒报道，首尔江西区在麻谷站附近试用两台除雪机器人。它们能推雪、撒融雪剂，还要识别行人、遇障停车。至于哪天出动，仍由当地工作人员看天气决定。

[IT之家](https://www.ithome.com/1/049/297.htm)

### 热点详解

三组 AI 写视频工具，只有一组做出了有声视频

研究团队让 AI 重写视频工具 FFmpeg 的部分功能。用默认设置导出一段有声视频，画面需要 MPEG-4 编码器，声音需要 AAC 编码器。第一组有成员指出缺了视频编码器，没人接手。第二组把缺少音频编码器的消息报给了负责人，负责人没再派活。第三组叫 SMAT，发现缺口的成员当场找来两个帮手，一个补画面，一个补声音。三组里，只有这一组交出了能看也能听的文件。换到智慧屏项目里，我也会多问一句。接口调通了，用户点一下门铃，屏幕能不能亮起来，喇叭能不能响？下次让 AI 分头写代码，我会把验收条件直接写成这两个动作，再请一个成员负责把它们连起来试一遍。你最近一次返工，是没人发现问题，还是发现以后没人接手？

[查看原始来源](https://delicatenorman.github.io/SMAT/)
