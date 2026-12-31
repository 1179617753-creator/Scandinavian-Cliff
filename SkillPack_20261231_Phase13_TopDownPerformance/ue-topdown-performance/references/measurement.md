# 芦湾测量夹具与复跑

本文说明怎样复核证据、重采图像、解释字段及定位失败。基准结果见 [参考实测](reference-run.md)。[来源索引](Sources.csv) 中 S1–S8 为浏览器 API 与软件渲染说明。

## 1　先选需要的复现程度

| 目标 | 在技能目录运行 | 资源 |
|---|---|---|
| 只看交付结论 | 打开上一级目录的 `Report.html` 或 PDF | 已解压目录，无外部网络 |
| 用浏览器测另一个镜头 | 打开上一级的 `Inspector.html`，选择镜头与方法再点测量 | 需浏览器本身支持 WebGL 2，无 Python 依赖 |
| 检查证据、预算和回滚 | `python -B scripts/verify.py ../evidence --manifest` | Python 依赖，无浏览器，不写源目录 |
| 快速检查运行环境 | `python -B scripts/run.py --out ../smoke --smoke` | 一个浏览器、主镜头和较少轮次 |
| 正式复跑 | 见下方两阶段命令 | 两次主实验会话及两次后续会话 |
| 目标机 UE | [引擎实机采集](ue-field-guide.md) | 自有打包 Development 构建及相应采集工具 |

完整包采用 `ue-topdown-performance/` 与 `evidence/` 并列的结构。单独复制技能目录时，已有截图与 PDF 不随之复制。源码仍可在新目录运行。已有报告的 PDF 由固定案例模板生成，只对应本次发布的数据。

**交互对照台。** 保持整个包的相对路径，打开 [Inspector.html](../../Inspector.html)。初始静帧取自交付记录，只有点击“开始本机测量”才会在当前浏览器重新发出 WebGL 绘制。可调整镜头、视宽与旋转，切换整块、细分、逐物、错误对照、透明卡片、LOD 或替换。拖动滑杆查看同镜头两图，选择差异图或覆盖热图，点击画面读取像素 ID。透明测试的 ID 对应不透明底层。改变参数后旧图仍可阅读，下载操作暂时停用，需重新测量。导出的本机 JSON 包含实际渲染器与浏览器标识，仅保存在本机，分享前检查设备信息。交互版不计时，不会写入 UE，也不自动开启浏览器的软件回退开关。若浏览器禁用 WebGL 2 或不允许同目录脚本，仍可打开 PDF 或使用隔离的命令行流程。

在与参考数据相同的软件环境，运行 `python -B scripts/check_inspector.py ..` 可回归检查八组交互对照，包括不同于基准的视宽与旋转。该检查针对交付场景精确计数，使用不同渲染器时应单独分析差异。

## 2　环境

参考运行使用 Linux x86_64、Python 3.12.16、NumPy 2.3.5、Pillow 13.0.0、Playwright 1.62.0、jsonschema 4.26.0。参考 Chromium 为 Linux 无头版 158.0.8127.0，实际 WebGL 字符串、渲染器、扩展、启动参数、UTC 时点和代码哈希在 `environment.json`。版本号与目标机不同可另开目录重测。检查 `unmaskedRenderer`，无法确认时停止软件基准归类。

已有环境可直接用。新环境可在独立虚拟环境安装 `scripts/requirements.txt`，再按平台准备 Chromium。下面给出 POSIX shell 示例，其中最后一步仅在没有可用浏览器时需要。

```sh
python3 -m venv ../bench-env
. ../bench-env/bin/activate
python -m pip install -r scripts/requirements.txt
python -m playwright install --only-shell chromium
```

若使用现有可执行文件，在两个阶段都给出 `--browser /path/to/chromium` 或设置环境变量 `CHROMIUM_BIN`。Windows 可用 `.venv\Scripts\python.exe` 替代 `python`，并给出本机可执行文件路径。Playwright 默认下载的浏览器版本可能不同。出包时没有捆绑浏览器、驱动、字体、第三方源码或项目资源。

**精确匹配本次 Linux 二进制的备选路径。** 参考环境的普通 Chromium 启动器缺失，Playwright 下载站返回 403，于是使用公开 npm 包 `@sparticuz/chromium@158.0.1` 的 Chromium 和 SwiftShader 文件。若需匹配，在新建空的 Linux x86_64 工具目录中按下列步骤执行，核对校验值，保留所列动态库与可执行文件同目录。需要 Node、npm、tar 及系统运行库。拉取的是浏览器运行工具，非测试资产。

```sh
npm pack @sparticuz/chromium@158.0.1 --ignore-scripts
printf '%s  %s\n' 7501f4d7659320a25c86568246c2ca87f5517860fb4af0e165d67c2e940fb84e sparticuz-chromium-158.0.1.tgz | sha256sum -c -
tar -xzf sparticuz-chromium-158.0.1.tgz package/bin/chromium.br package/bin/swiftshader.tar.br
node -e "const fs=require('node:fs'),z=require('node:zlib'); for(const f of ['chromium','swiftshader.tar']) fs.writeFileSync(f,z.brotliDecompressSync(fs.readFileSync('package/bin/'+f+'.br')),{mode:0o700})"
tar -xf swiftshader.tar
printf '%s  %s\n' 78af8b346e62fd075f14f898754c867a217302095cac0efb5560f9307aff3121 chromium | sha256sum -c -
./chromium --version
export CHROMIUM_BIN="$PWD/chromium"
```

校验失败时不要使用该副本。`--use-gl=angle`、`--use-angle=swiftshader` 和 `--enable-unsafe-swiftshader` 只在脚本启动的独立无头进程内使用。Chromium 指出软件回退有安全边界，限可信本地脚本，使用隔离环境和临时配置，禁止拿该进程访问不可信网页。脚本创建离线页面，不改日常浏览器设置。使用 `--native` 可取消强制软件参数，两个阶段均需同样设置。这个选项不能证明已使用硬件。

## 3　两阶段复跑和数据流

切回技能目录。不要用交付的 `evidence` 覆盖重跑。`--out` 必须指向空目录或尚不存在的位置。

```sh
python -B scripts/test_contracts.py
python -B scripts/run.py --out ../new-run
python -B scripts/detail.py ../new-run
python -B scripts/policy.py ../new-run --out ../new-run/proposal.json
python -B scripts/policy.py ../new-run --stream-bytes 16384 --out ../new-run/proposal_dynamic.json
python -B scripts/policy.py ../new-run --views main near far seam bank --out ../new-run/proposal_all_views.json
python -B scripts/pcg_export.py ../new-run --out ../new-run/pcg
python -B scripts/verify.py ../new-run
```

- `run.py` 创建原始数据，压缩传回的是完整的 `readPixels` 缓冲。走 `--raw-only` 时另行执行 `python -B scripts/analyze.py ../new-run`。`detail.py` 复用原配置并检查引擎字符串和脚本哈希，将新结果写到 `raw/detail.json` 后重算。已有该文件时拒绝混入另一批计时。
- 已有原始数据且汇总阶段失败时，先核实 `environment.json` 的结束时间及 `raw/` 的记录完整性，再用 `analyze.py` 重算。它会重写派生表，故要在工作副本上运行。重新计算后重新生成提案，避免沿用过期指纹。
- `verify.py` 在临时目录复制原始文件、重建所有派生指标和诊断图，逐项检查 JSON、CSV 与 PNG 数据，并验证脚本指纹和提案的正反操作。`--manifest` 仅用于含根目录 `SHA256SUMS` 的交付包。
- `report.py` 只核对或打印交付的标准五镜头案例。`python -B scripts/report.py .. --pdf ../reference-copy.pdf` 需要浏览器和可用的中文字体。`--bind` 会重写报告快照，勿在已校验发布目录使用。自定义配置使用生成的 CSV、预算 JSON 和原图，避免套用示例文案。
- 在同版本的独立会话内比较精确哈希。跨驱动、GPU 和精度实现的颜色可能有末位差别。先复查组内对照，再查不同机器。禁止用放宽错误阈值来掩盖同一运行的漏绘。

## 4　原始资产和坐标约定

`scene.js` 从 64 × 56 个候选格按稳定整数哈希抽取，格距 2.88 m，种子 130731。固定河流函数和植被分布形成 3,176 个对象。桤木、针叶树、芦苇和岩石均为原创参数网格。`renderer.js` 使用 GLSL ES 3.00 计算三角面方向光照，地面是一张生成的颜色与接触暗部纹理。地表接触色是静态输入，所有比较包括替换都沿用它。没有实时投影阴影、GI、时间抗锯齿或额外深度预通道。

- 夹具用米，Y 向上，平面为 XZ。相机为正交投影，输出 960 × 576，矩阵在 `raw/metadata.json` 以列主序保存。朝向与俯角见 `config.json`。`W/H`、视宽和方向共同决定取景，垂直移动相机并不直接改变同尺寸正交物体的投影比例。
- 世界实例键为 `delta/v1/gx/gz`，像素 ID 为 `gz × 256 + gx + 1`，0 保留给地面。它独立于生成顺序、物种、批次编号与缓冲下标。此编码只适用于该夹具的格点范围。
- 每个对象 8 个 float32。依次为 x、z、cosθ × s、sinθ × s、s、数值 ID、色调、色温。正交测试用 AABB 的中心和半长，按投影矩阵绝对值计算沿各轴的最大投影半径。左右及上下各留一个输出像素的余量，深度容差为 1e−5。没有采用真正的硬件遮挡查询。
- 一张离屏 RGBA8 + DEPTH_COMPONENT32F 帧缓冲，单采样，关闭抖动、背面剔除，深度比较 LESS。每个方法用相同的顶点/片元着色器和资源。摄像机不随对象移动。美图和 ID 图分开渲染，所有 ID 图无颜色后处理。PNG 以左上为原点，RGB8，逐行翻转，不经有损压缩。同内容哈希只存一份文件，见 `raw/<camera>.json` 的 `color.path` 和 `ids.path`。
- 最终可见数取 ID 图中非零值的去重计数。ID 解码为 `R + 256G + 65536B`。颜色差异取任一 RGB 通道变化的像素并集。RGB MAE 是所有像素及三通道绝对误差的算术平均，单位为 8 位码值。轮廓 IoU 为指定 ID 前后区域的交集面积除以并集面积，并集为空记 `null`。只看占地面积会漏掉两个对象交换 ID 的错误。

## 5　提交实验

| 编号 | 真正执行的操作 | 独立核查 |
|---|---|---|
| individual | 顶点属性常量承载姿态，每件调用一次 drawElements | 仍共享顶点和索引，不能按重复几何计节约 |
| global | 每种网格整批调用 drawElementsInstanced | 无视锥 CPU 预过滤，提交三角形不变 |
| tileN | 4、8、12、16、24、32、48、64 m 网格，测试整个分块的联合 AABB，再按网格发出 | 全部固定视角都需与逐件基准一致 |
| group12 | 同一批次偏移量和缓冲，对每个非空的块内网格组单独做 AABB 测试 | 测试盒数增加，额外的 CPU 元数据未计入实例字节 |
| compact | 逐对象测试，通过者写入同一动态缓冲，按网格分组上传 | 逐帧上传量按实际 bufferSubData 写入字节记录 |
| micro | 全部实例都使用一次只含一件的实例化调用 | API 变了，但调用数应与逐个绘制相同 |
| wrong | 忽略块的投影半径和高度，只测试块中心的地面投影 | 应发现丢失 ID 和彩色图差异 |
| lodN / forceLow | 对 LOD0 AABB 投影跨度小于 N px 的对象或全部对象改用 LOD1 | 按网格和 LOD 重组，再按新几何计算块界 |

顶点 stride 为 24 B，卡片为 8 B，索引均为 uint16。`issue` 紧接真实 API 调用记录次数和 `indexCount / 3 × instanceCount`。每张常规图含一张地面，两三角形。`submitted` 只数场景物件，卡片另计。`cellsTested` 在 group12 指网格组测试次数。`objectTests` 记录逐物方案。`plannedLod1` 记录整场选档，`drawnLod1` 记录通过分块后的提交实例。单树对照只取原场景所有针叶树，地表背景保留。

`detail.js` 不重新排列实例或拷贝缓冲，仅把同一分块条目拆为带原始偏移的组描述。`analyze.py` 独立重算 3D 组界与提交实例、三角形。每阶段沿同一平移、旋转和缩放轨迹对照 13 个点，保留逐帧数值，不存全套视频。

## 6　透明、内存与替换

1. 92 张面向视口的卡片共享自制 128² RGBA8 图。软混合按远到近，不写深度。裁边后仍以原始中心和半径重建 UV，固定采样首级。Mask 取原始 α ≥ 0.5，近到远写深度。八倍重叠把每张卡片重复 8 次。
2. 仪器重画不透明深度，清空颜色并保持深度，关闭深度写入，以 ONE + ONE 往 RGBA8 累加。红通道统计所有通过不透明深度的几何覆盖，绿通道为原始 α > 0，蓝通道为 α ≥ 0.5。各次写入 1/255。另行测一次有阈值且写深度的可见 Mask。它们刻画不同条件下的屏幕样本，不等于驱动实际着色器执行数、硬件早深度开销或 GPU 时间。
3. 七层校准中心必须得到 (7,7,7)，角点为零。计数触到 255 会拒绝结果，八倍压力图还要求每个通道每个像素正好八倍。逐像素直方图含 0 桶，`meanCovered` 排除零桶，`meanFrame` 包含全屏。诊断热图各自使用同一组断点 0、1、2、3、4、8、16。
4. `getBufferParameter(BUFFER_SIZE)` 返回缓冲声明大小。姿态数组、实例 VBO 与网格 VBO/IBO 逐类记录。多个测试计划可同时存在，表内按单一方案归属，不声称是进程内存峰值。`texStorage2D` 与 `generateMipmap` 建立实际 RGBA8 纹理。`mips.csv` 按每级宽高各自整除 2 且最小为 1，直到 1×1。未压缩按 4WH 字节，BC1/BC7 假设按 `ceil(W/4) × ceil(H/4) × 8/16`，最后的 2×2 和 1×1 各占一块。BC1 不能无损保留本例连续 α，仅作格式算例。未计块外对齐、平台尾包、虚拟页、解码缓存或实际驻留。
5. 替换 7201 只改变网格和包围盒，在 12 m 分块中重建受影响的块，块内排序允许改变。`getBufferSubData` 读回全部块并留存摘要，Python 从原始姿态独立重建每块的内容、分组偏移及摘要。替换前和替换后目标 ID 掩码并集之外不允许出现 RGB 或 ID 变化。反向恢复后重新比较所有记录、块和五视角。光照扩散的真实场景需要另外定义影响域。

## 7　计时解释与故障排查

主实验两个独立浏览器进程。每进程预热 3 轮、记录 20 轮，每轮 5 个方法，循环移位并交替方向。追加实验两个新进程，各在主、近、远三个镜头预热 2 轮，记录 12 轮，每轮 4 个方法，第二进程镜头顺序反向。每种方法均衡出现在各次序。输出保留所有帧和预热行。构建计划、初始上传、整图校验和文件 IO 在计时窗外。

`issueMs` 从 JS 开始发出这一帧命令到提交结束，也可能受排队和阻塞影响。`syncMs` 为 `finish` 及一次 1×1 同步读回阶段。`wallMs` 是同一帧两段之和。p50、p95 为线性插值分位数。同步吞吐为 1000 ÷ 平均 wallMs，不是显示器呈现帧率。主实验内同会话同轮次对逐个基准做差，使用固定种子对这些差值重抽样 4,000 次，取中位数分布的 2.5% 与 97.5%。它只描述该批数据，样本相关与机器负载漂移会影响解释。追加实验以同期 tile12 为参照，配对差值中位数不等于两个边际中位数相减。

上下文丢失、GL 错误、校准或精确对照失败时，先检查实际渲染器、采样、深度格式、相等深度竞争和脚本哈希。原始结果不完整就换新目录重跑。若 CPU 负载变化，保留完整会话结果，优先使用同一轮次差值并在隔离目标机复测。禁止据此预测 RTX 4060、UE、Nanite 或任何平台上线帧率。
