# Scope contract and acceptance
证据：公开官方文档查证；本目录脚本为原创、独立运行的教学夹具，仅验证数据层。没有连接用户本机，不是生产插件。

## 统一边界
- 本机模式分静态文件、loopback 服务、UE editor integration、实际 GPT 四级，不把任何一层通过当全部通过。服务同源、仅绑定回环地址，Origin/Host 与授权分离。生产 remote access 另行设计；默认绝不暴露端口。不得向模型开放通用 Python/控制台/任意磁盘文件命令。
- 操作必须通过 schema 与服务端语义验证；JSON Schema 可限定形状，无法单独验证 actor 存在、revision 匹配、用户授权、真实碰撞。拒绝或输出截断不提交。
- 客户端保存独立 draft，不直接修改 source of truth；提交时用 revision/ETag 风格乐观锁和唯一操作 ID，重复提交必须幂等或安全拒绝。修改前保存可逆状态，批量操作必须全验证。若 UE 写一半失败，回滚到预先记录状态且回读确认；不能保证事务的 API 不纳入首版。除非用户批准，不自动持久化地图。

## 数据契约
禁止在示例里填真实用户账号、完整本机路径、API key。示例使用合成地图。
```json
{"schemaVersion":1,"mapId":"FixtureMap","revision":7,"actors":[{"id":"rock-a","t":[200,-40,15],"locked":false},{"id":"control","t":[-50,30,0],"locked":true}]}
```
位置单位 UE cm, Z-up; 旋转与缩放若实现，则须显式标注四元数/轴和约束，首版示例仅移动。
```json
{"schemaVersion":1,"mapId":"FixtureMap","baseRevision":7,"patchId":"test-001","actions":[{"op":"move","actorId":"rock-a","expected":[200,-40,15],"requested":[300,-10,40]}]}
```
验证全部 action，再应用到副本，可返回 reverse patch 或快照恢复。实际 editor 事务必须绑定地图和对象实例 ID，不仅是名称。
- 选区状态：global（explicit=true）、local_valid（textureSetId、uvRevision、maskId 非空）、local_empty（禁止任何修改）。材质例 `roughness-add` 只作用到 mask 所覆盖区域，不允许写入 BaseColor/metallic/AO；全局必须经显式选择。选区遮罩是 mesh UV 内容而非屏幕坐标。
- AI 返回 proposal 时仅允许具名字段/有限枚举；不接受文本命令或 server 执行代码。服务器从可信 session 生成 mapId、revision、scope 等上下文，不把客户端或模型提供的这些字段直接视为授权。
- 通过原图或模型参考生成方案时明确模型只读取用户允许的最小资产信息；不上传私有图、纹理库、源文件或目录列表给未经确认的外部服务。

## 固定对照
A：一个负坐标、非零高度的演员，UE cm (200,-40,15) -> (300,-10,40)，另一个锁定 control 保持；位置输入不可自动取整。
B：全部合法但 revision 旧、对象不存在、动作重复、值 NaN 或非法数值、非法操作，整个 patch 拒绝，不修改任何对象。
C：空 actions 无变化且不得增加 revision；重复 patchId 拒绝，不能重播增量。逆操作恢复坐标（实际编辑器 Undo 必须另验）。
D：mask fixture 只提升选区粗糙度，BaseColor 和背景、未选区不变。清选区后显式 global 才应用全部。真实 3D 测试再加旋转后重选、保存重载、前后 UV atlas 解码对比。
E：效果质量另外验：真实 UE 截图、通行、照明、材质质量不由数值位置测试证明。
F：如果启用真实模型，限制工具调用次数、响应大小、超时和费用；测试 refusal / invalid JSON / incomplete / server failure 均没有写入。

## 公开来源
- OpenAI [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) — 输出结构保证及限制，应用仍需验证业务规则。
- OpenAI [API key safety](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety) — 凭据不置于浏览器端。
- MCP [Security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) — 局域桥的认证、句柄身份与重绑定风险。
- MCP [HTTP transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) — loopback、Origin 检查；实际协商版本以安装环境为准。
- OpenAI [Skill design](https://developers.openai.com/plugins/build/skills) 与 [Skill eval](https://developers.openai.com/blog/eval-skills) — 渐进披露、真实行为回归。
- Epic [Unreal MCP 5.9](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor) — 本机编辑器 MCP，不代替应用权限或事务测试。
