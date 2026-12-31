# 实施与验收
证据：官方技术文档已核对；当前本机离线，未实测浏览器/UE。阶段 V0 mock GLB/代理+数据导入导出；V1 localhost 读取真实隔离测试地图；V2 用户批准差异后回写并 Undo；V3 本地资产目录和组合；V4 UV 局部图层；V5 真实 GPT 仅输出受约束补丁。
## 工程设计
TypeScript + 固定版本 Three.js，UI→纯数据文档与命令栈→渲染适配层→可选 Worker→本地服务→UE Editor adapter。不以 GPU 句柄为真值。无 CDN 也可启动。file:// 权限在不同浏览器不一致；提供明确 loopback HTTP 入口，不要求关闭浏览器安全。服务同源、bind 127.0.0.1，既不暴露 LAN/NAT，也不将远程网页直接连接 UE MCP。网络断开仍可编辑保存本地草案，但禁用实时写回。GLB 首选自包含预览文件；不要全量拷贝资产。
## 实例、组合与散布
schemaVersion/projectId/mapId/snapshotRevision/assets/actors/groups。Actor: actorId、assetId、parentId、translationCm[3]、rotationQuat[4]（顺序约定）、scale[3]、bounds local min/max、pivot、locked。Group root world×child local，任意旋转缩放后子相对变换不变；无环、唯一 ID、有限数、无悬挂引用。组合类：
- 山石按主块轮廓与承托、局部交叠、碎块群落；不是独立散满。
- 生态按坡度、主树留空、乔灌草层、路线排除、簇密度及不同生长状态。
- 建筑整数网格，门窗/柱梁 socket、楼层高度、接口方向及门洞/楼梯净空。
区域散布在世界 XY polygon 中以固定 seed、密度、间距、资产白名单和排除区生成候选，使用权威地形采样或引擎 trace，越界/无 ground 拒绝。更新局部保留 locked actor，所有改变先形成 diff。物体贴地检查 pivot 与包围盒中心差异，不拿屏幕坐标猜高度。
## 坐标和交互
UE 位置 (X,Y,Z) cm -> 自定义网页代理 (X,Z,Y)/100 m；矩阵 B 交换 y/z，Rweb = B Rue B^-1。不直接交换 Euler/四元数分量；B 的负行列式涉及绕序与切线手性，如手工转顶点应独立测试。已有 glTF exporter 的轴变换不再做第二次。合成夹具 UE (200,-40,15) cm→(2,.15,-.4)m，移动 (+100,+30,+25)→(300,-10,40)→(3,.4,-.1)m；再加入非对称物体、非零旋转、非均匀缩放及偏移 pivot，前后回算矩阵。
TransformControls 拖拽物体、OrbitControls 旋转相机；拖动期间关闭 orbit。以 canvas.getBoundingClientRect 转 NDC；Raycaster 使用 layer、最近可见命中、editable 范围。InstancedMesh 的 instanceId 是渲染索引，映射稳定实例 ID 后再改文档。Pointer Events 统一鼠标/触笔/触摸，捕获 pointer，mouseup/cancel 释放。每次完整拖拽只提交一个撤销命令。
## 材质局部编辑
由 hit.object/faceIndex/uv/instanceId 查询正确 mesh+slot，UV raster 灰度 mask，不记录屏幕像素为最终选区。框选需考虑遮挡、最前面可见三角：首版采样射线，正式版深度/ID 可见性与 UV coverage；仅框顶点不够。重叠 UV 会同步修改另一面，首版明确限制非重叠 0..1 UV；镜像、UDIM、UV seam 独立支持。UV hash 不一致拒绝复用。Mask 的 UV 数据跟随模型旋转、缩放、记录笔刷尺寸单位和连接边界。scope=global 明确清除，local_valid 有 mask，local_empty 无命中为 no-op。选区不能因模型文字响应扩大。详细合成见 painter skill。
## 持久化和本地桥
IndexedDB project versions/schema/blob hash 索引；OPFS 可存较大 blob，origin 隔离、配额/清数据风险，不能替代移动备份。导入 manifest + assets bundle，先校验 schema/hash、保留备份再迁移。只在事务完成后说保存成功；文件选择是用户授权的目录。patchId+mapId+baseRevision+actions，数据校验与审批后 adapter 才可写。ETag/If-Match 可用于 revision，并发冲突返回 412；重复 patch ID 不执行。WebSocket 状态/进度与命令分离，重连先取完整版本。
安全：CORS 不等于授权，精确 Origin、Host、会话凭证、CSRF、防 DNS rebinding、大小/频率限制、canonical 路径及根目录检查、拒绝任意命令。禁止前端/API key/localStorage 存放密钥。真实模型的调用由后端控制权限与费用；结构化输出要求严格校验并处理拒绝/超时。
## 性能与验收
记录 GPU、固定数据集、渲染 triangle/draw-call、p50/p95 帧耗、输入延迟、峰值内存、加载耗时。重复 geo+material InstancedMesh，标记 instanceMatrix.needsUpdate、必要时重算 bounds；远处 proxy/LOD，DPR 上限、静止按需渲染，禁止每帧 readPixels/getParameter。2K RGBA8 16MiB，加 mip ~21.3MiB，五张 ~106.7MiB（不含 CPU），预览 512/1K 最终 2K；Worker transferable、过时任务取消，dirty region。释放独占 texture/geometry/material/render target，共享资源计引用。
Playwright 实际 pointer 路径、Chromium/Edge、移动触屏和无 WebGL 回退，记录版本/trace/console/export hash。1) 合成3对象 move XY/Z、真实 UE 读回、Undo、control 不变；陈旧/越界/重复 patch 无写。2) 非对称 bevel 选区仅 Roughness，BC/背面/非目标通道解码不变；旋转180°/重载/导出/Undo，空白框 no-op。3) 子变换不变、同 seed 稳定。4) 拔网、拒绝文件权限、保存失败均不假报完成。5) 2K ORM/normal/height fixture 与重复换资产20次内存测试。
已由独立研究线程验证纯 JS 6 项算术：位置往返、矩阵相似变换、控制对象不变、拒旧版本、Undo、遮罩通道选择；这不是浏览器或 UE 实机证明。
## 公开技术来源（24份，查证日期 2026-12-31）
- https://threejs.org/docs/pages/Raycaster
- https://threejs.org/docs/pages/TransformControls.html
- https://threejs.org/docs/pages/InstancedMesh.html
- https://threejs.org/docs/pages/GLTFLoader.html
- https://threejs.org/docs/pages/GLTFExporter.html
- https://threejs.org/manual/pages/color-management.html
- https://threejs.org/docs/pages/Texture.html
- https://threejs.org/manual/pages/how-to-dispose-of-objects.html
- https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events
- https://developer.mozilla.org/en-US/docs/Web/API/Element/setPointerCapture
- https://developer.mozilla.org/en-US/docs/Web/API/File_System_API
- https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API
- https://developer.mozilla.org/en-US/docs/Web/HTML/How_to/CORS_enabled_image
- https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/If-Match
- https://fastapi.tiangolo.com/tutorial/cors/
- https://fastapi.tiangolo.com/advanced/websockets/
- https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/api/docs/guides/function-calling
- https://playwright.dev/docs/test-snapshots
- https://playwright.dev/docs/trace-viewer
