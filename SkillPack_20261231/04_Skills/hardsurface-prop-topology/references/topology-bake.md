# 普通硬表面道具可复现流程
## 参考与结构
公开实拍尺寸、正侧后顶同正交比例、pivot、参考用途、可见距离、材质身份、可机动部位（只针对普通物件）、背面缺证据标推测。Blockout 一级轮廓体积/负空间→二级分割/厚度/倒角→三级装饰磨损。壳体/面板/把手/外观五金合理独立，不强焊功能分件；人模与 UE 相机旁检验。命名 SM_Prop_01、HP_Prop_Panel、Prop_Panel_low/high、MI/T_Prop_01_BC/N/ORM。Collection 中拆中模可编辑、HP、LP、cutter 和测试输出，保留源图。
## Modifiers
闭合基础对象加 Mirror/Array/Inset/Extrude/Boolean；应用必要 scale、反向法线检验；刀具避免不确定近共面。Exact/Manifold 根据网格条件选，不能盲开所有选项。Apply 到副本，保留刀具和编辑源；检查微薄片、凹面、自交、邻边短距。Bevel Clamp 限制时修短边/间隙而非盲关；Angle/weight/group 区分主体圆角与细边。连续曲面以低密 quad 中模+SubD、支持环调半径，避免曲率处密度突变。浮片可作高模浅压纹，轮廓/真实外露孔洞用几何，高低投射必须实际测试。同中模派生 HP（Bevel/SubD/小细节）与 LP（删内侧冗余/不可见支持环）；不把随机 decimate 当正确布线。
## 走线/法线
静态实时三角是最终；n-gon仅中间或平坦可确定三角化，非平面凹面重构；三角可在低曲率终止环，别在高曲率形成 pinching。留 silhouette、孔边、板缝、转折、材质边界/UV硬边/连接处；大平面不均匀铺网格。孔/圆→方顺序：轮廓环、孔边环、过渡环、向外围降低密度；低曲率放五向/三向点。曲面布尔结果不可未经检查直接细分；孔口沿可见厚度加内壁。圆盖可受控三角，侧面按轮廓。
圆弧段数起点 n ≥ π/acos(1-e/R)，R5cm允许弦高误差e=.025cm→n≥32；相机实际像素/LOD 进一步验证，不统一固定面数。Poly Build/Shrinkwrap 按件投射，限制方向/距离/offset，避免 nearest 粘错背面。Auto Remesh/QuadriFlow 只是起点。法线三层：几何 vs vertex/split/custom normals vs tangent map；Shade Smooth/Sharp 或实际 5.3 UI 按角度实现，Bevel Harden Normals 或 Weighted Normal（保 Sharp，必要 Face Strength/Influence），防两者互相抵消。法线不修 silhouette，裸模出现弯曲先修拓扑。清理重复孤立顶点、零面积/近零边、意外非流形、翻面、自交，合并容差用厘米物理意义，保留意图间隙、独立件和声明开放面。固化确定 Triangulate，bake 与 UE 同一三角、UV、法线；不在 bake 后改变对角线。性能看 tris、因 UV/hard edge/material split 的实际 render vertices、sections。
## UV
拓扑稳定→硬边/sharp 与 seam→unwrap→checker 方向拉伸和实际 texel density。硬法线分裂通常需要对应 UV seam；seam 不一定 hard。圆柱侧条隐蔽接缝、顶底独立；材料方向一致，大面/文字分配较高密度。UV0优先唯一，镜像/trim 明确复用且设 baker 避免重叠；独特文字污损不要镜像。2K padding 起点8–16px，按 mip/压缩/引擎实测；区分每侧 gap 和总间距。TD(px/cm)=res*sqrt(ΣnormalizedUVarea/Σworldarea_cm2)（方形纹理），项目按观看距离；案例10.24px/cm 非统一标准。必要UV1 lightmap非重叠并独立。重复五金优先 trim+unique mask，hero 独立2K；不默认UDIM/4K。
## High→Low
同世界坐标/尺寸、冻结 transform、命名 _high/_low。Cage 顶点数/顺序/拓扑对应最终低模、覆盖 HP 不穿邻件。先512/1K Normal：投射距离、平均法线、Mesh Match，浮片用对应组；AO 的整体接触/隔离组独立评估。Skew 先修 cage/拓扑及法线，局部才 paint。2K输出 tangent DX N、AO/Curv/ID/Position/WorldNormal 按需，H16可选；MikkTSpace 以项目实测，FBX normal 导入/重算与 baker一致。用非对称坡验证绿色方向；BC sRGB、ORM线性 R AO/G Rough/B Metal。金属露底/磨损基于材质身份、木非金属，固定AO与灯影不烧进BC。neutral+grazing High/Low/Low+baked 三栏及局部边角。
## UE
FBX 官方 pipeline 2020.2、实际 Blender export/import test；cm、pivot、旋转缩放、格点、槽位与材质链接。Static Mesh Editor 查 triangles、render vertices、tangent basis、UV、LOD、collision；复杂物件按玩法需要简化凸包命名 UCX_RenderMeshName_##。LOD保轮廓并逐级看 mip/normal，Nanite 仍需平台/RHI/fallback/material/内存/帧时测试，不默认升级旧项目渲染配置。ISM/HISM重复实例、同类减少槽位但透明特殊路径分离。
## 合成验收题
虚构非功能桌面仪表外壳 24×16×10cm、独立面板、圆形外观装饰和把手。阶段1 比例正侧后；阶段2 三级倒角灰 HP、曲面布线与开口；阶段3 LP剪影叠加、wire、tri数、槽位、UV checker；阶段4 低分 test→2K bake；阶段5 实机 neutral/warm、LOD/碰撞/性能。建议 silhouette IoU≥.98和≤1px误差按镜头调；意外退化/非流形/自交和非预期UV overlap=0。对比板需标真实 Blender/UE，非引擎渲染不冒充实机。
## 公开来源
- https://docs.blender.org/manual/ja/5.3/modeling/modifiers/generate/bevel.html
- https://docs.blender.org/manual/en/5.3/modeling/meshes/editing/vertex/bevel_vertices.html
- https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/booleans.html?highlight=boolean+union
- https://docs.blender.org/manual/en/5.3/modeling/modifiers/generate/subdivision_surface.html
- https://docs.blender.org/manual/ja/5.3/modeling/modifiers/normals/weighted_normal.html
- https://docs.blender.org/manual/en/5.3/modeling/meshes/editing/mesh/normals.html
- https://docs.blender.org/manual/en/5.3/modeling/modifiers/deform/shrinkwrap.html
- https://docs.blender.org/manual/en/5.3/modeling/meshes/editing/mesh/cleanup.html
- https://docs.blender.org/manual/en/5.3/modeling/meshes/editing/mesh/delete.html
- https://docs.blender.org/manual/en/latest/modeling/meshes/uv/unwrapping/introduction.html?highlight=island
- https://docs.blender.org/manual/en/dev/modeling/meshes/retopology.html （dev版本，5.3菜单现场验证）
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/baking/baking
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/baking/mesh-map-settings
- https://experienceleague.adobe.com/en/docs/substance-3d/bakers/features/matching-by-name
- https://experienceleague.adobe.com/en/docs/substance-3d-painter/using/baking/skew-correction
- https://experienceleague.adobe.com/en/docs/substance-3d/bakers/bakers-settings/normal-map-from-mesh
- https://experienceleague.adobe.com/en/docs/substance-3d/bakers/bakers-settings/ambient-occlusion-from-mesh
- https://experienceleague.adobe.com/en/docs/substance-3d/bakers/bakers-settings/common-parameters
- https://dev.epicgames.com/documentation/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/importing-static-mesh-lods-using-fbx-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/static-mesh-editor-ui-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/nanite-virtualized-geometry-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-technical-details?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/fbx-material-pipeline-in-unreal-engine
- Erik Hammarbäck 中模与测试 bake https://erikhammarback.artstation.com/blog/B1q4/prop-in-a-day-exercise
- Thomas Keir Diner 比例标尺/trim https://t_jkeir.artstation.com/blog/yzy9/decaying-1960-s-americana-diner-breakdown
- Thomas Grosjean 2K近/远预算 https://thomasgrosjean.artstation.com/projects/RKrl0W
- Ravikanth Gupta 收音机流程 https://80.lv/articles/breakdown-how-to-create-a-hard-surface-philips-radio-with-zbrush-substance-3d
- Pablo García 作品与wireframe、非教程 https://paburoviii.artstation.com/projects/mALzed
