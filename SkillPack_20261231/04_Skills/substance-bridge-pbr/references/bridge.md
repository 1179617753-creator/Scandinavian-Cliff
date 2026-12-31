# Bridge and PBR profiles
证据：相关官方公开文档已核对 2026-12-31；本机未连接，未编译运行。
## 3种集成
A V0：仅已知授权的 PNG/TIF/EXR 静态贴图、mask 本地导入，网页图层，不声称原生 SBSAR/Painter Smart Mask。来源与许可记录，不抓取付费库，不转发 Adobe 资源、私人课程、缓存。
B 本地 bridge：SBS 可编辑，编译 SBSAR 只操控公开输入和参数。使用安装 14.1.2 的 CLI --help 判断 cooker/render/baker，不把新版命令硬写进旧引擎；合法工具下做干净隔离图编译、参数种子渲染、日志与实际 PNG/H16。Engine 兼容表仅支持已列引擎，表列 Unreal 5.8.2 不能推断 UE5.9。Designer 应用内 Python API，Painter project/resources/textureSet/export 和 layerstack 能力以安装版本探针为准。Painter Remote Control 示例可执行脚本属高权限，不能向网页、网络、任意 GPT 开放；本地插件/严格白名单输入数据、同源、loopback、token/Origin、根路径限制。不自动安装独立 SAT 或升级应用。导出状态 busy/failed/cancelled，临时目录完整成功后才原子落盘；仅隔离工程避免源材质覆盖。
C SDK：官网存在 native Substance Materials SDK，但不证明浏览器 WASM 或 SPP 原生解析；核对 SDK 许可、目标平台、分发、版本。UE 可 Material Template/Instance/GraphInstance 等，未核验时静态 2K fallback；网页当近似 PBR 而非真实 UE ubershader。
## RGBA、线性与引擎
RGBA 独立 mask 可表示边缘磨损/尘/裂/流，层按固定顺序叠加，不要求和1。四种材质权重 sum>eps 才 normalize、全零回指定基材；3 mask + 剩余 base 则写清优先关系。BC sRGB 解码后在线性空间混合；数据图无 gamma，AO 不是固定灯影进 BC。不同材质真实 metal 属性。统一 neutral+grazing 和目标场景暖光相机，浏览器 BRDF、GI、tonemap 差异另记。
- Canonical BC RGB8 sRGB，N_GL RGB8 +Y，AO/Rough/Metal linear gray8，Height16 gray（注明物理幅度），Opacity 按工程独立。浏览器 glTF +Y；DX G=255-G，检查 exporter/importer 是否另翻。UV V方向及切线基底用非对称凹槽检验。
- UE 2K T_Name_01_BC(sRGB on), _N(DX normal compression,sRGB off), _ORM(R AO/G Rough/B Metal，masks compression/sRGB off), _H(真实16bit)。Master M及MI引用静态图，任意 mask alpha 不是自动 opacity，Height不自动等于位移几何。
- glTF2 metallicRoughness G rough、B metallic，occlusion R 可共图；normal +Y，baseColor sRGB，factor 默认 1 防重复乘；核心没有通用 Height 材质通道，旁车非所有 viewer 支持。
- Unity HDRP17 mask R Metal/G AO/B Detail/A Smoothness=1-Rough；勿用 ORM 代替。URP/Builtin Lit 版本通道可能不同，分别查实际 shader 文档。
## 固定验收值
AO64 Rough128 Metal192→ORM [64,128,192]; HDRP Detail255→[192,64,255,127]; N_GL(128,192,238)→DX(128,63,238)，逆转原值。Height PNG IHDR colorType0 bitDepth16，解码应包含非8bit量化值；Canvas Uint8 不能证明16位。MASK PNG 独立四通道要用 raw sample，不经视觉 alpha 合成。见专门 RGBA fixture。
Manifest: schemaVersion, assetId, meshHash, uvHash, textureSet, outputs[{filename,semantic,channels,bitDepth,colorSpace,normalConvention,sha256,size}], layerRecipeHash, physicalSizeMeters, rendererVersion, provenance/license。检查 2048²、通道值、边界、位深、是否经过不当转换，实际 UE buffer visualization 与浏览器同灯对照。只有真 UV局部、2K输出、UE真实导入验证才是端到端。
## 官方来源
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/before-you-start/overview/what-is-a-substance-3d-file
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/glossary
- https://experienceleague.adobe.com/en/docs/substance-3d/general-knowledge/ecosystem/substance-engine-versioning
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/scripting/scripting
- https://developer.adobe.com/substance3d-sdk/
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/export/export
- https://experienceleague.adobe.com/en/docs/substance-3d-dev/painter-python/api/substancepainter-package/export
- https://experienceleague.adobe.com/en/docs/substance-3d-dev/painter-python/api/substancepainter-package/project
- https://experienceleague.adobe.com/en/docs/substance-3d-dev/painter-python/tutorials/remote-control
- https://experienceleague.adobe.com/en/docs/substance-3d/ecosystem/game-engines/unreal-engine/unreal-engine-5/unreal-engine-5
- https://experienceleague.adobe.com/en/docs/substance-3d/ecosystem/game-engines/unreal-engine/unreal-engine-5/unreal-engine-5-scripting
- https://experienceleague.adobe.com/en/docs/substance-3d/bakers/common-questions/what-is-the-difference-between-the-opengl-and-directx-normal-format
- https://dev.epicgames.com/documentation/unreal-engine/using-texture-masks-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/physically-based-materials-in-unreal-engine
- https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@17.0/manual/Mask-Map-and-Detail-Map.html
- https://docs.unity.com/en-us/engine/6000.0/manual/materials-and-shaders/built-in/shaders-in-universalrp/reference/lit-shader
- https://wwwimages2.adobe.com/content/dam/cc/en/legal/servicetou/Adobe-Substance-3D-Assets-Product-Specific-Terms-20250422.pdf
