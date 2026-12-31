# 复验与构建

## 目录和依赖

完整 ZIP 解压后，同级有 Results 与 rig-retarget-skin-audit。以下命令都从 rig-retarget-skin-audit 目录运行，输出使用新的目录。公开版只带文本、脚本和精简实测表，需先执行“从零构建”。

最小环境为 Blender 4.3.2（自带 glTF 4.3.47）、Python 3.12 和 NumPy。实测 Python 3.12.16、NumPy 2.3.5，Blender 内置 NumPy 为 2.2.4。脚本调用 Blender 4.3 的 Action、导入和导出 API。其他版本，尤其是带新动作槽的版本，需要单独复测。运行时禁止 Python 优化标志 -O，以保留样本内部断言。

外部交叉验证另用 Node.js、gltf-validator 和 three。PDF 需 Matplotlib、fontTools 与 CJK 字体。视频可选 FFmpeg 和 ffprobe。查看页生成只需 NumPy，打开页面不需要联网。所有构建应在临时工程和新目录完成，脚本不会自动下载第三方库。

## 只读复验 ZIP 中的结果

~~~bash
python3 -B scripts/audit.py ../Results ../audit_again
python3 -B scripts/sensitivity.py ../Results ../audit_again/sensitivity.csv
~~~

第一条命令使用现有求值数据与真实 GLB。输出 11 个 CSV 和 audit.json。正常情况会打印 PASS、9 组原生评估（包含 3 组预期失败）、12 个正常 GLB、10,908,270 个顶点时刻组合和 10 个已检出对照。独立解析器只支持脚本声明的配置。非零退出需检查拒绝码、文件和最差帧，不要修改原始基准来消除偏差。

第二条命令在内存中做 12 组采样密度和速度敏感性试验，每组测 321 个时刻。4 组基准通过，8 组扰动按预期暴露水平或垂直偏差。

若要直接检查原生工程或其他授权副本的活动动作，使用如下命令。输出 JSON 包含有效影响数分布、异常顶点、骨头尾和局部轴、根骨与对象世界位移。手工复核 warnings。只读预检不探测所有穿插，也不自动重定向外来骨架。

~~~bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 ../Results/Blender/Moss_B.blend --python scripts/preflight.py -- --armature Moss_B --cap 4 --travel-m 0 --out ../checked_B.json
~~~

把输入换成 ../Results/negative/NEG_PelvisTravel.blend，期望位移换成 1.23076923，使用新的报告文件名。预期检查器写出 ROOT_TRAVEL 后非零退出。错误文件留在 negative 目录。

## 从零构建

运行以下任意一种。输出目录不得事先存在。首条只用 Blender、Python 和 NumPy。第二组在隔离目录安装固定版本的可选 npm 包，示例使用 POSIX 环境变量。已有依赖时跳过安装。全部执行位于当前工作目录，避免对系统全局环境写入。

~~~bash
python3 -B scripts/run.py ../new_results
~~~

~~~bash
npm install --prefix ../p11_deps --ignore-scripts --no-save --no-fund --no-audit gltf-validator@2.0.0-dev.3.10 three@0.180.0
NODE_PATH="$(cd ../p11_deps/node_modules && pwd)" python3 -B scripts/run.py ../external_results --external
~~~

- run.py 在独立后台 Blender 中运行 studio.py。生成并重新打开 A，取样后用源数据生成并重新打开 B，分动作导出。另起 Blender 进程逐个清空场景，再导入、取样并重导。崩溃或检测失败时保留日志和已写入文件。
- audit.py 从 GLB 原始 JSON/BIN 复算，生成 5 个单故障二进制对照。negative_lab.py 会另存独立根运动错例，重新打开后比较，另在临时网格上改坏三次权重。只允许对新生成的 Moss 工程执行 negative_lab.py。
- --external 加入 validate.cjs 与 runtime.py / runtime.cjs，分别执行 Khronos 格式检查和 Three.js 加载、AnimationMixer 求值、CPU 蒙皮。两条路径在 report/pipeline.json 中单列状态。未要求外部工具时，它们为 NOT_RUN。UE_5_9 始终为 NOT_RUN。
- Blender 可执行文件不在 PATH 时加 --blender 并指定路径。--art quick、--art hero、--art loop、--art both 可以选择快速渲染、正式静帧、序列或两者。动画会在 visuals/frames 保留中间帧。使用循环编码脚本生成 4 秒无声 MP4。正式包为节省体积只收录成片。
- 完整包的数值复跑与首轮渲染并行进行，所以 pipeline.json 的 art 为 none。正式静帧由首轮 hero.png 改名为 Moss11_Hero.png，动作首轮与复跑逐帧求值一致。视频中使用 Walk_IP 同步播放，两个展示台上的角色朝向作了调整，展示台不会写入 GLB。


## 用自己编辑的样本动作再烘焙

在 Moss_A.blend 的副本中编辑源架曲线，保留原始绑定和单位变换，保持根骨和骨盆朝向不变。对源架腿部的改动以脚踝位置与脚部朝向为目标，膝部按极向量重解。只支持本批模板、现有角色 ID、30 fps 和 0–40 帧，输入动作应与源架兼容。目标工程用干净的 Moss_B.blend，输出目录必须是新目录。

~~~bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/rebake.py -- edited_A.blend ../Results/Blender/Moss_B.blend ../edited_result --action A_Walk_IP
~~~

输出 B_Edited.blend、B_Edited.glb 与 rebake.json。实测使用未修改的 A_Walk_IP 跑通普通入口。重新打开 B 后，姿势矩阵元素最大绝对差为 7.16 × 10⁻⁷ 以内。该检查只确认烘焙回读，新动作仍需独立检查脚底和网格。

如需复现特定改动实验，改用两份原样本及 --probe。将右脚摆动阶段的源动作和头部一起改变，保存并重新打开 A，再重定向并重新打开 B。第二条命令在 Blender 之外直接比较两份 GLB。公开版用新构建目录替换 ../Results。

~~~bash
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/rebake.py -- ../Results/Blender/Moss_A.blend ../Results/Blender/Moss_B.blend ../motion_probe --probe
python3 -B scripts/check_rebake.py ../Results/GLB/B_Walk_RM.glb ../motion_probe/B_Probe.glb
~~~

对照样本位于 Results/probe。第 9–15 帧是修改窗口。第 12 帧的右踝前移量从 A 的 20.000 mm 转为 B 的 24.615 mm，头部旋转变化均为 12.000°。窗口之外的目标姿势仍与原动作重合，矩阵元素最大差小于 10⁻⁶。另附 GLB 读回和单独的 Khronos 验证记录。该实验独立于前述 12 个正常往返文件和 5 个故障变体。

## 生成图表和离线查看页

以下示例假设已经生成 ../external_results。出图脚本需要两份外部工具报告。默认查找 Linux 下的 Noto Sans CJK SC 组合字体，临时生成 PDF 字形子集。其他环境可用 P11_CJK 指定 Matplotlib 能找到的已安装中文字体名称。Matplotlib 的缓存可用 MPLCONFIGDIR 指向独立临时目录。

~~~bash
python3 -B scripts/plates.py ../external_results ../figures
python3 -B scripts/inspector.py ../external_results ../figures/Moss11_Inspector.html
~~~

解压后用支持脚本的浏览器打开 HTML 文件。滑杆每格为半帧，−1 和 +1 为整帧。先切换根运动与原地步态，再开关位移补偿。关闭跟随躯干，比较正常行走和骨盆故障时地面菱形的位置。检查扭转错例时，打开混合权重、关闭骨骼并左右拖动模型。橙色按三角形三个顶点的次要影响权重均值着色，不能替代逐点核验。查看页读取内嵌数组，无外部纹理、CDN 或联网请求。

自动验证查看页可选用 Python Playwright 及兼容 Chromium。脚本传入本批生成的 HTML，只执行本地自测且保持离线。若没有默认浏览器二进制，通过 P11_CHROMIUM 传入授权测试环境可执行文件的绝对路径。

~~~bash
python3 -B scripts/check_viewer.py ../figures/Moss11_Inspector.html ../viewer_check
~~~

## 文件对应关系

| 位置 | 内容 |
| --- | --- |
| Blender/Moss_A.blend 与 Moss_B.blend | 两套可编辑工程，活动动作均为 Walk_IP，其他动作以 Fake User 保留 |
| GLB 与 reexport | 每侧 Walk_RM、Walk_IP、Idle 的正常文件，首导和重导一一对应 |
| negative | 5 个故障 GLB 和 1 个骨盆前进故障工程 |
| telemetry/A.json、B.json | 参数、骨树、稳定 ID、静止基底、鞋底标记、曲线和导出设置 |
| telemetry/*_rest.npz | V 为原始米制顶点，W 为角色顺序的稠密权重，tri 为原始三角形 |
| telemetry/动作名.npz | verts 为 81 × 3036 × 3，joints 为 81 × 14 × 4 × 4，bind 为 14 × 4 × 4。序号 i 表示第 i/2 帧 |
| telemetry/*_reimport.json | Blender 重新导入后的骨 ID 与逐帧蒙皮、关节偏差 |
| report/native.csv、contact.csv、shape.csv | 原生汇总、脚底逐帧记录、截面和三角形比例。非支撑帧的漂移为空 |
| report/bones.csv、palette.csv、retarget.csv | 父子与轴、节点到关节表索引、转移动作对照 |
| report/glb.csv、errors.csv、reimport.csv | 独立文件验证汇总、逐帧最差顶点与关节误差、Blender 回读 |
| report/Khronos.json、Three.csv、Three.json | 验证器原始结果与 Three.js 独立求值报告 |
| report/negative.csv、telemetry/negative_lab.json | 反例拒绝原因、根运动假阳性和临时权重实测 |
| logs、visuals | 构建日志与图像、PDF、离线查看页、无声视频 |

后续改动模型或骨架后，先重新生成映射和休止基准，再逐项检查形变、接触、行程和文件。不要在同一轮用错误的目标文件反向生成自己的期望值。
