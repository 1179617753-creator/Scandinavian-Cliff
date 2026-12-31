# 故障记录

先区分主动注入的反例、格式工具未报出的语义错误，以及运行环境的限制。原始负例保存在主工程中的 NEG 动作、Results/negative 或可复现数据变体中。不要把它们并入正常动作库。

## Blender 中的姿势与运动反例

| 故障 | 实际现象 | 判定位置 |
| --- | --- | --- |
| B_NEG_LocalCopy | 腿部局部旋转照搬到滚转及比例均不同的 B。最大支撑漂移 256.255 mm，最大支撑期垂直偏差 85.140 mm | report/native.csv 的 SLIDE 与 FLOOR |
| B_NEG_AlignedFK | 已按基底对齐世界旋转。仍有 20.281 mm 漂移、19.470 mm 下沉 | report/native.csv 的 SLIDE 与 FLOOR |
| B_NEG_Twist | 左小腿绕局部 Y 轴扭转 180°，等权相消使膝中央环面积变成 0。81 个采样共记录 2,592 次极小面积三角形，即每次 32 个 | report/shape.csv 与 COLLAPSE |
| B_NEG_PelvisTravel | 将 1.230769 m 前进量转给骨盆，根骨行程变成 0。故障文件重新打开后，与正常行走最大顶点差约 0.00036 mm | negative/NEG_PelvisTravel.blend 和 telemetry/negative_lab.json 的 ROOT_TRAVEL |

正常目标架双段 IK 的支撑漂移在 60 Hz 时约 0.05555 mm，仍保留半帧下沉约 0.345 mm。若项目要求更严，先验证更密的时间采样、接触补偿、压缩前后误差，再调整预算。没有把这个残差归零。

原生权重故障另在 Blender 的临时网格副本上逐一注入。顶点 0 被赋予 5 个各 0.2 的权重、清空全部权重、只留单个 0.25 权重。预检分别定位到影响数超限、未绑定且权重和错误、权重和错误，均报告顶点 0。故障副本未保存，脚本会实际重建并测试它们。原对象再次检查无异常。另有 NumPy 数组层的五影响和空绑定两个检测用例。

## 故意改写 GLB

以 B_Walk_RM.glb 为基准。独立校验、官方格式检查、Three.js 求值分别跑完全部 5 个变体。表中 Three.js 的差值指整段 81 时刻中任意渲染顶点相对原生 Blender 基准的最大世界空间距离。

| 故障文件 | 实际改动 | 独立拒绝码 | 官方错误数 | Three.js 最大差 |
| --- | --- | --- | ---: | ---: |
| NEG_WeightSum.glb | 一个原始鞋底顶点的全部拆点权重从 1 降至 0.25 | WEIGHT_SUM | 3 | 0.00067 mm |
| NEG_WrongJoint.glb | 同一顶点保持权重和为 1，将左脚影响改为右脚 | WEIGHT_MAP | 0 | 615.430 mm |
| NEG_BindShift.glb | 左大腿逆绑定矩阵第一平移分量增加 0.05 m | BIND_IDENTITY | 0 | 50.000 mm |
| NEG_RoleSwap.glb | 交换两个大腿节点的自定义 p11_id | BONE_ID | 0 | 0.00067 mm |
| NEG_Retime.glb | 输入时间乘 0.8，并同步更新访问器上界 | SCHEDULE | 0 | 1,242.888 mm |

**读法**　三个 ACCESSOR_WEIGHTS_NON_NORMALIZED 来自同一个原始顶点的三个拆点。Three.js r180 此处自动归一化，载入后该错例的权重和偏差为 0，因而外观接近正常。交换自定义 ID 不会改变骨骼矩阵，但会破坏后续映射。重新计时的比较仍采用原采样时刻，超过变体末端后保持末帧。其余四个文件属于本项目语义违约，可通过 glTF 格式验证。详见 report/Khronos.json、report/Three.json 与 report/negative.csv。

汇总时避免重复计数。主审计表包含 3 个原生姿势、2 个数组权重和 5 个 GLB 反例。另一个 Blender 实验包含 1 个根骨故障和 3 个临时权重案例，部分故障类型重合。出现预期失败并且拒绝原因吻合才算检测器通过。

## 工具限制与修复

| 现象 | 处理 | 保留证据 |
| --- | --- | --- |
| Blender 插件报告无法找到 Draco 动态库 | 本批关闭压缩，实际 GLB 采用未压缩布局。压缩链路未验 | logs/01_build.log 与 logs/02_roundtrip.log |
| 首次 Cycles 出图报 Failed to denoise，构建缺 OpenImageDenoise | 显式关闭降噪，提高静帧采样，重新渲染 | logs/initial_render_failure.txt、visuals/Moss11_Hero.png |
| 初版 PDF 用 CFF 字体时解析器报字体类型不匹配 | 用本地 Noto Sans CJK SC 字形构建临时 TrueType 子集，重新生成四页并提取中文验读 | scripts/plot_font.py、visuals/Moss11_RigAudit_ZH.pdf |
| 云端 Chromium 启动器缺二进制，Playwright CDN 下载失败 | 在测试目录使用单独的 npm 无界面 Chromium 141，断网测试本地页 | report/browser.json |
| 初版查看页天线靠近上边缘，地面线遮住模型 | 调整取景和深度遮挡。初版检测还将大于 100 像素的上留白误判为裁切，修正为检查四边实际顶点边界 | report/browser.json 的 13 个界面检查与 32 组取景检查 |

本批没有把浏览器测试等同于 GPU 渲染验证。查看页通过真实绑定网格、实测关节矩阵和 CPU 三角形光栅化复画姿势。骨盆错例以实验约束重建，根位移从负对照读取，脚底与截面统计沿用外观等效的正常行走。所有截图仅用于内部布局检查。
