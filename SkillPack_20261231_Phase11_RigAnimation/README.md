# 第 11 批 · 机械双足的骨架、蒙皮与动画互操作

**Moss-11** 是一对原创运输机械代理。两套骨架各有 14 根骨骼，腿长从 0.78 m 变为 0.96 m，骨名和左右肢体滚转也不同。目标架从重新打开的源工程读取动作，按目标比例重新解算脚部，并烘焙为可编辑曲线。

## 使用入口

- 先读 [中文 SKILL](rig-retarget-skin-audit/SKILL.md)。按 [复验说明](rig-retarget-skin-audit/references/Reproduce.md) 检查现有副本、复算随包文件或从零构建。
- 查 [实测和阈值](rig-retarget-skin-audit/references/Measurements.md)、[故障对照](rig-retarget-skin-audit/references/FailureLog.md)、[UE 5.9 接入清单](rig-retarget-skin-audit/references/UE59.md) 与 [18 条官方来源](rig-retarget-skin-audit/references/Sources.csv)。
- 完整包解压后打开 Results/visuals/Moss11_Inspector.html，拖动时间轴比较骨架和权重。四页图解、Cycles 原图和无声循环视频也在 visuals。用 Blender 4.3.2 打开 Results/Blender 下任一工程，在动作编辑器切换 Walk_RM、Walk_IP、Idle。
- 正常交换文件在 Results/GLB，第二轮在 Results/reexport。主工程内的 NEG 动作与 Results/negative 的文件专供故障复验。公开轻量目录保留中文流程、源码和精简报告，不含二进制样本。

如需直接修改源动作再烘焙，请看复验说明中的 rebake.py。另附的 Results/probe 保留一次可追踪的动作修改。源架右踝前移 20 mm，目标右踝前移 24.615 mm，两架头部转角均改变 12°。

## 关键结果

| 目标架行走方式 | 支撑期最大水平漂移，60 Hz |
| --- | ---: |
| 直接复制局部旋转 | 256.255 mm |
| 按骨轴校正后的 FK | 20.281 mm |
| 按新腿长解算 IK | 0.056 mm |

补充试验中，目标架的原地移动补偿速度偏差 5% 就会产生约 36.92 mm 支撑期漂移。把 30 Hz 动画隔键删到 15 Hz，周期不变，最大下沉增至 1.20 mm。

正常步态保留的最小膝部截面为静止截面的 74.52%。目标架有约 0.345 mm 帧间下沉。原地动作的根骨行程为 0，移动版每周期前进约 1.231 m。单独制作的骨盆错例可维持相同外观却没有根运动。

12 个正常 GLB 通过 Khronos 检查，0 错误、0 警告。独立 NumPy 与 Three.js CPU 路径各自比较了 10,908,270 个顶点时刻组合。正常文件的最大顶点差约为 0.00103 mm。5 个 GLB 故障变体全部被独立检查识别，官方格式验证器只对其中的权重和错误报告异常。

本批为独立技能资料包。未安装到个人技能目录，未接入 UE 5.9，未测试 GPU 渲染一致性、压缩、地形适配或生产角色。所有几何和动作由本批脚本生成。保留失败项，未包含第三方教程正文、课程资产或第三方软件包。
