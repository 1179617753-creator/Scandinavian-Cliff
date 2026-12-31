# Phase04 — OpenUSD 场景资产组合

把跨 Blender/Houdini/UE 的非破坏迭代与 AI 局部修改具体化。独立包，合并 Skill 时保留既有版本。

- openusd-asset-assembly: 资产与层合同、units、引用、payload、变体、材质 API、稳定实例 ID、导入与验收。
- scripts/verify_stage.py: 实际 Pixar OpenUSD core（26.11）测试，独立临时场景，无项目文件。
- scripts/verify_ordered_modules.py: 对 Phase03 模块排列的补充回归，防止总长度正确却移动门洞。
- 本云端 Blender 构建不支持 USD；未测试本机 Blender 5.3.1、Houdini 或 UE5.9，不承诺引擎落地。
- 来源见 Sources.csv，仅公开官方资料与原创合成测试。无付费资源、模型或账号信息。
