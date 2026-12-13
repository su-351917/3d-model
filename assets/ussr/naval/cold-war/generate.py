"""Generate static, stylized fleet miniatures. Python 3, no dependencies."""
import math, struct, base64, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
palette = dict(steel=(.25,.34,.4), mist=(.45,.54,.57), brick=(.34,.087,.055),
               slate=(.12,.18,.21), glass=(.018,.065,.10), ivory=(.87,.83,.64),
               night=(.026,.042,.062), amber=(.94,.42,.08), charcoal=(.055,.075,.093))
parts = {}

def face(mat, *points):
    vertices, indices = parts.setdefault(mat, ([], []))
    for i in range(1,len(points)-1):
        for p in (points[0], points[i], points[i+1]):
            if p not in vertices:
                vertices.append(p)
            indices.append(vertices.index(p))

def loft(rows, color, lid=None):
    face(color,*reversed(rows[0]))
    for a,b in zip(rows,rows[1:]):
        for i in range(len(a)):
            face(color,a[i-1],a[i],b[i],b[i-1])
    face(lid or color,*rows[-1])

def block(x,y,z,w,h,d,c='mist',t=.84,shift=0,top=None,cut=.15):
    rows=[]
    for k in (0,1):
        a,b = w/2*(t if k else 1), d/2*(t if k else 1)
        r=min(a,b)*cut*2
        rows.append([(x+i,y+h*k,z+j+shift*k) for i,j in
                     [(-a,-b+r),(-a,b-r),(-a+r,b),(a-r,b),(a,b-r),(a,-b+r),(a-r,-b),(-a+r,-b)]])
    loft(rows,c,top)

def deck(stations,c='slate',depth=.8):
    rows=[]
    for z,left,right,y in stations:
        rows.append([(left,y-depth,z),(right,y-depth,z),(right,y,z),(left,y,z)])
    loft(rows,c)

def hull(L,B,H):
    stations=[(-.50,.61),(-.42,.87),(-.26,1),(.17,1),(.30,.84),(.42,.51),(.50,.035)]
    rows=[]
    for z,s in stations:
        a=B*s/2
        rows.append([(x*a,y*H,z*L) for x,y in
            [(-.46,-.84),(.46,-.84),(.86,-.46),(.95,-.045),(.96,.066),(1,1),(-1,1),(-.96,.066),(-.95,-.045),(-.86,-.46)]])
    for p,q in zip(rows,rows[1:]):
        for i,c in enumerate('brick brick brick night steel brick steel night brick brick'.split()):
            j=(i+1)%10
            face(c,p[i],p[j],q[j],q[i])
    face('steel',*reversed(rows[0]))
    face('steel',*rows[-1])

def tower(x,y,z,s,n):
    def tier(a,b,w,h,d,c,t=.85,offset=0):
        block(x,y+a*s,z+b*s,w*s,h*s,d*s,c,t,offset*s)
    tier(0,0,1.22,.64,1.92,'steel')
    tier(.62,.16,.96,.52,1.16,'mist',.7)
    tier(1.12,.25,1.12,.13,.83,'glass',1.04)
    tier(1.25,.25,1.21,.09,.9,'mist',.93)
    tier(1.31,.02,.46,n,.49,'steel',.28,-.15)
    tier(1.28+n*.68,-.09,.78,.07,.35,'slate')
    tier(1.27+n,-.12,.54,.21,.22,'mist',.87)
    tier(1.44+n,-.12,.054,.35,.054,'charcoal')
    tier(.54,-.58,.58,1.07,.57,'steel',.74,-.16)
    tier(1.6,-.74,.45,.16,.45,'charcoal')

def pad(x,y,z,r):
    for i in range(12):
        a,b=math.pi*i/6,math.pi*(i+1)/6
        face('ivory',*((x+k*r*math.sin(t),y,z+k*r*math.cos(t))
                       for t,k in [(a,.92),(a,1),(b,1),(b,.92)]))
    for side in (-1,1):
        block(x+side*r*.3,y-.015,z,.13*r,.05,r,'ivory',1)
    block(x,y-.02,z,.52*r,.046,.12*r,'ivory',1)

def carrier(kind,L,B,H):
    hull(L,B,H)
    y=H+.7
    if kind=='moskva':
        deck([(-.5*L,-12,12,y),(-.43*L,-17,17,y),(-.09*L,-16,16,y),(-.04*L,-10,10,y)])
        for x,z in [(0,-.416),(-8,-.27),(8,-.27),(0,-.13)]:
            pad(x,y+.02,z*L,6)
        tower(0,H,.082*L,15,1.3)
        block(0,H,.26*L,10,6,17,'steel',.62)
        return
    kiev=kind=='kiev'
    wide=kind.startswith('ulyanovsk')
    b=26 if kiev else 41 if wide else 35
    stations=[(-.5,-.75,.57,0),(-.43,-1,.76,0),(-.19,-1,.88,0),(.12,-.8,.88,0)]
    stations+=([(.22,-.73,.52,0),(.27,-.62,.06,0)] if kiev else
               [(.26,-.64,.66,0),(.38,-.59,.56,1),(.5,-.57,.55,6)])
    deck([(z*L,l*b,r*b,y+h) for z,l,r,h in stations],depth=1.6)
    x=.52*b
    block(x,y,-.025*L,14,6,74 if kiev else 59,'steel',.82)
    tower(x,y+6,.024*L,11 if wide else 13,1.1)
    block(x,y+5,-.09*L,8,16,10,'mist',.44,-3,'charcoal')
    for i in range(9):
        z=(-.451+.069*i)*L
        block(-b*.19,y-.012,z,.84,.053,.041*L,'ivory',1,.013*L)
    for i in range(4 if kiev else 3):
        pad(-.59*b,y+.02,(-.36+.145*i)*L,6.5)
    for i in range(3):
        block(.33*b,y-.01,(-.39+.09*i)*L,8,.06,1.2,'amber',1)
    if kiev:
        block(0,H,.33*L,12,5,18,'steel',.7)
    else:
        for x in (-.43*b,.43*b):
            deck([(.26*L,x-.35,x+.35,y+.08),(.38*L,x-.35,x+.35,y+1.08),
                  (.499*L,x-.35,x+.35,y+6.08)],'ivory',.12)
        if wide:
            block(32,H,-45,13,1,50,'mist',1)

def surface(L,B,H,z,s,n,stacks,back,bumps):
    hull(L,B,H)
    block(0,H,-.02*L,.75*B,.35*H,.5*L,'steel',.89,top='brick')
    base=1.35*H
    tower(0,base,z*L,s,n)
    for i in range(stacks):
        block(0,base,(z-.15-.096*i)*L,.42*B,1.57*H,.063*L,'mist',.78,-.027*L,'charcoal')
    if back:
        block(0,base,-.20*L,.61*B,back,.105*L,'mist',.68,top='slate')
        pad(0,H+.03,-.373*L,.37*B)
    for p in bumps:
        block(0,H if abs(p)>.25 else base,p*L,B*.46,H*.53,L*.07,'steel',.68)
    if n>1.4:
        for side in (-1,1):
            for i in range(4):
                block(side*.39*B,H,(.08+.05*i)*L,.16*B,H*.81,.037*L,'slate',.8,-.016*L)

def save(name,label,feature,L):
    status='未成・完成想像図' if 'unfinished' in name else '就役実績あり'
    data=bytearray()
    views,acc,prims,mats=[],[],[],[]
    def pack(rows,index=False):
        while len(data)%4:
            data.append(0)
        start=len(data)
        for row in rows:
            data.extend(struct.pack('<H' if index else '<3f',*row))
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(data)-start,target=34963 if index else 34962))
        acc.append(dict(bufferView=len(views)-1,count=len(rows),componentType=5123 if index else 5126,
                        type='SCALAR' if index else 'VEC3',min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows)))))
        return len(acc)-1
    for mat,(v,i) in parts.items():
        prims.append(dict(attributes=dict(POSITION=pack(v)),indices=pack([(a,) for a in i],True),material=len(mats)))
        mats.append(dict(name=mat,pbrMetallicRoughness=dict(baseColorFactor=[*palette[mat],1],metallicFactor=0,roughnessFactor=.91)))
    doc=dict(asset=dict(version='2.0',generator='Cold Sea Miniatures'),scene=0,scenes=[dict(nodes=[0])],
             nodes=[dict(name=name,mesh=0,extras=dict(status=status,label=label))],
             meshes=[dict(name=name,primitives=prims)],materials=mats,accessors=acc,bufferViews=views,
             buffers=[dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+base64.b64encode(data).decode())])
    (ROOT/(name+'.gltf')).write_text(json.dumps(doc,separators=(',',':'))+'\n')
    catalog.append(f'| [{label}]({name}.gltf) | {status} | {L} | {feature} |')
    parts.clear()

catalog=['''# ソ連冷戦期の代表艦と艦級

ゲーム用の単一固定メッシュ。水線中央を原点、Y 上、+Z 艦首。長さはゲーム内の目安（m）。色・比率・甲板標示はいずれも創作で、改装時点や実艦の細部は再現していない。就役は級内に就役例があることを示す。

級名には西側呼称を含む。ローマ字転写や艦種訳は資料によって異なる。モスクワはヘリ巡洋艦、キーロフは原子力艦を指す。クズネツォフは改名前後を個別にモデル化していない。ウリヤノフスクの外観は仮想。未成の確認に [BIISS Journal, 1995](https://www.biiss.org/storage/uploads/pdfs/4d526626ac191123d7051db393544a6f.pdf#page=29) を参照。

再生成は `python3 generate.py`、読み込み検査は `blender -b -t 1 --factory-startup --python-exit-code 1 -P verify.py`。

|代表艦・級|状態|長さ|主な外形|
|---|---|---:|---|''']
for name,label,feature,L,B,H in [
 ('moskva','モスクワ級','前寄りの艦橋と後部ヘリ甲板',190,30,9),
 ('kiev','キエフ級','片側に張り出す短い航空甲板',270,34,13),
 ('admiral-kuznetsov','アドミラル・クズネツォフ','反り上がる全通甲板',305,37,15),
 ('ulyanovsk-unfinished','ウリヤノフスク','広幅甲板と短い艦橋',325,42,17)]:
    carrier(name,L,B,H)
    save(name,label,feature,L)

def submarine(L,B,R,sail,height,flat,spine):
    rows=[]
    for z,a in [(-.5,.075),(-.44,.23),(-.33,.66),(-.21,.95),(-.12,1),(.23,1),(.38,.96),(.45,.77),(.485,.44),(.5,.12)]:
        def curve(k):
            return math.copysign(abs(k)**flat,k)
        rows.append([(B*.5*a*curve(math.cos(i*math.pi/8)),R*(a*curve(math.sin(i*math.pi/8))-.56),z*L)
                     for i in range(16)])
    for p,q in zip(rows,rows[1:]):
        for i in range(16):
            j=(i+1)%16
            face('charcoal' if i in range(2,6) else 'night',p[i],p[j],q[j],q[i])
    face('night',*reversed(rows[0]))
    face('night',*rows[-1])
    y=.44*R
    if spine:
        block(0,y-.84,-L*.045,B*.66,spine+.84,L*.518,'charcoal',.77,top='night',cut=.36)
    base=y+spine
    block(0,base-.63,L*sail,B*.32,height+.63,L*.133,'night',.74,-height*.15,'slate',.41)
    block(0,base+height-.11,L*sail,.19*B,.3,L*.06,'charcoal',.91)
    for j in (0,1):
        block(0,base+height,L*(sail-.024*j),B*.022,height*(.4-.13*j),B*.022,'slate')
    for side in (-1,1):
        block(side*.42*B,-.58*R,-.402*L,B*.87,R*.118,.082*L,'charcoal',.8,-.01*L)
    block(0,-1.39*R,-.416*L,.119*B,1.85*R,.077*L,'night',.66,-.023*L)
    if flat<.85:
        block(0,y-.55,.283*L,.64*B,.67,.16*L,'slate',.78)
    if sail>.1:
        block(0,base+.52*height,L*sail,B*.88,.095*R,.035*L,'charcoal',.91)

for name,label,feature,*args in [
 ('foxtrot','フォックストロット級','細い船体と長い上部甲板',90,8,4,.045,5,.79,1),
 ('kilo','キロ級','丸い艦首と短い船体',75,11,5,.095,5,1,0),
 ('victor-iii','ヴィクターIII級','流線形の船体と低いセイル',105,11,5,.124,4,1,0),
 ('oscar-ii','オスカーII級','幅広の肩と中央寄りのセイル',155,19,6,.049,6,.68,0),
 ('typhoon','タイフーン級','非常に広い背と後寄りのセイル',175,25,8,-.096,7,.59,1),
 ('delta-iv','デルタIV級','高く長い背の張り出し',165,13,6,.163,6,.94,4),
 ('november','ノヴェンバー級','細長い胴と前寄りの高いセイル',110,10,4.8,.17,6,1,0)]:
    submarine(*args)
    save(name,label+'（潜水艦）',feature,args[0])

surfaces=[
 ('kirov','キーロフ級（原子力巡洋艦）','高い塔と長い前甲板',250,29,11,.085,18,1.72,1,13,[.32]),
 ('slava','スラヴァ級','両舷の段状突起と後部甲板',185,21,8,.12,12,1.5,1,6,[.34]),
 ('sverdlov','スヴェルドロフ級巡洋艦','細長い船体と前後の段差',210,22,8,.14,10,1.27,2,0,[.35,.26,-.299,-.39]),
 ('kotlin','コトリン級駆逐艦','低い艦橋と二本の煙突',125,13,5,.15,7,1.11,2,0,[.33,-.35]),
 ('kashin','カシン級駆逐艦','高い中央構造と細い船尾',145,16,6,.13,9,1.3,2,0,[.34,-.29]),
 ('kresta-i','クレスタI級巡洋艦','細塔と低い後部構造',155,18,7,.13,10,1.63,1,4,[.32]),
 ('kresta-ii','クレスタII級巡洋艦','前寄りの幅広い塔と高い後部構造',160,18,7,.17,12,1.23,2,8,[.34]),
 ('kara','カラ級巡洋艦','高い塔と大きな後部構造',175,19,8,.108,13,1.6,1,10,[.33,.235]),
 ('kynda','キンダ級巡洋艦','中央寄りの塔と前後の低い突起',145,16,6,.074,9,1.81,1,0,[.29,-.29,-.385]),
 ('sovremenny','ソヴレメンヌイ級駆逐艦','前後の突起と角張った艦橋',155,18,7,.14,11,1.44,2,0,[.34,-.345]),
 ('udaloy','ウダロイ級駆逐艦','長い後部甲板と二段の前甲板',165,19,7,.103,10,1.34,1,9,[.34,.253]),
 ('osa','オーサ級高速艇','短い船体と低い中央キャビン',40,8,2,.034,3.9,.78,0,0,[.32,-.34]),
]
for name,label,feature,*args in surfaces:
    surface(*args)
    save(name,label,feature,args[0])
(ROOT/'catalog.md').write_text('\n'.join(catalog)+'\n',encoding='utf8')

