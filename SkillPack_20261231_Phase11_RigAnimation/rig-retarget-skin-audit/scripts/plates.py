"""Create plotted plates directly from scene telemetry. Requires Matplotlib and a CJK font."""
from pathlib import Path
import sys,json,csv,os
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib import font_manager
from audit import vector_area

font=os.environ.get('P11_CJK')
if not font:
    import tempfile
    from plot_font import chart_fonts
    temporary=tempfile.TemporaryDirectory(prefix='p11-font-')
    local=chart_fonts(temporary.name,Path(__file__).read_text(encoding='utf8'))
    for path in local: font_manager.fontManager.addfont(str(path))
    font='P11 Chart' if local else 'Noto Sans CJK JP'
font_manager.findfont(font,fallback_to_default=False)
mpl.rcParams.update({'font.family':font,'axes.unicode_minus':False,'pdf.fonttype':42,
                     'xtick.labelsize':10,'ytick.labelsize':10,'axes.labelsize':11})
INK='#172e39'; DIM='#496271'; QUIET='#8296a0'; PAPER='#f7f8f6'; BLUE='#275474'
TEAL='#007b75'; ORANGE='#bc571e'; RED='#af3e3a'; RULE='#cedbdc'; PALE='#e7efee'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def txt(f,x,y,s,size=13,c=INK,b=False,ha='left'):
    return f.text(x,y,s,color=c,fontsize=size,fontweight='bold' if b else 'normal',va='center',ha=ha)
def rule(f,y,x1=.048,x2=.952):
    f.add_artist(Line2D([x1,x2],[y,y],color=RULE,linewidth=1,transform=f.transFigure))
def page(num,kicker,title,sub):
    fig=plt.figure(figsize=(15.5,9.5),facecolor=PAPER)
    txt(fig,.048,.946,'MOSS  /  11      '+kicker,11,TEAL,True)
    txt(fig,.952,.946,'RIG   +   MOTION      /      %02d   —   04'%num,10,DIM,True,'right')
    txt(fig,.047,.874,title,26,INK,True)
    txt(fig,.048,.813,sub,12,DIM)
    rule(fig,.77)
    rule(fig,.076)
    txt(fig,.048,.042,'原创机械双足样本     /     Blender 4.3.2     ·     30 fps     ·     0–40 帧     ·     长度单位为米',10,DIM)
    txt(fig,.952,.042,'UE 5.9 仅核对文档，未接入引擎',10,DIM,False,'right')
    return fig
def panel(f,box):
    ax=f.add_axes(box)
    ax.set_facecolor(PAPER)
    for pos in ['top','right','left']: ax.spines[pos].set_visible(False)
    ax.spines['bottom'].set_color(RULE)
    ax.tick_params(axis='both',colors=DIM,length=0,pad=7)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color=RULE,linewidth=.7)
    return ax
def plot_pose(fig,box,t,tag,fidx):
    a=read(t/(tag+'.json'))
    with np.load(t/(tag+'_Walk_IP.npz')) as b:
        vertices=b['verts'][fidx*2]; joints=b['joints'][fidx*2]
    with np.load(t/(tag+'_rest.npz')) as b: tris=b['tri']
    ax=fig.add_axes(box)
    ax.set_aspect('equal'); ax.axis('off')
    def proj(v): return np.stack((.82*v[...,0]-.57236*v[...,1],v[...,2]),axis=-1)
    projected=proj(vertices)
    ax.add_collection(PolyCollection(projected[tris],facecolors='#dae3e3',edgecolors='none',antialiaseds=False,rasterized=True))
    ax.plot([-.54,.54],[0,0],color=RULE,lw=2)
    for r in ['thighR','shinR','footR','armR','foreR','pelvis','spine','head','thighL','shinL','footL','armL','foreL','root']:
        i=a['roles'].index(r); b=a['bones'][r]
        h=joints[i,:3,3]; e=h+joints[i,:3,1]*b['length']
        color=(TEAL if tag=='B' else ORANGE) if r.endswith('L') else BLUE if r.endswith('R') else INK
        v=proj(np.stack((h,e)))
        ax.plot(*v.T,color=color,lw=3.1,zorder=3,solid_capstyle='round')
        ax.scatter(*v.T,c='white',edgecolors=color,s=33,linewidths=1.4,zorder=4)
        if r=='root': ax.scatter([0],[0],marker='D',s=35,c=INK,zorder=5)
        if r.startswith('thigh'):
            h2=joints[a['roles'].index('pelvis'),:3,3]
            ax.plot(*proj(np.stack((h,h2))).T,color=QUIET,lw=1.2,ls='--')
    ax.set(xlim=(-.55,.55),ylim=(-.06,1.91))

def draw_all(d,out):
    t=d/'telemetry'; rep=d/'report'; j=read(rep/'audit.json')
    stats={r['asset']:r for r in j['native']}
    lab=read(t/'negative_lab.json')
    three=read(rep/'Three.json'); official=read(rep/'Khronos.json')
    out.mkdir(exist_ok=True,parents=True)
    with PdfPages(out/'Moss11_RigAudit_ZH.pdf',metadata={'Title':'Moss 11  骨架与动画复验','Author':'Moss-11 Lab'}) as pdf:
        def finish(fig,name):
            fig.savefig(out/(name+'.png'),dpi=110)
            pdf.savefig(fig,dpi=150)
            plt.close(fig)
        fig=page(1,'SKELETON     /     骨架映射','两套骨架，用同一组落脚目标',
                 '源架的实际动作先在 Blender 中求值。目标架沿用上身相对静止姿势的旋转，双腿按新长度重新求解。')
        for z,tag in enumerate('AB'):
            x=.043+.267*z
            plot_pose(fig,[x,.204,.253,.505],t,tag,8)
            txt(fig,x+.127,.711,'A   /   源架' if z==0 else 'B   /   目标架',14,ORANGE if z==0 else TEAL,True,'center')
            txt(fig,x+.127,.166,'0.400 + 0.380 m' if z==0 else '0.560 + 0.400 m',15,INK,True,'center')
            txt(fig,x+.127,.12,'左侧肢体用橙色标出' if z==0 else '左侧肢体用青色标出',10,DIM,False,'center')
        txt(fig,.61,.71,'逐骨对齐',15,INK,True)
        txt(fig,.61,.655,'14 个骨骼 ID 跨架固定，实际骨名全部不同。',12,DIM)
        txt(fig,.61,.612,'局部 +Y 从头指向尾，目标左大腿滚转 +17°。',12,DIM)
        rule(fig,.56,.61,.947)
        txt(fig,.61,.501,'目标步幅按腿长放大 %.2f%%'%((j['transfer'][0]['leg_scale']-1)*100),15,TEAL,True)
        txt(fig,.61,.447,'一个周期内，源架前进 1.000 m，目标架前进 1.231 m。',11.4,DIM)
        txt(fig,.61,.402,'与统一缩放相比，目标膝关节位移相差最多 %.2f mm。'%(1000*j['transfer'][0]['knee_difference_vs_uniform_m']),11.4,DIM)
        rule(fig,.35,.61,.947)
        txt(fig,.61,.295,'如何读图',14,INK,True)
        txt(fig,.61,.243,'灰色为第 8 帧网格投影，深蓝为右侧肢体。',11.6,DIM)
        txt(fig,.61,.198,'地面菱形标出根骨，悬空的髋部负责身体起伏。',11.6,DIM)
        txt(fig,.61,.14,'见 report/bones.csv 与 report/retarget.csv',10,TEAL)
        finish(fig,'01_RigMap')
        fig=page(2,'CONTACT     /     足底轨迹','校正骨轴后，支撑脚仍然会滑',
                 '每脚跟踪 8 个鞋底顶点。上方数值取双脚各自支撑期内相对首次接触的最大水平距离。曲线展示左脚的完整支撑窗口。')
        with (rep/'contact.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
        options=[('B_NEG_LocalCopy','直接复制局部旋转',RED),('B_NEG_AlignedFK','对齐骨轴后做 FK',ORANGE),('B_Walk_RM','按目标腿长做 IK',TEAL)]
        for i,(k,label,col) in enumerate(options):
            x=.051+i*.307
            txt(fig,x,.708,'0%d    %s'%(i+1,label),12,DIM,True)
            txt(fig,x,.627,'%.3f mm'%stats[k]['xy_mm'],25,col,True)
            data=[r for r in rows if r['asset']==k and r['side']=='L' and r['stance']=='1']
            ax=panel(fig,[x+.031,.358,.225,.206])
            xx=[float(v['frame']) for v in data]; yy=[float(v['adjusted_drift_mm']) for v in data]
            ax.fill_between(xx,yy,color=col,alpha=.10); ax.plot(xx,yy,color=col,lw=2.2)
            ax.set(xticks=[0,6,12,18,24],xlim=(0,24),ylim=(0,max(yy)*1.12))
            ax.set_xlabel('帧',color=DIM,labelpad=4)
        txt(fig,.05,.252,'各图纵轴均为毫米，量程不同。每半帧采样一次。',10,DIM)
        rule(fig,.219)
        txt(fig,.05,.169,'原地步态',13,INK,True)
        ip=stats['B_Walk_IP']
        txt(fig,.163,.169,'固定角色时脚底回摆 %.2f mm。按计划补回前进位移后，最大水平漂移为 %.3f mm。'%(ip['raw_xy_mm'],ip['xy_mm']),12,DIM)
        txt(fig,.163,.12,'目标架在半帧处的最大下沉为 %.3f mm。整数帧与半帧应分开记录。'%(-ip['z_min_mm']),12,DIM)
        finish(fig,'02_Contact')

        fig=page(3,'SKINNING     /     蒙皮变形','膝部保留多少截面，取决于姿势与权重',
                 '目标架左膝截面由相同的 16 个顶点围成。先消除平移，再投影到各自的最佳拟合平面，三图采用相同比例。')
        ids=read(t/'B.json')['marks']['kneeL']
        with np.load(t/'B_rest.npz') as r: neutral=r['V'][ids]
        with np.load(t/'B_Walk_RM.npz') as r: animated=r['verts'][:,ids].astype(float)
        with np.load(t/'B_NEG_Twist.npz') as r: failure=r['verts'][0,ids].astype(float)
        ratio=vector_area(animated)/vector_area(neutral)
        frame=int(np.argmin(ratio))
        for i,(label,v,col) in enumerate([('静止姿势',neutral,BLUE),('正常行走  ·  第 %g 帧'%(frame/2),animated[frame],TEAL),('故障姿势  ·  扭转 180°',failure,RED)]):
            x=.047+.303*i
            txt(fig,x+.14,.708,label,13,INK,True,'center')
            ax=fig.add_axes([x+.004,.402,.27,.263])
            ax.set_aspect('equal'); ax.axis('off')
            ax.add_artist(plt.Circle((0,0),radius=.06016,fill=False,ls='--',lw=1.3,color=QUIET))
            pts=v-v.mean(axis=0)
            _,_,basis=np.linalg.svd(pts,full_matrices=False)
            pts=pts@basis[:2].T
            ax.fill(*pts.T,color=col,alpha=.16)
            ax.plot(*np.vstack((pts,pts[0])).T,color=col,lw=2)
            ax.scatter(*pts.T,s=34,color=col,edgecolors='white',lw=.65)
            ax.set(xlim=(-.072,.072),ylim=(-.072,.072))
            txt(fig,x+.14,.363,'%.2f%%'%(100*vector_area(v)/vector_area(neutral)),20,col,True,'center')
        rule(fig,.31)
        txt(fig,.049,.263,'检查范围',13,INK,True)
        txt(fig,.177,.263,'每个网格有 3,036 个顶点，其中 364 个受两根骨骼影响。其余顶点随单个零件刚性运动。',12,DIM)
        txt(fig,.049,.205,'判定方法',13,INK,True)
        txt(fig,.177,.205,'截面按三维多边形向量面积计算。项目下限为静止截面的 60%，另逐帧核查全部 5,784 个三角形。',12,DIM)
        txt(fig,.049,.148,'负对照',13,RED,True)
        txt(fig,.177,.148,'左小腿绕局部 Y 轴扭转 180°。等权混合使中央环收缩到一点，滑足检测无法识别这一问题。',12,DIM)
        finish(fig,'03_Deformation')
        fig=page(4,'INTERCHANGE     /     交叉验证','格式验证通过，仍可能绑错骨骼',
                 '6 个首次导出文件与 6 个重导文件均通过 Khronos 验证。下列 5 个错误分别写入独立的目标架行走文件，逐一读回。')
        labels=['故意改变的内容','Khronos 错误数','独立检查的拒绝原因','Three.js 最大顶点差']
        columns=[.05,.324,.525,.785]
        for x,k in zip(columns,labels):txt(fig,x,.715,k,12,DIM,True)
        neg={r['name']:r['report']['issues']['numErrors'] for r in official['checks'] if r['stage']=='negative'}
        tests=[('WeightSum','权重和降至 0.25','WEIGHT_SUM'),('WrongJoint','把左脚顶点绑到右脚','WEIGHT_MAP'),
               ('BindShift','逆绑定矩阵偏移 50 mm','BIND_IDENTITY'),('RoleSwap','互换左右大腿 ID','BONE_ID'),
               ('Retime','把时间轴压至 80%','SCHEDULE')]
        for i,(key,label,code) in enumerate(tests):
            name='NEG_'+key+'.glb'; y=.642-.071*i
            rule(fig,y+.036)
            err=three['negative_m'][name]*1000
            vals=(label,str(neg[name]),code,('%.5f mm' if err<1 else '%.3f mm')%err)
            for k,(x,val) in enumerate(zip(columns,vals)):
                txt(fig,x,y,val,12,RED if (k==3 and err>1) or (k==1 and neg[name]) else INK,k==0)
        rule(fig,.32)
        txt(fig,.05,.271,'为何画面没变',13,TEAL,True)
        txt(fig,.205,.271,'加载器会归一化该错误权重。ID 在自定义字段里，交换后不会直接改变绘制结果。',11.7,DIM)
        txt(fig,.05,.207,'根骨还需单验',13,TEAL,True)
        txt(fig,.205,.207,'将 %.3f m 前进量移至骨盆，根骨停在原地。网格与正常动作的最大差仅 %.5f mm。'%(abs(lab['pelvis_local_y_delta_m']),lab['max_mesh_difference_m']*1e3),11.7,DIM)
        txt(fig,.05,.142,'可复核数据',13,TEAL,True)
        txt(fig,.205,.142,'report/Khronos.json    ·    report/negative.csv    ·    report/Three.csv    ·    telemetry/negative_lab.json',11,DIM)
        finish(fig,'04_Gates')

if __name__=='__main__': draw_all(Path(sys.argv[1]),Path(sys.argv[2]))
