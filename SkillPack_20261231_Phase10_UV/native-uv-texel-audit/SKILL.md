---
name: native-uv-texel-audit
description: 在 Blender 中为模块化建筑、家具和硬表面代理划缝、展开、打包并复核世界尺度下的纹素密度、跨岛净空、重叠、拉伸和角点法线。用于选择独立 UV 或 Trim 复用、准备第二套光照 UV、复查 FBX 往返，以及定位密度合格却仍有渗色的原因。
---

# Blender UV 展开与密度验收

先按项目约定确认哪些面共享一张贴图、哪些面需要独立烘焙，以及项目真正使用的最小分辨率。本包以米、2K 方图、512 px/m 和 256² 光照图做可重复的标定实验。

## 两分钟看懂样本

- [六页速查手册](results/FieldGuide.pdf) 汇总实际布局、切缝试验、过滤曲线和故障定位。针对远景漏色，先读 [像素预算与软件采样](references/mip.md)。
- 打开 [原生场景](results/Workbench.blend) 或 [Cycles 渲染](results/scene.jpg)。左侧是拱门，右上是饰带复用的百叶窗，右下是同一网格的唯一布局。各对象使用独立贴图。两种百叶窗是替代方案。
- 打开 [离线检查页](results/review.html) 切换布局、通道与故障样本。若预览器禁用脚本，直接读 [双通道图](results/atlas.png)、[切缝实验](results/seam-study.png) 和 [mip 采样图](results/mip-sweep.png)。
- [故障场景](results/Faults.blend) 中所有模型都故意带错，不作合格资产使用。根据 [实测记录](references/evidence.md) 和 [故障表](results/controls.csv) 区分问题。

## 执行动作

1. **确定贴图用途与单位**。先在授权副本上核对真实外形和场景单位。用世界矩阵变换三角形后算面积。明确每张图的宽高、材质采样倍率、最低驻留 mip、光照需求和允许共享的面。见 [流程与取舍](references/workflow.md)。
2. **逐边确定切缝**。区分硬边标记、实际角点法线分裂、缝标记和 UV 端点是否断开。允许平滑处因展开需要开缝。使用法线贴图时固定三角化、UV0 和切线空间。
3. **实际展开与打包**。在编辑模式选面，运行 Unwrap、Average Islands Scale、Pack Islands。记录打包前后变化，再校准密度。若校准使岛出界，回到切缝或贴图分配阶段。重新量最终净空和边界距离。
4. **逐三角形检查**。分别报告面积等效密度、世界面积加权均值、局部极值、方向倍率比、角差和翻转。按共享网格边还原岛，求真实交面积与最短边界距离。只对精确声明且通过形状和位置校验的 UV0 复用组豁免。算法和阈值见 [验收方法](references/metrics.md)。
5. **独立处理 UV1**。按实际光照分辨率再打包和复查。保留自制 UV1 时防止导入器覆盖。交接按 [UE 5.9 待测清单](references/ue59.md) 记录引擎版本、坐标索引、压缩和照明结果。

## 执行复验

在本技能目录运行。第一条仅用 Python 标准库，第二条启动新的 Blender 进程。第三条检查单个指定对象，默认禁止重叠。

```bash
python3 -B scripts/run.py
python3 -B scripts/run.py --reopen results
python3 -B scripts/check_asset.py results/Workbench.blend B_Screen --size-m 1.8 0.32 1.12
```

完整重建、换名通道、声明 Trim、依赖和限制见 [复跑与接入](references/replay.md)。本检查器针对封闭静态网格、两个方形通道和一个 0–1 区域。大型场景、开放面片、多材质共享图或 UDIM 需按实际采样域另做分组和适配。

交付时分别写清 Blender 原生操作、独立几何计算、软件采样与引擎验证。这里已完成前三项和 Blender 内的 FBX 往返。实体显卡和 UE 5.9 尚未测。来源、页面版本及适用边界见 [Sources.csv](Sources.csv)。
