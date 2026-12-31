---
name: substance-bridge-pbr
description: Substance Designer/Painter 与网页、UE或glTF桥接，SBS/SBSAR版本与授权、RGBA通道编码、2K贴图交付。
---
# Substance桥接和跨引擎 PBR
三层能力分开：V0 本地合法静态图/mask 导入和非破坏性层；V1 目标机授权的 Designer/Painter API、cooker/render 与实际导出；V2 SDK 原生运行/分发，须核准许可证与兼容。SBS 可编辑源，SBSAR 编译后仅已暴露参数，不逆向为节点；网页不因有遮罩缩略图就支持 Smart Mask。当前 14.1.2、UE5.9、SDK 实际版本与接口待本机检查。官方表只列 Unreal 5.8.2 时不可宣称 5.9 已支持。
- PBR 通道写语义协议，BC sRGB，mask/rough/metal/AO/normal/height 为线性数据。RGBA 自定义四遮罩不等同 ORM 和视觉透明度；独立 mask 可同时非零，权重分层才归一，零权重回底材。
- UE ORM R AO/G Rough/B Metal、DirectX normal，glTF +Y OpenGL normal，Unity HDRP Mask Map 独立转换。除法零、normal 双翻、误用 Canvas alpha、颜色管理、8-bit 假 Height16 均列为失败。
- 保存 editable recipe、2K贴图、metadata、SHA、license、物理尺寸及通道语义。Adobe 资产公开可读不代表允许再分发；不打包第三方原始资源。
- 用 [桥接与导出规范](references/bridge.md) 及 [RGBA无损测试](references/rgba-test.md)，脚本与合成样本是可复现 QA 而不是真实引擎验收。
