# 分层和局部材质编辑
证据：Adobe Layer/Mask/Generator/Bake/Python 文档；未在目标本机 Painter 或网页原型验收。
## 基础烘焙
高模→低模（固定三角化和顶点法线，目标一致 MikkTSpace）→独立 UV 与足够 padding→高低烘焙。AO 凹部积尘，Curvature 凸缘磨损/凹处，World Space Normal 顶面/方向，Position 高度和雨流，Thickness 几何厚度，ID 材料区域，Normal 微几何。投射 cage、重叠、穿帮、UV 针缝检查；高低工程与最终渲染统一切线。几何 AO 不等于 Height 推算 AO。
## 图层结构
左模型球/箱体/管件/用户模型视图、Orbit/灯光/对比、Brush/Rect/清除，右基础金属木陶瓷+独立 Color Variation/Wear/Scratches/Dust/Stain/Streak 层。layerId/name/enabled/order/channel values/opacity/blend/seed/mask recipe/mask raster/dependencies；以 meshHash/uvHash/textureSet/materialSlot/resolution/engine preset 存档。每个通道有 opacity/blend，预览某通道不等于仅改该通道。Mask 只覆盖，Generator 依赖具体 Mesh Maps；Smart Mask 是生成器/效果组合；Anchor 依赖关系先计算底层后上层，禁止循环。Flatten 仅最终导出，保留可编辑源图层。
## 局部指令
可见射线命中 UV，跨 seam 划分 island，0..1 非重叠 UV 初版；镜像/重叠影响共享 UV，阻止或显式说明。scope local_valid 有 mask ID+revision+textureSet，local_empty=无命中 no-op，明确 clear 才 global。图层例：{id:"wear-01",kind:"roughness-adjust",scope:{mode:"selection",id:"mask-3",revision:4},channels:{roughness:{op:"mix",value:0.75,opacity:0.7}},mask:{procedural:"edgeWear",seed:14,intersect:"mask-3"}}。服务器校验 schema/范围/资源 ID 和 scope，拒绝自定义脚本。
M=selection×proceduralMask×opacity；scalar lerp(old,target,M)，clamp。BC 线性混合后 sRGB 编码，未授权通道保持原字节（编码流程不变）；Normal 不能 RGB 任意相加，使用经验证的切线正规化/RNM 或高度派生。首版 roughness-only，之后颜色及 Height。金属覆盖涂漆/积尘与裸露基体分别计算，颜色亮不代表 metal=1；木清漆接触磨亮与流痕有方向；陶瓷釉面与胎体的磨损分离。
## 验收
正面倒角选择后只 roughness 提高，BC不变；旋转180°背面未动，选区随表面；保存重载 layer JSON/mask hash 相同，Undo/Redo/隐藏/重排可逆；框到空白不生效，禁止透明或背面穿透；UV 无效/重叠/mesh revision mismatch 阻止。2K图解码逐通道逐区域比对，padding容差另定。显式清空后全局测试，多 textureSet 不串改。真实 GPT 拒绝/网络失败保留草案，规则模式不冒充 AI。合成试算 base rough [64,88,120,93], mask [1,0,.5,0], target192, opacity.75 → [160,88,147,93]。
## 官方来源
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/interface/layer-stack/layer-stack
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/interface/layer-stack/masking-and-effects
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/generators/generator
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/features/smart-materials-and-masks
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/baking/baking
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/effects/anchor-point
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/interface/layer-stack/flatten-layers
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/interface/project-configuration
- https://experienceleague.adobe.com/en/docs/substance-3d/bakers/features/tangent-space
- https://experienceleague.adobe.com/en/docs/substance-3d-dev/painter-python/api/substancepainter-package/layerstack-module/layers-and-effects/fill
- https://experienceleague.adobe.com/en/docs/substance-3d-dev/painter-python/api/substancepainter-package/layerstack-module/layers-and-effects/smartmask
