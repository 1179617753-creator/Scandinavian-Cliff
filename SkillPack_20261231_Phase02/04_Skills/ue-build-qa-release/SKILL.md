---
name: ue-build-qa-release
description: UE5.9版本管理、二进制资源协作、CI内容校验、构建打包、QA、性能本地化与安全发布回滚。
---
# 构建与质量
源控制区分真实源资产、可再生DerivedDataCache、交付build artifact。Perforce/Git LFS/OFPA/协作按项目规模选，保存未提交内容，勿擅自reset/forcepush。
- DataValidation/Map Check/Reference Viewer先隔离测试，失败输出原因，不默认修生产。
- Clean revision固定引擎/SDK/插件/工具链，UBT/UAT/BuildGraph编译cook-stage-package；真实启动和运行测试，保build ID及hash。
- 数据单测、Editor Automation、地图Functional、PIE、Gauntlet包体验证与设备性能分别记录。留失败负控、过期测试拒绝、日志与回滚。
- FText稳定本地化key、文化/长文本/字幕调试；候选发行前真实清安装升级与存档兼容，必须用户批准实际发布。参考[CI和QA流程](references/ci.md)。
