"""Paginated Chinese research report. Original art, local measurements, direct source links."""
from pathlib import Path
from html import escape
import argparse
import csv
import collections
import json
import math

HOME=Path(__file__).resolve().parents[1]
SOURCES=HOME/'references'/'Sources.csv'


def read(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def grid(body,kind='two',extra=''):
    return f'<div class="grid {kind}" {extra}>{body}</div>'


def table(head,rows,kind=''):
    labels=''.join(f'<th>{h}</th>' for h in head)
    entries=''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows)
    return f'<table class="{kind}"><thead><tr>{labels}</tr></thead><tbody>{entries}</tbody></table>'


def strip(text):
    return f'<div class="strip">{text}</div>'


def call(heading,body):
    return f'<div class="callout"><h3>{heading}</h3><p>{body}</p></div>'


def box(heading,body,kind=''):
    return f'<article class="block {kind}"><h3>{heading}</h3><p>{body}</p></article>'


def textcol(*items):
    return '<div class="textcolumn">'+''.join(items)+'</div>'


def paragraph(text,css=''):
    return f'<p class="{css}">{text}</p>'


def big(num,label):
    return f'<div><div class="loud">{num}</div><p class="note">{label}</p></div>'


def fig(name,height=550):
    return f'<img alt="{name}" src="../figures/{name}.svg" class="graph" style="height:{height}px">'


def pairnotes(left,right):
    return f'<div class="inline-answers">{left}{right}</div>'


def checklist(items):
    return '<div class="checklist">'+''.join(f'<article><h3>{a}</h3><p>{b}</p></article>' for a,b in items)+'</div>'


def compose(folder,preview=False):
    src={r['id']:r for r in read(SOURCES)}
    config=json.loads((HOME.parent/'topdown-camera-audit'/'assets'/'mistford.json').read_text(encoding='utf-8'))
    dry=folder/'data'
    def dataset(name):
        if preview and not (dry/f'{name}.csv').exists():
            return []
        return read(dry/f'{name}.csv')
    pages=[]
    def link(id_):
        row=src[id_]
        return f'<a href="{escape(row["url"],quote=True)}" title="{escape(row["title"],quote=True)}">{id_}</a>'
    def case(label,heading,body,lesson,ids):
        refs='　'.join(link(k) for k in ids.split())
        return f'<article class="block case"><div class="kicker">{label}　{refs}</div><h3>{heading}</h3><p>{body}</p><p class="lesson">{lesson}</p></article>'
    def foot(note='',ids=''):
        refs=''.join(link(k) for k in ids.split())
        nav='<nav>原文　'+refs+'</nav>' if ids else ''
        return f'<footer><span>{note}</span>{nav}<span class="folio">{len(pages)+1:02} / __COUNT__</span></footer>'
    def add(group,kind,title,sub,body,note='',ids='',dark=False):
        style='page dark' if dark else 'page'
        pages.append(f'''<section class="{style}">
<header><span><span class="dot"></span>{group}<em> /　{kind}</em></span><span class="series">MISTFORD　/　12</span></header>
<h2>{title}</h2><p class="sub">{sub}</p><div class="content">{body}</div>{foot(note,ids)}
</section>''')
    def draw(points,hud=False,windows=None,edges=None):
        parts=['<svg viewBox="0 0 1440 810">']
        if hud:
            for label,(l,t,r,b) in config['camera']['hud'].items():
                parts.append(f'<rect x="{1440*l}" y="{810*t}" width="{1440*(r-l)}" height="{810*(b-t)}" stroke="#ffe1a4" stroke-width="3" fill="#0c252c" fill-opacity=".64"/>')
        colors={'clear':'#4effd8','solid':'#ff6753','hud':'#ffdb55','masked':'#f397e7','back':'#d0c2ff'}
        for r in points:
            if r['state']=='clip':
                continue
            x,y=r['px'],r['py']
            color=colors[r['state']]
            parts.append(f'<circle cx="{x}" cy="{y}" r="6.2" fill="{color}" stroke="#102f31" stroke-width="2"/>')
        for r in windows or ():
            parts.append(f'<circle cx="{r["px"]}" cy="{r["py"]}" r="{r["r_px"]}" fill="none" stroke="#ffe48a" stroke-width="5"/>')
        for r in edges or ():
            parts.append(f'<rect x="{r["l"]}" y="{r["t"]}" width="{int(r["r"])-int(r["l"])}" height="{int(r["b"])-int(r["t"])}" fill="none" stroke="#fff" stroke-width="5"/>')
        return ''.join(parts)+'</svg>'
    def photo(name,title,caption='',layer='',extra='',foldername='views'):
        k=foldername+'/'+name+'.png'
        attr='style="'+extra+'"' if extra else ''
        pic=f'<img alt="{name}" src="../{k}" {attr}>'
        if preview and not (folder/k).exists():
            pic=f'<div style="background:#d1dfd0;color:#154242;aspect-ratio:16/9;padding:40px;{extra}">预检占位 · {name}</div>'
        cap=f'<figcaption><b>{title}</b><span>{caption}</span></figcaption>' if title else ''
        return f'<figure><div class="photo">{pic}{layer}</div>{cap}</figure>'
    def motion(k,title,caption):
        if k=='fit' or k.endswith('_fork'):
            cfg=k.split('_')[0]
            tick='30' if k.endswith('_fork') else '0'
            pts=[r for r in dataset('framing_center') if r['tick']==tick and r['config']==cfg]
        else:
            pts=[r for r in dataset('approach_samples') if r['station']=='4' and r['pose']=='O0'
                 and r['config']==k and r['target'] in ('walker','sun','south','threat')]
        return photo('B_'+k,title,caption,draw(pts,True),foldername='guidance')
    def duo(a,b,notes,statement=''):
        return grid(a+b)+pairnotes(*notes)+(strip(statement) if statement else '')
    # 01–04. Purpose, boundaries and design brief.
    pages.append('''<section class="page cover">
    <img class="coverShot" alt="雾渡关鸟瞰原景" src="../views/B_O0.png">
    <div class="mast"><span class="brand">关卡美术研究　12</span><span>MISTFORD　/　TOP-DOWN LEVEL ART</span></div>
    <h1>雾渡关</h1><h2>一处岔路，三道检验</h2>
    <p>走得过去吗？从当前机位看得清吗？<br>哪条路最值得先走？</p>
    <div class="deck">原创竹林关卡　·　Blender 实验　·　Unreal Editor 工具设计</div>'''+foot('2026.12　　中文研究报告　　图像均为本包原创场景与分析图')+'</section>')

    add('01　阅读方法','H 假设　M 实测','让三种判断各自成立',
        '先固定角色、状态、视口和目标。两项通过仍不能推断第三项。缺失证据时，保留“未知”。',
        grid(''.join([
        box('<span class="letter">R</span>能不能到','查从指定起点出发的完整路线、角色体型、门锁与楼层。<br><br><strong>反例</strong>　路中央多一堵看不见的墙，门楼还亮着，路线却中断。','dark case'),
        box('<span class="letter">V</span>看不看得见','检查此时此刻的视图、近远裁剪、实体、背向、剖切和界面。<br><br><strong>反例</strong>　低棚下角色可通行，九个角色点全部受挡。','dark case'),
        box('<span class="letter">G</span>先读到什么','明确探索、交战和搜寻时的焦点。局部颜色与边缘只能支持美术复核。<br><br><strong>反例</strong>　门牌仍可见，六组暖灯却在争夺视觉层级。','dark case')
        ]),'three')+
        strip('<strong>另存四项</strong>　角色感知、弹道命中、指针选取、交互执行。屋顶变透明时，这些规则不会自动改变。'),
        '实验入口　Results / Lab.html　·　R / V / G 是本报告自拟维度，未合成为总分。')

    add('01　阅读方法','证据与范围','怎样区分资料、观察和实验',
        '从开发者原话追踪到具体章节，再把可迁移的问题写成原创测试。所有设计数值只针对雾渡关。',
        grid(textcol(
            big('78 条','资料记录，含 16 条 Epic 引擎文档。部分条目同页不同节。'),
            big('52 张','主对照 33 张，接近 7 张，地标 10 张，小孔 2 张。'),
            big('3 份','技能入口，分别负责艺术方向、相机巡检和布局契约。')
        )+table(['标记','本报告能据此说明什么'],[
            ['D　开发资料','56 条。厂商文章、提案、公开讲义、补丁和工具文档。版本与阶段单独记录。'],
            ['I　访谈或字幕','5 条。限于受访者的表述或公开可查的演讲字幕。'],
            ['P　作品署名','9 条。定位具体作者参与的区域和职责。'],
            ['V　画面观察','8 条。只观察公开预览中的相对构图与色块。'],
            ['H　设计假设','本包提出的方案与规则，待项目和玩家验证。'],
            ['M　实测结果','Blender、Python 与离线网页的可重放记录。']
        ]),'g-44')+strip('页脚编号可点击。原文段落、适用范围与画面出处见 <strong>topdown-art-direction/references/Sources.csv</strong>。'),
        '资料标记 V 指观察来源，三道检验中的 V 指相机可见性。没有在 UE 实机或商业项目中运行。')

    add('02　空间设计','H 简报　M 平面','把四个方向分配给不同动作',
        '从南竹路入关。赶路者往北登台，调查者过西桥，寻找补给的人去东铺。中央还有一块预警区。',
        grid(fig('plan',565)+textcol(
          call('北　出关','门台先抬高，再露出完整的门楼剪影。入口到北端的直线长度为 18.5 m。'),
          call('西　过水','木桥与石岸换材。西祠是停留点。河中箱子是故意保留的不可达错误。'),
          call('东　补给','檐下是支线目的地。路旁的箱子需要可走近、可看见、可点选。'),
          call('南　返回','保留石路与竹墙之间的连续空隙。回头看时不能只靠北门的正面徽记。')
        ),'hero'),'平面图　figures / plan.svg　·　空间单位为米。地标职责属于本场景设定。')

    add('02　空间设计','H 从概念到体块','先用大形说明空间职责',
        '远看靠屋脊和门台，中看靠铺路与桥，近看靠门牌、货箱和危险边。每一级都能提出一个可检验的问题。',
        duo(photo('W_O0','W　体块稿','保留地表语义色与基础光'),
            photo('B_O0','B　造景稿','相同正交相机与焦点'),
            [call('先确认可走负形','用建筑间隙指向北门，桥栏限定西路。核对体块边缘与碰撞，不从铺装颜色推断通行。'),
             call('再确认信息优先级','竹墙把密度放到外圈。交战地面保留连续面，沿路肩放变化。门台的暖色只承担探索提示。')],
            'W 使用独立体块构型，不承担通行或遮挡测量。造景批准前应在相同视图复拍，并保留差异。'),
        '从白盒进入装饰与照明的跨项目参考。右侧为原创场景。','B7 B8 P2 G1')

    add('02　空间设计','M 原始与调整','正面看，四项改动共同影响选择',
        '相机、焦点、日光和随机种子一致。A 增加顶棚、缩窄石墩、增加碎纹和竞争灯组。B 去掉三组干扰并让开夹口。',
        duo(photo('A_O0','A　原始','棚下角色 0 / 9　·　主路夹口 0.76 m'),
            photo('B_O0','B　调整','角色 9 / 9　·　同处夹口 3.34 m'),
            [call('两类问题同时出现','侦察员被石墩卡住，玩家相机也看不到棚下角色。仅删掉棚，通路仍然断开。'),
             call('调整后仍有失败点','主路可通行。西桥仍有 3 个地面点被木件遮住，孤岛上的拾取也仍在。')],
            '后面逐项加回低棚、隐藏碰撞、地面碎纹和完整灯组。A/B 只能证明这组变化的综合结果。'),
        '实渲　views / A_O0.png　·　B_O0.png　　测量　traversal.csv　·　visibility.csv')

    add('02　空间设计','M 横截面','窄口打开以后，瓶颈换了位置',
        '先按来路、广场、夹口、台阶和门台划段。局部最宽的空间不能代替整段可通行性。',
        grid(fig('sections',480)+textcol(
            big('0.76 → 3.34 m','石墩内侧间距。固定单墩宽度，改变离中心线的距离。'),
            big('2.78 m','B 全程最窄位置变成两座门柱之间。'),
            big('1.88 / 2.40 m','西桥护栏之间与东路的局部净宽。')
        ),'hero')+strip('<strong>留下两种空地</strong>　路口前留出预读方向的视野，路口内留出可点选地面和回避终点。'),
        '数据　width_slices.csv　·　按 0.10 m 采样路径横截面，简化碰撞与实际装饰独立。')

    add('02　空间设计','M 角色与坡度','能站立、能走通、能结队是三个问题',
        '下表从南入口出发，按固定碰撞轮廓与四邻接网格求解。✓ 为到达指定终点，× 为未到达。',
        table(['测试体','直径 m','跨级上限 m','A 北门','B 北门','B 西祠','B 东铺'],[
            ['轻装 runner','0.56','0.24','✓','✓','✓','✓'],
            ['侦察员 scout','0.86','0.22','×','✓','✓','✓'],
            ['挑夫 porter','1.26','0.16','×','×','✓','✓'],
            ['手车 cart','2.16','0.06','×','×','×','✓']
        ],'giant')+
        pairnotes(call('六级台阶会改变答案','每级高 0.20 m、深 0.40 m。挑夫的单步能力不足。改作理想连续坡后坡角 26.57°，低于其 27° 假设上限。'),
                  call('两人并排仍需另算','假设两人直径各 0.86 m，中间留 0.20 m，两侧各 0.10 m，合计 2.12 m，超过西桥 1.88 m。转身与避让仍要动态测试。'))+
        strip('孤岛可站却无法从入口步行抵达。A、B、C、E 的侦察员北路在 0.20、0.10、0.05 m 三种网格下通断一致。'),
        '数据　traversal.csv　·　resolution.csv　·　stair_cases.csv　　理想坡只验角度，未重建碰撞。')

    add('03　负对照','M 视线剖面','顶棚能让角色通过，却挡住镜头',
        '连接视点和目标。在 x = 0 时，插值比例为 8 / 12，高度为 8 − 7 × 8 / 12，约 3.333 m。',
        fig('rays',503)+strip('二维算例只验证几何关系。下一页的三维节棚使用独立尺寸、真实相机和网格射线，不沿用这组剖面数值。'),
        '原创建模　figures / rays.svg　·　离线数学反例见 contract_tests.csv。')

    add('03　负对照','M 分离通行与视觉','把每一种失败单独放回场景',
        'B、C、E 保持同一路线和角色。C 增加高悬棚，E 只加不可见的寻路阻挡。D 移去 A 的棚，保留其余干扰。',
        grid(photo('C_O0','C　高悬棚','R 通　·　角色 0/9')+
             photo('D_O0','D　保留窄口','R 断　·　角色 9/9')+
             photo('E_O0','E　测试墙','R 断　·　门牌 9/9'),'three')+
        '<div style="height:18px"></div>'+
        table(['版本','侦察员北路','触发原因','应把问题交给谁'],[
            ['B　基础','通','角色、门牌均为 9 / 9','继续查侧向和门后镜头'],
            ['C　悬棚','通','简化碰撞下沿 2.94 m，实际几何挡住视线','相机与环境美术'],
            ['D　窄口','断','角色比夹口宽，移棚没有改变净宽','关卡与碰撞'],
            ['E　墙体','断','y = 2.23 至 2.57 m 的无形测试墙阻断行走','碰撞与任务状态']
        ],'tight')+
        '<p class="finepoint">E 与 B 的 RGB 比较　__PIXEL__。真实剧情门须显示受限原因。</p>',
        '数据　traversal.csv　·　visibility.csv　·　pixel_comparison.csv　　E 的墙只有物理语义。')

    # 10–16. Projection and the choice point.
    add('04　镜头','M 投影','同样的焦点尺度，远近两端会变',
        '两机位都朝北，俯角 48°，距焦点 24 m，焦点平面水平视宽 30.2 m。蓝绿点清晰，朱红点受挡，黄点落入 HUD。',
        duo(photo('B_O0','O0　正交','近 / 中 / 远　47.68 px/m',draw([r for r in dataset('screen_samples') if r['variant']=='B' and r['pose']=='O0' and r['target'] in ('bridge','south','sun')],True)),
            photo('B_P0','P0　透视','57.22 / 47.68 / 40.87 px/m',draw([r for r in dataset('screen_samples') if r['variant']=='B' and r['pose']=='P0' and r['target'] in ('bridge','south','sun')],True)),
            [call('正交按像素起射','近面各点共用同一方向。将侧箱测试点沿相机前向推 2 m，屏幕落点几乎不变。'),
             call('透视射线从共同眼点发散','同样前推导致约 20.39 px 漂移。沿该点本身的视线移动，屏幕漂移才近似为零。')],
            '近与远指离焦点平面前后各 4 m。左图西桥 6/9，右图 9/9。右图来路却有 3 点进入底栏。'),
        '方法　CameraProtocol.md　·　固定视向与是否正交要分别记录。','D2G P1 U9')

    add('04　镜头','M 旋转','转身之后，原来的门牌不再可靠',
        '同一 B 场景和焦点，旋转机位观察正面、侧面与背面，统计门牌、夹口、宝箱和桥面。',
        grid(photo('B_O45','45°　斜看','门牌 9/9')+
             photo('B_O90','90°　侧看','门牌 0/9')+
             photo('B_O180','180°　背看','门牌 0/9'),'three')+
        '<div style="height:18px"></div>'+
        grid(table(['偏航','门牌','夹口','宝箱','桥面'],[['0°',9,9,9,6],['45°',9,9,9,8],['90°',0,6,9,9],['180°',0,0,1,6]],'tight')+
             textcol(call('背看时，北门还挡住夹口','正面门牌的穿透射线先碰门楼。宝箱也只有 1 点避开竹叶。角色自身依然 9 点全清。'),
             paragraph('设计选项　补足侧向轮廓或独立提示。让玩家知道从哪边回来，再谈提高门牌亮度。','note'))),
        '数据　visibility.csv，station = −1。表中每项满值为 9，不能换算成轮廓可见面积。')

    add('04　镜头','M 画幅与 HUD','拉近、分屏和超宽各自丢掉什么',
        '画幅变化时重算受约束视口与 HUD。没有把两台玩家相机合并为一张大屏幕来算。',
        grid(photo('B_Split','单个分屏','720 × 810','',extra='height:490px;object-fit:contain;background:#112f31')+
             textcol(photo('B_Wide','超宽','1890 × 810'),
                paragraph('超宽保持水平视宽，纵向可见范围缩小。来路只有 3 / 9 点清晰。','note'))+
             textcol(photo('B_Near','拉近','19.2 m 视宽'),
                paragraph('来路有 3 点出画、6 点进底栏。人物纵向跨度增加，退路提示反而消失。','note'),
                paragraph('分屏维持焦点像素密度，西桥仍有 3 个实体阻挡点，又有 4 点被界面覆盖，只剩 2 / 9。','note')),
             '','style="grid-template-columns:435px 450px 1fr"'),
        '图像为干净渲染。HUD 在离线页面可开关。分屏为子视口模拟。','B5 B12 U2 U13')

    add('04　镜头','M 俯角','更陡的俯角打开地面，也压扁了竖直信息',
        '固定正交视宽、焦点与角色位置，比较 34° 和 78°。贴地物和立面目标必须分别取样。',
        duo(photo('B_Low','低俯角 34°','桥面 5 / 9　·　来路 9 / 9'),
            photo('B_Top','高俯角 78°','桥面 9 / 9　·　来路 3 / 9'),
            [call('遮挡从屋顶和栏杆开始','低机位能拉开人物头脚，但高物更容易压住后方地面。桥栏让桥面只剩五个清晰点。'),
             call('面积和清晰点数一起看','高机位的桥面探针全部清晰。门牌虽然九点仍可见，竖直方向的投影跨度却已压缩。')],
            '对竖直线段，正交投影的像素跨度随 cos(俯角) 变化。对于沿地面前向的线段，改用 sin(俯角)。'),
        '数据　B / Low　·　B / Top　　可见点数、对象大小和实际可读性分别判定。')

    add('05　接近实验','M 同站位比较','提前看到门牌，代价可能是丢掉来路',
        '角色沿南路走到距交叉中心 1.5 m 的位置。保持 17.2 m 视宽，把镜头焦点向北推 3.8 m。',
        duo(motion('fixed','居中跟随','门牌 0/9　·　来路 9/9'),
            motion('lead','前移 3.8 m','门牌 9/9　·　来路 0/9'),
            [call('出口出现得太晚','以八个离散站位观察，居中镜头直到越过交叉点才看全门牌。此时玩家可能已决定走哪一边。'),
             call('大幅前移不适合所有状态','指向前方时，来路离开画幅或进入 HUD。若从后方遇袭或需要折返，这个代价就很高。')],
            '探针只查角色、朝南门牌、来路和危险面。示意 HUD 已叠加。真实玩家何时选路还要记录输入。'),
        '数据　approach_samples.csv　·　4 方案 × 5 相机 × 8 站 × 8 组 × 9 点。')

    add('05　接近实验','M 状态变化','路口前通过，不等于路口上也通过',
        '组合方案把视宽放到 24 m、向前移 2.2 m。接近时四个目标都可见，走到中心时底栏盖住来路。',
        duo(motion('blend','站 4　距中心 1.5 m','四组共 36/36'),
            motion('blend_fork','站 5　正处路口','来路 0/9'),
            [call('把距离切成更细的样本','从 Y = −1.50 到 0，每 0.05 m 取一个位置。中线来路从第 9 步开始丢点，此时 Y = −1.05 m。'),
             call('回查直接原因','这段中线的 279 个来路点次中，有 108 个落到底栏。删竹或开天窗不能解决界面问题。')],
            '31 个位置是距离采样。没有给定移动速度或游戏帧率，不能把连续两个失败位置换算成持续秒数。'),
        '数据　framing_center.csv　·　framing_views.csv　　黄点代表受 HUD 遮挡。')

    def sweepchart():
        x=lambda a:54+(a-17.2)*60
        y=lambda a:385-a*85
        pieces=['<svg viewBox="0 0 737 460" style="width:100%;display:block"><rect width="737" height="460" rx="10" fill="#e8eee0"/>']
        for a in range(5):
            pieces.append(f'<path d="M54 {y(a)}H704" stroke="#c0cbbb"/><text x="39" y="{y(a)+5}" font-size="16" text-anchor="end" fill="#28584e">{a}</text>')
        for a in [17.2,20,22,24,26,28]:
            pieces.append(f'<text x="{x(a)}" y="415" text-anchor="middle" font-size="16" fill="#28584e">{a}</text>')
        for r in dataset('framing_search'):
            if r['pad_px']=='12' and r['valid']=='1':
                pieces.append(f'<rect x="{x(float(r["width_m"]))-5.5}" y="{y(float(r["lead_m"]))-3.9}" width="11" height="7.8" fill="#147669"/>')
        for w,l,name,col in [(24,2.2,'原组合','#b7472e'),(25.2,1.1,'候选','#c48329')]:
            px=x(w)
            py=y(l)
            pieces.append(f'<path d="M{px-78} {py-27}h45L{px} {py}" stroke="{col}" stroke-width="2" fill="none"/><circle cx="{px}" cy="{py}" r="8" fill="#fffdf4" stroke="{col}" stroke-width="4"/><text x="{px-84}" y="{py-20}" font-size="20" font-weight="bold" text-anchor="end" fill="{col}">{name}</text>')
        pieces.append('<text x="24" y="26" font-size="16" fill="#153737">前移量 m</text><text x="370" y="446" font-size="18" text-anchor="middle" fill="#153737">正交视宽 m</text></svg>')
        return ''.join(pieces)
    add('05　接近实验','H 约束　M 搜索','在一组可行参数里保留尽量大的角色',
        '先查画幅和界面，再查真实几何。绿格是留白 12 px 的屏幕可行域，金圈是按最窄视宽、最少前移选出的候选。',
        grid(sweepchart()+textcol(
            call('55 档宽度 × 41 档前移','宽 17.2 至 28.0 m，步长 0.2 m。前移 0 至 4.0 m，步长 0.1 m。每档留白共试 2,255 组。'),
            table(['留白','可行组合','宽 / 前移 m'],[['0 px','258','24.4 / 1.1'],['12 px','159','25.2 / 1.1'],['24 px','79','26.0 / 1.1']],'tight'),
            paragraph('每组在 31 个位置检查四套九点。留白同时缩小画幅、扩张 HUD。上表是采样网格里的选择。','note')
        ),'','style="grid-template-columns:760px 1fr"')+
        strip('<strong>代价</strong>　候选的人物探针纵跨从原组合 49.78 降到 47.41 px。若客户端对角色尺寸另有要求，应重算可行域。'),
        '数据　framing_search.csv　·　framing_choices.csv　　留白值为敏感性试验，未按玩家能力校准。')

    add('05　接近实验','M 复核','同一候选在透视镜头仍会失败',
        '用 Blender 对两种方案复测 5 个视角、3 个横向偏移和 31 个距离位置。每种方案每个视角共 3,348 点次。',
        grid(textcol(motion('fit_fork','候选到达路口','正交 0°　·　25.2 / 1.1 m'),
              paragraph('蓝绿点代表最终清晰。额外要求 12 px 留白后，正交 0° 与 45° 的候选仍全部满足。','note'))+
             textcol(table(['镜头','原组合','候选','候选另留 12 px'],[
             ['正交 0°',3024,3348,3348],['正交 45°',3348,3348,3348],
             ['正交 90°',2511,2511,2511],['正交 180°',2325,2325,2325],
             ['透视 0°',2601,3186,3114]],'tight'),
             paragraph('侧向与背向时，门牌被门楼挡住。透视下候选来路仍有 162 点进入 HUD。由正交机位得出的可行域不能直接移用。')))+
        strip('候选适用于这条路的指定区间。其他镜头分别测量，必要时做侧向地标、界面重排或额外构图方案。'),
        '数据　framing_summary.csv　·　framing_views.csv　·　横移为 −0.33、0、+0.33 m。')

    # 18–24. Occlusion and combat.
    # Four-way reinforcement. A clipped image remains at its own pixel scale.
    cshots=dataset('compass_shots')
    csums=dataset('compass_summary')
    def cshot(key,title,caption,targets,center=(720,405)):
        left,top=center[0]-326,center[1]-166
        cols={'clear':'#5affcf','solid':'#ff614a','actor':'#ffa1ff','hud':'#ffdc5e','back':'#9fafff'}
        overlay=[f'<svg viewBox="{left} {top} 652 332">']
        for r in cshots:
            name='_'.join([r['kind'],r['site'],r['yaw']])+('_P' if r['projection']=='P' else '')
            if name!=key or r['state']=='clip' or r['target'] not in targets:
                continue
            x,y=r['u'],r['v']
            f=cols[r['state']]
            overlay.append(f'<circle cx="{x}" cy="{y}" r="3.45" fill="{f}" stroke="#12232c" stroke-width="1.3"/>')
            if r['add_blocker'] and not (r['original_blocker'] or int(r['moving_actor']) or r['ui']):
                overlay.append(f'<circle cx="{x}" cy="{y}" r="7.4" fill="none" stroke="#fff" stroke-width="1.9"/>')
        overlay.append('</svg>')
        return photo(key,title,caption,''.join(overlay),f'height:332px;object-fit:none;object-position:-{left}px -{top}px','compass')
    add('05　四向地标','M 补偿线索','从门背面，也能认出通往北门的路吗',
        '将门牌的圆形纹章移到两侧石墩顶面，另保留原牌。这里和后面四页取原始镜头的局部。完整原图见验收台“四向地标”。',
        duo(cshot('base_X0_180','反向 180°　原牌','原牌 0 / 9',['sun'],(720,420)),
            cshot('pair_X0_180','同一镜头　双墩','左右标记各 9 / 9',['west','east'],(720,420)),
            [call('重新定义可以替代的提示','原牌朝南，转到门后看不清。用相同纹章提示方向，门是否已开仍由门闩和任务状态说明。'),
             call('把四个方向放进同一测试','从南、东、北、西距路口 1.5 米内各取六站。加中心一次，共 25 个独立位置。每站旋转八个方向。')],
            '同一机位至少一枚纹章或门牌的九点都清晰，才计为有完整线索。它只说明几何可见，仍需验证玩家是否认得。'),
        '数据　compass_views.csv　·　正交 48° 俯角，水平视宽 25.2 m。红点为实体遮挡，绿点为清晰。')

    add('05　四向地标','M 移动角色','忘记移动角色，地上标记的成绩会偏高',
        '沿北臂回到离中心 1 米的位置。把角色的网格和脚圈移动到对应站位，检验实体对其他目标的遮挡。',
        duo(cshot('paving_N4_0','正向 0°　路面纹章','九点里有五点被角色挡住',['paving'],(720,440)),
            cshot('pair_N4_0','正向 0°　路肩纹章','两枚各有九点清晰',['west','east'],(720,440)),
            [call('紫点表示只被人物遮挡','同一机位原门牌仍可见。要判断铺地方案还能救回多少机位，需要比较所有角度。'),
             call('统一分母才能比较','200 个正交机位中，忽略角色时铺地组 175 处有完整线索。加入角色后剩 155 处。原牌单独为 75 处。')],
            '这里仅平移同一个站立姿势。队友、敌人、装备高度、转身和动画造成的遮挡还未覆盖。'),
        '数据　compass_summary.csv 的 fit / O　·　比较 full 与 without_actor。')

    add('05　四向地标','M 屋脊','越高的地标，越可能成为另一方向的前景',
        '在门脊上固定水平纹章。原牌和屋脊组合在标准正交组里 200 处全都有线索，但人物新增了遮挡。',
        duo(cshot('crown_X0_180','路口中心　X0','人物 9 / 9，屋脊 9 / 9',['walker','crown'],(720,410)),
            cshot('crown_N6_180','沿北臂移 1.5 m　N6','人物 6 / 9，屋脊 9 / 9',['walker','crown'],(720,398)),
            [call('细白圈表示新增损失','两台相机都是反向 180°。仅仅向北移动，屋脊结构就挡住人物三点，全部发生在右图。'),
             call('为不能牺牲的目标记账','切换到标准透视组后，合计新增损失为人物 6 点、墩间地面 35 点。不能用路标的高覆盖抵扣。')],
            '每个点次只算基准清晰、改动后消失的那一次。已经被门楼挡住的部分不再扣一次。'),
        '数据　compass_shots.csv　·　compass_views.csv 的 walker_lost、neck_lost。')

    add('05　四向地标','M 左右差异','对称的做法，会得到不对称的结果',
        '西墩和东墩的标记高度、半径与材质相同。查看东侧竹林在不同方位上与标记的重叠。',
        duo(cshot('pair_X0_90','侧向 90°　双墩','两枚各 9 / 9',['east','west']),
            cshot('pair_X0_135','转到 135°　双墩','西 9 / 9，东 3 / 9',['east','west']),
            [call('六个点被竹叶挡住','东墩在画面下半。135° 时，25 个正交站位上都只剩三点。平移视图没有改变平行射线方向。'),
             call('两种判定有不同答案','标准正交组，至少一处完整为 200 / 200。若要求两枚路肩纹章同时完整，结果为 175 / 200。')],
            '只需一个方向线索时可以互相补位。若门宽、阵营或入口边界靠两件物体共同表达，就应逐件校验。'),
        '数据　compass_views.csv 与 compass_shots.csv　·　东、西为世界方向。')

    add('05　四向地标','M 交战复核','标记多抬高十厘米，会挡住危险边缘吗',
        '同一反向透视机位。圆周按 32 点抽样。白圈标出基准清晰、被新件拦下的位置。红点还包括原来就有的遮挡。',
        duo(cshot('pair_X0_180_P','双墩　高出 10.5 cm','危险边 24 / 32',['ring'],(810,425)),
            cshot('thin_X0_180_P','单西墩　高出 0.5 cm','危险边 25 / 32',['ring'],(810,425)),
            [call('先分离数量与厚度','单独保留原厚度的西墩，与双墩各有 14 个危险点次新增损失。东墩单独为零。'),
             call('再降低同一枚西墩标记','保持半径和位置，只降低厚度。标准透视组新增危险损失归零。原石墩仍有遮挡，当前帧七点不可见。')],
            '角度变化时，一次只少一个点也值得回看。探针记录的是几何边界，无法说明玩家是否能成功回避。'),
        '数据　compass_summary.csv 中 fit / P 的 west、east、pair 与 thin。')

    def cscore(profile,proj,name):
        return next((r['full'] for r in csums if r['profile']==profile and r['projection']==proj and r['kind']==name),'待测')
    add('05　四向地标','M 复查　H 评审','给候选换一组没见过的机位',
        '表中为有完整线索的机位数。复查采用半档偏航、每条支路六个新距离和两种俯角。同一投影的两组复查只改变俯角。',
        table(['相机组','分母','原牌','铺地','屋脊','双墩','西贴面'],[
            [label,den]+[cscore(cfg,proj,k) for k in ('base','paving','crown','pair','thin')]
            for label,cfg,proj,den in [('标准 48°　正交','fit','O','200'),('标准 48°　透视','fit','P','200'),
            ('复查 38°　正交','tilt38','O','192'),('复查 58°　正交','tilt58','O','192'),
            ('复查 38°　透视','tilt38','P','192'),('复查 58°　透视','tilt58','P','192')]
        ],'tight')+
        pairnotes(call('先追最集中的失败区','西贴面在 38° 透视中缺少完整线索的 37 处，有 24 处被 157.5° 的门楼挡住，另 13 处被竹叶挡住。'),
                  call('保留拍摄条件','屋脊在复查组表现良好，标准组却有新增人物遮挡。没有一个方案可以靠单列第一自动获批。'))+
        strip('候选经过前一轮反馈才形成。复查组只检验采样外的角度，不代表玩家表现或所有连续机位。'),
        '数据　compass_summary.csv　·　compass_failures.csv　·　九点全见只是一项刻意严格的样例条件。')

    add('05　旋转采样','M 角度分辨率','八个方向全部通过，中间仍有缺口',
        '场景固定，角色站在路口中心。对门牌加西墩贴面做 1° 步进的正交旋转。黑点是以 0° 为起点、间隔 45° 的八个机位。',
        fig('yawband',488)+strip('48° 俯角的 11 个失败方向仍能看到 7 或 8 点。38° 俯角则有 36 个整数方向同时失去两枚标记。'),
        '数据　yaw_sweep.csv　·　yaw_intervals.csv　·　色带按偏航排列。1° 是参考分辨率，未证明连续角度全部可见。')

    add('05　旋转采样','M 漏报率　H 编辑器策略','相同的采样间隔，换个起点也能改变答案',
        '九个站位、两种投影和三个俯角共有 54 组。其中 28 组在逐度检查时出现过缺口。只对这 28 组统计漏报。',
        grid(textcol(
            table(['间隔','每圈机位','漏报 / 分组及起点'],[
              ['45°','8','349 / 1,260'],['30°','12','199 / 840'],['15°','24','58 / 420'],
              ['10°','36','17 / 280'],['5°','72','3 / 140'],['2°','180','1 / 56'],['1°','360','0 / 28']
            ],'tight'),
            paragraph('间隔为 k°，取起点 0 至 k−1°。分母是 28 组乘 k 个起点。1° 一行与参考组相同，按定义为零。','note')
        )+textcol(
            call('怎样才是一次漏报','参考组有一个或多个方向未看全，稀疏采样却全部看全。表格不统计漏掉多少区间，更不代表玩家出错概率。'),
            call('窄区间尤其容易漏掉','北 1.5 米站的标准透视组仅在 184° 和 186° 失点。每两度检查一次，若从奇数度开始，两处都会漏。'),
            call('插件应该把未采样处留白','巡检记录起点、间隔、方向与覆盖范围。关键事件和高风险方位加密。即使粗扫全绿，也要在间隙做错位复查。')
        ))+strip('在验收台“逐度扫描”选择站位，改变起点和间隔，点击色带查看门楼、竹叶、界面和原牌背向的影响。'),
        '数据　yaw_summary.csv　·　yaw_sampling.csv　·　各起点共享同一批参考视图，不能视为独立玩家或独立试验。')

    add('06　遮挡与战斗','M 目标分组','看清角色以后，危险还在棚下',
        '把局部剖切限定为可以隐藏的棚面。K 只保护角色，Q 另为危险区域保留独立的屏幕窗口。',
        grid(photo('C_O0','C　遮棚','人物 0/9')+
             photo('K_O0','K　角色开孔','人物 9/9')+
             photo('Q_O0','Q　双窗口','人物 9/9'),'three')+
        '<div style="height:20px"></div>'+
        grid(table(['对象','C','K','Q'],[['角色九点',0,9,9],['危险面九点',0,0,9],['预警边界 32 点',0,0,32]],'tight')+
             textcol(call('不能只向角色中心打一条射线','角色、危险边、前方落脚面、门牌和拾取各自有不同的任务。切掉棚面以后还要查下一层阻挡。'),
             paragraph('局部窗口使用透明材质模拟。可走、选取和 AI 感知仍由各自规则决定。','note')))+
        strip('限制可隐藏分组，保留支撑结构与必要轮廓。双窗口只是对照方案，未经动态过渡和引擎性能验证。'),
        '数据　visibility.csv　·　ring_boundary.csv　　相关公开示例与战斗层级参考','U12 D4V')

    add('06　遮挡与战斗','M 预警边缘','开了第二个窗口，背面仍有缺口',
        '用 32 条射线沿半径 0.84 m 的预警边界取样。每个符号只代表一个方向，图中各环按地面方位对齐。',
        fig('boundary',480)+strip('Q 正向 32/32，斜向损失 1 点，背向损失 9 点。把摄像机遮蔽、角色自身和石块的影响拆开登记。'),
        '数据　ring_rays.csv　·　5 版本 × 4 镜头 × 9 个半径时刻 × 32 点，共 5,760 条射线。')

    add('06　遮挡与战斗','H 合成时序　M 数值','看清边界还要对齐生效时刻',
        '把游戏逻辑、视觉半径与显示优先级分成三条记录。下方是原创的 30 Hz 合成序列，静态可见性来自正向实测。',
        grid(box('0–11　预警','预告即将发生的危险。检测边线、人物与退路是否同时可读。')+
             box('12–19　生效','伤害半径从 0.46 m 起，每步增加 0.06 m。逐步比较画面和伤害。','cream')+
             box('20–29　余波','逻辑伤害结束，允许提高战利品提示。反查视觉是否仍像有效范围。'),'three')+
        '<div style="height:22px"></div>'+
        table(['轨道','生效期间缺失','结束后残留','优先级错误','平均面积交并比'],[
            ['Q　同步','0 步','0 步','0 步','1.000'],
            ['Q　视觉慢 3 步','3 步','3 步','0 步','0.362'],
            ['Q　过早提示拾取','0 步','0 步','11 步','1.000'],
            ['K　仅角色开孔','0 步','0 步','0 步','1.000']],'tight')+
        strip('<strong>为什么最后一行仍失败</strong>　K 的几何范围和时序可以完全对齐，但预警与生效的 20 步里，危险面一直被挡。'),
        '数据　combat_track.csv　·　combat_summary.csv　　交并比按同心圆面积计算，没有模拟真实技能。','D4V S7')

    add('06　遮挡与战斗','M 穿门','救回了人物，也切掉了提示',
        '角色走到门后，跟随相机视宽 17.2 m。R 允许在人物附近剖切门楼和徽记。对比同一站位，同步记录代价。',
        duo(photo('B_Walk12','B　实心门楼','人物 0/9　·　门牌 9/9'),
            photo('R_Walk12','R　局部剖切','人物 9/9　·　门牌 3/9'),
            [call('不要奖励被自己切掉的标识','如果目标本身属于被切掉的组，射线看似畅通也要改记为 masked。这里有六个门牌点被剖切。'),
             call('给转向留下线索','可在不消失的门柱上加方向信息，或在过门后改用下一处地标。保留返回方向与楼层提示。')],
            '高亮轮廓、局部半透明、开洞和楼层切换各有适用范围。方案切换要复测阴影、输入和跨屏一致性。'),
        '数据　follow_samples.csv　·　Walk12，站 12，角色地面位置 (0, 8.5)。')

    add('06　遮挡与战斗','M 二次阻挡','同一扇门，从侧面看又会失效',
        '在门后把相机旋转 90°。R 只准剖切门楼组，S 加入竹叶和幡旗。沿同一射线检查首层后面的对象。',
        duo(photo('R_Walk12Yaw','R　只切门楼','角色 2/9'),
            photo('S_Walk12Yaw','S　再处理竹叶与幡旗','角色 9/9'),
            [call('先查第二个命中物','B 原始侧看为 1/9，R 仅恢复一个点。余下七条受阻射线都指向竹子。'),
             call('再决定该隐藏谁','S 恢复角色。该镜头仍看不清朝南门牌，不能靠扩大人物窗口代替方向提示。')],
            '工程上停止于第一个阻挡的多重检测无法一次返回后方所有实体。只对明确获准跳过的部件继续追踪。'),
        '数据　Walk12Yaw　·　实际引擎查询语义见 Epic 多重检测说明。','U3')

    add('06　遮挡与战斗','M 支路复访','主路通过后，再走到支路尽头',
        '把镜头转向来路。S 的规则到建筑屋盖就停止，T 再允许茶铺与小祠所属组在局部窗口内被隐藏。',
        duo(photo('S_Walk19','S　茶铺屋盖','角色 0/9'),
            photo('T_Walk19','T　限定建筑组剖切','角色 9/9'),
            [call('西祠有同类问题','西侧站位 16 从 S 的 3/9 恢复到 T 的 9/9。保留屋顶外缘和建筑身份，让玩家知道自己站在哪里。'),
             call('室内切层还需检查附属物','实机需逐项复查挂件、植被、贴花、光源、阴影和交互代理。避开全局关掉建筑的做法。')],
            'T 是看过 S 的失败样本后增加的修正。它对已知失败集的良好表现不等于在其他关卡同样有效。'),
        '数据　Walk16　·　Walk19　　将官方补丁中的楼层与分屏问题改造成测试用例。','B4 B5')

    add('06　遮挡与战斗','M 多角度复测','有多少机位连一个人物探针也看不到',
        '左图是基础跟随组。另把偏航错开 22.5°，更换俯角和横向偏移，在右侧压力组查漏。',
        grid(fig('heat',540)+textcol(
             big('76 → 10 → 0','B / S / T 各 960 个压力机位，人物九点全部受阻的机位数。'),
             table(['版','清晰 / 8,640'],[['B','7,166'],['S','8,436'],['T','8,634']],'tight'),
             paragraph('T 仍有 6 点受挡。桥梁木件涉及 4 个机位，宝箱涉及 2 个机位。即使未丢光九点，也要检查脚点、攻击和拾取。','note')
        ),'heroWide'),
        '数据　stress_views.csv　·　每版 20 个站位 × 8 个偏航 × 2 个俯角 × 3 个偏移。')

    # Compare an actual render to geometric, pixel-centre body/foot coverage at the same radius.
    with (dry/'silhouette_masks.json').open(encoding='utf-8') as f:
        bodymask=json.load(f)['K_O0']
    def bodyplate(cm,caption):
        x,y=bodymask['center']
        radius=bodymask['ppm']*cm*.01
        path='aperture/K_O0_047.png' if cm==47 else 'views/K_O0.png'
        frame=f'viewBox="{x-63} {y-63} 126 126" style="width:100%;display:block;border-radius:8px;background:#132f32"'
        crop=f'<svg {frame}><image width="1440" height="810" href="../{path}" style="image-rendering:pixelated"/></svg>'
        ink=['#ae574b','#70eed2','#ac5749','#ffcd65']
        shape=[f'<svg {frame}>']
        parts=[[] for _ in range(4)]
        for j,l,h,part,state in bodymask['runs']:
            prev=-1
            a=l
            for i in range(l,h+2):
                visible=state==0 or (state==1 and (i+.5-x)**2+(j+.5-y)**2<radius**2)
                k=2*part+int(visible) if i<=h else -1
                if k!=prev:
                    if prev>=0:
                        parts[prev].append(f'M{a} {j}h{i-a}v1H{a}z')
                    a=i
                    prev=k
        for col,commands in zip(ink,parts):
            shape.append(f'<path fill="{col}" d="{"".join(commands)}"/>')
        shape.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="none" stroke="#fffde9" stroke-width=".8" stroke-dasharray="2 2"/>')
        for a,b in bodymask['samples']:
            shape.append(f'<circle cx="{a}" cy="{b}" r="1.72" stroke="#102629" stroke-width=".77" fill="#fffceb"/>')
        shape.append('</svg>')
        return ('<figure><div style="display:grid;grid-template-columns:1fr 1fr;gap:7px">'+crop+''.join(shape)+
                f'</div><figcaption><b>半径 {cm} cm</b><span>{caption}</span></figcaption></figure>')
    add('06　遮挡与战斗','M 轮廓测量','同样看见九点，脚圈却只剩一小段',
        '每组左边为实渲局部，右边为几何分类。青色是可见本体，金色是可见脚圈，暗红是受挡部分。白点表示九个探针。',
        duo(bodyplate(47,'本体 1,362 / 2,170　脚圈 5 / 310'),
            bodyplate(94,'本体 2,170 / 2,170　脚圈 218 / 310'),
            [call('小孔的九点全见，只覆盖部分轮廓','47 cm 时，约 62.76% 的人物本体像素中心可见。增大到 94 cm，可见本体增加 808 点。这 808 处的实际 RGB 值全部发生变化。'),
             call('人物完整，仍要独立测脚圈','按 1 cm 步长扫描，九点、本体和脚圈首次全见分别在 47、78、100 cm。偏航换为 45° 后，本体首次全见改为 83 cm。')],
            '孔径以角色深度处的投影换算。计数基于每像素中心一条射线，不能替代抗锯齿后的最终成像。打开验收台“人物轮廓”拖动半径。'),
        '数据　silhouette.csv　·　aperture_curve.csv　·　aperture_pixels.csv　　47 和 94 cm 实渲，其他孔径只做几何复核。')
    contrast={(r['frame'],r['offset']):r for r in dataset('silhouette_contrast')}
    nominal={r['view']:r for r in dataset('silhouette')}
    def edge_row(id,label):
        m=contrast[id,'2']
        n=nominal[id]
        return [label,n['nine']+' / 9',f'{int(n["body_visible"]):,} / {int(n["body"]):,}',m['pairs'],
                f'{float(m["median_abs_y"]):.4f}',f'{float(m["median_abs_red_minus_blue"]):.4f}']
    add('07　艺术引导','M 轮廓对比','轮廓没有丢，亮度分离也可能下降',
        '沿可见本体的水平或垂直外缘，匹配间隔 3 像素的内外颜色。下表是线性亮度差与红减蓝差绝对值的中位数。',
        table(['视图','探针','可见本体 / 总计','可用像素对','|ΔY|','|Δ(R−B)|'],[
            edge_row('B_O0','B　无棚'),edge_row('K_O0','K　棚下开孔'),
            edge_row('F_O0','F　增加碎纹'),edge_row('B_Low','B　34°'),
            edge_row('B_Top','B　78°'),edge_row('S_Walk19','S　茶铺回望')
        ],'tight')+
        pairnotes(call('同样的 2,170 个本体像素中心','B 和 K 的可见本体相同，但 K 仍有棚影，轮廓亮度分离变小。F 加入碎纹后局部亮度差变大，地面噪声也同时上升。'),
                  call('九点全挡，仍可能看见一部分','茶铺回望还有 808 个本体像素中心露出。轮廓越少，可配对的样本往往越少。不要把残留边缘的高对比度当成整个角色清晰。'))+
        strip('先看可见范围，再看色差并标出取样尺度。只读轮廓颜色无法判断操作准确度，稀疏探针同样不能证明人物完全消失。'),
        '数据　silhouette_contrast.csv　·　另测间隔 1 与 7 像素。色差是局部读数，未做感知标定。')

    # G. Color, local edge density and environmental storytelling.
    proxy=dataset('art_proxy')
    windows=dataset('art_windows')
    edges=dataset('art_edges')
    def portion(k,r=37):
        return next((f'{100*float(t["gate_fraction"]):.1f}%' for t in proxy if t['variant']==k and int(t['r_px'])==r),'待测')
    def colorlayer(k):
        return draw([],windows=[r for r in windows if r['variant']==k and r['r_px']=='37'])
    def noisecol(k,name):
        return next((f'{float(t["mean_edge"]):.4f}' for t in edges if t['variant']==k and t['roi']==name),'待测')
    def noisy(k):
        return draw([],edges=[r for r in edges if r['variant']==k])
    add('07　艺术引导','M 局部颜色代理','门楼本身很亮，为什么还要检查旁边',
        'G 版在 B 的基础上加回六组完整灯具。圆圈标识七个固定投影窗。改变窗半径，复核相对关系是否稳定。',
        grid(photo('G_O0','G 版　增设竞争灯组','门牌份额 '+portion('G'),colorlayer('G'))+
             photo('B_O0','B 版　保留基础照明','门牌份额 '+portion('B'),colorlayer('B')))+
        '<div style="height:16px"></div>'+
        grid(table(['半径','A 原始','G 灯组','B 基础'],[[f'{r} px',portion('A',r),portion('G',r),portion('B',r)] for r in [27,37,47]],'small')+
             paragraph('线性 RGB 中，每窗取亮度乘正的红蓝差，再取均值。门牌窗除以七窗总和。该局部统计不含视线或行为数据。','pairtext')),
        '数据　art_windows.csv　·　art_proxy.csv　　灯组改变轮廓、发光和局部照明，不能当纯光照试验。')

    add('07　艺术引导','M 局部边缘代理','把碎纹放回地面，在哪一段最明显',
        'F 只加碎纹。白框是入口、广场和落脚区的固定矩形。比较线性亮度的水平与垂直相邻像素绝对差均值。',
        grid(photo('F_O0','F　碎纹版','固定地面窗',noisy('F'))+
             photo('B_O0','B　基础版','固定地面窗',noisy('B')))+
        '<div style="height:16px"></div>'+
        grid(table(['局部窗口','入口','广场','落脚区'],[[k]+[noisecol(k,t) for t in ('entry','court','foot')] for k in ('F','B')],'small')+
             paragraph('高频差异也可能来自石缝、阴影、抗锯齿或采样噪声。逐窗检查，不用一个整屏阈值把地面磨平。','pairtext')),
        '数据　art_edges.csv　·　清晰度、辨认时间和误点率仍须用任务实测。')

    add('07　艺术引导','H 状态与叙事','同一片空地，在不同阶段交给不同信息',
        '先决定正在发生的行动，再指定形状、位置、光色和持续时间。保留至少一种不依赖色相的编码方式。',
        table(['阶段','优先读取','空间与形状','有意降低竞争'],[
           ['接近','主去向','门台上抬，屋脊越过竹梢，路面连续','两侧与正门同形同色的光源'],
           ['选择','分支用途','木桥短且窄，茶铺有横檐和卸货区','广场中部的碎边和高光'],
           ['遭遇','危险与退路','危险边带内齿，角色使用脚圈和帽檐','永久路标、战利品与背景动效'],
           ['调查','可交互物','靠近才显出箱扣和文字，明确可点面','已打开的箱子与过期标记'],
           ['复访','剧情变化','门闩、废弃物与修缮痕迹随状态改变','已完成任务的反复提示']
        ],'giant')+
        strip('<strong>用活动解释细节</strong>　给茶铺搬运带加短擦痕，在台阶边角留苔，保留中央磨平的低频面。先问谁经过、谁维护，再决定多脏。'),
        '设计迁移　战斗优先级、材质叙事、色觉与任务提示。','D4V X2 B11 B12')

    add('08　楼层与地图','M 有向图','三个对象在同一 XY，路线仍然独立',
        '茶铺前场、楼台、地窖分别位于 0、+3.6、−2.6 m。锚点与楼层联合定位。只有显式边能跨楼层。',
        fig('floors',505)+strip('全图包含 6 个锚点。门、楼梯和钥匙组成 8 个状态，每个状态检查 36 个有向起终点。离线网页与 Python 互核了 288 项。'),
        '数据　floor_combinations.csv　·　楼层为独立逻辑图，未另外建造可漫游三维室内。','S3 S11')

    add('08　楼层与地图','M 图条件　H 实机检查','房间发生变化，地图和输入也要更新',
        '把图标状态、可走路线、传送落点和相机切层分开记录。检查门两侧、不同玩家和读档后的第一帧。',
        checklist([
        ('01　锁门与高差','前门锁住时，持有钥匙也无法从前场直接进入地窖。已在室内的角色可以走开放的楼梯。'),
        ('02　单向落差','楼台能跳到前场落点，反向无法凭同一落差返回。对每条非对称边分别验证出发和落地。'),
        ('03　地图坐标','先旋转世界 XY 差向量，再缩放并翻转屏幕 Y。保留夹持前的原坐标和楼层。边缘箭头只表达方向。'),
        ('04　任务标记','茶铺可见不代表账本已发现。发现、领取、完成和退役分开记录，避免玩家加入后重复显示。'),
        ('05　输入仲裁','先看 UI 是否截获指针，再按楼层和对象状态排候选。选中了物件，距离仍可能不够。'),
        ('06　多视口恢复','不同楼层切换分屏、合屏和读档时，重建每个视口的剖切列表和淡出历史，检查屋顶附件。')
        ])+strip('地图例子在五档偏航各测八个锚点或远处目标。位置反算仅使用夹持前像素。真实分屏和存档需要 UE 验收。'),
        '数据　map_projection.csv　·　fade_timeline.csv　　回归依据见 Larian 官方补丁。','B4 B5 B11 B12')

    picks={(r['view'],r['agent'],r['site'],r['policy']):r for r in dataset('pointer_cases')}
    if not preview:
        assert len(picks)==1872
        assert picks['K_O0','scout','hero','solid']['pick']=='block.canopy'
        assert picks['K_O0','scout','hero','cut']['pick']=='hero'
        assert picks['Q_O0','scout','threat','cut']['avoid']=='disconnected'
    def clickframe(variant,site,title,note):
        row=picks.get((variant+'_O0','scout',site,'cut'))
        if not row:
            return photo(variant+'_O0',title,note)
        x,y=float(row['px']),float(row['py'])
        left,top=364,292
        radius=config['camera']['aperture_m' if site=='hero' else 'danger_radius_m']*1440/config['camera']['width']
        overlay=f'''<svg viewBox="{left} {top} 652 332">
        <g transform="translate({x} {y})" fill="none">
        <circle r="{radius}" stroke="#fff3bc" stroke-dasharray="5 4" stroke-width="2"/>
        <path d="M-24 0H-6M6 0H24M0 -24V-6M0 6V24" stroke="#173733" stroke-width="5"/>
        <path d="M-24 0H-6M6 0H24M0 -24V-6M0 6V24" stroke="#fff5b8" stroke-width="2"/>
        <circle r="3.5" stroke="#183534" stroke-width="1.5" fill="#fff4c2"/>
        </g></svg>'''
        return photo(variant+'_O0',title,note,overlay,f'height:332px;object-fit:none;object-position:-{left}px -{top}px')
    add('08　点选与行动','M 指针代理','角色脚下的地面，谁来接收点击',
        '十字线是屏幕输入，虚线是指定开孔。用简化点选体重建射线命中顺序，另从 Blender 读回同一目标的可见性。',
        duo(clickframe('K','hero','K　人物中心','悬棚 → 人物'),
            clickframe('Q','threat','Q　预警中心','悬棚 → 广场'),
            [call('光学开孔不改变点选策略','两种策略都能看见人物 9 / 9 点。若棚始终拦截，十字线点中棚。只允许穿过当前孔时，输入才抵达人物。'),
             call('面向行动的落点还要检验风险','点选预警中心，地面目标落到 (−1.9, 1.1) 米。侦察员普通路线长 3.6 米。以危险半径加角色半径排除地面后，该处不能作为安全终点。')],
            '打开 Results/Picking.html，切换“棚顶点选”和“避开预警环”。普通点击可自由重算射线，无同位实测时不补填 V。'),
        '数据　pointer_cases.csv　·　简化代理没有植被、粒子、屋瓦和逐像素透明。引擎权限与动作结果未知。')
    def pc(view,agent,site,desc,label):
        row=picks.get((view,agent,site,'cut'),{})
        def display(s):
            return f'{int(s)*.1:.1f} m' if s.isdecimal() else {'disconnected':'不通','invalid':'站不下'}.get(s,'—')
        return [view,desc,label,display(row.get('plain','')),display(row.get('avoid',''))]
    add('08　点选与行动','M 路径复测','同一个输入，换个体型再问一次',
        '门牌把任务指向门后出口。补给箱指向箱旁的取物位。输入像素、选中物件、行动位置和最终执行相互独立。',
        table(['视图','输入与角色','检查目标','普通路线','避险路线'],[
          pc('B_O0','scout','sun','门牌 · 侦察员','越过门楼，到达北出口'),
          pc('E_O0','scout','sun','门牌 · 侦察员','同一出口，加入不可见墙'),
          pc('B_O0','scout','chest','箱子 · 侦察员','走到补给箱旁边'),
          pc('B_O0','cart','chest','箱子 · 板车','相同地点，通行半径变大'),
          pc('B_O0','scout','island','孤岛箱 · 侦察员','能在岛上站立，缺少连边'),
          pc('B_O0','cart','pinch','两墩间 · 板车','绕开按 1.08 m 车体半径扩大的预警区')
        ],'tight')+
        pairnotes(call('1,872 组条件','18 个实渲机位组合 × 4 个通行体 × 13 个命名点 × 2 种棚顶策略。浏览器重算命中与路径，再和 Python 对照。'),
                  call('改用避险约束','26 组路线变长，165 组原来可走、现在没有安全路线。样本复用相机和场景，不能推算玩家遇险概率。'))+
        strip('从场中人物附近的 (0, −0.6) 米起步，以 0.1 米格四邻接求路。它与前面的南入口出发实验有不同的起点。'),
        '数据　pointer_cases.csv　·　普通距离和避险距离都指水平路程，不计转身、速度和动作时间。')

    add('09　生态变体','M 插口与候选','先保护路线，再允许生态改变',
        '晨雾、干季与雨季共享位置约束。植被、摆件和拾取分组抽取，地标由固定锚点提供。',
        grid(fig('placement',550)+textcol(
            big('384 份','3 套生态 × 每套 128 个种子。每份含 5 株、2 摆件、1 拾取和 1 地标。'),
            big('96 种','按槽位去重后的占位组合。'),
            big('382 种','包含具体资产键后得到的组合。没有因此增加同样数量的可走路线。'),
            paragraph('固定 m0，强制纳入 v2，排除 v0。河中拾取虽能站立，却不在入口可达区。','note')
        ),'hero'),
        '数据　candidate_mask.csv　·　seed_sweep.csv　·　pcg_assets.json　　计划为离线清单。','T2 T3 S10')

    add('09　生态变体','M 接缝断言　H 工具建议','每条接缝都要有身份与方向',
        '资产外轮廓可以超出局部底板，但通行开口、插口基准面和不可侵占区必须独立表达。',
        grid(textcol(
          call('位置和单位','在局部坐标记录插口朝向、宽度、楼层、手性与高度族。对齐时核单位、旋转与镜像，最后再解外观。'),
          call('闭环检查','三个高差 +1.2、+0.2、−1.4 m 可以闭合。把末项改成 −1.2 m，残差变为 +0.2 m。报告冲突边与累积残差。'),
          call('版本保存','保留模块族 ID 与每个插口的稳定 ID。模型替换后，用同一套兼容、路径与镜头检查回放。')
        )+textcol(
          table(['扰动','离线判定'],[['开口基准 3.30 m','相容'],['插口误差 1 mm','在容差内'],['插口误差 3 mm','拒绝'],['错误手性 / 楼层','拒绝'],['闭环残差 +0.20 m','拒绝']],'tight'),
          paragraph('示例容差为 2 mm，专门验证接受与拒绝两侧。没有据此推断商用项目的尺寸标准。','note'),
          paragraph('模块接边与叙事上的传送分开建模。故意制造不可能空间时，明确声明传送或重定位。','note')
        ))+strip('BG3 作者记录了墙件的挪动与换型，以及玻璃结构套件跨地点复用。换型先查接边与包围，移墙再查路线和镜头。'),
        '数据　contract.json　·　contract_tests.csv　　讲义与案例支持模块方法，数值另行设定。','D2G G2 S4 T9 B14 B15 B16')

    # Design evidence. All borrowed claims point to readable public text or a named preview.
    def triple(section,headline,subtitle,blocks,tip,label='D 开发资料　H 迁移'):
        add(section,label,headline,subtitle,grid(''.join(case(*b) for b in blocks),'three')+strip(tip),
            '卡片编号链接到公开资料。下方加粗段为本包的迁移建议。证据边界与章节见 Sources.csv。')
    triple('10　系列对读','暗黑破坏神　从场所组合到战斗读序',
           '不同年代解决的问题不同。早期提案、复刻兼容目标、固定视向和现代特效分级要分开读。',
           [('1994','原始提案','Condor 设想以城镇补给承接地下探索。随机房间、走廊和楼梯之间可放入完整的预制场所。提案当时仍是回合制。',
             '把需要复访的服务点和可随机的探索段分开，独立检查回程。','D1'),
            ('II　REMASTER','像素与实际高差','重制讲义讨论固定正交下沿视向微调、地砖和预设块接边。屏幕落点相同，世界高程仍可能矛盾。',
             '加入沿视线调整时，联动显示台阶高度、坡角与接缝残差。','D2G D2'),
            ('III / IV','层级随状态变化','三代摘要关联画风、相机和玩法。四代日志介绍前景、视差、主题层和过渡段，特效团队区分攻击危险与掉落。',
             '固定视向下可借前景围出行动区。旋转镜头必须另查反向遮挡。','D3 D4 D4V')],
           '暴风海岸可以用日志与偶遇逐步揭露。借鉴这种做法时，让快走者仍看得到出口，愿意停留的人能读出另一层故事。 '+link('D3I'))

    triple('10　系列对读','博德之门　地点从背景变成可反复进入的空间',
           '旧作制作流程揭示大量信息需要与底图同步。BG3 的城市案例进一步提出了多个入口、能力和同一目标的关系。',
           [('I / II','预渲染也有层次','早期回访提到底图分块和墙体裁分。二代复盘把概念、模型、灯光、剪裁与高度等地图、对象和脚本排成一条生产链。',
             '更改墙体时同步检查遮挡、可走、交互与剧情。留下可追踪的版本与对象 ID。','B1 B9'),
            ('III　CITY','入口比门更多','发售前城市更新介绍，原型曾用传送连接较小区域。团队提到能远望的钟楼，以及飞行、钻行或变形进入不同地点。',
             '把目的地和入口分离。若能从屋顶先到，核查任务是否错误依赖经过正门。','B13'),
            ('III　TEAM','建筑要经得起走查','作品署名区分布局、建筑转化、装饰和内外照明。作者访谈说明地形、基础光、距离、碰撞和相机先接受检验。',
             '携同关卡人员走一遍白盒，逐个确认交战、叙事和复访要求，再补小物。','B6 B7 B8 B10')],
           'B13 记录开发期方向，不证明发行版不存在加载。作品集只用于核对具体作者参与的区域与任务。','D / I / P　H 迁移')

    add('10　系列对读','D 补丁证据　H 实机回归','把 BG3 的故障记录变成可复现步骤',
        '补丁支持发生过何种用户可见的问题。具体根因、材质实现和关卡内部组织仍未知。',
        table(['记录','公开资料能支持的范围','在原创项目中复测'],[
            [link('B3'),'PS5 拉至远端进入俯瞰战术视角，可在直接控制与光标之间切换。','走到栏杆后拉远，切换控制再点同一处地面。记录命中层与实际目的地。'],
            [link('B4'),'关门周围旋转曾使当前房间看似不可进。楼层淡出后还可能残留植被。','在门里、门外、门线各转一圈，读出被切组、附属物与点击对象。'],
            [link('B5'),'不同楼层合屏或读档时曾有地面消失、环境淡出异常。','两人位于同 XY 不同层。合屏、拆屏、战术模式中途读档，核对各视口。'],
            [link('B11'),'色觉选项涉及轮廓、脚圈、阵营头像边框和地图图标。','同一友方或敌方在四个界面同步切换。去色后再检验形状和线型。'],
            [link('B12'),'分屏加入后曾有标记缺失或频繁刷新，部分隐藏宝藏调整为区域提示。','分别用未发现、已发现和已领取存档加入。检查信息粒度与去重键。']
        ],'tight')+
        strip('早期潜行说明还把视锥、光暗与高差联系起来。玩家看见敌人不能推出敌人已经发现玩家。 '+link('B2')),
        'GPC 2024 演讲摘要提到分屏、淡出与看穿效果，并未给出适用于本项目的公式。','B17')

    triple('10　系列对读','神界：原罪　同一块地承载多套规则',
           '公开工具文档可以证明编辑器提供哪些操作。它不能直接证明另一款游戏采用相同的内部实现。',
           [('I / II','地表能改变行动','开发者举例说明水、油、火、电与蒸汽可以参与组合。飞行和传送又能改变到达方式。',
             '保存普通走、可承伤走、免疫和特殊动作四类状态。危险不必一律标成不可走。','S0 S7'),
            ('II　AI GRID','可站与可达','公开文档区分求站立高度、坡度、从种子计算连通、动态对象占位。移动、视野、弹道及地表操作也能分离。',
             '保留无人可达的小岛反例。只有玩法明确提供传送或跳跃时才加跨区边。','S1 S2'),
            ('II　VISION','视线与感知','直线查询与含潜行的角色感知查询语义不同。某些感知查询还可能建立临时关系。落点可指定相机方向。',
             '离线评审使用只读快照。落地时同时确认角色位置和第一帧视向。','S8 S9 S3 S11')],
           '作者作品集另展示一套约 160 件、三档高度、两套顶边的地牢模块。该套资产的件数不能换算成整个项目的制作预算。 '+link('S4')+'　'+link('S5')+'　'+link('S6'))

    triple('10　系列对读','火炬之光　把节奏和生产方式分开',
           '空间可以承担过路或探索。生产上可以手摆、分块，也可以只从作者预设的候选点中挑选。',
           [('I　FORM','用轮廓分层','初代美术文章说明绘画感背景与更清楚的角色装备线条如何配合。二代还要让玩家读懂起伏地面是否能走。',
             '在竹墙与道路之间保留大面积转折，把高对比的小图形留给角色与关键目标。','T1 T2'),
            ('II　RHYTHM','过渡和展开','紧凑过路段和开放探索区承担不同节奏。示例中的河流可变，重要地标持续存在，外形和位置可以变化。',
             '固定地标身份与入口条件。让进入方向、时间和生态变化承担新鲜感。','T8 T9'),
            ('II　CHUNKS','接缝和孤岛','户外模板对三边接缝有要求。教程提醒走查碰撞，避免刷出不可达掉落。规则集暴露地块宽高和相机参数。',
             '四向相连的十字路口保护四边。相机角度字段并不能证明玩家能自由旋转。','T3 T4 T5')],
           '三代产品页还说明堡垒可装修并提供升级功能。迁移后增加一项检查，玩家改摆后服务点能否继续到达。 '+link('T6'))

    triple('10　系列对读','哪些部分值得随机，哪些需要稳定',
           '从重复游玩、程序化世界和预渲染环境各取一项可检验的决定。三个项目解决的制作成本不同。',
           [('HADES','先看变化值不值','设计师回顾，随机障碍和陷阱曾带来高成本。美术总监访谈谈及早期色彩脚本。官方更新给过渡房专用预览图标。',
             '等时比较手工房间加战斗变化，与随机障碍加可通行复测。记录净新增的选择。','H1 H3 H2'),
            ('PATH OF EXILE','房间图还需落地','演讲字幕谈到连接轮廓、户外路径、房间图与生成失败。Heist 更新预览还单独调整主路门数和支路奖励。',
             '给关键路线同时记录步程、强制停顿和可选收益。保留首次失败种子。','X1 X2 X3'),
            ('PILLARS OF ETERNITY','按游玩视窗校验','初代日志明确固定无透视画面。二代以总部场景展示白盒、地墙、大件、基础光和回引擎检查。',
             '大地图负责方向关系，局部镜头负责实际能读到的线索。按未知问题决定概念与白盒的先后。','P1 P2')],
           'X1 只核读公开英文字幕索引，未观看完整视频。Hades 的案例也不意味着关卡完全没有随机性。','D / I　H 迁移')

    add('10　系列对读','V 画面观察　H 实验命题','从公开画面只提取能看见的关系',
        '核看了八幅公开预览。这里仅保留原创文字和链接。缩略图不能用于反推相机矩阵、碰撞尺寸、精确色值或操作时长。',
        table(['作品与画面','可观察到的空间线索','如何把观察改成检验'],[
           ['暗黑 IV　'+link('VD1')+' '+link('VD2'),'雪地里的暖火斑和角落界面。地牢暗廊中，部分人物外缘亮于地面。','去掉瞬时技能效果，再看路标。分别关闭轮廓和地面亮度变化。'],
           ['BG3　'+link('VB1')+' '+link('VB2'),'横梁斜切近景，梁上梁下有不同色标。海滩画面的水沟隔开岩台。','拆开同 XY 的上层、下层和目标地面，检查光标当前选中了哪一层。'],
           ['DOS2　'+link('VS1')+' '+link('VS2'),'门口叠着局部蓝色覆盖。木栈道、木桶和明火靠近平台连接处。','切换地表、云、感知和选取，验证“能走但危险”是否可以表达。'],
           ['火炬 II　'+link('VT1')+' '+link('VT2'),'塔楼与大石之间露出斜向草径，另一幅亮草地向木桥收窄，旗与地表有色差。','去色、去旗、去战斗特效再试，检查桥口本身能否表达收窄。']
        ],'giant')+
        strip('画面来源与图名另见 VisualObservations.md 和 Sources.csv。所有公开提交的图片均来自本次原创建模或图解。'),
        'V 只记录静帧。动作机制、玩家意图和开发者的设计目标需另找证据。')

    # Implementation plan. Engine references plus hypotheses, never a claim of a UE run.
    add('11　插件设计','H 数据契约','从“这扇门看不清”追到一条可重放记录',
        '这些名称是本包建议的项目类型。保存稳定 ID、角色、视图、任务阶段和证据引用，再按失败原因定位。',
        table(['建议记录','必需字段举例','防止哪种混淆'],[
            ['场景 Scenario','WorldId、SchemaVersion、Units、AxisBasis、AgentProfiles、CameraPolicies','米和厘米，世界北向与画面朝向'],
            ['节点 Anchor','StableId、FloorId、ZoneId、Role、Facing、Samples、StatePredicate','楼上与楼下，同一门的门牌与门洞'],
            ['路径 RouteEdge','From、To、Direction、Kind、Capability、GateState、Clearance','直线距离与路径，单向跳落与可逆楼梯'],
            ['视图 ViewSample','ViewId、Frame、Rect、ViewProjection、Inverse、HUD、FloorId','编辑器预览、玩家视口、分屏与相机切换'],
            ['遮挡 OcclusionGroup','Members、CutPolicy、ClickPolicy、ShadowPolicy、SemanticLocks','剖切或轮廓变化与真实碰撞、射击权限'],
            ['生成 Placement','SlotId、Bounds、Seed、RecipeVersion、ManualOverride、Owner','固定锚点与派生实例，过期预览与可提交差异'],
            ['诊断 Diagnostic','Rule、Severity、Expected、Actual、Evidence、Repro、Revision','未知状态与已通过，视觉提醒与任务硬错误']
        ],'small')+
        strip('只在导入边界转换单位和坐标基。交换两个水平轴会改变手性，需复核法线、插口、三角绕序和地图北箭头。'),
        '实施文档　topdown-layout-contracts / references / UnrealEditor.md　·　JSON Schema 仅实现可运行的子集。')

    add('11　插件设计','D 接口　H 接线','拿到真实视图，再做屏幕判定',
        '先用中心点和四角验证视口坐标。截图、投影矩阵、约束画幅与 UI 必须对应同一玩家、同一时刻。',
        grid(textcol(
           call('编辑器视口','FEditorViewportClient::CalcSceneView 取得场景视图。记录约束矩形、投影、逆矩阵和视图源。'),
           call('玩家视口','ProjectWorldToScreen 可按玩家子视口返回。统一物理像素、DPI、黑边与分屏原点，避免坐标重复平移。'),
           call('反投影','DeprojectScreenToWorld 返回射线。用真实裁剪约定和有符号深度判断目标。不要直接移用 Blender 深度规则。')
        )+textcol(
           call('碰撞查询','多重检测在首个阻挡处停止。若遮挡物允许局部剖切，再按白名单重查下一层。保留首个物体及最终物体。'),
           call('材质与轮廓','策略模板展示了正交镜头和 M_Cutout 屋顶。换到透明瓦、随风植被、粒子与描边后，还要比对最终帧和目标遮罩。'),
           call('两人异层','按 ViewId 与 OccluderId 保存可见历史。读档、传送或切镜重置历史，防止一台相机改变另一台的房间。')
        ))+strip('此处是实施方案。Epic 页面覆盖 5.5 与 5.9，需按目标工程版本核对签名、模块依赖与渲染路径。'),
        'Epic 文档　相机、视图、反投影、碰撞与策略模板。','U1 U2 U3 U9 U12 U13 U14 U15 U16')

    add('11　插件设计','M 离线事务　H UE 交付','生成器先解释差异，再允许提交',
        '把候选过滤、设计师覆盖、提交与复测拆开。预览只能读取场景快照，提交前重查版本。',
        grid(textcol(
            table(['步骤','修订','可观察结果'],[
              ['初始 / 预演',0,'原快照保持不变'],
              ['注入中途失败',0,'不写入半份方案'],
              ['提交 / 重复提交',1,'空变化不增加撤销项'],
              ['撤销',2,'恢复原值，旧预览失效'],
              ['重做',3,'恢复已提交的方案'],
              ['撤销后另提案',5,'旧重做分支失效']
            ],'tight'),
            paragraph('左表是 Python 内存模型。验收台另用内存模拟选择、撤销、重做和分支。','note')
        )+textcol(
            call('先保护设计师的选择','固定、强制、禁用和自动生成分别存储。遇到冲突说明原因。河中箱子即使被强制也要返回不可达。'),
            call('建议的 UE 事务边界','在 FScopedTransaction 范围内，对需要保留原值的对象先调用 Modify，再写变更。失败要恢复值，重建派生实例和缓存。'),
            call('提交后回归','重算受影响的导航、地标、镜头和选择。撤销后比较稳定身份、对象值、实例归属及包保存状态。')
        ))+strip('在编辑器做可定位预览。把确定性契约放入 Data Validation。缺失关卡分区或导航仍在生成时，保留“未知”。'),
        '数据　transaction_trace.csv　·　contract_tests.csv　　UE 事务和插件尚未实机编译。','U4 U5 U6 U7 U8 U10 U11')

    add('12　交付与下一步','H 项目验收','下一次到实机，先重复这六件事',
        '只有真实引擎、输入设备和玩家结果，才能把离线提示校准成项目门槛。',
        checklist([
          ('01　回放真实相机','分别从编辑器、PIE、打包版本录下投影和截图。覆盖旋转、缩放、宽屏、分屏和切镜。'),
          ('02　沿能力测路径','将本例外形换成实际胶囊、角色高度、队形和根运动。查门槛与楼梯、跳落与返程。'),
          ('03　分通道查命中','记录地面选择、门、敌人、可拾取物与 UI 抢占。逐条查相机、角色感知、弹道和可交互范围。'),
          ('04　战斗中查可读性','记录预警、命中、生效结束和战利品显示。加入多人、粒子、烟、雾和曝光切换。'),
          ('05　压力测试和撤销','变化种子、切换数据层、重建导航与实例。保存、重载、撤销和重做后比对稳定标识及设计师覆盖。'),
          ('06　给玩家一个目标','不给方向提示，分别记录第一次越过哪条支路、耗时、回头、误点与失败原因。留出复访和熟悉度对照。')
        ])+strip('先处理永久卡关、错误交互和危险遗漏。缺少玩家依据的暖色占比、边缘密度与造型偏好只触发人工复核。'),
        '建议走查表　topdown-art-direction / references / JunctionReview.md　　上述实机与人测尚未进行。')

    add('12　交付与下一步','索引','三条进入研究包的路径',
        '完整解压后从根目录 README.md 进入。浏览器页面依赖相邻的图片与图解，无需联网。点击资料编号时才需要访问外部来源。',
        '<div class="output"><h3>01　看图与复核</h3><p>打开 Results/Lab.html，拖动分界，开关 HUD、探针和颜色窗口。先比较 A/B，再对照 B/C、B/E 和 K/Q。进 Results/Picking.html 点击实渲画面。</p></div>'+
        '<div class="output"><h3>02　按照任务选技能</h3><p>艺术走查选 topdown-art-direction。相机和投影选 topdown-camera-audit。楼层、接缝、生态、事务和 Unreal 方案选 topdown-layout-contracts。</p></div>'+
        '<div class="output"><h3>03　复跑和追溯</h3><p>Results/Mistford.blend 提供可编辑场景。data 保留原始点与汇总，各分组图像目录保留无损渲染。用 README 的独立目录命令复跑，来源和适用限制见 Sources.csv。</p></div>'+
        '<div class="output"><h3>适用范围</h3><p>原创研究夹具。未加载真实竹林关卡，未复刻商业游戏资产，未接入 UE，未开展玩家实验。所有参数、分数代理和响应策略都应在目标项目重新标定。</p></div>'+
        strip('<strong>结论</strong>　一扇亮门可以走不到。一个能穿过的棚可以挡住人物。一个清楚的人物旁边，仍可能藏着危险。'),
        'MISTFORD　/　Phase 12　·　完整来源、原创建模与复现步骤收录在同名研究包。',dark=True)

    compare=next((r for r in dataset('pixel_comparison') if r['variant']=='E'),None)
    if compare:
        replacement=f'逐像素核对 {int(compare["pixels"]):,} 个像素，有 {int(compare["changed_px"]):,} 个 RGB 值变化'
    else:
        assert preview
        replacement='数据待装配'
    body='\n'.join(pages).replace('__COUNT__',str(len(pages))).replace('__PIXEL__',replacement)
    css=(HOME/'assets'/'report.css').read_text(encoding='utf-8')
    target=folder/'report'
    target.mkdir(exist_ok=True,parents=True)
    html='<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8"><title>雾渡关 · 俯视关卡的三道检验</title><style>'+css+'</style></head><body>\n'+body+'\n</body></html>\n'
    (target/'Mistford.html').write_text(html,encoding='utf-8')
    print('REPORT_HTML',len(pages),'pages',len(html),'characters')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--results',type=Path,required=True)
    p.add_argument('--preview',action='store_true',help='Use labelled placeholders for missing renders. Never publish a preview.')
    args=p.parse_args()
    compose(args.results,args.preview)
