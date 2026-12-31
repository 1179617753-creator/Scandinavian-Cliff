# 结构层配方与验收
## 统一结构
01 Base/Macro → 02 Secondary → 03 Erosion → 04 Micro → 05 Channel Derive → 06 Output。类型明确：Height/mask 灰度、BC RGB、normal RGB 向量；Height16 不经过8位截断，输出尺寸继承 Parent，宏观低分辨率可升采样但2K实测。参数分组、命名/usage 稳定、合理范围/默认/seed、物理覆盖面积、Height物理幅度。各分支单独存 mask，提高可复用性。
## 岩板
最多两类 Polygon2 基础板，母形有方向梯度、变体，Tile Sampler 用同步属性生成位置/高低/色调/方向，主大板相互交叠。不摆很多单件、不让表面密裂统一分布。Flood Fill 若项目允许，黑色干净分离的二值岛先存每岛 ID，再梯度随机；不要先侵蚀模糊再重新识别。严格递归零 PP 下改为母形渐变+同种子 sampler 参数同步。粗细断层长度/宽度/深度/方向变化，自然间断；Cloud+Levels 门控 Slope Blur 在边缘或局部，用 Blend Lerp(H原,H侵蚀,M局部) 保留净面。Height Blend 的遮罩用于上下结构对应色与粗糙度，不盲目全局相减。真实方向、岩理和大中小比例参考对比。
## 木板
定板宽长缝隙、随机高度及轻翘曲；同一板散布驱动每板色调、高度、纹理方向。沿长轴构造纹理层级（年轮→孔隙→射线→少量划痕），节疤稀疏且局部 Directional Warp 弯邻纹，不贴一团黑斑；接触磨损先变化 Roughness，真实裂损腐蚀才 Height。木非金属；木作史料不能推出地板材种。检查宽面不是等距的拉丝纹或塑料。
## 砖、瓷砖与板材
形状错缝→二值ID→每岛微高度/局部渐变→边缘 bevel→局部缺口→釉层/基材 Height Blend。颜色、破损、光泽独立；釉层磨损露底材，不把整块变粗糙噪点。裂痕贯通/碎裂用范围控制，不平均铺。
## 质检
每轮同相机同灯同物理尺寸 1×1/真实4×4 平铺，远中近档；无接缝不等于不重复。2048² BC/N_DX/ORM/H16，SBS 保存、可选 SBSAR；实际版本 native cook/render 日志与 SHA256，output identifier、位深、通道统计、边界跳变。按外观目标比较宏观缩略图及局部 ROI 差分，不以全局相关性代替美术验收。三 seed 试退化、每分支可旁路；检查图节点可达性、Frame/Blend 主线、直接与递归依赖。只复制交付文件到独立临时目录并 native cook，验证单文件可移植，不把原目录成功当自包含。不能承诺高版本图自动降级。
## 公开来源（14.1版本相关）
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/release-notes/version-14-1
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/best-practices/graph-creation-etiquette
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/best-practices/performance-optimization-guidelines
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/output-size
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/manage-parameters/exposing-a-parameter
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/texture-generators/patterns/tile-sampler
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/filters/effects/flood-fill
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/filters/effects/flood-fill-to-gradient
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/filters/blurs/slope-blur
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/material-filters/effects-material/height-blend
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/node-library/texture-generators/noises/anisotropic-noise
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/nodes-reference-for-substance-graphs/atomic-nodes/directional-warp
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/pipeline-and-project-configuration/project-configuration-files-sbsprj
- https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/substance-graphs/publishing-substance-3d-asset-files-sbsar
