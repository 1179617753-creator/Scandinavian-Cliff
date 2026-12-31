# 2026-12-31 实战 Skill 增量包
本批次是公开官方文档及原作者公开案例的自主归纳，不是完整课程复制或第三方素材库；不含私人课程、用户项目源文件、密钥、Adobe/Fab 原始遮罩资产。
## 用法
1. 将本目录下载、解压到独立 E 盘 staging 文件夹。只迁移本包 `04_Skills/` 内 9 个以目录名命名的独立 Skill。
2. 对照现有 Skill 主库，先检查路径冲突与内容范围；此批新增技能不覆盖原 master。既有 sd-readable-layers、ue-surface-layers、prop-bake-transfer、game-concept-art-direction 等继续保留。若同名已存在，先比较、备份，再人工合并。
3. 各 SKILL.md 为入口、references/ 按需读取，scripts/ 是只读/合成数据校验，不会连接 UE、不修改真实工程、不安装依赖。自动发现目录以实际 Codex/UE版本及本机配置为准；不改用户的已安装 Skill。
4. 真实 UE/SD/Blender/Painter 均待主机恢复后，使用隔离测试工程验证，不允许用通过的合成夹具冒充原生工具实测。

## 9 个独立 Skill / 6 条专项研究
| 领域 | Skill | 用途 |
|---|---|---|
| 网页开发 | scene-web-editor | 本地网页3D、场景编辑、组装、交互与持久化 |
| UE插件 | ue-editor-bridge | 官方 Unreal MCP、插件、资产、关卡事务和PCG |
| 跨端AI | scene-ai-patch | 有界数据补丁、权限、选区、撤销与回归 |
| Substance Designer | sd-procedural-materials | 常规节点结构、高度、木板/岩板/瓷砖、图与平铺验收 |
| Substance Painter | painter-layer-masks | Mesh Maps、分层、UV局部绘制、Smart Mask |
| Substance桥接 | substance-bridge-pbr | SBS/SBSAR、SDK、UE/glTF/Unity、通道与2K导出 |
| 概念原画 | concept-art-visual-review | 构图、透视、色彩、空间动线、叙事 |
| 硬表面布线 | hardsurface-prop-topology | 普通道具建模、高低模拓扑、UV、烘焙、UE导入 |
| UberShader | ue-ubershader-mask-paint | 分层主材质、RGBA、画笔、Height Blend、着色成本 |

## 可复现合成测试
- `python 04_Skills/scene-ai-patch/scripts/validate_fixture.py`：13项，只读内存数据；坐标变换补丁、锁定/陈旧/非法/重放、局部与全局范围。
- 运行 `python 04_Skills/substance-bridge-pbr/scripts/make_fixture.py` 后 `python 04_Skills/substance-bridge-pbr/scripts/check_pixels.py 04_Skills/substance-bridge-pbr/assets/rgba-mask-fixture.png`：4像素RGBA8独立通道保持；可用真实浏览器/SD导出的同规格样本逐字节对比。
- `Sources.csv` 公开资料索引，`VALIDATION.md` 当轮测试状态；GitHub 文件为UTF-8文本，85字节PNG由同目录Base64恢复。
