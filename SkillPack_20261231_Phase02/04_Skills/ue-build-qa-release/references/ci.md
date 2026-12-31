# 版本管理、真实构建和QA
版本化uproject、Config、Source、Content、必要插件源/Build配置和脚本、DCC源关联资产ID与许可。Intermediate/Saved/DDC通常再生排除，Binaries按团队二进制交付策略而定；archived packaged build/symbols/registry/version另保存。先备份未提交改动，拒绝随意reset--hard、force-push、history migrate、删除内容。Perforce binary+l独占编辑要先typemap，p4 lock限制提交不等于独占；Git LFS pretrack uasset/umap与gitattributes，真实clone/pull打开样品验LFS不是pointer缺件。Git binary merge和锁服务限制。OFPA外部Actor、World Partition层级提交需完整地图/ExternalActors/引用审查，不能凭编码包名猜对象、未加载不等于删除；MultiUser实时协作非source control，会话后保存/提交。升级隔离副本测试，不能期待旧UE读新包；Rename用UE工具，Reference Viewer审查Redirector后独立修复，不OS移动包。
Data Validation规则检查路径命名/许可、真实尺度pivot、UV N/collision/LOD、纹理压缩/色空间/MI与引用，C++CanValidateAsset/ValidateLoadedAsset、IsDataValid，Python validator注册及CLI默认只C++的限制需实测。例 UnrealEditor-Cmd <测试工程> -run=DataValidation，核查日志/exitcode/断言；失败报告对象、规则、值、建议，不自动修改。Size Map是文件估计非真实resident。Map Check无错误非玩法全通过。
UBT compile，UAT BuildCookRun，BuildGraph task DAG/产物/依赖及代理机。Launch Profile固定 revision、engine、SDK、platform/config、插件、地图和culture；干净工作区验证LFS真实文件及没有私人未跟踪内容。例 RunUAT.bat BuildCookRun -project=<isolated.uproject> -platform=Win64 -configuration=Development -build -cook -stage -pak（具体help依据本机），开发包诊断和Shipping候选分开；cook/stage不代表软件运行成功，输出文件+日志+可执行实际运行。BuildGraph -ListOnly / -Target核验，默认不执行提交/发布trigger，团队规模再Horde/UGS。候选artifact含 revision、engine、参数、SHA256、报告，发布只提升已批准artifact；重建后重新验证。预提交快检、合并后相关引擎tests、定期干净cook、候选全设备矩阵；flaky识别不靠无限重试直到通过。
测试层：纯数据→Low Level Tests/Catch2→Automation→Functional Test Map→Gauntlet cooked多进程/设备；用例独立、Ready、timeout、负控、清理。CLI Automation RunTest MySet.MySubSet;Quit + ReportExportPath示例，检查真实运行/JSON结果，不把命令成功当通过，不在生产写档。测试asset正常+错误命名+缺依赖；CI失败不得产release。截图对照固定相机/FOV/RHI/res/exposure/warmup/time，功能差分和真实美术画质分开，人工批准新baseline。
性能固定平台/版本/路线/分辨率preset，先stat unit、Insights/Timing/Mem/AssetLoad等，stat streaming、memreport -full、GPUprofile，p50/p95/p99、最大hitch、CPU/GPU、VRAM/RAM、真实加载与包体；流水线时间不简单相加。冷/热启动、重复进出、实际包实测；禁为了通过改默认画质。
Localization FText stable namespace/key、whole-sentence format，避免拼串；Dashboard Target native culture/support/gather→PO导出译文审核→Compile locres→cook cultures，包体实际切换/长译文/font/RTL/plural/placeholder/字幕/热重绑测试。未覆盖语种按产品实际决定。发行候选记录source/build/许可/商店或平台政策/缺陷签核/升级与存档兼容/网络恢复等；UE CreateReleaseVersion/Patch/Chunk需验证原release基线与真实安装大小，PAK模式非全平台通用。Steam beta/private branch先小范围验证，公开live须明确批准，Xbox官方公开规则不等现场通过认证。回滚保存最后可用artifact与数据协议，迁移不可逆需恢复演练；热修复最少变更并全包烟测。
独立研究线程纯合成发版门禁8/8：任一阶段非pass、未审批、测试revision/hash旧、blocker或缺artifact拒绝。实际Build/Cook/Package/Runtime仍not-run。
## 来源
- https://dev.epicgames.com/documentation/unreal-engine/source-control-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/using-source-control-in-the-unreal-editor?application_version=5.9
- https://help.perforce.com/helix-core/quickstart/current/Content/quickstart/admin-create-typemap.html
- https://help.perforce.com/helix-core/server-apps/cmdref/current/Content/P4Guide/resolve.lock.exclusive.html
- https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage
- https://docs.github.com/en/repositories/working-with-files/managing-large-files/configuring-git-large-file-storage?apiVersion=2022-11-28&platform=linux
- https://dev.epicgames.com/documentation/unreal-engine/one-file-per-actor-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/multiuser-editing-overview-for-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/using-derived-data-cache-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/en-us/unreal-engine/versioning-of-assets-and-packages-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/asset-redirectors-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/reference-viewer-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/data-validation-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/how-to-use-buildgraph-for-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/unreal-automation-tool-overview-for-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/packaging-your-project?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/using-the-project-launcher-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/resources-for-scaling-your-unreal-engine-team
- https://dev.epicgames.com/documentation/unreal-engine/horde-automation-hub-for-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/lowlevel-tests-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/automation-test-framework-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/gauntlet-automation-framework-overview-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/running-gauntlet-tests-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/screenshot-comparison-tool-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/introduction-to-performance-profiling-and-configuration-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/stat-commands-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/guidelines-for-optimizing-rendering-for-realtime-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/localization-overview-for-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/localization-tools-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/text-localization-in-unreal-engine
- https://dev.epicgames.com/documentation/unreal-engine/ftext-in-unreal-engine?lang=en-US
- https://dev.epicgames.com/documentation/unreal-engine/preparing-unreal-engine-projects-for-release?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-in-unreal-engine?application_version=5.9
- https://dev.epicgames.com/documentation/unreal-engine/preparing-assets-for-chunking-in-unreal-engine?application_version=5.9
- https://partner.steamgames.com/doc/store/application/branches
- https://partner.steamgames.com/doc/store/application/builds?language=english
- https://partner.steamgames.com/doc/store/review_process/build
- https://learn.microsoft.com/en-us/gaming/gdk/docs/store/policies/console/console-certification-requirements-and-tests?view=gdk-2610
