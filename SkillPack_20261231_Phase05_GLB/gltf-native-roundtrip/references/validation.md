# 可复现资产往返验收

## 先运行

三个脚本产生并检查全新合成样本，不需要真实工程、任何下载模型或收费服务。选择空的独立输出目录；Python/Pillow 和 Node 校验器使用隔离环境。

    # Linux 示例，在技能目录运行
    export GLTF_FIXTURE_DIR="$(mktemp -d)"
    export BLENDER_USER_CONFIG="$(mktemp -d)"
    blender -b -t 2 --python-exit-code 1 --python scripts/blender_roundtrip.py
    python scripts/check_glb.py "$GLTF_FIXTURE_DIR"
    npm --cache /tmp/gltf-npm-cache --prefix /tmp/gltf-validator-env install --ignore-scripts --no-audit --no-fund gltf-validator@2.0.0-dev.3.10
    NODE_PATH=/tmp/gltf-validator-env/node_modules node scripts/validate_glb.cjs "$GLTF_FIXTURE_DIR"

Windows 使用 PowerShell 设置相应环境变量，所有输出路径归入用户指定资产研究目录；不改真实工程、全局安装、用户配置或共享素材。

## 实际观测 2026-12-31

Linux Blender 4.3.2；实际 Python bpy glTF export/import，独立重新初始化文件。造一个不对称立方体道具，两个材质槽，A、B 共享 mesh、独立 ID、不同位移旋转缩放；父组有位移/旋转。基础 GLB 4968 字节，编辑后 GLB 8464 字节（生成版本相关）；另有 local_uv_patch.glb。
- 17 项 Blender 原生检查通过：导出节点唯一 ID、A/B 共用 mesh、2 材质槽、UV/N/Tangent accessors；重新导入后 ID/parent、A/B 各自世界矩阵（误差<2e-5）、UV corner（量化到4位）、三角面数；A 的材料从 B 隔离、再导出 ID 和 mesh/material 连接正确；独立 UV 贴图节点链接和再次导出的稳定 ID 正确。
- 30 项实际嵌入纹理信号检查通过：2×2 四个不同像素；基础版以及常数修改版以及单 UV texel 修改版，A/B 六组各五项，BC 和 Normal 解码像素一致，AO 的 R、metallic 的 B 不变；未选择 B 的 G 及 roughnessFactor 不变。
- 关键观测：A 将原 ORM 粗糙度贴图连接断开并设成 0.77 后，Blender 生成 A 的独立 texture，G=255、roughnessFactor≈0.77；R/B 仍保留原像素。不是粗糙度无效，而是纹理与因子组合表达。B 原 ORM 不变。只有比对最终有效信号才正确。另独立 UV texel 夹具将 A 一个 G 从128改为201（其他三个 G 20/140/50 不变），A 的 R/B、BC/Normal 与全部 B 均逐像素一致。该实验验证数据出口，不是交互画笔命中或 UV 背面选区算法。
- Khronos gltf-validator 2.0.0-dev.3.10 对三个 GLB 均 0 errors、0 warnings；基础版 2 infos、两个局部编辑版各 4 infos，因为无 normal map 的第二槽有未使用 tangent/UV。不要藏这些 infos。若追求带宽优化，可有针对性去冗余，先确认下游还需要哪些 UV。
- Blender 提示 Draco 库缺失，本实验明确未开启 Draco；导出器提示多个纹理节点共享时取第一个 sampler，本测试使用相同采样默认值，需对多个 UV/sampler 的真实资产另测。
- Blender 4.3.2 与目标 Blender 5.3.1 不同；在本机重复。几何/数据回读是实测，不包含 3A 视觉质量、UE 实机、浏览器渲染、骨骼、动画、压缩、GT 真实模型、交互画笔命中及复杂重叠 UV或 alpha=0 RGBA 独立遮罩等。后者需按相关 Skill 单独验收。

## UE 深入

Epic UE5.9 文档将导入框架分成 pipeline stack / intermediary nodes / factories。GLB 里可见的场景层级只是传输输入，正式项目仍核对 UE 资产引用与路径、相同单位、重复导入资产无意外复制。对照预览网页使用传输光照而非宣称还原 Lumen/材质函数。复杂材质若依赖位置/顶点色等 Mesh Data，用目标 mesh 烘焙不是简单平面；官方导出器将顶点颜色解释为基色乘数，若只是 UberShader 遮罩需避免错误导出为显示色。Runtime export 无法做许多材质烘焙/表达式转换，需要提前准备合格 proxy。

来源见 Sources.csv；重复核心标准保留为引用，不把它算成新的知识条目。
