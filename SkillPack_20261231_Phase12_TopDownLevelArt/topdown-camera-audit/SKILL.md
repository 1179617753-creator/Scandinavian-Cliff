---
name: topdown-camera-audit
description: 用实际相机和可复算的屏幕投影检查俯视场景可见性、旋转缩放、近远裁切、透明剖切、战斗预警与 UI 遮挡。提供可运行的 Blender 原创场景、逐点射线和镜头压力测试。适合需要画面证据和数值复核的关卡评审。
---

# 俯视镜头巡检

## 执行顺序

1. 固定视图来源。记录相机位姿、投影、焦点、正交视宽或视场角、轴约束、裁剪、视口尺寸、分屏和 HUD。区分编辑器、游玩、战术、过场和传送到达后第一帧。
2. 将玩家、队友、危险边、门牌、门洞、拾取与路口分开布点。给每组点保存所有者、楼层、正面、相机依赖性和状态。屏幕一条射线只允许跳过明确指定的部件。
3. 对静止和跟随镜头各跑一组。先投影，分别记录裁切、几何首命中、背向、叠层和最终读数。正交按像素生成平行射线，透视按眼点发散。为每个原始点保存视图和阻挡物。
4. 在关键机位复测本体、脚圈与危险边缘。核对遮挡和轮廓内外亮度差随动作的变化。角色清晰无法证明脚底、技能范围或可点区域清晰。场景切层时同步复测射线选择与输入反馈。
5. 对照同镜头、同光照、同状态、同种子。先移除单个遮挡，再测试限定组的局部开孔。记录救回的对象与被切掉的提示。比较最差机位、连续失败与覆盖分布。
6. 用新偏航、侧向偏移和另一俯角复查。给每个报告标注采样范围、遗漏类型和适用相机。不能以一次静帧、正视图或高平均值宣告通过。

## 可直接复跑

在技能目录，指定空的独立输出目录。示例要求 Blender 4.3.2。脚本以空场景后台启动，不加载个人文件。

```bash
blender -b --factory-startup -t 4 --python-exit-code 1 --python scripts/run_blender.py -- --out ./scratch-check --variants B,C,K,Q --render off
blender -b --factory-startup -t 4 --python-exit-code 1 --python scripts/run_blender.py -- --out ./scratch-images --variants B,C,K,Q --poses O0 --skip-audit
```

只复跑部分版本时使用新目录。输出表会覆盖该目录的同名结果。完整复跑见 [总入口](../README.md)。

## 资源

- [可编辑模型](../Results/Mistford.blend) 提供 B 的 16 个同画幅静态镜头。另见 [工程导出](scripts/export_scene.py) 与 [查看说明](references/EditableModel.md)。
- [岔路预读实验](references/Approach.md) 在离散画幅搜索后使用 Blender 验证实体、侧移和其他角度。
- [四向地标](references/FourWays.md) 追查门背线索、角色自遮挡与候选增加的危险损失。[独立脚本](scripts/compass.py) 可复测七种方案。
- [旋转漏报](references/Rotation.md) 用 1° 参考组与七种稀疏间隔比较，记录跨零角区间、采样起点和未观察区域。[扫描脚本](scripts/angular.py) 用 Blender 复算。
- [人物轮廓与脚圈](references/Silhouette.md) 将九点和逐像素中心几何分类对照。由 [几何脚本](scripts/silhouette.py)、[小孔渲染](scripts/small_aperture.py) 和 [实渲差异](scripts/silhouette_contrast.py) 交叉复核。
- [实验协议与判读](references/CameraProtocol.md) 说明坐标、相机、遮挡、时间、颜色指标与局限。
- [夹具参数](assets/mistford.json) 同时驱动 [几何生成](scripts/model.py)、[渲染与巡检](scripts/run_blender.py)、[偏移实验](scripts/stress.py)、[危险边界](scripts/ring.py) 和 [图像统计](scripts/measure.py)。
- [Unreal 接入设计](../topdown-layout-contracts/references/UnrealEditor.md) 区分引擎接口与本包方案。
- [可交互验收台](../Results/Lab.html) 需要完整解压 Results 与技能目录后打开。
