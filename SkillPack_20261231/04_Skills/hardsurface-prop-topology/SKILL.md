---
name: hardsurface-prop-topology
description: 普通非武器硬表面游戏道具的照片比例分析、布线、布尔倒角细分、可控法线、高低模UV烘焙与UE静态网格验收。
---
# 硬表面与游戏拓扑
适用于工业仪表盒、家具、建筑五金、外观面板等普通道具。先锁结构比例、轮廓、真实厚度/分件；高模灰模验收后做低模，不靠颜色/小碎件遮掩体块错误。
- Non-destructive 中模派生 High 与 Low；Boolean cutter 保留，Bevel 控宽/选择与高光，SubD 用支持环。低模三角面是实时真值，quads 为好编辑/细分而非硬性优化目标。
- 布线密度按曲率/轮廓/观看距离，直平面溶解无效环，圆环过渡合理，高曲率区避免 pole 集中；重拓扑投射避免穿背面/跨间隙。检查非流形、自交、重叠、法线；意图开放面另记。
- 固定 triangulated low、UV/seam、split normals、tangent basis，再 bake。硬边通常切 UV；2K优先；镜像只在有意复用且可验时使用。
- 512/1K test bake 检 cage/ray/name match/normal，再最终 2K PBR，固定 neutral/grazing High vs Low vs Low+normal 对照。
- UE 实际导入、单位/pivot/UV、section/tri/render vertices、LOD、collision/perf。Nanite 不替代优化或不支持的平台。详细 [布线、烘焙与实例 QA](references/topology-bake.md)；文档已核对但未本机实测。
