+++
title = "AI 晚报｜这场跨年晚会，台下观众也是 AI？"
description = "跨年晚会把 AI 用到了观众席。还有一段 4 秒动画、一组失效的对照数据，以及两款编程工具的变化。元旦晚报，八条消息。"
date = 2027-01-01
weight = 3

[extra]
edition_label = "晚报"
archive_anchors = ["2027-01-01-evening"]
+++

新年好，我是皮哥。看跨年晚会时，你可能会盯着台上的人，猜猜谁是 AI 生成的。可镜头转向观众席呢？今晚从这场晚会说起，再看一段 4 秒动画和一次没能测出 AI 记性的实验。

### 台上的主持人、台下的观众，都由 AI 生成

安徽卫视播出的爱奇艺跨年晚会，开场就标明画面由 AI 生成制作。创作者提交点子，制作团队用 AI 搭舞台、排节目，镜头切到台下时，连观众也是生成的。

[IT之家](https://www.ithome.com/1/050/766.htm)

### AI 写的动画能播放，细节能对上多少？

两位开发者让 Inkling-2-Mini 把场景描述写成代码，播放 4 秒动画。他们在 Hugging Face 社区公布了测试结果。每个版本各试 300 次，训练后能运行的比例从 54% 升到 96%。把旋转方向也算进去，所有细节都对的比例从 29% 升到 51%。

[Hugging Face Blog](https://huggingface.co/blog/harness-hub/inkling-2-mini-shaders)

### 刚说完杭州，又改去北京，语音助手跟得上吗？

量子位展示了蚂蚁开源语音模型 LLaDA3.0-Live 的一段对话。它正推荐杭州的演出，用户插话改了目的地。模型停下原来的介绍，接着问北京的行程和预算。这个例子展示了它如何一边说话一边听用户改要求。

[量子位](https://www.qbitai.com/2027/01/520456.html)

### 关了分析开关，代码变更怎么还会发出去？

据 The Decoder 报道，研究者在测试项目里关闭了分析和模型训练选项，只发了一句问候，桌面应用仍上传了本地文件变动。OpenAI 确认相关功能存在缺陷，已停用该功能，并称收到的变更数据未被使用。

[The Decoder](https://the-decoder.com/openais-desktop-app-kept-sending-local-code-to-its-servers-despite-privacy-opt-outs/)

### Qwen Code 会告诉你，任务在等什么

Qwen Code 0.36.0 在托管会话里增加了等待提示。工作区正忙、工具还在重试时，界面会显示已等了多久。用户也能在输入框里切换推理强度。

[Qwen Code Releases](https://github.com/QwenLM/qwen-code/releases/tag/v0.36.0)

### AI 真记住了，还是系统递了小抄？

Jeremy Felps 在 Hugging Face 社区披露了一次对照实验的失误。本应拿不到外部资料的那一组，124 次测试都收到了系统检索出来的段落。作者撤回了这组比较，单靠这些回答，无法判断模型自己记住了多少。

[Hugging Face Blog](https://huggingface.co/blog/Spectorfrost123/functional-selfhood-and-self-governance-in-a-persi)

### 多张显卡一起做推理，怎么少等一会儿？

据量子位报道，是石科技按 Apache 2.0 协议开源了推理引擎 Meta-Infer。它先把显卡之间要交换的数据压缩，再让部分传输和计算同时进行。团队公开了代码，开发者可以用自己的硬件和请求量测试效果。

[量子位](https://www.qbitai.com/2027/01/520603.html)

### 从六万多条证据里找线索，接下来还得做实验

据 cnBeta 转述，蔡磊在元旦公开信里说，团队的渐冻症药物研究助手近三个月筛查了六万多条药物与实验证据，部分线索已进入后续实验或合作研发。候选药物是否安全、有效，仍待研究验证。

[cnBeta](https://www.cnbeta.com.tw/articles/tech/1593654.htm)
