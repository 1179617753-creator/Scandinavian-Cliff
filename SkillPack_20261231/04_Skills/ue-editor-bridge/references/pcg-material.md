# 进阶：地形、PCG/组合、材质
组合存逻辑 root、父子关系统一 child local transform，稳定 ID 和 seed。父链算 world、防成环；复制新 ID、组撤销一步；不要 destructive mesh merge。初版普通 Actor，后选 LevelInstance/BP/Packed Level Actor/ISM-HISM，实例数组索引变化不当持久 ID；Foliage instance != 普通 AActor。WP/OFPA/data layers 的加载范围标 partial，不自动载全世界或以未加载当删除。
Landscape 只读16bit高度/spacing、世界 transform、空洞和有效性；合法 section/component resolution，Z scale 可按全高度范围 m×100/512 的官方计算说明校准；16bit 中点/offset 和 slope 现场检验。分清屋顶/悬空与地面，落地 trace/碰撞/路宽由引擎确认。区域规则明确 polygon、锁定/排除、多层簇密度、确定性 seed，先生成候选点再审核 spawn。PCG graph + seed 为真值，避免再生成覆盖临时 Actor。岩石有主块/支撑块/碎屑方向，树木分乔灌草有效留白；建筑整数网格、module socket、楼层高和入口净空。Shape Grammar 适用于尺寸明确的墙/围栏等模块拼装；优先复用现有可验收 graph 或 Epic examples，先确认实际节点、插件许可和版本。
测试：两种网格 root+child 旋转后 world 正确、拆组复组和 Undo、同 seed 一致；批量 30/300/3000 点逐级测试帧耗/内存/响应，建议 socket 配对误差≤1cm（项目自定）。
Shader Lab：只给指定 mesh slot 创建独立 MI，不覆盖共享 Parent/MI，复用标准母材质和 functions。纹理2K、BC sRGB、ORM linear R AO/G rough/B metal、DX normal，Height16 若需。RGBA 自定义 mask 另有通道协议。只设置已存在且类型匹配的参数，检查 shader compile 和读回、独立导入，不自动替换既有贴图；同样预览审批和事务。浏览器 PBR 非 UE Lumen/Nanite，固定灯光和曝光进行 neutral/grazing 实机比较，测采样数、指令、shader cost 与 draw calls。
## 官方来源
- https://dev.epicgames.com/documentation/unreal-engine/landscape-technical-guide-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/importing-and-exporting-landscape-heightmaps-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/foliage-mode-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/instanced-static-mesh-component-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/world-partition-in-unreal-engine?lang=es-MX
- https://dev.epicgames.com/documentation/de-de/unreal-engine/one-file-per-actor-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/world-partition-data-layers-in-unreal-engine
- https://dev.epicgames.com/documentation/ja-jp/unreal-engine/level-instancing-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-overview-for-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/using-shape-grammar-with-pcg-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/working-with-pcg-and-llms-using-unreal-mcp-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/using-texture-masks-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/layering-materials-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/instanced-materials-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.9
