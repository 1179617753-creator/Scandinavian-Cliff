# UE Layered Master、Mask Library、UV/Vertex Paint
## 母材质架构
公共2K木/石/金属/漆/锈/陶瓷 BC、Normal、ORM、可选H；唯一图表示位置、部件、历史，不复制造整套。M_Uber_Opaque_01、M_Uber_Layered_01、专用透明/植被等；Blend Mode、TwoSided、ShadingModel影响渲染路径，普通scalar不能都动态切换。默认关闭无用POM/透射/发光。MF_SurfaceInputs → MF_BakedMaskDecode → MF_PaintMaskDecode → MF_GenerateLayerMask → MF_BlendSurface → MF_SurfaceDetail → Material Attributes。TextureObject传入采样，明确单位参数，不同UV不串联；Make/Get/Set/Blend Material Attributes维持可读。普通MF和 Material Layer/Blend Asset不同，频繁在MI重排替换多层则评估后者。命名M、MF、MI、T；ML/MLB按项目约定。
每类基础 MI 缓存少量实际静态组合，子MI覆盖Tint、Roughness、Tiling、MaskIntensity等。组：00_TextureSet/01_UVScale/02_PBR/03_Blend/04_Wear/05_Environmental/06_Debug；取值业务校验，UI slider非强制。n个布尔最坏2^n组合，Static Switch由编译期剔除路径但过多 permutation贵；动态强度0不保证无sample。MID不能改静态开关。CPD / ISM HISM Per Instance Custom Data用于少量颜色/湿度，不适合高精度独立遮罩。
## RGBA 与遮罩库
Effect RGBA示例 R边磨/G积土/B划痕或污斑/A流痕，各值独立，按露底→划痕→灰尘→潮湿固定顺序，可同时非零；M=clamp(手绘scope×位置/ID×noise×强度)，各通道按指定属性lerp，不归一。权重四材质 R基材 G/B/A上层，w=max(raw,0)/sum，零回(1,0,0,0)；绘某层需将其余按规则重新归一。UE Vertex Weights 2/3/4/5纹理官方编码需另核实；离散ID与mip边界查值。ORM是物理属性数据，完全不同文件协议。Mask库分类：手绘alpha形状，tile grunge按尺度方向，mesh-specific AO/Curv/WorldN/Position/ID，授权UV选区；配方记录阈值、反相、seed、许可、hash、依赖；白=效果，乘交集、max并、max(a-b,0)扣除、smoothstep柔边；低频分布、高频破边。Smart Mask不是可从一张缩略图重建的预设；只用自产或授权素材。
## 混合与空间
裸金属和涂漆/灰尘表层身份区分，真实露底一致mask切BC/metal/rough；不随意压暗AO；BC线性混、数据属性线性。Height代表实际局部起伏，统一 mm 幅度再 blend；同一alpha传相关属性。HeightLerp 参数对应现场 API；独立试验公式 p=clamp(p), a=clamp(p+4*p*(1-p)*k*(hB-hA)) 非Epic原公式，仅验证端点和偏高。叠同一面细Normal用经验证的BlendAngleCorrectedNormals；不同面法线转同空间正规化，三轴Normal要转到共同空间。共享 tile UV 按厘米规模，固定环境可 WorldAlignedTexture/Normal 三投影；移动物件用局部UV避免游动。WorldAlignedTexture 默认无 A，RGBA检查ExportFloat4。Unique UV 单独存 bake/painter mask 不与 tile UV 一起缩放；重叠/镜像会共同改。方向沉尘/雪用几何 world normal dot Z和高度/环境暴露，而非微normal；雨流重力、接缝积污、接触处抛光，稀疏性按历史。
## UE 四类绘制
Modeling Paint Vertex Colors 改 StaticMesh 资产，所有实例共享；支持Nanite asset但非独立component。Level Editor Mesh Paint Vertex Color/Vertex Weights 主要非Nanite component，顶点密度和各LOD决定分辨率，检查 brush radius/strength/falloff/channel lock/frontface。Nanite 不支持 per-component 顶点色，目标版本实测。
Mesh Paint Texture Color 为component专有 Mesh Paint Texture，依赖VT；经 MeshPaintTextureObject 接 Texture Sample，匹配UV index与分辨率。Nanite适用方向但必须核对项目设置，DX11/SM5旧配置不要盲改；普通2K unique mask fallback。MeshPaintTextureReplace default/paint替换路径，Python写专用VT未验证。Textures模式改纹理资源，使用相同资源的对象可能共变，独立资产才隔离。ScenePilot 用 UV持久化mask、actor+component+slot+meshHash+uvHash+revision，先只支持普通纹理导出/MI赋值；不伪造UE内部资产；旋转/重载/Undo/重导保持局部范围，clear才global。
## Alpha/性能
四数据通道 PNG A=0 下RGB仍有意义；Canvas视觉 alpha 预乘可能丢RGB。读 raw decoder→TypedArray→数据纹理非sRGB/无视觉合成，再 raw encoder；确认 WebGL UNPACK_PREMULTIPLY_ALPHA_WEBGL 设置，不用截图导出。使用 substance-bridge-pbr 的 4像素夹具，UE Source Alpha / Compress Without Alpha=false、WorldAlignedTexture ExportFloat4 需验证；GPU压缩误差独立于源字节测试。
样本数≠sampler slot≠内存≠GPU时间。Shared Wrap/Clamp可省slot但不省fetch，独立mask Clamp适用时选。4层各BC/N/ORM约12 UV采样加mask；全3轴约36加mask（理论估计，编译器可能复用），多数先两主层+小效果。2K RGBA8 mip0 16MiB/full mip21.33；BC1 2/2.67MiB，BC3/7 4/5.33MiB理论值，A可能增大压缩格式。G在部分格式精度有优势但禁止悄改既定ORM。4个数据mask仅在UV/res/sampling/lifecycle同才适合pack。验证mip0/1/2串扰和色阶；高频划痕远处mip消失正常，强行Mip0闪烁。
同隔离地图、平台、相机、分辨率：Material Stats/Platform Stats、Shader Complexity、GPU profiler、texture memory/draw calls、permutation、Material Analyzer查重复静态组合，Lite作基线。不是节点少即性能好。
## 练习与验证
旧木饰板：公共木纹+唯一接缝灰/划痕/边漆磨损/门边雨痕；金属灯靠接触磨亮和局部氧化，陶瓷釉露胎，砖裂缝積灰与岩块方向破损。湿痕局部 decal/normal roughness，避免整体高度变动。
数据样本：权重[.8,.4,.2,.6]→[.4,.2,.1,.3]；全0→[1,0,0,0]。先A后B顺序示例 base.2、A.8掩码.5、B.4掩码.7→.43，反序.57。试验高度公式0/1保端点，p=.5,hA=.2,hB=.8,k=.5→.8。独立研究线程JS数值测试通过，不等于UE实机。真实验收：双材质倒角箱逐通道；选区 rough-only 背/BC 不变；同网格双实例不同绘制语义；Lod seam；移动道具/固定岩墙接缝；RGBA低alpha；性能对比及mask重放；隔离地图无全局改动。
## 官方来源
- https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-material-functions-overview
- https://dev.epicgames.com/documentation/unreal-engine/layered-materials-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/using-material-layers-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/instanced-materials-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/material-parameter-expressions-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/storing-custom-data-in-unreal-engine-materials-perprimitive?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/instanced-static-mesh-component-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/activating-and-using-mesh-paint-mode-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/setting-up-a-texture-blended-material-for-vertex-weights-painting-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/getting-started-with-mesh-texture-color-painting-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/paint-vertex-colors-tool-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/how-to-share-vertex-color-data-between-instances-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/mesh-paint-tool-reference-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/texturing-material-functions-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/creating-human-skin-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/using-texture-masks-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/texture-asset-editor-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ESamplerSourceMode
- https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-material-editor-ui
- https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-material-analyzer-tool
- https://dev.epicgames.com/documentation/unreal-engine/guidelines-for-optimizing-rendering-for-realtime-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/supported-features-by-rendering-path-for-desktop-with-unreal-engine
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/features/dynamic-material-layering
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/technical-support/performance-guidelines/layer-management
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/interface/assets/navigation
- https://developer.mozilla.org/en-US/docs/Web/API/WebGLRenderingContext/pixelStorei
- https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/putImageData
- https://wwwimages2.adobe.com/content/dam/cc/en/legal/servicetou/Adobe-Substance-3D-Assets-Product-Specific-Terms-20250422.pdf
