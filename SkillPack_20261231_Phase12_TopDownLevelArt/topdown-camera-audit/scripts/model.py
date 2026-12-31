"""Original, dependency-free Mistford geometry in metres. Triangles and quads only."""
from collections import defaultdict
from math import cos, sin, pi, tau, floor, sqrt, atan2
from pathlib import Path
import random
import json

HERE = Path(__file__).resolve().parent
SCENE = json.loads((HERE.parent / 'assets' / 'mistford.json').read_text(encoding='utf-8'))


def elevation(y):
    a = SCENE['stairs']
    return round(min(max(floor((y-a['y0'])/a['run']+1e-9)+1, 0), a['count'])*a['rise'], 6)


def obstacles(flags):
    ans = [row for row in SCENE['solids'] if not row.get('when') or flags.get(row['when'])]
    b = SCENE['pinch']
    x = b['narrow' if flags.get('narrow') else 'open']
    w, h = b['width']/2, b['depth']/2
    for i in (-1, 1):
        ans.append(dict(id='rubble_'+('l' if i < 0 else 'r'), rect=[i*x-w, b['y']-h, i*x+w, b['y']+h], z=[0, b['height']]))
    return ans


def axis(a, b, t=1):
    return tuple(ai+(bi-ai)*t for ai, bi in zip(a, b))


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def unit(a):
    d = sqrt(sum(x*x for x in a))
    return tuple(x/d for x in a)


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return (y*k-z*j, z*i-x*k, x*j-y*i)


def vec(a, n):
    return tuple(x*n for x in a)


class Model:
    def __init__(self, flags):
        self.flags = flags
        self.parts = defaultdict(lambda: [[], [], []])
        self.lights = []
        self.g = 'base'

    def face(self, points, col):
        pts, faces, cols = self.parts[self.g]
        i = len(pts)
        pts.extend(points)
        faces.append(tuple(range(i, i+len(points))))
        cols.append(col)

    def loft(self, rows, col, cap=True, side=None):
        pts, faces, cols = self.parts[self.g]
        idx, n = len(pts), len(rows[0])
        for r in rows:
            pts.extend(r)
        if cap:
            faces.append(tuple(range(idx+n-1, idx-1, -1)))
            cols.append(side or col)
        for i in range(len(rows)-1):
            for j in range(n):
                a = idx+i*n+j
                b = idx+i*n+(j+1) % n
                faces.append((a, b, b+n, a+n))
                cols.append(side or col)
        if cap:
            faces.append(tuple(range(len(pts)-n, len(pts))))
            cols.append(col)

    def box(self, x, y, z, w, d, h, col, turn=0, bevel=0, side=None):
        # Position is the centre in all three axes.
        a, b = w/2, d/2
        t, s = cos(turn), sin(turn)
        k = min(bevel, .86*a, .86*b)
        xy = [(-a,-b),(a,-b),(a,b),(-a,b)] if not k else [
            (-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)]
        self.loft([[(x+t*i-s*j, y+s*i+t*j, z+q*h/2) for i,j in xy] for q in (-1,1)], col, side=side)

    def beam(self, a, b, r, col, sides=7, top=None, angle=0):
        if a == b:
            return
        d = unit(tuple(y-x for x,y in zip(a,b)))
        u = unit(cross(d, (0,0,1) if abs(d[2]) < .92 else (0,1,0)))
        v = cross(d, u)
        circle = [add(vec(u,cos(angle+tau*i/sides)),vec(v,sin(angle+tau*i/sides))) for i in range(sides)]
        self.loft([[add(c,vec(p,rr)) for p in circle] for c,rr in [(a,r),(b,r if top is None else top)]], col)

    def stone(self, x, y, z, w, d, h, col, rng, n=7, side=None):
        ph = rng.random()*tau
        ring = [(cos(i*tau/n+ph)*rng.uniform(.79,1.1),sin(i*tau/n+ph)*rng.uniform(.8,1.08)) for i in range(n)]
        self.loft([[(x+w*(a*k+dx),y+d*(b*k+.04),z+h*t) for a,b in ring]
                   for t,k,dx in [(0,.8,.01),(.53,1,0),(.89,.76,.085),(1,.42,.14)]],col,side=side)

    def disk(self, x, y, z, radii, col, n=30, span=tau, start=0):
        a,b = radii
        for i in range(n):
            p,q = start+span*i/n, start+span*(i+1)/n
            self.face([(x+r*cos(t),y+r*sin(t),z) for r,t in ((a,p),(b,p),(b,q),(a,q))],col)

    def lamp(self, x, y, z, size=1, glow=True):
        r = .205*size
        c = 'ffad35+2.2' if glow else '66b9b6+.25'
        for t in (-1,1):
            self.box(x,y,z+t*r*1.28,2*r,2*r,.075*size,'592c26',bevel=.035)
            self.box(x,y,z+t*r*1.05,1.86*r,1.86*r,.04*size,'e79c43',bevel=.025)
        self.beam((x,y,z-r),(x,y,z+r),r,c,8)
        for i in range(4):
            a = pi*.25+i*pi*.5
            self.beam((x+r*cos(a),y+r*sin(a),z-r),(x+r*cos(a),y+r*sin(a),z+r),.014*size,'a64b20',4)
        self.beam((x,y,z-r*1.4),(x,y,z-r*2.44),.036*size,'bb381f',6,.065*size)
        if glow:
            self.lights.append(((x,y-.08,z-.42*size),39*size*size,(1,.36,.062),.34*size))

    def ground(self):
        self.g = 'land'
        rng = random.Random(SCENE['seed']+4)
        self.box(0,0,-1.21,70,66,1.6,'0d3337')
        # Stream banks leave a continuous band beneath the bridge.
        self.box(-20,0,-.49,23.6,64,.92,'245249')
        self.box(11,0,-.49,31.7,64,.92,'285548')
        self.box(0,15.1,.48,9.8,19,1.36,'31574b')
        self.box(-7.1,4.1,-.17,2,2,.34,'64865a',bevel=.22)
        for _ in range(1350):
            x, y = rng.uniform(-20,20),rng.uniform(-14,17)
            if -8.46 < x < -4.6:
                continue
            z = 1.165 if y>5.6 and abs(x)<4.75 else -.026
            w = rng.uniform(.24,1.33)
            h = rng.uniform(.18,.7)
            self.box(x,y,z+rng.uniform(0,.012),w,h,.009,rng.choice(['26544c','305c4d','38644e','426e50','294e48','375e4b']),rng.uniform(-.9,.9),.18)
        self.g = 'water'
        self.box(-6.525,0,-.33,3.53,60,.24,'167584')
        for _ in range(350):
            x,y = rng.uniform(-8.15,-4.91),rng.uniform(-15,16)
            self.box(x,y,-.205+rng.uniform(0,.001),rng.uniform(.015,.115),rng.uniform(.09,1.14),.002,
                     rng.choice(['338f98','247c8a','11596d','398e8b','61b6af']),rng.uniform(-.28,.18),.02)
        for _ in range(38):
            x,y = rng.choice([-7.91,-5.13])+rng.uniform(-.13,.17),rng.uniform(-11,14)
            self.beam((x,y,-.21),(x,y,-.18),rng.uniform(.1,.24),rng.choice(['569d68','89b45c']),8)
        self.g = 'bank'
        for j in (-8.2,-4.85):
            for i in range(-20,26):
                y = i*.65+rng.uniform(-.15,.15)
                if abs(y)<1.4:
                    continue
                self.stone(j+rng.uniform(-.21,.21),y,-.26,rng.uniform(.25,.61),.54,rng.uniform(.34,.82),
                           rng.choice(['5e8069','647f74','59877a','496d68']),rng,side='365354')
        # An intentionally unreachable test spot. The walk audit must reject a loot spawn here.
        for k in range(12):
            a=k*tau/12
            self.stone(-7.1+.98*cos(a),4.1+.98*sin(a),-.22,.26,.3,.35,'76917a',rng,side='425d59')
        self.g='island_cache'
        self.box(-7.1,4.1,.15,.55,.4,.28,'906343',bevel=.04)
        self.box(-7.1,4.1,.325,.61,.46,.105,'bfa15d',bevel=.04)
        self.box(-7.1,4.1,.39,.12,.49,.03,'ffd275+.24')
        self.g='bank'
        # Low retaining slopes and taller terraces, with a clean stair opening.
        for i in (-1,1):
            for j in range(11):
                x=i*(2.2+.63*j)
                if -8.75 < x < -4.38:
                    continue
                y=5.7+rng.uniform(-.27,.28)
                self.stone(x,y,-.13,.87,.82,rng.uniform(1.2,1.9),'67805c',rng,side='425c58')
            for j in range(7):
                y=3.23+.42*j
                self.stone(i*rng.uniform(2.15,2.68),y,-.18,.77,.68,.43+j*.21,'5c795e',rng,side='344957')

    def paving(self):
        self.g = 'paving'
        rng=random.Random(SCENE['seed']+5)
        rects=SCENE['walk_rects']
        for name,(l,b,r,t) in rects.items():
            if name in ('steps','island'):
                continue
            if name=='south':
                b=-16
            if name=='terrace':
                t=18
            if name=='west':
                l=-16
            if name=='east':
                r=7.2
            z = 1.2 if name=='terrace' else 0
            main=name in ('south','terrace','north','plaza')
            palette = ['a69c80','a99f88','a69f89','b2a98d','a79d84','afa58c'] if main else [
                '778477','7d8b80','81897a','81927e','899077']
            for l1,r1 in ([(l,-8.2),(-4.85,r)] if name=='west' else [(l,r)]):
                self.box((l1+r1)/2,(b+t)/2,z-.048,r1-l1,t-b,.139,'867e6f' if main else '596c66')
                nrows = max(1,round((t-b)/(.74 if main else .6)))
                height = (t-b)/nrows
                for j in range(nrows):
                    xx=l1
                    while xx<r1-.04:
                        wd=min(r1-xx,rng.uniform(.85,1.67))
                        if r1-xx-wd<.34:
                            wd=r1-xx
                        self.box(xx+wd/2,b+height*(j+.5),z+.031+rng.uniform(-.004,.004),
                                 wd-.015,height-.018,.032,rng.choice(palette),bevel=rng.uniform(.025,.085),side='706e61')
                        xx+=wd
        for i in (-1,1):
            for y0,y1,h in [(-14,-2.8,0),(5.6,13,1.2)]:
                n=round((y1-y0)/.82)
                for j in range(n):
                    self.box(i*1.94,y0+(j+.5)*(y1-y0)/n,h+.06,.17,(y1-y0)/n-.025,.135,'8f8e75',bevel=.027,side='535d58')
        self.g='stairs'
        a=SCENE['stairs']
        for j in range(a['count']):
            y,z=a['y0']+(j+.5)*a['run'],a['rise']*(j+1)
            self.box(0,y,z/2,3.3,a['run'],z+.045,'b6ae92',side='686954')
            self.box(0,y-.155,z+.033,3.29,.08,.025,'d8c598')
            for i in (-1,1):
                self.box(i*1.83,y,z/2+.084,.36,a['run'],z+.28,'8ca082',bevel=.025,side='445a5c')
        for i in (-1,1):
            for y,z in [(3.35,.29),(5.48,1.33)]:
                self.box(1.82*i,y,z+.24,.4,.4,.54,'708372',bevel=.06,side='394f4b')
                self.box(1.82*i,y,z+.54,.53,.53,.115,'b3b792',bevel=.055,side='59645d')
        self.g='bridgewood'
        for j in range(14):
            self.box(-8.22+(j+.5)*3.4/14,0,-.02,3.4/14-.012,2.08,.15,rng.choice(['946540','895637','966344','a87952']),bevel=.022)
        for sign in (-1,1):
            for j in range(4):
                x = -8.17+1.09*j
                self.box(x,1.045*sign,.35,.205,.21,1.15,'663f36',bevel=.026)
                self.box(x,1.045*sign,.95,.235,.25,.075,'d6a564',bevel=.02)
            for z in (.33,.75):
                self.box(-6.54,1.045*sign,z,3.5,.106,.11,'ad603e')
        # Broken brass inlay marks a historic postal turn, not a painted arrow.
        self.g='inlay'
        for i in range(4):
            self.disk(0,0,.059,(2.18,2.24),'887956',14,pi*.41,pi*(i*.5+.045))
            self.disk(0,0,.061,(2.25,2.285),'d6b878',14,pi*.41,pi*(i*.5+.045))
        for i in (-1,1):
            self.box(i*.73,-6.55,.057,.046,6.95,.012,'c3af84')
        self.box(0,1.9,.059,.4,.4,.012,'947852',pi*.25)
        self.box(0,1.9,.067,.245,.245,.012,'ebc982',pi*.25)

    def roof(self, x, y, z, w, d, h, small=False):
        # A bowed ridge and a series of tiled eaves, no imported meshes or textures.
        def site(i,j,offset=0):
            return (x+w*.5*i*(1-.1*(1-abs(j))),y+d*.5*j,z+h*((1-abs(j))**1.35+.38*i**4)+offset)
        ridge='477576' if not small else '39817b'
        tile=['25414d','2f505c','34515b','243f50'] if not small else ['27605f','316662','2b5c5b','366762']
        n=28 if not small else 16
        for k in range(n):
            a,b=k*2/n-1,(k+1)*2/n-1
            for j in range(-4,4):
                s,t=j/4,(j+1)/4
                self.face([site(a,s),site(b,s),site(b,t),site(a,t)],tile[k%len(tile)])
                self.face([site(a,t,-.1),site(b,t,-.1),site(b,s,-.1),site(a,s,-.1)],'572725')
                self.beam(site(a,s,.02),site(a,t,.02),.031,ridge,5)
            for i in (-1,1):
                self.beam(site(a,i),site(b,i),.105,'6b3626',6)
                self.beam(site(a,i,.076),site(b,i,.076),.037,'d59641',5)
                if k%2==0:
                    self.beam(site(a,.58*i,-.155),site(a,i,-.105),.051,'b45635',5)
            self.beam(site(a,0,.05),site(b,0,.05),.105,ridge,7)
            self.beam(site(a,0,.13),site(b,0,.13),.037,'e9aa51',5)
        for i in (-1,1):
            a=site(i,0,.14)
            self.beam(a,add(a,(i*.18,0,.26)),.09,'c68136',7,.018)
            for j in range(-4,4):
                self.beam(site(i,j/4),site(i,(j+1)/4),.085,ridge,7)

    def architecture(self):
        self.g='gate'
        for i in (-1,1):
            x=i*1.67
            self.box(x,7.33,1.56,.56,.56,.72,'9d9e85',bevel=.067,side='586562')
            self.box(x,7.33,1.92,.65,.65,.14,'d2c597',bevel=.05,side='887d5f')
            self.beam((x,7.33,1.97),(x,7.33,4.44),.204,'bf3824',12,.168)
            for z in (2.05,3.98,4.19):
                self.beam((x,7.33,z),(x,7.33,z+.105),.226,'de9e46',10)
            for side in (-1,1):
                self.beam((x,7.32,3.48),(x+.83*side,7.32,4.24),.103,'932c22',6)
            self.box(x,7.33,4.27,.51,2.24,.15,'c44929')
            self.box(x,7.33,4.40,.62,1.26,.15,'f39843')
            for j in (-1,1):
                self.box(x+j*.33,7.24,4.46,.33,1.83,.21,'8c3124')
            self.box(x,6.61,4.21,1.22,.23,.24,'a73220',bevel=.05)
            self.beam((i*2.07,6.45,4.4),(i*2.07,6.45,3.53),.037,'855737',5)
            self.lamp(i*2.07,6.45,3.28,1.36)
            # Twin streamers create a unique fork silhouette.
            for k in (-1,1):
                xx=i*2.72+k*.065
                self.box(xx,7.32,2.42,.11,.06,2.06,'ad3826' if k<0 else 'f2953a')
            self.box(i*2.72,7.34,1.54,.46,.5,.68,'817f68',bevel=.06)
            self.beam((i*2.72,7.32,1.55),(i*2.72,7.32,4.06),.052,'5b4437',5)
            for j in range(3):
                self.box(i*2.72,7.27,2.07+j*.56,.29,.08,.08,'e9ad4c')
        self.box(0,7.33,4.2,5.21,.42,.39,'a23121')
        self.box(0,7.33,4.41,5.64,.51,.121,'e8993c')
        self.box(0,6.48,4.38,4.61,.21,.25,'aa3624')
        self.roof(0,7.33,4.61,6.68,2.48,.83)
        self.beam((0,7.33,5.46),(0,7.33,5.94),.168,'ce823b',8,.045)
        for i in (-1,1):
            for j in range(3):
                self.box(i*(2.16+j*.74),7.35,1.76,.76,.37,1.1,'7f7660',bevel=.02,side='425354')
                self.box(i*(2.16+j*.74),7.35,2.36,.8,.48,.16,'a99b76',bevel=.02)
        self.g='sun'
        for i in (-1,1):
            self.beam((i*.36,6.1,4.63),(i*.36,6.015,3.73),.035,'e3a84d',5)
        for k,(r,c) in enumerate([(.62,'7d291d'),(.554,'e99726+1.5'),(.485,'bc3f21'),(.34,'ffb631+1.68')]):
            self.beam((0,6.09-.047*k,3.67),(0,6.03-.047*k,3.67),r,c,16)
        self.lights.append(((0,5.88,3.42),68,(1,.34,.08),.59))
        self.g='teahouse'
        for i in (-1,1):
            for j in (-1,1):
                x,y=8.83+1.52*i,2.95+j*1.06
                self.box(x,y,1.34,.26,.26,2.93,'733f2e',bevel=.025)
                self.box(x,y,.24,.46,.46,.53,'435359',bevel=.06)
        self.box(8.83,2.84,.025,3.69,2.4,.15,'765535',bevel=.04)
        self.box(8.83,3.66,1.36,3.12,.17,2.72,'c09363')
        for j in range(11):
            self.box(7.4+j*.29,3.54,1.36,.083,.18,2.72,'583931')
        self.box(8.83,3.07,2.77,3.74,2.45,.3,'805031')
        self.roof(8.83,3.03,3,4.86,3.3,.86,True)
        self.box(8.83,2.32,.59,3.08,.86,.33,'844735')
        for i in (-1,1):
            self.box(8.83+i*.94,2.3,.28,.23,.8,.58,'804126')
            self.lamp(8.83+i*1.18,1.73,2.36,.78,False)
        self.g='shrine'
        for i in (-1,1):
            x=-10.26+i*.6
            self.box(x,1.71,1.02,.18,.24,2.05,'5d3832')
        self.box(-10.26,1.8,1,1.19,.16,1.96,'497975')
        self.box(-10.26,1.49,.41,1.35,.85,.84,'586359',bevel=.06)
        self.roof(-10.26,1.67,2.08,2.45,1.8,.53,True)
        self.lamp(-10.26,1.15,1.35,1.14,False)
        self.lights.append(((-10.26,.73,1.16),33,(.22,.84,.95),.42))

    def rubble(self):
        rng=random.Random(SCENE['seed']+8)
        for p in obstacles(self.flags):
            if not p['id'].startswith('rubble'):
                continue
            self.g=p['id']
            l,b,r,t=p['rect']
            x,y=(l+r)/2,(b+t)/2
            self.box(x,y,.48,r-l,t-b,.91,'938b73',bevel=.09,side='4b5c5a')
            self.box(x,y,1,r-l,t-b,.18,'828773',bevel=.11,side='626755')
            for i in range(4):
                self.box(x+(i-1.5)*.41,y,1.17,.4,.76,.16,'648054' if i%2 else '9c9b7c',bevel=.045)
            for i in range(3):
                self.box(x+(i-1)*.5,b-.01,.58,.29,.026,.39,'6f7662',bevel=.02)

    def veil(self):
        self.g='veil'
        # A temporary festival awning. Test fixture C adds only this overhang.
        for i in range(15):
            x=(i-7)*.36
            def at(y,s):
                return (x+s,y,3.28+.58*(abs(x+s)/2.72)**2+.10*cos(y*1.85)+(.042 if s==0 else 0))
            for j in range(6):
                a,b=-4+j*.575,-4+(j+1)*.575
                for q,t in ((-.18,0),(0,.18)):
                    self.face([at(a,q),at(a,t),at(b,t),at(b,q)],['317e7b','215962','2e7776'][i%3])
            for y in (-4,-.55):
                a,b=at(y,-.18),at(y,.18)
                self.beam(a,b,.046,'cc8b41',5)
                self.face([b,a,add(a,(0,0,-.15)),add(b,(0,0,-.15))],'ab5429')
                self.face([add(b,(0,0,-.15)),add(a,(0,0,-.15)),add(at(y,0),(0,0,-.31))],'f3b458')
        for x in (-2.71,2.71):
            self.beam((x,-4,3.78),(x,-.55,3.78),.068,'a57736')

    def bamboo(self, x, y, z, h, rng, lean):
        dx,dy=lean
        def trunk(t):
            return (x+dx*(t*t+.1*t),y+dy*(t*t+.1*t),z+h*t)
        r=rng.uniform(.045,.095)
        col=rng.choice(['3d754e','668347','45734e','739353','3b7054'])
        self.beam(trunk(0),trunk(.52),r,col,6,r*.8)
        self.beam(trunk(.52),trunk(1),r*.8,col,6,r*.34)
        for j in range(1,7):
            q=j/7
            # Rings follow the two straight shaft segments.
            u,v=(0,.52) if q<.52 else (.52,1)
            a=axis(trunk(u),trunk(v),(q-u)/(v-u))
            self.beam(a,add(a,(0,0,.04)),r*(1.23-.75*q),'9da257',6)
        leaf_colors=rng.choice([['288569','267960','63a66a','38895b'],['689b4a','568541','528b42','80b153'],
                                ['105348','156255','247e62','096451'],['31704e','408356','548d50','307854']])
        az=rng.random()*tau
        for j in range(4):
            p=trunk(.58+j*.115)
            a=az+j*2.36
            q=add(p,(rng.uniform(.4,.9)*cos(a),rng.uniform(.4,.9)*sin(a),rng.uniform(.16,.64)))
            self.beam(p,q,.024,col,4,.012)
            for k in range(9):
                start=axis(p,q,rng.uniform(.45,1.16))
                angle=a+rng.uniform(-1.41,1.41)
                length=rng.uniform(.41,1.19)*min(1,h/3)
                tip=add(start,(length*cos(angle),length*sin(angle),rng.uniform(-.5,.18)))
                mid=add(axis(start,tip,.42),(0,0,.13))
                side=vec((-sin(angle),cos(angle),.15),rng.uniform(.062,.135))
                self.face([start,add(mid,vec(side,-1)),tip,mid],rng.choice(leaf_colors))
                self.face([start,mid,tip,add(mid,side)],rng.choice(leaf_colors))

    def forest(self):
        self.g='bamboo'
        rng=random.Random(SCENE['seed']+11)
        for attempt in range(580):
            x,y=rng.uniform(-20,20),rng.uniform(-15,18)
            if abs(x)<3.25 or abs(y)<2.25 or -8.7<x<-4.3 or (6.1<x<11.8 and 0<y<6.3):
                continue
            if (x+10.26)**2+(y-1.61)**2<5 or abs(x)<4.2 and abs(y)<6:
                continue
            if ((x+4.45)**2+(y+3.41)**2<7 or (x-4.85)**2+(y+4.72)**2<6):
                continue
            if 0<y<5 and 0<x<6:
                continue
            n=rng.randint(2,5)
            h=rng.uniform(2.5,6.33)
            if -7.8<y<-2.2 and abs(x)<12.0:
                h=min(h, -y*.67-.4)
            if abs(x)<5.55 and y<2.6:
                h*=.65
            if abs(x)<5.3 and y>5.5:
                h*=.78
            if self.flags.get('blockout'):
                self.beam((x,y,0),(x,y,h),.36,'688174',6,.26)
                continue
            for _ in range(n):
                a=rng.random()*tau
                u,v=x+.34*cos(a),y+.34*sin(a)
                base=1.13 if abs(u)<4.85 and v>5.6 else -.05
                self.bamboo(u,v,base,h*rng.uniform(.77,1.08),rng,(rng.uniform(-.64,.64),rng.uniform(-.5,.5)))
        self.g='undergrowth'
        for _ in range(1850):
            x,y=rng.uniform(-16.5,16.5),rng.uniform(-12,14)
            if -8.43<x<-4.66 or abs(x)<2.08 or abs(y)<1.4 or (abs(x)<3.45 and -3.1<y<3.1):
                continue
            if (6.18<x<11.56 and 0<y<5.56) or ((x+10.26)**2+(y-1.61)**2<2):
                continue
            z=1.14 if abs(x)<4.8 and y>5.6 else -.044
            u=rng.random()
            if u<.22:
                self.stone(x,y,z,rng.uniform(.19,.58),rng.uniform(.16,.58),rng.uniform(.16,.76),
                           rng.choice(['5b785f','618274','7b8469','566e67']),rng,6,'41574e')
            elif not self.flags.get('blockout'):
                col=rng.choice(['568542','527d49','80a653','2b7146','428151','54804a'])
                for k in range(6):
                    ang=k*2.4
                    q=rng.uniform(.14,.4)
                    self.face([(x-.083*sin(ang),y+.083*cos(ang),z),(x+.083*sin(ang),y-.083*cos(ang),z),
                               (x+q*cos(ang),y+q*sin(ang),z+rng.uniform(.22,.61))],col)
                if u>.947:
                    for j in range(3):
                        u1,v1=x+rng.uniform(-.13,.13),y+rng.uniform(-.13,.13)
                        self.beam((u1,v1,z+.235),(u1,v1,z+.36),.087,'ffc766' if j%2 else 'f0853e',5,.05)
        # Sandstone teeth frame the close edges, away from the walk mask.
        for i in (-1,1):
            for x,y,big in [(3.53,-5.44,1.14),(4.5,-6.37,1.27),(4.04,-7.45,.86),(3.22,-8.26,1.13),(3.56,5.53,.81)]:
                self.stone(x*i,y,-.17,.96*big,.81*big,1.43*big,'77906e',rng,7,'36555a')

    def focus(self):
        self.g='hero'
        x,y=0,-.56
        self.disk(x,y,.076,(.495,.537),'82efe8+.98')
        self.disk(x,y,.072,(.55,.579),'165e6b')
        for i in (-1,1):
            self.box(x+.145*i,y,.23,.178,.28,.36,'3f2c30',bevel=.05)
        self.beam((x,y,.43),(x,y,1.01),.338,'143e55',9,.21)
        self.beam((x,y,.57),(x,y,.65),.303,'e6a54a',9)
        self.beam((x,y,.87),(x,y,1.19),.248,'bc3422',9,.32)
        self.beam((x,y,1.14),(x,y,1.44),.212,'cf8b5c',9)
        self.beam((x,y,1.32),(x,y,1.39),.432,'6f351e',12)
        self.beam((x,y,1.39),(x,y,1.69),.466,'ffca52',12,.045)
        self.beam((x,y,1.58),(x,y,1.75),.152,'c73b20',9,.026)
        self.beam((x+.39,y,.1),(x+.34,y,1.65),.039,'462824',5)
        self.beam((x+.34,y,1.6),(x+.33,y,1.86),.064,'d1d0c6',6,.009)
        self.face([(.18,y-.05,1.21),(-.22,y-.08,1.21),(-.46,y-.48,.51),(.12,y-.43,.48)],'db3b21')
        self.g='chest'
        x,y=4.6,-.36
        self.box(x,y,.284,.92,.52,.44,'855031',bevel=.048)
        self.box(x,y,.545,.97,.53,.15,'a77c46',bevel=.05)
        for i in (-1,1):
            self.box(x+i*.29,y,.377,.079,.57,.57,'d6a34b')
        self.box(x,y-.29,.423,.18,.06,.159,'fad67c+.68')
        self.disk(x,y,.071,(.665,.704),'c1cd83+.26')
        self.g='threat'
        x,y=-1.87,.97
        self.disk(x,y,.071,(.792,.9),'91352c')
        self.disk(x,y,.082,(.805,.852),'ff532c+1.36')
        for i in range(8):
            a=tau*i/8
            self.face([(x+cos(a+u)*r,y+sin(a+u)*r,.087) for u,r in ((-.085,.769),(.085,.769),(0,.572))],'fe522d+.92')

    def details(self):
        rng=random.Random(SCENE['seed']+35)
        self.g='fallen'
        for _ in range(190):
            x,y=rng.uniform(-10.5,10.5),rng.uniform(-9.5,9.5)
            if abs(x)<1.48 or abs(y)<.73 or -8<x<-5 or (abs(x)<3.2 and -2.7<y<2.1):
                continue
            z=(elevation(y) if abs(x)<1.68 else 1.2 if abs(x)<4.8 and y>5.6 else 0)+.085
            self.box(x,y,z,.048,.2,.006,rng.choice(['b59747','ceb45b','63834e']),rng.random()*tau,.02)
        if self.flags.get('veil'):
            self.veil()
        if self.flags.get('noise'):
            self.g='noise'
            for _ in range(1060):
                x,y=rng.uniform(-4.6,5.8),rng.uniform(-6.6,5.9)
                if abs(x)>1.64 and abs(y)>1 and not (abs(x)<2.97 and -2.65<y<2.04):
                    continue
                z=elevation(y)+.066+rng.random()*.003
                self.box(x,y,z,rng.uniform(.063,.23),rng.uniform(.08,.29),.003,
                         rng.choice(['dcbb72','3d4237','52503e','f1dfb2','71634a']),rng.random()*tau,.032)
        if self.flags.get('decoys'):
            self.g='decoys'
            for x,y in [(-3.55,1.6),(-3.82,-1.57),(3.6,1.59),(3.86,-1.6),(-2.45,-5.1),(2.45,-5.1)]:
                self.beam((x,y,0),(x,y,2.22),.082,'844631',6)
                self.box(x,y,.26,.42,.42,.53,'675649',bevel=.06)
                self.lamp(x,y,2.12,1.53)
                self.roof(x,y,2.63,1.27,.86,.27)
        for x,y in ((-4.05,-3.91),(4.41,-4.28),(5.42,3.7),(-9.42,-2.4)):
            self.g='fence'
            for j in (-1,1):
                self.box(x+j*.63,y,.405,.13,.13,.92,'734c35')
            for z in (.27,.62):
                self.box(x,y,z,1.65,.066,.093,'a47943')



    def heritage(self):
        self.g='standards'
        # Silk standards sit outside the route, with one asymmetrical high note.
        for x,y,z,k,turn,c in [(3.39,6.27,1.2,3.75,.82,'b73e24'),(4.13,6.9,1.2,2.79,.62,'a53522'),
                                (9.97,1.91,0,2.8,.59,'397e84'),(-11.28,1.25,0,2.19,.53,'437985')]:
            self.beam((x,y,z),(x,y,z+k),.063,'583828',7,.039)
            self.beam((x,y,z+k),(x,y,z+k+.27),.087,'d8963a',7,.011)
            self.box(x,y,z+.19,.34,.34,.38,'6b725f',bevel=.035)
            self.beam((x-.1,y,z+k-.14),(x+turn+.22,y,z+k-.14),.034,'b5803f',6)
            for j in range(12):
                def cloth(i,a):
                    return (x+.052+turn*a+.18*sin(i*.55)*i/12,
                            y-.05-.24*sin(i*.51+a*.86)-i*.042,
                            z+k-.15-k*.558*i/12)
                self.face([cloth(j+1,.02),cloth(j+1,1),cloth(j,1),cloth(j,.02)],
                          'e7ac48' if j in (1,10) else c)
                for t in (.06,.97):
                    self.beam(cloth(j,t),cloth(j+1,t),.012,'d89442',4)
            self.face([cloth(12,.02),cloth(13,.54),cloth(12,1)],c)
        # Modest roadside sun crest repeats the destination without another beacon.
        self.g='post'
        x,y=2.63,-3.19
        self.box(x,y,.77,.14,.16,1.58,'683d2e')
        self.box(x,y,.2,.42,.44,.36,'737966',bevel=.04)
        for z,dx,col in [(1.1,-.1,'935533'),(1.39,.12,'b27034')]:
            self.box(x+dx,y-.1,z,.95,.15,.22,col,bevel=.05)
        self.beam((x,y,1.56),(x,y,1.74),.135,'e2a241',7,.035)
        self.g='petals'
        rr=random.Random(SCENE['seed']+262)
        for cx,cy,n in [(3.7,-2.93,32),(-3.38,1.57,24),(3.17,4.13,36),(-8.95,1.33,36),
                        (9.48,-2.3,38),(5.38,-5.9,31),(-3.23,-5.45,40),(-4.17,8.12,35)]:
            for _ in range(n):
                a=rr.random()*tau
                x,y=cx+rr.uniform(.23,1.28)*cos(a),cy+rr.uniform(.19,1.34)*sin(a)
                if abs(x)<2.14 or abs(y)<1.28 or -8.5<x<-4.7:
                    continue
                z=1.163 if abs(x)<4.84 and y>5.6 else .003
                h=rr.uniform(.15,.53)
                self.beam((x,y,z),(x,y,z+h),.017,'73914e',3)
                if rr.random()<.76:
                    self.beam((x,y,z+h),(x,y,z+h+.071),.083,
                              rr.choice(['ef8645','f9ba5a','ffd997','df693a']),5,.045)
        self.g='creek'
        for j in range(34):
            x=rr.choice([-7.88,-5.18])+rr.uniform(-.14,.18)
            y=rr.uniform(-10.5,11.65)
            if abs(y)<1.48 or -8<=x<-6 and 2.93<y<5.32:
                continue
            for k in range(6):
                a=rr.uniform(-pi,pi)
                self.face([(x-.037,y-.041,-.207),(x+.065,y+.027,-.207),
                           (x+.24*cos(a),y+.34*sin(a),rr.uniform(.13,.54))],rr.choice(['7e9745','558748','437654']))
        # These objects have no navigation role. A production scene still needs collision review.
        self.g='tea_display'
        for x in (7.88,9.33,9.84):
            self.beam((x,2.1,.765),(x,2.1,.976),.122,'cfa761',8,.156)
            self.beam((x,2.1,.971),(x,2.1,1.08),.146,'597e79',8,.073)
        for x in (7.69,8.48,9.78):
            self.box(x,1.58,.29,.46,.35,.13,'996642',bevel=.053)
            for i in (-1,1):
                self.box(x+i*.14,1.58,.16,.09,.29,.29,'643d32')

    def block(self):
        self.g='land'
        self.box(0,0,-.51,60,55,.9,'668377')
        self.box(0,14.2,.51,9.6,17,1.27,'668377')
        self.g='water'
        self.box(-6.525,0,-.035,3.35,57,.042,'418292')
        for i in range(-16,17):
            for x,y,w,d in [(i,0,.012,32),(0,i,32,.012)]:
                self.g='grid'
                self.box(x,y,-.052,w,d,.015,'405851')
        self.g='paving'
        for name,(l,b,r,t) in SCENE['walk_rects'].items():
            if name=='steps':
                continue
            z=1.2 if name=='terrace' else 0
            self.box((l+r)/2,(b+t)/2,z,r-l,t-b,.09,'a3987d')
        self.g='stairs'
        a=SCENE['stairs']
        for j in range(a['count']):
            y=a['y0']+(j+.5)*a['run']
            z=a['rise']*(j+1)
            self.box(0,y,z/2,3.3,a['run'],z+.05,'c1baaa')
        for p in obstacles(self.flags):
            self.g='gate' if p['id'].startswith('gate') else 'bridgewood' if p['id'].startswith('bridge') else p['id']
            l,b,r,t=p['rect']
            z,h=p['z']
            self.box((l+r)/2,(b+t)/2,(z+h)/2,r-l,t-b,h-z,'907b6b')
        for g,x,y,z,w,d,h in [('gate',0,7.33,4.8,6.68,2.48,.6),('teahouse',8.83,3.03,1.57,4.8,3.3,3.14),
                              ('shrine',-10.26,1.67,1.12,2.45,1.76,2.24),('chest',4.6,-.36,.35,.92,.52,.7)]:
            self.g=g
            self.box(x,y,z,w,d,h,'778782')
        self.g='sun'
        self.beam((0,6.09,3.67),(0,5.9,3.67),.62,'fc9327',16)
        self.g='hero'
        self.beam((0,-.56,.056),(0,-.56,1.74),.32,'fc9327')
        self.g='threat'
        self.disk(-1.87,.97,.075,(.74,.86),'f05f42')
        self.g='bamboo'
        for x,y,w,d,h in [(-12,-6.2,6.6,6,3.7),(-13,8,7,8.2,4.6),(11,-6,11,6,3.1),
                          (9.5,9.2,11,6.9,4.1),(-3.76,-8.3,1.8,5.4,2.8),(3.86,-8.3,2.6,5.4,2.7)]:
            self.box(x,y,h/2,w,d,h,'558674',bevel=.49)
        return self

    def build(self):
        if self.flags.get('blockout'):
            return self.block()
        for fn in [self.ground,self.paving,self.architecture,self.rubble,self.forest,self.focus,self.heritage,self.details]:
            fn()
        return self
