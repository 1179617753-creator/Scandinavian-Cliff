# 模块、Trim、Decal与PCG地形
模块表（assetPath,type,widthCm,depthCm,heightCm,pivotRule,frontAxis,sockets,compatibilityTags,collisionProfile,materialSlots,trimLane,bounds,lodInfo），示例主网格100cm/细10cm，800cm=400+200+200，合法转角/门窗/尾件，禁止强拉伸变形。统一pivot、轴、scale，几何边界接点公差项目定义，AABB粗筛后真实碰撞，测试2×2转角和两层、门开启净空，构件独立资产展示。建筑不可互穿，自然石可合理搭接。
Tileable大重复材质，Trim条纹/雕花，Hero独立bake，Decal局部湿痕；读取制作人案例Naughty Dog TLOU Part1以真实度量匹配装饰trim与平铺石，Splash Damage Gears Tactics共享trim/tile加独立RGB遮罩。atlas 2048U覆盖4m即512px/m，25cm strip有效128px+两侧8px padding=144；起始像素256时有效V(264.5..391.5)/2048，1.5m构件U0.375。记录lane、rect、物理尺度、tile轴与扩边，UV0 repeat另unique wear UV、避免lightmap重叠。U环绕和方向、V限制、翻面切线、真实mip0/1/2/4、直面和90°角3块拼接。真实剪影由几何，不让纹理代替大雕刻厚度。SD少量母形+可复用自然节点，常规Blend/frame。
Decal物理小体积投射、接收材质/DBuffer response与RHI核验，侧面和背面无串墙；rough-only不改BC，手动读DBuffer防叠两次，重叠/SortOrder有局限。Mesh decal贴曲面需depth/LOD验证；入口左右足迹变体、小范围向内递减，暖冷灯下不夺眼，动态事件另实现（静态贴花不称动态）。
PCG候选Surface Sampler/filters/spatial/Distance/Transform/Spawner签名看实际版本，逐层Debug points数量/seed/meshID。地形高度/坡度n_z (acos→度)，真实地形/气候才引入环境属性；路径排除=步行半宽+玩家包络/余量+候选半径，斜坡重投射，树幹Z-up少量倾斜。主簇+不同密度/阴湿层与林缘、负空间再小变体，主岩锚点与碎屑方向。Electric Dreams导出Level点数据含层级/材质路径，root + child local可独立编辑；不破坏合并。固定seed/输入/版本及稳定ID排序hash，局部生成保留手摆locked hero，失败回滚；版本变化不保证逐点相同。Foliage ISM/HISM静态重复、Actor Foliage只交互少数，近景树干大岩碰撞、草不阻挡；NavMesh与实际玩家走测，LOD按screen size，transparent/WPO/阴影预算。WorldPartition/HLOD作用域，runtime generation先小样，stream和弹出/hitch实测。Shape Grammar尺寸/符号/合法filler/门窗端角、Spline变体，有长度不足返回错误而非拉伸。
Landscape例 section64顶点63quads，2×2 sections/component=126quads，2×2components=252quad/253样本，XY=100cm→252m；20m Z范围约2000/512=3.90625 scale，中心与最低标高单记。Height16/r16合法尺寸和单位，不把2048颜色贴图当高程。EditLayers base/整形/道路线/局部手绘权重；Weight Blend互斥，Height Blend统一物理高度尺度且保底避免全零黑斑，Alpha overlay湿雪；GrassOutput低价值草按权重，复杂群落PCG避免两套重叠。RVT是运行时shader结果缓存，SVT是可见纹理tile流送；RVT正确Volume/写输出/岩底窄带采样，统一normal空间，高度实际校准；负Z投影和无普通Z排序不适垂直多层。移动内容/缓存mip糊检查，VT开关回退。
Nanite几何、Lumen GI/reflections、VSM、VT不是同一个开关。UE5.9 Windows Nanite DX12/SM6，HWRT Lumen条件实际核验，旧DX11/SM5不直接改。透明/复杂WPO/shader/实例数/collision/fallback/VRAM、Lumen漏光实际调试。Asset台账源/运行tris、Nanite资源、LOD、slot、drawcall、纹理分辨率格式mip resident、碰撞、许可证。目标帧时间30=33.33ms/60=16.67ms，项目实际分配；Texture Pool over budget查 stat streaming Wanted/VisibleMip/RequiredPool/NonStreaming等，不关streaming或无限pool。Shader Complexity/SizeMap/memreport/Insights同机位p95/max。独立实验20×20m，3seed/同seed hash，路径10点无障碍，局部修改不串，坡度与景观极值、RVT回退、decal背面负控、真实ShaderStats与三张镜头。
## 来源
- https://www.adobe.com/products/substance3d/magazine/designing-the-last-of-us-3d-materials-and-shaders.html
- https://www.adobe.com/products/substance3d/magazine/destroyed-beauty-texturing-gears-tactics-with-splash-damage.html
- https://www.adobe.com/us/learn/substance-3d-painter/web/trim-sheets-with-substance-painter
- https://dev.epicgames.com/documentation/unreal-engine/designing-and-building-worlds-in-unreal-engine-for-maya-users
- https://dev.epicgames.com/documentation/unreal-engine/actor-snapping-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/designer-01-project-setup-and-level-blockout-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/decal-materials-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/using-mesh-decals-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-overview-for-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-framework-node-reference-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-pcg-biome-core-and-sample-plugins-reference-guide-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-in-electric-dreams
- https://dev.epicgames.com/documentation/en-us/unreal-engine/using-shape-grammar-with-pcg-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/creating-a-fence-generator-using-shape-grammar-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/working-with-pcg-and-llms-using-unreal-mcp-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/foliage-mode-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage
- https://dev.epicgames.com/documentation/unreal-engine/landscape-technical-guide-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/landscape-materials-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/landscape-edit-layers-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/runtime-virtual-texturing-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/nanite-virtualized-geometry-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/lumen-technical-details-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/hardware-and-software-specifications-for-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/texture-streaming-metrics-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/using-pcg-with-world-partition-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/world-partition-hierarchical-level-of-detail-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/texture-streaming-configuration-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/runtimevirtual-texturing-quick-start-in-unreal-engine?application_version=5.9
