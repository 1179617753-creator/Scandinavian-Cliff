---
name: ue-game-audio-production
description: UE5.9游戏音频素材及事件、MetaSounds、空间衰减与混音、对白本地化、自适应音乐接口、并发性能与验收。
---
# 游戏音频
Cue Sheet先写用途、触发状态、距离、循环、反馈优先级、授权与平台。Sound Wave保原始无损、Sound Cue/MetaSound Source/Patch/Preset职责分清。脚步、门、环境事件通过标签与表面类型映射数据，不能每帧重复播放。
- 3D定位优先合适单声道、共享衰减/遮挡/Room Reverb，Audio Volume或Gameplay Volume依据项目能力，2D背景分离。
- Sound Class分分类、Submix信号路由与共享DSP/Control Bus Mix调制，避免重复增益，保必听反馈。
- Dialogue LineID、语境、字幕/文化版本；音乐仅讨论原创/合法授权片段，Quartz事件调度与状态机，不能重构商业音乐；无声仍有视觉反馈。
- Concurrency、virtualization、streaming、AudioInsights等目标实机测，不在文档学习中声称已制作音频。详见[音频流程](references/audio.md)。
