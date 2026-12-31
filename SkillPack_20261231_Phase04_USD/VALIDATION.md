# 2026-12-31 实际验证

环境：Linux / CPython 3.12 / Pixar usd-core 26.11；28.8MB wheel 安装在隔离临时目录，未更改本机或项目。
Blender 4.3.2 的构建选项 USD=False，未运行 DCC 导入器；UE5.9 未接入。

复现命令：

    python -m pip install usd-core==26.11
    python openusd-asset-assembly/scripts/verify_stage.py
    python openusd-asset-assembly/scripts/verify_ordered_modules.py

第一脚本在临时目录实际建立、解析和修改 USDA，检查 16 项：单位、payload 按实例载入、200cm 真实边界、300cm 实例中心、材质绑定、单实例变体/位移、稳定 ID、原文件 SHA256 未改、mute/unmute、依赖解析、搬移后重开并检查包内路径、flatten 快照。第二脚本额外检查门洞的绝对位置和实例 ID 顺序。
