---
name: ue-pcg-cell-lab
description: 为 UE 5.9 俯视场景的 PCG 分格、稳定身份、局部刷新、GPU 装饰回退与表驱动插件设计建立可复验契约。适用于诊断漏边、重复、流送和参数覆盖。仅有离线数据时须将 UE 实机结论留待验收。
---

# 风栖关 · UE PCG 第 20 批检查点

先读 [图文实测](report/Windpass.md)、[来源索引](Sources.csv) 和 [UE 待验清单](contracts/UE_acceptance.csv)。本包未安装到任何项目。所有引擎验收均未执行。

## 用法

在本目录用 Python 3.11+ 执行。为每次运行指定新目录。主流程只依赖标准库。

```bash
python3 -B scripts/generate.py --out runs/base
python3 -B scripts/generate.py --out runs/edit --cache runs/base/cache.json --edited
python3 -B scripts/generate.py --out runs/one --cell F_1_0 --quality medium --order reverse --budget 2
python3 -B scripts/regress.py --out runs/full --perms 8 --repeat 13
python3 -B scripts/stress.py --out runs/stress
python3 -B scripts/check_bridge.py --out runs/bridge
python3 -B scripts/verify_capture.py --self-test --out runs/parser.json
```

`generate.py` 读 `inputs` 或 `--input` 的编辑副本。`--call` 接 JSON 覆写对象。`make_inputs.py --out` 可重建原始输入。`regress.py` 专测本例固定探针。C++17 可跑 `scripts/compare_resolver.py --out runs/cpp`。另具 EGL 和 GLES3 可跑 `scripts/compare_kernels.py --out runs/gl`。保留失败实验 `compare_resolver_edge_experiment.py`，详情见报告。

## 数据与回归规则

- `points.csv` 以 source_id 标识来源。世界和格范围用整数厘米，XY 左闭右开，负数向下取整。`cells.json` 固化 range、seed、tag、biome、默认半径、生成半径、层与实例。实际生效参数按图默认、实例、格约束、调用覆盖依次合并。这是离线约定。
- StableId 为 namespace、语义层、source_id 小写拼接。跨格移动不改键，换语义层需迁移。PointSeed 是身份、世界种、格种、点种混合后的非负 31 位数。禁止把点序、临时索引、浮点位置或随机种当存档键。
- `World.prepare` 按标签、群系、道路胶囊、禁区、高度、坡度千分比、切平面偏差、作者阈值筛选。锁点仍验硬禁区，台座三角中心仅豁免自己的营地区。优先序为锁点、较小优先值、稳定键。单跳竞争允许已受阻的强点继续挡弱点，不能直接替换成贪心或 Self Pruning。
- 冻结全域输入。同级 C32 与 F16 分别外扩 520 与 172 cm 读原始合格候选，F 另读 346 cm 内已解粗点。按中心仅向 owner 发布。改动重建全域预处理索引，格求解按依赖签名复用。流送采用源到格矩形的距离、1.25 倍清理半径和代次令牌。不可等待同级邻格先完成。
- 品质在竞争完成后只过滤 F。整数 rank16 严格小于 CutQ，点标签掩码与允许位求交，坡度小于等于上限。若先改 author_q，会改变竞争关系。`evidence/prefilter_counterexample.json` 保存了重新出现的点。

## UE 接入路径

1. 对照 `evidence/bridge_tables.csv` 的表名、行型和行数，在授权的 5.9 测试副本编译 `ue/PassagePCG` 后导入。`DT_Windpass.csv` 位于 evidence，其余六表在 contracts。Name 为行键，PosXYZcm 是世界厘米，YawDeg 为度，RadiusCm 是排斥半径。九个 MeshPath 保留 None，由项目另绑授权资产。
2. `DT_Nodes / DT_Wires` 仅定义 Windpass Rows → Windpass Audit → Graph Output 三节点预览。临时建图先查 pin，再 ValidateEdge 和 TryAddEdge。源码按主线程读取、关闭元素缓存、逐点建立元数据。临时图默认不存盘。手工启用 bDumpRows 后以 `python3 -B scripts/verify_capture.py --log 你的日志 --out runs/capture.json` 对账，多批指定 --batch。当前包内只有合成日志解析自测。
3. `DT_PlanNodes / DT_PlanLinks` 是 Author 和 Delivery 两图的逻辑设计，端口别名需要映射，adapter 子图需实现。分两轮冻结粗层输出给细层。勿在每格重放完整表。`PassageResolver.h` 的 Key 是当轮排序映射，回写时必须还原 StableId。GPU 只接细装饰，关闭前置重复降档，按 Declarations 核对两份 HLSL。C++ 预览统一缩放 1，GN 另按代理名义半径缩放。
4. 依次执行 `contracts/UE_acceptance.csv`。有 UE 构建日志、真实图、设备和结果后才将对应项改为已测。
