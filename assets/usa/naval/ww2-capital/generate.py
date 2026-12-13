"""Generate original static low-poly US ships. Python 3, no dependencies."""
from pathlib import Path
import json, math, struct, base64, hashlib

ROOT = Path(__file__).resolve().parent
SHIPS = [
 [
  "Enterprise CV-6",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/e/enterprise-cv-6-vii.html"
 ],
 [
  "Essex CV-9",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/e/essex-iv.html"
 ],
 [
  "Iowa BB-61",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/i/iowa-iii.html"
 ],
 [
  "North Carolina BB-55",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/n/north-carolina-iii.html"
 ],
 [
  "Lexington CV-2",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/l/lexington-cv-2-iv.html"
 ],
 [
  "Wasp CV-7",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/w/wasp-viii.html"
 ],
 [
  "Ranger CV-4",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/r/ranger-ix.html"
 ],
 [
  "Independence CVL-22",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/i/independence-iv.html"
 ],
 [
  "Casablanca CVE-55",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/c/casablanca.html"
 ],
 [
  "Bogue CVE-9",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/b/bogue-i.html"
 ],
 [
  "South Dakota BB-57",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/s/south-dakota-ii.html"
 ],
 [
  "Pennsylvania BB-38",
  "https://www.history.navy.mil/content/history/nhhc/research/histories/ship-histories/danfs/p/pennsylvania-ii.html"
 ],
 [
  "Colorado BB-45",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/c/colorado-iii.html"
 ],
 [
  "Tennessee BB-43",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/t/tennessee-bb-43-v.html"
 ],
 [
  "New Mexico BB-40",
  "https://www.history.navy.mil/research/histories/ship-histories/danfs/n/new-mexico.html"
 ],
 [
  "Nevada BB-36",
  "https://www.history.navy.mil/content/history/nhhc/research/histories/ship-histories/danfs/n/nevada-ii.html"
 ],
 [
  "Alaska CB-1",
  "https://www.history.navy.mil/content/history/nhhc/research/histories/ship-histories/danfs/a/alaska-iii.html"
 ]
]
# Stylised game envelopes and graphic motifs
STYLES = [
    (250,34,16, 'fleet', '細身の艦橋と濃紺の飛行甲板'),
    (270,42,18, 'wide', '幅広の甲板と左舷の張り出し'),
    (270,33,9, 'swift', '長い前甲板と背の高い艦橋'),
    (220,34,9, 'twin', '離れた二本の煙突と段状艦橋'),
    (270,36,17, 'slab', '右舷の長大な煙突'),
    (225,33,15, 'short', '短い艦橋と明るい甲板縁'),
    (220,32,15, 'edges', '後部両舷に並ぶ小煙突'),
    (190,28,14, 'row', '細長い船体と右舷の煙突列'),
    (155,31,14, 'square', '角の残る短い甲板と小艦橋'),
    (150,27,15, 'merchant', '高い舷側と絞った甲板端'),
    (210,34,9, 'compact', '中央に集中した上構'),
    (185,32,8, 'tripod', '傾斜支柱と後方の高い楼'),
    (190,31,8, 'cage', '二つの籠形を抽象化した塔'),
    (190,36,8, 'block', '重厚な段状の塔と広い船体'),
    (190,33,8, 'step', '前後で高さの異なる角形の楼'),
    (175,31,8, 'low', '短い船体と低い後楼'),
    (245,28,8, 'cruiser', '細い船体と単一の大煙突'),
]
PALETTE = dict(keel='833e38', boot='1f2a35', navy='435a73', grey='8197a7',
               light='afbfca', shade='304455', timber='ba9973', deck='516c84',
               paint='e6dfc8', brass='d49b48')

def build(i):
    name, url = SHIPS[i]
    length, beam, h, style, _ = STYLES[i]
    cv = ' CV' in name
    groups = {}

    def face(color, *points):
        vertices, indices = groups.setdefault(color, ({}, []))
        ids = [vertices.setdefault(tuple(round(a, 4) for a in p), len(vertices)) for p in points]
        for k in range(2, len(ids)):
            indices.extend((ids[0], ids[k-1], ids[k]))

    def solid(bottom, top, color, cap=None, floor=True):
        # Top loop faces +Y
        if cap is not False:
            face(cap or color, *top)
        if floor:
            face(color, *bottom[::-1])
        for j in range(len(top)):
            face(color, bottom[j-1], bottom[j], top[j], top[j-1])

    def block(x, y, z, w, height, depth, color='grey', cut=.14, scale=1, shift=0, cap=None):
        a, b = w/2, depth/2
        c = min(w, depth)*cut
        outline = [(-a,-b+c),(-a,b-c),(a-c,b),(a,b-c),(a,-b+c),(a-c,-b),(-a+c,-b)]
        outline.insert(2, (-a+c,b))
        if not cut:
            outline = [(-a,-b),(-a,b),(a,b),(a,-b)]
        solid([(x+u,y,z+v) for u,v in outline],
              [(x+u*scale,y+height,z+v*scale+shift) for u,v in outline], color, cap)

    def ring(profile, y, w, l):
        return [(s*u*w/2,y,v*l/2) for s in (-1,1)
                for v,u in (profile if s<0 else profile[::-1])]

    wide = style in ('merchant','square','block','compact')
    profile = [(-1,.32 if wide else .16),(-.89,.72),(-.61,.96),(-.25,1),
               (.26,1),(.58,.91 if wide else .78),(.84,.42), (1,.025)]
    width = beam*(.8 if cv else 1)
    prev = ring(profile,-8,width*.58,length*.81)
    for y,w,l,color in [(-3,.92,.94,'keel'),(-.7,.95,.965,'keel'),
                         (.7,.97,.97,'boot'),(h*.55,1,.99,'navy'),
                         (h-.5,1,1,'grey'),(h,1,1,'light')]:
        top = ring(profile,y,width*w,length*l)
        solid(prev,top,color,('navy' if cv else 'timber') if y==h else False, y==-3)
        prev = top

    def mast(x,y,z,size):
        block(x,y,z,1.3,size,1.3,'shade',scale=.46)
        block(x,y+size*.65,z,9,.55,.7,'light',0)
        block(x,y+size-.7,z,4,1.4,.65,'grey',0)

    def stack(x,y,z,w,t,d):
        block(x,y,z,w,t,d,'grey',.27, .94,-1)
        block(x,y+t,z-1,w,1.3,d,'boot',.27)

    if cv:
        small = i in (7,8,9)
        d = length*(.89 if small else .96)
        aft, bow = (.91,.92) if style in ('wide','square') else (.67,.74)
        edge = [(-1,aft),(-.9,1),(.83,1),(1,bow)]
        solid(ring(edge,h,beam*.94,d),ring(edge,h+1.4,beam,d),'light',
              'navy' if i in (0,4,7,9) else 'deck')
        y = h+1.4
        for s in (-1,1):
            block(s*beam*.335,y,0,.48,.08,d*.97,'paint',0)
            for j in range(-3,4):
                z = d*j*.105
                block(s*width*.48,h*.64,z,2,3,d*.074,'shade',0)
                block(s*width*.49,h*.84,z,3,1,d*.082,'grey')
            for j in (-1,1):
                block(s*beam*.22,y,j*d*.46,beam*.16,.09,1,'brass',0)
        for j in range(-7,8):
            block(0,y,j*d*.06,.65,.08,d*.033,'paint',0)
        if style in ('wide','short'):
            block(beam*.48,h,-8,10,1.39,14,'light',cap='deck')
        x,z = -beam*.414, d*[.07,.11,0,0,.15,.06,.04,.13,.08,.03][i]
        k = .63 if small else (.8 if style in ('edges','short') else 1)
        block(x,y,z,6*k,8*k,19*k,'grey',scale=.86)
        for j in range(2):
            block(x,y+(8+j*2)*k,z+3*k,7*k,k,12*k,'light')
            block(x,y+(9+j*2)*k,z+3*k,6*k,k,11*k,'shade')
        mast(x,y+12*k,z,13*k)
        if style in ('edges','row'):
            for s in ((-1,1) if style=='edges' else (-1,)):
                for j in range(3 if style=='edges' else 4):
                    stack(s*beam*.49,h-2,-d*.12-j*8,2.7,6,3.8)
        elif not small:
            size = [15,19,0,0,37,10][i]
            stack(x,y,z-size/2-6,6,17 if style=='slab' else 12,size)
    else:
        old = i in range(11,16)
        t = [0,0,26,22,0,0,0,0,0,0,24,15,19,23,18,16,21][i]
        f = length*(.092 if old else .122)
        block(0,h,0,beam*.68,3,length*.38,'grey',.28,.95,cap='deck')
        for s in (-1,1):
            for j in range(4):
                block(s*beam*.34,h,(j-1.5)*length*.074,5,4,6,'grey',.35,.83,cap='navy')
            for j in range(2 if old or s>0 else 1):
                z = s*length*((.32 if old else .30)-j*.09)
                base = 1+j*4
                block(0,h,z,12,base,12,'navy',.34)
                block(0,h+base,z,13,4,13,'grey',.29,.78,cap='light')
                block(0,h+base+2,z+s*10,3,1.45,10,'shade',0)
        aft_ratio = dict(tripod=.97,cage=.97,step=.73,low=.3,block=.6).get(style,.45)
        for z,u in ((f,t),(-f,t*aft_ratio)):
            w = 8 if style in ('tripod','cage','cruiser') else 12
            block(0,h+3,z,w,u,w+1,'grey',.24,.54)
            for j in range(3):
                a = h+3+u*(.38+.24*j)
                block(0,a,z,w+3-j,1,w+1-j,'light',.22)
                block(0,a+1,z,w+1-j,1,w-j,'shade',.22)
            if style=='cage':
                for s in (-1,1):
                    for j in (-1,0,1):
                        block(s*4,h+3,z+j*4,.68,u,.68,'light',0,1,-j*3)
            if style=='step':
                block(0,h+3,z-4,10,u*.65,9,'grey',.09,.84,cap='navy')
            if style=='tripod':
                for s in (-1,1):
                    block(s*2,h+3,z-8,1,u,1,'light',0,1,8)
            if z>0 or style!='low':
                mast(0,h+3+u,z,11 if z>0 else 7)
        if style in ('swift','twin','cage'):
            for s in (-1,1):
                stack(0,h+3,s*length*(.05 if style=='twin' else .039),8,t*.64,10)
        else:
            stack(0,h+3,-3,10,t*.75,15 if style in ('compact','cruiser') else 10)
    return encode(name, groups)

def encode(name, groups):
    buf = bytearray()
    access, views, mats, prim = [], [], [], []
    def add(values, pos):
        buf.extend(bytes(-len(buf)%4))
        raw = b''.join(struct.pack('<3f', *v) if pos else struct.pack('<H',v) for v in values)
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(raw),
                          target=34962 if pos else 34963))
        buf.extend(raw)
        item = dict(bufferView=len(views)-1, componentType=5126 if pos else 5123,
                    type='VEC3' if pos else 'SCALAR', count=len(values))
        if pos:
            p = list(struct.iter_unpack('<3f', raw))
            item.update(min=list(map(min,zip(*p))), max=list(map(max,zip(*p))))
        access.append(item)
        return len(access)-1

    for color,(verts,ids) in groups.items():
        rgb = [(v/255)**2.2 for v in bytes.fromhex(PALETTE[color])]
        mats.append(dict(name=color,pbrMetallicRoughness=dict(
            baseColorFactor=[round(v,4) for v in rgb]+[1],metallicFactor=0,roughnessFactor=.92)))
        prim.append(dict(attributes=dict(POSITION=add(verts,True)),
                         indices=add(ids,False),material=len(mats)-1))
    uri = 'data:application/octet-stream;base64,'+base64.b64encode(buf).decode()
    return dict(asset=dict(version='2.0',generator='US fleet miniatures'), scene=0,
                scenes=[dict(nodes=[0])],nodes=[dict(name='USS '+name,mesh=0)],
                meshes=[dict(name='silhouette',primitives=prim)],materials=mats,
                buffers=[dict(byteLength=len(buf),uri=uri)],accessors=access,bufferViews=views)


def check(doc):
    buf, = doc['buffers']
    data = base64.b64decode(buf['uri'].split(',')[1],validate=True)
    assert len(data)==buf['byteLength']
    def read(idx,fmt):
        ac = doc['accessors'][idx]
        view = doc['bufferViews'][ac['bufferView']]
        start = view['byteOffset']
        assert start%4==0 and start+view['byteLength']<=len(data)
        rows = list(struct.iter_unpack(fmt,data[start:start+view['byteLength']]))
        assert len(rows)==ac['count']
        return rows
    count = 0
    for p in doc['meshes'][0]['primitives']:
        pos = p['attributes']['POSITION']
        v = read(pos,'<3f')
        assert all(math.isfinite(x) for pt in v for x in pt)
        for op in (min,max):
            assert list(map(op,zip(*v)))==doc['accessors'][pos][op.__name__]
        assert p['material']<len(doc['materials'])
        ids = [n for n, in read(p['indices'],'<H')]
        assert len(ids)%3==0 and max(ids)<len(v)
        for j in range(0,len(ids),3):
            a,b,c = [v[n] for n in ids[j:j+3]]
            x,y,z = [m-n for m,n in zip(b,a)]
            u,r,w = [m-n for m,n in zip(c,a)]
            assert math.hypot(y*w-z*r,z*u-x*w,x*r-y*u)>1e-6
            count += 1
    return count


def export(limit):
    catalog = ['# 米海軍の大型艦 | 第二次世界大戦', '',
        '就役した代表艦を各級1点収録。艦名は米海軍史料（NHHC / DANFS）へのリンク。Enterprise は Yorktown 級 CV-6 で、CVN-65 とは別艦。ほかは級名と同名の代表艦。', '',
        '右手系、Y 上、+Z 艦首、原点は中央水線。全長はゲーム用の目安。各ファイルは埋込 glTF 2.0、単一の固定メッシュで、船体・甲板・上構を含む。色別にマット材を分け、面法線は読込側で生成。', '',
        '史料は名称・分類の照合に使用。特定時点の改装状態・塗装・構造物の形と配置は未考証。各艦の特徴は識別用に誇張し、内部や可動・運用機能は含まない。', '',
        'このフォルダで `python3 generate.py` を実行して再生成し、`blender -b -t 1 --factory-startup --python-exit-code 1 -P generate.py` で読み込みを検証。', '',
        '|代表艦|分類|ファイル|概算全長|デザイン上の特徴|','|---|---|---|---:|---|']
    results = []
    try:
        import bpy
    except ImportError:
        bpy = None
    for i,(name,url) in enumerate(SHIPS[:limit]):
        slug = name.lower().replace(' ','-')+'.gltf'
        file = ROOT/slug
        if not bpy:
            file.write_text(json.dumps(build(i),separators=(',',':'))+'\n')
        raw = file.read_bytes()
        doc = json.loads(raw)
        n = check(doc)
        if bpy:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            assert bpy.ops.import_scene.gltf(filepath=str(file))=={'FINISHED'}
            obj, = bpy.context.scene.objects
            assert obj.type=='MESH' and len(obj.data.polygons)==n
            assert not obj.data.validate()
            assert abs(obj.dimensions.y-STYLES[i][0])<.01
        kind = dict(CV='空母',CVL='軽空母',CVE='護衛空母',BB='戦艦',CB='大型巡洋艦')[name.split()[-1].split('-')[0]]
        catalog.append(f'|[{name}]({url})|{kind}|[{slug}]({slug})|{STYLES[i][0]}|{STYLES[i][-1]}|')
        results.append(dict(file=slug,triangles=n,sha256=hashlib.sha256(raw).hexdigest()))
        print('OK',slug,n)
    if bpy:
        report = dict(blender=bpy.app.version_string,checks=['buffer bounds','indices','finite positions',
            'min/max','triangle area','Blender import','mesh validation','game length'],passed=results)
        (ROOT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    else:
        (ROOT/'catalog.md').write_text('\n'.join(catalog)+'\n', encoding='utf-8')


if __name__ == '__main__':
    export(len(SHIPS))

