---
name: ue-ubershader-mask-paint
description: UE5.9可复用主材质、Material Layers/Functions、RGBA数据遮罩库、网格与纹理绘制、Height Blend及着色性能。
---
# UberShader 与 Mask 绘制
同类复用2K平铺材质（是什么）+ 单资产唯一遮罩（哪里、程度）为核心，不为每件物体复制整套纹理。按渲染路径拆普通Opaque、复杂Layered、Glass/Masked/Foliage master，不把所有功能塞到一个巨图。
- Material Attributes 主线，函数输入/输出明确，固定层序的 MF 优先；需要艺术家在实例替换、排序层时评估 Material Layers，MI 参数命名分组。静态开关控制采样路径并限制 permutation，动态强度不代表剔除成本；CPD/ISM per-instance data 只适合少量参数。
- RGBA 区分独立 effect mask、互斥 weights、材质ID和ORM；独立效果不归一，权重才归一，全零回底材。共享 alpha 确保相关属性边界一致。Height/Normal 不用任意 RGB 相加；方向性磨损与沉积来自实物机制。
- Vertex/texture paint 明确资产级、组件级、采样UV 与 LOD，Nanite 与 VT 支持现场查；不让同 mesh 其他实例串改，不随意修改全局渲染配置。网页优先 UV mask 与 MI texture 参数交换。
- RGBA A 是第4份数据，不等于透明度；检查 Alpha=0/1 下RGB不丢、UE sRGB/压缩/ExportFloat4；绘画保持 raw samples。来源许可明确，不上传第三方资产原图。
- 不只看节点数，目标平台实测shader stats/采样/内存/帧时。先小样分层、固定灯光与局部负控再扩展。阅读 [分层与绘画](references/ubershader.md)；当前离线、未原生编译。
