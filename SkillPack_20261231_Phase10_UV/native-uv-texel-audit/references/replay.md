# 独立复跑与项目接入

所有命令均从包含 `SKILL.md` 的目录执行。脚本不联网，不安装依赖。用指定新目录重建，不要覆盖用户工程。脚本不需要用户账号、外部模型、在线字体或付费服务。

## 三种复验强度

| 目标 | 工具 | 动作 |
|---|---|---|
| 独立计算 | Python 3.10+ 标准库 | 读取原始 JSON，重建岛与全部三角形指标，检查故障命中和报告一致性 |
| 原生回读 | 上述工具和 Blender 4.3.2 | 在临时目录重新导出两个场景的原始值，重新导入三个 FBX，再逐值比较 |
| 从空场景再生 | 另需 Pillow 生成检测纹理 | 七轮原生展开和打包，保存并重开，生成故障副本、诊断表和离线检查页 |

```bash
python3 -B scripts/run.py
python3 -B scripts/run.py --reopen results
python3 -B scripts/run.py --out ../uv-rebuild-01 --fbx
python3 -B scripts/run.py --check ../uv-rebuild-01
```

完整构建包含 CPU Cycles、Mesa 采样、FBX 传输和中文图版。

```bash
python3 -B scripts/run.py --out ../uv-rebuild-02 --threads 5 --render --fbx --gles --plates
python3 -B scripts/run.py --reopen ../uv-rebuild-02
python3 -B scripts/test_policy.py ../uv-rebuild-02
python3 -B scripts/test_cli.py ../uv-rebuild-02
python3 -B scripts/compare_runs.py results ../uv-rebuild-02
node scripts/test_review.cjs ../uv-rebuild-02/review.html
python3 -B scripts/test_browser.py ../uv-rebuild-02/review.html --screens ../uv-browser-02
python3 -B scripts/crosscheck.py ../uv-rebuild-02
python3 -B scripts/guide.py ../uv-rebuild-02
```

- 实测环境为 Linux、Blender 4.3.2、Python 3.12.16、Pillow 13.0.0、NumPy 2.3.5、SciPy 1.17.0。可用 `--blender "/path/to/blender"` 指定程序。所有 Blender 进程使用工厂设置、关闭自动执行，脚本异常会导致失败退出。
- `--fbx` 依赖 Blender 自带 FBX 功能。`--render` 使用 Cycles CPU、128 样本上限与自适应采样。墙面、地面和灯光只在渲染进程创建，不写进工作文件。渲染脚本关闭了会向 JPEG 注释添加文件名的元数据选项。
- `--gles` 需要 Linux 的 libEGL.so.1、libGLESv2.so.2、Mesa 的无窗口软件渲染支持、NumPy 和 SciPy。环境不支持时可先只做几何重建。不要把已有的采样表复制到新输出冒充实测。
- `--plates` 需要 `--gles` 的结果和 Pillow。脚本默认读取系统 Noto Sans CJK 的常规、粗体以及 DejaVu Sans Mono Bold。如路径不同，设环境变量 `UV_FONT`、`UV_BOLD`、`UV_MONO` 指向本地字体。TTC 默认读第 2 号简体中文字体面。包中不提供可安装的字体文件。
- 可选交叉检查实测使用系统 GEOS 3.13.1 的 C 接口和 NumPy 2.3.5。它从原始场景快照重新恢复 UV 连通和三角形，再逐对求交面积与距离。详细口径见 [交叉验证](metrics.md#独立交叉验证)。
- 可选的 [六页手册](../results/FieldGuide.pdf) 由 guide.py 从本批完整图表与渲染生成，使用 PyMuPDF 1.26.6 和其内置的中文字体子集。先跑带 `--gles --plates --render --fbx` 的重建，再生成手册。输出文件必须不存在。手册的文字和阈值针对本次固定样本，改模型后应同步改写文案。
- 离线检查页是一个带内嵌数据的本地 HTML，可以直接在浏览器打开。Node v24.24.0 单元测试只使用内存 DOM 替身。另一个测试 test_browser.py 用 Python Playwright 1.62.0 和实际无头 Chromium 加载本地页面。可用 `--executable /path/to/chrome-headless-shell` 指定兼容的程序。脚本不下载浏览器。不要对未知来源的 HTML 运行测试。两项测试的固定数值断言针对本次 2K 夹具与软件采样表。无 GLES 的重建仍有几何检查页。
- 版本变动可能改变打包姿态、浮点末位、三角顺序和软件采样结果。随包精确回归时保留错误信息。跨版本比较先重建至新目录，再比较门槛、相交和方向等语义指标。封装文件的字节散列用于交付校验，不能据此判断另一次生成的 Blender 文件是否等价。

附加测试与两次构建比较的 JSON 默认打印到标准输出。如需存档，可将输出重定向到新文件。对照结果以本次实际版本与配置为准。

如需验证收到的文件，在解压后的外层目录执行 `sha256sum -c SHA256SUMS`。清单覆盖技能目录的所有文件。

## 检查单个模型

给出含两个 UV 通道、已完成静态求值的封闭网格副本。脚本只抽取指定对象原始数据到临时目录，不保存或修改输入场景。用 `--json-out` 可把完整面、角点和问题索引写到一个新 JSON。默认使用唯一布局，指定 `--trim` 才会加载重叠许可。

```bash
python3 -B scripts/check_asset.py results/Workbench.blend A_Arc --size-m 1.8 0.28 2.34
python3 -B scripts/check_asset.py results/Workbench.blend B_Trim --size-m 1.8 0.32 1.12 --trim scripts/recipe.json
python3 -B scripts/check_asset.py results/Workbench.blend B_Screen --size-m 1.8 0.32 1.12 --light-res 128
```

[命令行复验报告](../results/cli_test.json) 来自 10 次独立 Blender 文件读取，其中三个合格输入通过，七个反例按预期失败。读取前后两个原生文件的 SHA-256 均未变化。

上面前两条应通过。第三条应失败并返回 `lightmap.gap`。对 B_Trim 省略许可时应报 `texture.overlap`。对 B_Screen 改用 `--target 1024` 应报密度错误。换成不存在的第二通道时应报 `missing_channel`。

指定其他资产时按真实约定填写，例如使用 `--uv0 UVMap --uv1 Lightmap --res 2048 --target 512 --gap 24 --border 12 --light-res 256 --light-gap 4`。尺寸为世界坐标轴对齐外包尺寸，旋转后的外包尺寸会变化。脚本假定 UV 与材质取样倍率为 1。其他倍率需另做有效密度换算。

`--policy` 支持与 [recipe.json](../scripts/recipe.json) 同名的 texture、lightmap、controls 数值块。通道名、分辨率、目标、两种净空与表面外边距以命令行选项及其默认值为准。未知的区块内参数、非有限阈值和不合法的角度会停止检查。合法复用组用 `--trim` 提供独立声明。面编号从 0 开始，改变拓扑后重建面映射。

退出码 0 表示通过，1 表示发现几何或通道问题，2 表示输入、运行环境或拓扑超出适用范围。检查器按当前活动场景的指定真实网格工作。带修改器和形态键的资产应先生成静态求值副本。对非流形、开放边、负比例镜像、跨物体共图、多个材质采样域、UDIM、平铺越界、任意形状复用组，本例不足以给出完整结论。原始三角形比较最坏情况为平方级，适合小型代理和抽样核对。

## 定位证据

- 先读 [summary.json](../results/summary.json)、[controls.csv](../results/controls.csv) 和 [faults.json](../results/faults.json)。模型名、通道和错误码会导向具体见证三角形或边号。
- [triangles.csv](../results/triangles.csv) 可按面号和索引定位每片的像素角点、面积、主方向倍率与角差。[charts.csv](../results/charts.csv) 给出每岛面对照和最近净空。[pairs.csv](../results/pairs.csv) 包含非豁免岛对边界见证点。[overlaps.csv](../results/overlaps.csv) 是所有合格样本里的正面积相交记录。
- [seams.csv](../results/seams.csv) 列出网格边、两侧面与角点、二面角、法线差和两套实际切口。[seam_plans.csv](../results/seam_plans.csv) 记录四种拱门切法。[seam_trials.json](../results/seam_trials.json) 包含试验中间态，仅有 UV0。
- 工作场景的原始数据为 [before.json](../results/before.json) 与 [reopened.json](../results/reopened.json)，故障场景对应 [fault_before.json](../results/fault_before.json) 和 [fault_reopened.json](../results/fault_reopened.json)。[fault_recipe.json](../results/fault_recipe.json) 指定最少应出现的失败项。
- [fbx_import.json](../results/fbx_import.json) 为实导回读，[transfer.json](../results/transfer.json) 为逐角对比。[gles.json](../results/gles.json) 记录软件设备与校准值，[gles.csv](../results/gles.csv) 记录每个岛与层级的采样结果。[mip_budget.csv](../results/mip_budget.csv) 是几何缩放表。
