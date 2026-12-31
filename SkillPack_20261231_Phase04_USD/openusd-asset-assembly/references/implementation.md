# 场景迭代与 SDK 验收

## 工具层与根文件

建议用明确的资产版本目录和可移植的 JSON 清单：

- root.usda：场景元数据与审阅层路径；强层由上到下为 review、look、layout，root 局部意见可能更强。用实际 stage 检验每个意见。
- assets/prop/v003/asset.usda：轻量组件接口，defaultPrim 及自定义资产 ID，引用或 payload 指向几何、材质层。
- assets/prop/v003/geometry.usdc：真实几何（示例脚本使用便于审阅的 USDA）。不要求所有文件都格式相同。
- review.usda：只有本次经过审批的有限增量；切换到该 edit target 写入。会话层可用于暂时预览，不应默认为永久发布。
- snapshot.usda：flatten 后的交付预览；为独立分发检查外部贴图和其他资产文件，不能因为 flatten 成功就宣称所有资源内嵌。

稳定标识合同：assetId、assetRevision、instanceId、primPath、parentInstanceId、transformMatrix、variantSelection、materialSlot、localBounds、sourceUnits、upAxis。标识与坐标分开，路径变化不自动改 ID；拒绝重复 ID。成组的模板墙/家具可复用，布局序列按批准的空间位置保存，不应为了总长度匹配而重新排序实例。

## 单位与坐标

示例中源资产 metersPerUnit=1.0，场景 metersPerUnit=0.01。显式 wrapper scale=100 后源模型 2 m 的世界宽度为 200 cm，wrapper translate=300 表示场景内 300 cm。要先确定变换数据属于源空间还是目标 stage；不要对每一级都重复乘 100。旋转转换用完整基矩阵 C 和 T' = C T C^-1（若用列向量约定），行向量库使用对应约定。检测镜像 determinant<0 的绕序/法线、非均匀父缩放导致的 shear，必要时烘焙到网格并保留源。禁止简单交换欧拉三轴后声称正确。

## 实施步骤

1. 在隔离验证关卡选择 1 个 2m 墙板、2 个相同实例、1 个门框组、1 个偏轴不对称网格。量出边界尺寸/锚点/门洞。场景批准顺序和 ID 不可被模块组合求解器排序打乱。
2. 建立可见的 base 干态、湿态等有限变体，并确保 source 材质槽仍存在。若编辑 variant 无效果，检查更强层、局部属性与继承绑定。绑定通过 UsdShade MaterialBindingAPI，分别验收材质目的与渲染上下文；Preview Surface 只是简化 PBR 意图。
3. 独立 review layer 移动 A 且改变 A 的 variant，检查 B 原样。用源文件 hash 证明未动，mute review 后读回基线，unmute 后重现；重开 stage 验证保存。对于实际 UE 场景，先 Stage Actor 查看，再单独导入原生资产，使用不同测试目录并验证重导、碰撞和材质。
4. 用 UsdUtils.ComputeAllDependencies 检查递归依赖：返回 layers、assets、unresolved；同时检查路径在批准项目范围、固定版本、打包中是否可解析。真实 USDZ 与外部贴图还需要目标软件测试，不能仅从文件扩展名推断。
5. 如果 Blender 导入 USD 后只是生成普通物体，与 USD 原生层的语义保留是两件事。目标 Blender 5.3 手册提示材质转换有损，实例选项与层/引用能力需实际核查。
6. UE 5.9 官方文档明确 Stage 与原生导入是不同路线，Stage 资产不会自动生成静态光照 lightmap；检查是否使用实际 Lumen/其他照明配置而不是归咎于材质。正式项目继续以 UE .umap 关卡为版本单位。

## 证据分级

- 本批实际验证：Pixar usd-core 26.11 Linux CPython 3.12，原创临时 USDA/几何，无真实项目资料。不是模拟 USD 数学，也不是视觉渲染。
- 当前云端 Blender 4.3.2 的 build_options.usd=False，不能做 Blender USD 读写；未尝试替换用户本地 Blender/UE。
- UE 5.9、Houdini、Windows Blender 5.3.1 的真实导入、着色、碰撞以及打包暂待联机验证。

## 来源

详见包内 Sources.csv。OpenUSD 组合、性能、材质和依赖 API 是本测试所依赖的核心语义；Epic 和 Blender 文档用于可行性及版本边界。只引用官方资料并独立撰写流程。
