# 打开可编辑白盒与造景

[可编辑工程](../../Results/Mistford.blend) 是原创 B 版静态场景。保存与重开检查使用 Blender 4.3.2，采用 Cycles CPU 和 Standard 色彩变换。源文件未引用外部模型、贴图、字体、脚本或库，不需安装扩展。建议复制一份再修改，保留已发布基准。

## 场景内有什么

- 61 个对象。主要几何按照含义合成独立网格，合计 244,054 个面。竹墙是分组网格，若要单独调一株，需要在编辑模式分离所需部分，或改 [model.py](../scripts/model.py) 后重生。它不是逐根带骨骼的可动画植物库。
- 地形、水、建筑、细节、植被、角色与地标、灯光、相机、辅助线分别组织。公制单位。X 向东，Y 向北，Z 向上。默认镜头 Cam.O0。
- 16 台同分辨率静态相机，包括八档正交偏航、透视、远近与高低角。使用场景的相机字段切换。不同画幅的 Split、Wide 以及移动人物的 Walk 系列需要更改场景分辨率或角色位置，统一交由生成脚本处理。
- 08 Guides 集合含 11 个节点和 3 条路线。默认在视口与渲染中都隐藏。查看时打开该集合的视口开关及叠加层。bad_loot 是故意放在无桥小岛上的错误。路线曲线只是示意线，不参与碰撞。
- 默认实体视图使用材质基础色，主要便于编辑。要看光照和透明效果使用渲染模式或直接查看附带的 PNG。
- E 版的错误墙只在 [简化碰撞](../assets/mistford.json) 中出现，导出的 E 可视网格与 B 相同。模型不包含 UE 导航数据或实机角色控制器。

## 导出与复查

在研究包根目录运行，使用独立后台进程。生成脚本会在该后台进程中创建空场景，不要粘贴到仍有未保存工作的交互会话。输出必须是新的 .blend 路径。

```bash
blender -b --factory-startup -t 4 --python-exit-code 1 --python topdown-camera-audit/scripts/export_scene.py -- --variant B --file ../Mistford-edit.blend
blender -b --factory-startup -t 4 --python-exit-code 1 --python topdown-camera-audit/scripts/export_scene.py -- --check --variant B --file Results/Mistford.blend
```

导出支持 A、B、C、D、E、F、G、W。剖切版的屏幕着色会随相机重算。用 [run_blender.py](../scripts/run_blender.py) 生成 K、Q、R、S、T 的视图，避免把固定的孔位置误用于另一个镜头。

.blend 是便于手工修改的一份快照。调整对象后，离线分析表不会自动更新。复测时先把变更写回原创参数或构建代码，再在独立目录重跑。由于灯光、网格或集合顺序、文件版本和处理器差异，不能承诺重开后每个 RGB 样本逐位相同。
