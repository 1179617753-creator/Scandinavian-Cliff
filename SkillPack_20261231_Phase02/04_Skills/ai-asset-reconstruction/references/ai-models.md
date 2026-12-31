# 生成形状与摄影测量选择
明确用户有图片的使用权和商业发布权、模型/权重/依赖/license、版本commit、实际显存和完整下载量。下载、环境、缓存和结果全部放项目批准的磁盘，单次/整套>5GB先确认。已删除工具不擅自恢复。
## 路线矩阵（官方README/模型卡，不是本机测试）
- 多张真实照片：COLMAP SfM→MVS→稠密点云→Poisson/Delaunay→高模清理。Meshroom GUI官方16GB RAM最低、32GB推荐，实际GPU/驱动/CUDA版本确认；重建实物优先，不把镜像/背面AI当测量。
- Hunyuan3D-2 官方README shape6GB/shape+texture16GB，modelzoo合并24.5GB，证据冲突按版本核验，8GB只能试shape不承诺完整纹理。真实2mv模型checkpoint对应front/left/back/right接口（官方示例和Gradio字典支持范围不同，实际签名核对），不能拼四视图冒充。2mini不是必然多视图。许可含地域、月活与输出使用等限制，不等MIT，查原文。Hunyuan3D-2.1官方shape10GB/texture21GB/combined29GB，8GB跳过。
- TripoSG形状代码/权重MIT，但模型卡约8GB或更多，transformer单部分5.76GB就>5GB，不擅自下载。官方demo的RMBG-1.4可能非商用，选授权透明输入；可选FlashVDM/diso另查限制；不将SR、SG、web H3.5混称。
- Stable Fast3D单图官方约6GB，Windows实验版，许可须同意；源码 roughness/metallic是标量材质因子非像素图，不能宣称空间PBR达标。
- TRELLIS官方≥16GB，TRELLIS.2≥24GB，8GB暂不试；主许可证不覆盖其他依赖。MeshAnythingV2自动重拓扑输出预算有限且许可查证，不必适用高质量游戏面流。
## 照片形体与真实结果
同一相机/尺度和物体位置；单图锁相对比例，已知标尺才报绝对尺寸；相机透视误差分别分析。真实照多高度弧线、重叠、静物、漫射光、清晰，反光/透明/遮挡需另处理。保持留出真实视角不用于生成。RGBA遮罩和原始图、相机信息与预处理存档；补视图标注推测。模型实际支持checkpoint才真多视输入；纹理流程多视投影/去光/填UV并不证明背面真实。
灰高模固定前左右后45°且背景一致，清浮片、自交、非流形、地面伪几何但保脸/衣褶/倒角主结构。按低频比例→关键形体→高频材质排序；假阴影伪凹槽用灰模检查。规则机械盒/收音机/灯具优先Blender可控布尔/Bevel，高模通过才retopo，静态保剪影锐角，动画保变形环；不以1M面替代结构。2K bake Normal/AO/Curv、BC清除照明、Rough/Metal独立、ORM linear、Normal方向检查，三方固定光与UE实导入碰撞/LOD/尺度。
## Gaussian区别
实拍多视→相机标定→优化3DGS可做观察/空间参考；单图投影仅初始化或伪GS。原3DGS项目24GB参考质量、研究/非商用约束；PLY SH/opacity/scale/rotation不是三角网格，不等碰撞/UV/PBR/重打光。gsplat Apache库作者的效率收益非8GB保证，训练数据流程另验。SuGaR/2DGS可研究表面提取（许可限制），网格提取≠游戏拓扑。商用选权利清晰扫描或程序白盒模块，严格同视角和物理动线。
## 可量化验收
IoU=交集/(面积和-交集)；示例100/110/95=0.826；报告每个已知真实视图，不能平均掩盖背面失败。初筛建议各已知面IoU>0.90和P95轮廓偏差≤2%图对角线（项目自定），五官/孔边人工审批。真实3D扫描同尺度才 Chamfer/F-score；生成视图不能报真实3D误差。检连通组件/悬浮/非流形/翻法线/自交/UV重合/纹素密度/烘焙错误，拆件保pivot。严格2K中性三向光 PBR/灰模/BC/N/R/AO对照、不同光方向避免烘死阴影。
本机GPU名称/driver/峰值allocated+reserved、系统专用VRAM/系统RAM、耗时/seed、checkpoint、输出hash。HuggingFace/Torch/pip/Conda/TEMP等缓存配置到批准磁盘；Gradio缓存目录可能按上限清理，正式留档与缓存分开。
## 一手资料/源码（未安装运行）
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/README.md
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/docs/source/modelzoo.md
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/examples/shape_gen_multiview.py
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/gradio_app.py
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/hy3dgen/texgen/pipelines.py
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/examples/textured_shape_gen_multiview.py
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/examples/fast_texture_gen_multiview.py
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/LICENSE
- https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/README.md
- https://github.com/VAST-AI-Research/TripoSG/blob/main/README.md
- https://huggingface.co/VAST-AI/TripoSG/tree/main/transformer
- https://huggingface.co/VAST-AI/TripoSG
- https://arxiv.org/abs/2502.06608
- https://github.com/Stability-AI/stable-fast-3d
- https://github.com/Stability-AI/stable-fast-3d/blob/main/sf3d/system.py
- https://github.com/Stability-AI/stable-fast-3d/blob/main/LICENSE.md
- https://github.com/microsoft/TRELLIS
- https://github.com/microsoft/TRELLIS.2
- https://github.com/buaacyw/MeshAnythingV2/blob/main/README.md
- https://github.com/buaacyw/MeshAnythingV2/blob/main/LICENSE.txt
- https://docs.blender.org/manual/en/5.3/modeling/meshes/retopology.html
- https://github.com/colmap/colmap
- https://colmap.github.io/tutorial.html
- https://meshroom-manual.readthedocs.io/en/latest/getting-started/requirements.html
- https://github.com/graphdeco-inria/gaussian-splatting/blob/main/README.md
- https://github.com/graphdeco-inria/gaussian-splatting/blob/main/scene/gaussian_model.py
- https://github.com/nerfstudio-project/gsplat
- https://github.com/nerfstudio-project/gsplat/blob/main/LICENSE
- https://github.com/Anttwo/SuGaR
- https://github.com/Anttwo/SuGaR/blob/main/LICENSE.md
- https://github.com/hbb1/2d-gaussian-splatting
- https://github.com/hbb1/2d-gaussian-splatting/blob/main/LICENSE.md
