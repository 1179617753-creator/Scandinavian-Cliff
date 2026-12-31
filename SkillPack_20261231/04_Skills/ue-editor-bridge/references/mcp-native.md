# UE 5.9 原生 MCP 和插件架构
官方 5.9 Unreal MCP 插件标识 ModelContextProtocol，Experimental。默认 loopback http://127.0.0.1:8000/mcp，Streamable HTTP；不能作为 WebSocket/stdio。官方文档与 PCG 指南对 auto-start 描述有差别，现场看 Output Log 与实际设置。Initialize 检查 instance ID、PID、engine version、project；多 editor 不同端口，核对目标。工具检索模式先查 list_toolsets / describe_toolsets / describe_tools / call_tool 范围和 schema，不猜工具名。控制台受控启停 ModelContextProtocol.StartServer [port]、StopServer、RefreshTools、GenerateClientConfig Codex；已有 config 不覆盖，审查合并。MCP 本身无认证，不暴露 0.0.0.0、LAN、公网或任意 Origin。代理同源、Origin/Host 校验、会话令牌、窄权限 schema，不开放通用 Python/Console/磁盘读取，禁止浏览器存 API key。
ToolsetRegistry 可登记 C++ UToolsetDefinition + UFUNCTION 元数据 AICallable、AIAccessMode；Python ToolsetDefinition、@unreal.uclass()、@toolset_registry.tool_call(mode=unreal.ToolAccessMode.READ/WRITE) staticmethod，Content/Python/init_unreal.py 注册；具体安装版本签名必须看生成 API/stub 或头文件。READ/WRITE 标签不等于授权，不标 AIRuntimeCallable。MCP calls 在 game thread 串行，耗时工作拆批。Epic 5.9 可从 <EnabledPlugin>/Skills/<skill>/SKILL.md 或 <Project>/Skills/<skill>/SKILL.md 发现 Skill；实际启用后检查。保持现有主库和版本，不重复拷贝整个库。
插件建议：Plugins/ScenePilot/ScenePilot.uplugin，ScenePilotCore 纯校验、ScenePilotEditor Editor module，ScenePilotPCG 可选依赖。Editor 模块按需 UnrealEd/AssetRegistry/Json 等 Build.cs；不进入 Shipping。EditorSubsystem 管生命周期，启动注册工具/委托，关闭注销、取消任务。HTTP worker 只解码数据，Actor/Asset 修改排 game thread 后检查 world/session。早期 Python，缺未暴露 API/复杂高频类型才 C++；官方 5.9 默认嵌 Python 3.11.8，先读取实际版本而非假设，旧 API 类页面不能作 5.9 实测。使用 UE API 管理 uasset/umap，不用 OS 文件移动改引用。
## 官方来源
- https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor
- https://dev.epicgames.com/documentation/unreal-engine/using-python-with-ai-agents-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/run-external-ai-agents-in-the-unreal-assistant-panel-in-unreal-engine
- https://dev.epicgames.com/documentation/en-us/unreal-engine/plugins-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-modules
- https://dev.epicgames.com/documentation/en-us/unreal-engine/programming-subsystems-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python
- https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/?application_version=5.9
- https://dev.epicgames.com/documentation/en-us/unreal-engine/remote-control-quick-start-for-unreal-engine?application_version=5.9
