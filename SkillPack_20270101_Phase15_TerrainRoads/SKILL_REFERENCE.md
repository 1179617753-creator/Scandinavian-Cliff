---
name: build-terrain-roads
description: 为俯视或 2.5D 场景生成可编辑的地形与道路网格。适用于曲线变宽、林间土路、T 形或 Y 形岔口、十字路口、台阶、坡面材质、分块接缝、碰撞代理，以及 Blender 与 UE 5.9 的道路数据交换。用户要求修改路宽或路径且保护已定区域时也可使用。
---

# 地形与道路生产

> 本次为阶段存档。请先读 [CHECKPOINT.md](CHECKPOINT.md)。第 3、12 页有待渲染框，整包终验待完成。

从中心线、原地形和可变截面生成一张共享边界的地表。先完成几何验收，再设置路肩与岩土的材质过渡。输出可编辑母版、定稿网格、参数和可复查的误差记录。导航、散布、场景构图与整机渲染预算留给各自的流程。

## 先选工作方式

- 快速查看时打开 `assets/Qingxi.blend`。选中 `01 ROAD` 中的地表，按小键盘 0 查看主相机。用渲染模式检查材质。需要编辑时另存副本。图文报告为 `Phase15_Qingxi_TerrainRoads_CN_DRAFT.pdf`。
- 只有源码时按下方命令重建。参数模板见 `assets/site.json`。测试用地块为 48 × 48 m、中心一个路口、三或四个出口，北臂固定包含七级石阶。地形来自本包合成的高程函数。该模板不处理跨线桥、洞穴、任意多路口图或垂直悬崖。
- 要改地形来源或扩成插件，先读 [求解与字段](references/method.md)。要送进 UE，先读 [UE 5.9 落地与证据](references/ue59.md)，逐行填写 [实机测试表](references/UE_CHECKLIST.csv) 的副本。项目案例和出处见 [一手案例](references/cases.md) 与 [Sources.csv](Sources.csv)。

## 在 Blender 中编辑

1. 在主对象的 GN 修改器调整 `E width m`、`E bend m`、`E crown delta m`、`E rut delta m`。它们分别增加全宽 0 至 0.86 m、中心左移 0 至 0.63 m、路拱 −0.020 至 +0.025 m、车辙深度 −0.008 至 +0.016 m。初始值全为 0。
2. 或打开 `05 CTRL` 内对象的眼睛，进入曲线编辑模式，只选中间点。沿局部左法线移动，或按 Alt+S 改半径。横向位移投影和半径变化的两倍分别与修改器的弯曲、全宽相加，再限幅。向东路大致北侧拖动即可看到横移。恢复时同时重置修改器和曲线，或重开未改母版。
3. 本地编辑只动东臂参考桩号 4.30 至 17.15 m 开区间内、固定边界内侧的 1,798 个候选点。相邻一环另有 180 个点允许法线和派生材质变化。入口、出口、路口、北阶和其他路臂固定。权重组锁定并不能阻挡任意手动改网格，提交前必须比较拓扑、ID 与锁区。
4. `02 PLAN` 中的 Bézier 曲线可以改半径并用真正的 GN 生成规划平带。它们位于 8.3 m 高度，单独显示，不参与定稿切地。主地表为原生 Mesh，其拓扑由外部 Python 求解。主修改器实际读取 CTRL、混合九个预计算样本、移动点并重写属性。修改不会实时执行完整地形求解。
5. 将修改后的母版另存为 `../Qingxi_edit.blend`。在下列命令中选择新的空目录。读取步骤禁用脚本自动执行，取出四个控制量、控制点与实际求值网格。提交步骤重新投射、检查并导出，原文件不变。

```sh
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python scripts/read_controls.py -- --blend ../Qingxi_edit.blend --save ../qx_input/controls.json
python3 -B scripts/author.py --snapshot ../qx_input/controls.json --out ../qx_commit
```

`controls.json` 与同名 `.npz` 必须成对保留。输出的 `Committed.blend` 是精算后的原生网格和规划参考线。后续实时调整继续使用另存的母版。若报告 `TOPOLOGY_CHANGED`、`EDIT_ESCAPED` 或 `PREVIEW_ERROR`，回到母版检查手工网格改动、曲线变换与脚本版本。不要强行放宽校验。

## 从参数生成

在包根运行。外部 Python 依赖和已测版本见 `requirements.txt`。Blender 4.3.2 使用自带 Python、NumPy 和 FBX 支持。若系统使用其他路径，给 `rebuild.py` 或 `author.py` 加 `--blender` 和可执行文件路径。用独立环境安装依赖，勿更改现有项目或 Blender 自带解释器。

```sh
python3 -B -m unittest discover -v -s tests
python3 -B scripts/rebuild.py --out ../qx_run --stage all --photo smoke
```

- `--stage geometry` 仅求解、负控、分块、代理、数据图和地形输入。可接着在同一目录运行 `--stage blender`，再用 `--stage render --photo full`。从零运行 `--stage all` 时 `smoke` 只出一张验证图，`proof` 出十二张小图，`full` 出十二张正式图。图表需要中文字体。重建的母版在输出根目录，素材在其 `textures/`。
- 单次定稿用 `author.py`，在另一个空目录生成 `Committed.blend`、11 个 FBX、记录表、两幅高程图、四幅权重图、两幅叠加图和实测 JSON。仅取数据加 `--data-only`。示例如下。

```sh
python3 -B scripts/author.py --site assets/site.json --preset fork --width 0.32 --shift -0.23 --out ../qx_fork
```

- 选 `cross`、`tee`、`fork`、`wide`、`bend` 或 `alpine`。参数中的 `width` 是全宽。命令行的 `--width` 和 `--shift` 为相对基线的东臂增量，会覆盖该预设的同名增量。大改走向时在参数副本改 `knots`、`width`、`shoulder`、`fillet`、`paved_radius`。保留示例地块、出口朝向、固定桩号和北侧阶梯平台约束。仅在同一拓扑及采样布局下复用 ID。
- 交付前运行 `python3 -B scripts/accept.py --root ../qx_run` 检查完整重建结果。预制包解压后在包根用 `python3 -B scripts/accept.py --root . --manifest` 检查随包证据和文件完整性。

## 设定验收条件

| 检查 | 做法与失效处置 |
| --- | --- |
| 走向与截面 | 按平面弧长采样。最大曲率乘偏移距离超过本例限值 0.94 时，增加转弯半径或缩小边带。全宽变化率上限 0.38 m/m。先修控制点，再检查实际三角形。 |
| 路口与边界 | 比较端口索引、环面积、边邻接和非相邻边相交。内部裸边、重面、倒面、T 接点和重叠均须为零。外圈为单一开放边界。 |
| 坡与接地 | 普通中心线检查坡度和每米坡度变化，本例上限 0.18 和 0.15/m。台阶单列，用起落点与总高复验。原地形采样间距最多 0.25 m，挖填峰值低于 1.4 m。这些是场景门槛，不能用作现实工程标准。 |
| 材质 | 检查 UV0 世界相位、UV1 臂内米制桩号、UV2 辅助层、四个基础权重之和与边界的共享数据。台阶、铺面是额外覆盖层。 |
| 分块和碰撞 | 逐边比较高低精度的坐标、法线、UV 与权重。再用高低网格交点和 Blender 射线验证。碰撞网格是静态三角面候选。 |
| 防回归 | 逐一运行 `results/negative_controls.csv` 对应的故障注入。检查 `results/geometry.json`、`blender.json`、`surface_overlay.json`、`fbx_roundtrip.json`。任何异常先保留参数和错误码，再在新目录重建。 |

## 交付边界

附上母版、定稿、参数、重建命令、近景和俯视图、基线与调整后差分、故障记录、实测软件版本及未验清单。区分外部求解、原生 GN、Blender 回读、官方文档与引擎实测。此包完成了 Blender 与文件往返验证。UE 5.9 的编辑器导入、RVT、碰撞、打包及目标设备表现均待实机测试。
