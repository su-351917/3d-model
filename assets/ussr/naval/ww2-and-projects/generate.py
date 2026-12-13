"""Generate independent, flat-shaded fleet miniatures. No external dependencies."""
from pathlib import Path
import base64
import json
import math
import struct

ROOT = Path(__file__).resolve().parent
# Game length, beam, height unit, bridge tiers, funnel centers, silhouette study
ships = [
    ('unfinished-if/sovetsky-soyuz-23','ソビエツキー・ソユーズ（23）戦艦',270,39,9,4,[.044,-.115],'広い甲板と太い二本煙突'),
    ('unfinished-if/kronshtadt-69','クロンシュタット（69）大型巡洋艦',250,31,8,3,[.025,-.085],'低めの艦橋と寄せた二本煙突'),
    ('unfinished-if/stalingrad-82','スターリングラード（82）大型巡洋艦・戦後',275,33,8,5,[.058,-.132],'細長い船体と高い塔、離れた煙突'),
    ('planned-if/project-24','Project 24 戦艦構想',290,43,10,5,[-.034],'幅広の船体と集合煙突に見立てた中央の大きな塊'),
    ('commissioned/marat-gangut','マラート（ガングート級）戦艦',185,28,6,4,[.133,-.153],'前後に分かれた楼と平たい中央甲板'),
    ('commissioned/kirov-26','キーロフ（26）巡洋艦',190,18,6,3,[.042,-.102],'細い塔と左右に張る艦橋翼'),
    ('commissioned/maxim-gorky-26-bis','マクシム・ゴーリキー（26-bis）巡洋艦',190,18,6,4,[.04,-.103],'幅のある段状艦橋'),
    ('commissioned/chapayev-68k','チャパエフ（68K）軽巡洋艦・戦後竣工',200,20,6,4,[.057,-.056],'前後の高い甲板と中央寄りの煙突'),
    ('commissioned/leningrad-1','レニングラード（1）嚮導駆逐艦',130,12,4,3,[.061,-.079],'尖った艦尾と高い前楼'),
    ('commissioned/minsk-38','ミンスク（38）レニングラード級嚮導駆逐艦',130,12,4,2,[.048,-.09],'広い艦尾と低い前楼'),
    ('commissioned/tashkent','タシュケント 嚮導駆逐艦',140,14,4.6,3,[.052,-.063],'青みの強い舷側と後傾した煙突'),
    ('commissioned/gnevny-7','グネフヌイ（7）駆逐艦',110,11,3.8,2,[.025],'単煙突'),
    ('commissioned/soobrazitelny-7u','ソオブラジーテリヌイ（7U）駆逐艦',112,11,3.8,2,[.054,-.087],'二本煙突と後部の小楼'),
    ('commissioned/shchuka-class','シチューカ級 潜水艦',58,6,2,1,[],'短いセイルと丸い船首'),
    ('commissioned/s-class','S級 潜水艦',78,7,2.4,2,[],'前寄りの二段セイル'),
    ('commissioned/k-class','K級 潜水艦',98,8,2.8,3,[],'長い上甲板と高いセイル'),
]
colors = dict(oxide='863e37', boot='222f39', steel='637c8b', ice='98adba',
              shadow='374e5e', deck='a48a69', glass='204456', rim='cedad7',
              coral='c44832', blue='5889a9', pine='425d59')


class Hull:
    def __init__(self, name):
        self.name = name
        self.faces = {}
        self.pts = []
        self.lookup = {}

    def face(self, color, *points):
        ids = []
        for p in points:
            key = tuple(round(x, 4) for x in p)
            if key not in self.lookup:
                self.lookup[key] = len(self.pts)
                self.pts.append(key)
            ids.append(self.lookup[key])
        for i in range(2, len(ids)):
            self.faces.setdefault(color, []).extend((ids[0], ids[i-1], ids[i]))

    def loft(self, rings, paint, cap):
        self.face(cap, *reversed(rings[0]))
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)):
                self.face(paint[i], a[i-1], a[i], b[i], b[i-1])
        self.face(cap, *rings[-1])

    def block(self, z, y, w, d, h, color, taper=1, lean=0, x=0):
        # Chamfered horizontal footprints, wound towards +Y.
        outline = [(-.7,1),(.7,1),(1,.55),(1,-.55),(.7,-1),(-.7,-1),(-1,-.55),(-1,.55)]
        rings = [[(x+a*w*s/2, y+h*t, z+b*d*s/2+lean*t) for a,b in outline]
                 for t,s in [(0,1),(1,taper)]]
        self.loft(rings, [color]*8, color)

    def write(self, path):
        buf = bytearray()
        views, acc, prim, mats = [], [], [], []

        def pack(rows, fmt, kind, code, target):
            buf.extend(bytes(-len(buf) % 4))
            raw = b''.join(struct.pack('<'+fmt, *r) for r in rows)
            acc.append(dict(bufferView=len(views), componentType=code, count=len(rows), type=kind))
            views.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(raw), target=target))
            buf.extend(raw)

        pack(self.pts, '3f', 'VEC3', 5126, 34962)
        acc[0].update(min=list(map(min,zip(*self.pts))), max=list(map(max,zip(*self.pts))))
        for col, ix in self.faces.items():
            rgba = [round((i/255)**2.2,5) for i in bytes.fromhex(colors[col])] + [1]
            mats.append(dict(name=col, pbrMetallicRoughness=dict(
                baseColorFactor=rgba, metallicFactor=0, roughnessFactor=.9)))
            prim.append(dict(attributes=dict(POSITION=0), indices=len(acc), material=len(mats)-1))
            pack([(i,) for i in ix], 'H', 'SCALAR', 5123, 34963)
        uri = 'data:application/octet-stream;base64,' + base64.b64encode(buf).decode()
        data = dict(asset=dict(version='2.0', generator='Baltic Miniatures'), scene=0,
                    scenes=[dict(nodes=[0], name=path.parent.name)],
                    nodes=[dict(name=self.name,mesh=0)], meshes=[dict(name=self.name, primitives=prim)],
                    buffers=[dict(byteLength=len(buf),uri=uri)], bufferViews=views,
                    accessors=acc, materials=mats)
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data,separators=(',',':'))+'\n', encoding='utf8')
        return [round(b-a,1) for a,b in zip(acc[0]['min'],acc[0]['max'])]


def build(slug, title, L, W, H, tiers, stacks, note):
    name = slug.split('/')[1]
    hull = Hull(name)
    block = hull.block
    if not stacks:
        rings = []
        for z,s in [(-.5,.07),(-.4,.52),(-.25,.93),(-.12,1),(.18,1),(.36,.88),(.46,.59),(.5,.14)]:
            rings.append([(W*.5*s*math.cos(i*math.pi/6), W*(.49*s*math.sin(i*math.pi/6)-.29),
                           z*L) for i in range(12)])
        hull.loft(rings,['pine']*6+['boot']*6,'shadow')
        block(0,.08*W,.48*W,(.64+.04*tiers)*L,.16*W,'pine',.93)
        mid = [0,0,.075,.02][tiers]*L
        for i in range(tiers):
            block(mid,.23*W+i*.43*H,.39*W,(.12+.026*tiers)*L*(1-.2*i),.44*H,'shadow',.88)
        y = .23*W+tiers*.43*H
        block(mid,y,.36*W,.085*L,.15*H,'pine')
        for j in (-1,1):
            block(mid+j*.018*L,y,.044*W,.044*W,(.7+.17*j)*H,'boot')
        block(-.412*L,-.29*W,1.24*W,.045*L,.08*W,'pine',.78)
    else:
        stern = .13 if name=='leningrad-1' else .64 if name=='minsk-38' else .42
        rings = []
        for z,s,r in [(-.5,stern,1),(-.45,.77,1),(-.34,.94,1),(-.18,1,1),
                      (.14,1,1),(.27,.88,1),(.38,.58,1.06),(.46,.24,1.2),(.5,.025,1.43)]:
            side = [(1,r),(.98,.09),(.96,-.09),(.76,-.88),(.4,-1.11)]
            outline = side + [(-x,y) for x,y in reversed(side)]
            rings.append([(x*W*s/2,y*H,z*L) for x,y in reversed(outline)])
        steel = 'blue' if name=='tashkent' else 'steel'
        deck = 'deck' if L>150 else 'shadow'
        hull.loft(rings,[deck,steel,'boot']+['oxide']*5+['boot',steel],steel)
        old = name.startswith('marat')
        f = .207 if old else .15
        width = .32 if name=='kirov-26' else .52
        block(f*L,H,W*.72,L*.108,H*.58,steel,.89)
        for i in range(tiers):
            block(f*L,H*(1.57+i*.45),W*width*(1-.1*i),L*.067*(1-.095*i),H*.46,
                  'ice' if i%2==0 else steel,.88)
        top = H*(1.57+tiers*.45)
        block(f*L,top,W*.62,L*.041,.18*H,'glass')
        block(f*L,top+.18*H,W*.64,L*.044,.095*H,'rim')
        block(f*L,top+.27*H,W*.047,W*.047,1.52*H,'shadow',.52)
        block(f*L,top+1.25*H,W*.53,.042*W,.059*H,'shadow')
        aft = -.22 if old else -.178
        block(aft*L,H,.51*W,.078*L,H*(1.28 if old else .78),steel,.76)
        block(aft*L,1.76*H,.046*W,.046*W,1.66*H,'shadow',.72)
        for j,z in enumerate(stacks):
            w = W*(.39 if len(stacks)==1 else .26)
            d = L*(.084 if len(stacks)==1 else .052)
            h = H*(2.3-.24*j)
            lean = -H*(.62 if name=='tashkent' else .21)
            block(z*L,H,w,d,h,steel,.89,lean)
            block(z*L+lean,H+h,w*.94,d*.94,H*.29,'boot')
            block(z*L+lean,H+h-.05*H,w*.93,d*.93,H*.06,'coral')
        # Fixed silhouette masses. No articulation or separate equipment.
        stations = [-.35,-.07,.045,.335] if old else [-.32,.253,.346]
        if name.startswith('chapayev') or L<135:
            stations.append(-.237)
        for z in stations:
            y = H
            if .23<abs(z)<.27:
                block(L*z,H,.56*W,.079*L,.57*H,steel)
                y += .57*H
            sign = 1 if z>0 else -1
            block(L*z,y,.49*W,.062*L,.53*H,'ice',.77)
            block(L*(z+sign*.044),y+.28*H,.115*W,.056*L,.112*H,'shadow')
        for x in [-.33*W,.33*W]:
            for z in [-.093,.014]:
                block(L*z,H,.14*W,.058*L,.22*H,'rim',.77,x=x)
                block(L*z,1.22*H,.09*W,.038*L,.045*H,'deck',x=x)
    return hull.write(ROOT/(slug+'.gltf'))


if __name__ == '__main__':
    rows = []
    for ship in ships:
        slug,title,*_,note = ship
        w,h,l = build(*ship)
        rows.append(f'| [{title}]({slug}.gltf) | {slug.split("/")[0]} | {l} × {w} × {h} | {note} |')
    (ROOT/'catalog.md').write_text("""# ソ連海軍の代表艦と構想案

右手系、Y上、+Z艦首。原点は浮上時の水線中央。数値はゲーム内の外接範囲（概寸、m）。
各ファイルは色付き単一メッシュ。船体、上甲板、艦橋、煙突、マスト、固定の凸部、潜水艦のセイルなどを抽象化。内部・可動部・機能設定なし。

* commissioned は就役した艦・級の代表。戦時中の特定の改装状態や塗装を再現していない。
* unfinished-if は起工後に未成となった艦の架空の完成姿。実際の建造進捗を表すものではない。
* planned-if は計画段階の構想。Project 24 は複数案のうち特定の案や艦名を採用していない。
* 外形の差はゲームで見分けるための創作。煙突や楼の形状、配置、配色に史実の裏付けはない。大型巡洋艦は巡洋戦艦とも表記される。

| 艦・級（計画番号） | 区分 | 長 × 幅 × 全高 | 造形の目印 |
|---|---|---|---|
""" + '\n'.join(rows) + """

## 艦名・分類・時期の照合先

[戦艦](https://en.wikipedia.org/wiki/List_of_battleships_of_Russia_and_the_Soviet_Union)・[計画番号](https://en.wikipedia.org/wiki/List_of_ships_of_Russia_by_project_number)・[未成艦](https://russia-history.narod.ru/sovships.htm)・[戦後計画](https://cnrs-scrn.org/northern_mariner/vol07/tnm_7_3_51-61.pdf)・[キーロフ級](https://en.wikipedia.org/wiki/Kirov-class_cruiser)・[68K](https://www.kchf.ru/eng/ship/cruisers/kuybyshev.htm)・[嚮導駆逐艦](https://en.wikipedia.org/wiki/Leningrad-class_destroyer)・[潜水艦](https://uboat.net/allies/warships/types.html?navy=USSR&type=Submarine)

## 再生成・検査

このフォルダで `python3 generate.py`、次に `blender -b --factory-startup --python-exit-code 1 -P verify.py` を実行。結果は [validation.md](validation.md) に出力。ゲームエンジン内での表示や衝突判定は未確認。
""", encoding='utf8')

