---
name: ue-chaos-prop-art
description: 为俯视角游戏的陶罐、木箱与装饰砖片制作可逆分片，审查 Blender 拓扑、碰撞代理、碎片状态和预算，并按版本核对 UE Chaos 与 Geometry Collection 美术接入。
---

# 潮汐作坊 · 普通道具分片

聚焦娱乐美术和非功能性仿真。只处理非武器道具的造型、展示、回收。排除现实结构、武器、爆炸装置、伤害和攻击策略。先区分完整陈列、预制片展示和需要独立物理的散件。未安装 Unreal Editor 时，将 UE 操作和性能一律标作待测。

## 从镜头选切法

1. 陶罐用周期展开的 Voronoi 单元，按高度环与角度切分外壁及内腔，反向配对封口，器足单列。木箱按板件组织，仅在局部板件加斜切。砖片用裁剪到八角边界的平面 Voronoi，保留中央纹样。先在目标俯视角确认能读出主形。
2. 记录源版本、单位、原点、分片编号和材质。每块检查闭合边、顶点扇、相邻绕序、正体积、连通岛和小面。对每个切面找坐标相同且方向相反的另一面。排除切面后按有向三角、UV、材质比较完整件，再用独立几何公式核实体积。不能只看总体积抵消后的结果。
3. 碎片原点用体积质心，摆放根另存。H 与 L 各自绑定编号，先选档再切换。同名网格重切后核对几何指纹。用独立的完整和分片显示通道，先原位互斥切换，再展开。清理时保留作者指定片，检查同档复拼和首尾姿态。
4. 自定义切面材质分别用 Cut_Clay、Cut_Wood、Cut_Stone。装饰砖片用 Inlay，木纹顺着板件局部 UV。按面名核对，避免假定固定内部槽号。外观代理与碰撞代理分别验收。陶片单凸包会填充弧面内侧，比较体积比、凸包数与误接触。隐藏线框只作诊断。
5. 用 [UE 逐项表](references/UE59_Checklist.csv) 的 UE01–20 处理导入、Fracture 与 Dataflow。预制片和引擎再切是两条独立路线。UE21–32 复核近邻图、簇、底座固定和休眠清理。共享切面表只代表几何配对，箱板间的设计接触需另查。UE33–46 处理装饰尘效、缓存、复制和布偶边界。UE47–52 记录目标平台性能与回滚。每行按[来源表](references/Sources.csv)核对版本。行号来自本次页面文本，网站改版时按页面标题与字段检索。
6. 主状态持久化到实例级。重复通知去重，迟加入恢复最新状态，尘效本地限流。复位前取消监听与计时器，停止缓存，移除旧碰撞，再恢复完整件。检查三轮后是否回到基线。CVD 调试记录与 Chaos 演出缓存分开，ChaosCaching 在 5.9 插件索引仍标实验性。

## 重建和检查

下列命令从技能目录运行。使用新的输出目录，保留交付样本。实测 Python 3.12、NumPy、SciPy 和 Blender 4.3.2。每个 Blender 脚本使用独立后台进程。只打开随包工程无需安装 Python 依赖。

```bash
python3 -B scripts/compile_props.py --out ../Run21
blender -b --factory-startup --python-exit-code 1 -P scripts/build_scene.py -- --out ../Run21
blender -b ../Run21/scene/Tidework.blend --python-exit-code 1 -P scripts/check_scene.py -- --out ../Run21 --geometry
blender -b ../Run21/scene/Tidework.blend --python-exit-code 1 -P scripts/projected_visibility.py -- --out ../Run21
blender -b ../Run21/scene/Tidework.blend --python-exit-code 1 -P scripts/exchange.py -- --out ../Run21
blender -b --factory-startup --python-exit-code 1 -P scripts/tile_drop.py -- --out ../Run21 --study
blender -b ../Run21/scene/TileDrop.blend --python-exit-code 1 -P scripts/tile_drop.py -- --out ../Run21 --verify
python3 -B scripts/make_review.py --out ../Run21
```

在 Review.html 中选片、修改偏移或保留名单并导出配置。先运行 `python3 -B scripts/author_guard.py --out ../Run21 --config author_tidework.json`，通过后在另一空目录以 `compile_props.py --config author_tidework.json --out ../Run21B` 重建。发现旧编号指向新几何时先重新绑定。回滚用原始 assets/author.json 和原工程，比较姿态摘要。

静帧用 `blender -b ../Run21/scene/Tidework.blend --python-exit-code 1 -P scripts/render.py -- --dest ../Run21/images --frames 1,19,60,90,127`。离线动画脚本 `python3 -B scripts/movie.py --out ../Run21 --scratch ../Frames21` 需要 FFmpeg、libass 和中文字体。可选 --oidn 指向受信任的 OIDN 1.4.x 动态库。视频编码尚未完成验收。使用 `check_review.py` 做可选离线浏览器测试需 Playwright 与 Chromium。

## 交付格式

分别列出 DCC 实测、公开文档、作者选择与未测项。附网格和姿态清单、切面配对、代理误差、原位对齐、负对照、性能窗口及恢复步骤。不得把计数写成帧率或把 Blender 缓存写成 Chaos 结果。
