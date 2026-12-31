# 复验手册

## 三种入口

以下路径从解压后的包根目录开始。仅安装 Skill 源码时，把命令前缀 `layered-material-signals/` 换成实际 Skill 路径。不要在已有项目里直接执行清空场景的脚本。

**查看结果**。先看 `Results/QA/01_studio.jpg` 到 `04_web_replay.jpg`。打开 `Results/NorthQuay_07.html` 可离线绘画。打开 `Results/NorthQuay_07.blend` 可编辑几何与节点。选中 `Enamel face | A`，材质节点组 01–04 分别负责覆盖与磨损、底材与污斑、法线重定向、雨水表面。着色前请使用 Cycles。默认实体视图不会显示所有分层效果。

**只核验交付证据**。需要 Python 3.10+、NumPy 和 Pillow。完整包内运行下列命令，校验 SHA-256、读出 8,015 个原始 AOV 样本，再独立解码全部 393,216 个 EXR 像素，和原始图层公式及 PBR 输出交叉核对。该命令不启动浏览器或 Blender。只安装源码时没有历史数据，使用下一种入口。

```sh
python3 -B layered-material-signals/scripts/verify.py
```

**从空目录重建**。实测 Linux、Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、Pillow 13.0.0、Blender 4.3.2 自带 Cycles 与 NumPy。网页复验使用 Playwright Python 1.62.0 和 Chromium 158.0.8127.0，配置 ANGLE SwiftShader。脚本不下载依赖，复用已有工具。中文图版优先查找本机 Noto Sans CJK、微软雅黑或苹方，缺少时用 `--font /path/to/font` 或 `--skip-plates`。建议预留至少 2 GiB 临时空间，本例只需约 1.3 GiB，每个阶段使用独立目录。默认 6 线程，可通过 `--threads` 改写。

```sh
# Blender 信号测试、展示图、工作台构建，不启动浏览器
python3 -B layered-material-signals/scripts/run.py ./north-quay-native

# 完整复验。替换为实际 Chromium 可执行文件
python3 -B layered-material-signals/scripts/run.py ./north-quay-full --browser /path/to/chromium

# 已有 Playwright 默认 Chromium 时可省略自定义路径
python3 -B layered-material-signals/scripts/run.py ./north-quay-fast --web --quick
```

- `--quick` 只将三张棚灯展示图降低到 840 像素宽、6 spp。默认展示图为 1440 × 1066、96 spp。两者都保留完整分辨率的信号、相同 RNG 种子和精度。目录已含文件时程序拒绝覆盖。
- 产物在新目录的 `proof/`，浮点数组在 `raw/<case>/*.npy`。日志保存在本次运行目录。使用 `--browser` 或 `--web` 时还生成 `updated.blend`，该副本绑定网页导出的新遮罩。压缩包中的静态说明、哈希清单、两次对照记录属于交付快照，不由单次复验覆盖。
- 在全新后台进程加载并替换样本遮罩时，用下列命令。目标只限本包的铭牌对象，输出路径必须尚不存在。它先校验 PNG，再复制材质并设置 OBJECT 级材质槽，保存后重新打开并比较文件字节。没有用户脚本需要启用。

```sh
blender -b --factory-startup --python-exit-code 1 --python layered-material-signals/scripts/bind_mask.py -- Results/NorthQuay_07.blend Results/web_stroke.png ./NorthQuay_after.blend
```

## 证据如何得到

| 步骤 | 脚本与输出 | 重点判断 |
|---|---|---|
| 输入 | `scripts/generate.py`，原创钢材、釉漆、木纹、划痕和四通道数据 | 只依赖几何图元、固定种子与程序噪声，未读入外部项目或艺术家素材 |
| 信号 | `scripts/render.py`，21 组单板、3 组双实例 | 原生 Principled 材质的输入与 [AOV](https://docs.blender.org/manual/en/4.3/render/shader_nodes/output/aov.html) 共用节点输出。独立源图还必须落盘回读 |
| 演示 | 同一脚本的 hero 和 reopen | 真实光照对照、相同相机、物理厚度、紧固件和木背板。重开验证 [打包资源](https://docs.blender.org/manual/en/4.3/files/blend/packed_data.html) |
| 单板与实例断言 | `scripts/audit.py` | 读取 EXR 衍生的 float32，独立四元数旋转检验 RNM，输入字节与区外变化按精确相等验收 |
| 网页重建 | `scripts/build_web.py` 和 `assets/` | 将同一套原始字节压缩嵌入单个 HTML，八个采样器，输入默认以最近点读取 |
| 跨端回放 | `scripts/web_qa.py`、`scripts/mip_probe.js` | Chromium 离线运行，真实 WebGL2 读回和指针操作，解码下载文件，再启动独立 Cycles 进程 |
| 可视 QA | `scripts/plates.py` | 取渲染图与直接读回的同位置放大图，展示热图、错误对照与真实数据 |

### 摄影与量化不能混用

- 材质信号采用单独正交板，正面 UV 与 768 × 512 采样逐点对应，Closest、Box、固定 seed 901、1 spp、点光源、零次间接反弹、无降噪。Compositor File Output 写三通道 32 位浮点 EXR。以相同设置重渲一遍确认基线差异为零。这个条件适合隔离信号，不用于评价棚灯图的采样品质。
- 展示图使用带厚度的道具、线性插值、4 次最大反弹、AgX 和四盏面光源。真实间接照明、相机抗锯齿和材质过滤可能让反射或边界附近的最终颜色出现额外差异。因此零越界的结论针对逐点材质属性以及本例受控直接光测试。
- `RMH` 在本包专指 R=粗糙度、G=金属度、B=名义高度毫米，不是交付的 ORM 贴图。`NTS` 保存编码到 0–1 的切线法线。`WorldN` 是经 Normal Map 节点变换后的世界法线编码。平面和切线对齐时两者应相同。任意旋转网格不可直接照搬这个等式。
- 原图字节、保护区与预期不变通道要求零差异。独立公式或不同渲染器比较使用 float32 容差，原生参考通常为 2×10⁻⁶，网页为 3×10⁻⁶，错误公式对照为 4×10⁻⁶。8 位或 16 位成品量化容许 1 个编码单位。这些是本例回归标准。更换过滤、压缩、空间或硬件后重新标定。
- `vs_local.csv` 统一相对局部湿润结果，任一通道绝对差大于 10⁻⁶ 计为 1 个变化点。`audit.json` 另含限定区域、角度、严格逐值或相对干板的指标，统计口径不同。展示用的“可见”阈值为线性受光先按 x/(1+x) 映射，再转 sRGB8，最大通道差至少 3 个编码单位。这是便于复测的显示门槛，不是人眼感知模型。
- 开箱核验中的 EXR 读取器只适用于样本的单部件 RGB32F、ZIP16、递增扫描线。格式参照 [OpenEXR File Layout](https://openexr.com/en/latest/OpenEXRFileLayout.html)。任意外部 EXR 请使用正式 OpenEXR 工具。不同时间渲染的 EXR 头可能包含不同时间戳，先核对像素数组。

## 失败时的排查顺序

1. 原始 RGB 在低 Alpha 被清零，先查图像解码、预乘、透明优化、打包设置。确认 `InputRGB` 与 `Controls.R` 四路，而非看缩略图。
2. 128 读成 0.216 左右，检查数据图是否误进 sRGB。颜色图太亮则排查是否没解码。A 正确不能证明 RGB 正确。
3. 所有平面都掉漆，先显示 edge 和 contact。污斑和雨痕越界，分别显示 limits.B、limits.A。只在远处越界则追加 mip 级别与 UV 岛边距检查。
4. 底色有变化或第二实例同步，先检查绑定与写入掩码。材质已复制但同一像素缓冲仍被复用时，仍可能串改。
5. 湿润几乎不可见，移动反射光源，分别测试只改粗糙度、只改法线，再检查法线平均化、Y 向和湿区强度。不要先给底色染黑。
6. 未运行的引擎、平台或压缩路径标为待测。某个浏览器不支持浮点附件时，仍可检查原始 PNG 和 Blender 证据，并将跨端浮点回读列为待测。
