# Phase05 — GLB 原生资产往返

新增一个独立 Skill，重点为实际 Blender 4.3.2 导出、重新导入、实例材质分离、单UV texel局部粗糙度、PBR 逐像素回读及 Khronos 格式验证。和第一批的网页/材质桥 Skill 互补，而非重复纯数值测试。

- 17 项原生 Blender 检查、30 项图片/材质信号检查、三个 GLB 官方 validator 均无错误和警告。
- 9 条官方引用，其中已有来源只用于支撑实验。
- 只公开原创脚本与流程；运行时生成自制 2×2 贴图和非对称测试道具，不需上传任何私有资产。
- UE、浏览器、真实 GPU 输出和本机 Blender 未验证；详细结果及限制见 Skill 内 references/validation.md。
