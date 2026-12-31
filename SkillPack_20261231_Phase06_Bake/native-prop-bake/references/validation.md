# 已验证：真实 Cycles selected-to-active

## 环境与复现

2026-12-31，Linux Blender 4.3.2，Cycles CPU 2 threads，16 samples，256×256，原始高模 32768 三角面、低模 2 三角面；低模 UV 岛 [0.125,0.875]，数值验证排除岛边缘。

    export BAKE_FIXTURE_DIR="$(mktemp -d)"
    blender -b -t 2 --python-exit-code 1 --python scripts/bake_fixture.py
    python scripts/check_saved_maps.py "$BAKE_FIXTURE_DIR"

第二脚本需 Pillow 和 NumPy。Blender 内置 NumPy 用于第一脚本。Windows 设置对应进程环境变量并选择授权目录。

## 观测结果

| 真实 Cycles 烘焙 | 测量 |
|---|---|
| 预期正确 source ID | ROI 100% 绿色，0% 其他色 |
| max_ray_distance .035 错误对照 | ROI 0% 正确命中 |
| 误选邻组 source ID | ROI 94.7277% 正确，5.2723% 红色错误命中 |
| GL tangent map 对解析高模梯度 | RMS 0.30183° / p95 0.54864°（采样 324 个内部 texel） |
| DX 原生重新烘焙 | R/B byte 完全相同，abs(G_GL+G_DX-255)≤2 |
| margin 0 vs 8px | UV 岛外 4px 对照从黑变绿 |
| AO | 样本 min 0.87451 / mean 0.99596 / max 1.0；灰度非平坦 |

11 项 native bake 检查和 8 项独立落盘像素检查通过。生成的真实 PNG 有 7 张；results.json 为一次实测数值和 SHA256，平台、采样器版本变化可能导致文件 hash 改变；不能拿固定 hash 要求不同机器一致。

本几何是 1×1 逻辑单位面，源顶面带正向鼓包和局部凹陷，低面 z=0，正确 extrusion .15、max_ray_distance .20。距离只是该夹具测量，不适用其他资产尺寸。对照组把 ray shortening 到 .035；另加入高于原表面的红色邻面模拟邻组串烤，不属于正常生产内容。本实验未创建自定义 cage，而用 selected-to-active 的 extrusion 与 bounded ray 设置。

解析验证：高模高度 h(x,y) = .025 + .065 exp(-((x-.32)/.135)^2-((y-.42)/.175)^2) - .018 exp(-((x-.72)/.11)^2-((y-.68)/.15)^2)。平面低模切线方向为 +X/+Y，预期单位法线 normalize(-dh/dx,-dh/dy,1)。将烘焙 texel 2RGB-1 后归一化，点积求夹角，得到角度 RMS 和 p95。不是用输入高度直接伪造贴图；真实 Cycles 烘焙结果与解析值独立比较。

## 排查说明

- 真错射线与串烤均可产生表面上正常的输出文件，所以预先 block source group、烘焙 debug ID，不可只检查文件存在。
- 高模未选中与低模未 active 属于工具状态错误；先确认选择，后调参数。文件保存到低模纹理路径前确保是当前 bake target。
- 需要曲面 cage 时再建一个闭合倒角硬表面普通道具测试，验证 seam、非重叠/镜像 UV、不同平滑组、投射 skew、高低模轮廓、真实 UE 侧 MikkTSpace/FBX 导入和渲染。当前无自定义 cage、Painter Baker、UE5.9 或最终视觉比对；不要做超范围成功声明。
- AO 对照时将邻组完全从渲染移除，便于验证预期自遮挡。实际多部件接触 AO 需按项目需求有意识加入，和颜色/法线串烤区分。

## 源文档

Blender Manual 与实际 bpy API 解释 selected-to-active、extrusion/ray limit、UV margin；Adobe Mesh Map Settings、Matching by Name、常见串烤、Skew Correction 指导 Painter 落地；Epic FBX/Interchange 文档用于导入、法线与切线方式约束。MikkTSpace 源注释明确共享三角化的重要性。详见包内 Sources.csv。Adobe 当前 12.2 cage painting 文档仅作能力提示，未测试本地 Painter。
