"""Original game silhouettes. Run with Python 3, or blender -b --factory-startup --python-exit-code 1 -P generate.py to also test imports."""
from pathlib import Path
from math import sin, cos, tau, dist, isfinite
import struct
import base64
import json

root = Path(__file__).resolve().parent
palette = dict(keel='702f35', stripe='182531', steel='617b90', deck='344958',
               mist='96abb5', glass='153245', sand='c99f68', foam='d3dcd9',
               deep='253442', slate='465a68', signal='b75635')


def solid(rings, side, top=None):
    """Rings wind toward the far cap. Each consecutive pair forms a band."""
    n = len(rings[0])
    def face(mat, points):
        group = faces.setdefault(mat, [])
        for i in range(1, len(points)-1):
            group.append((points[0], points[i], points[i+1]))
    face(side if isinstance(side,str) else side[0], rings[0][::-1])
    for a,b in zip(rings,rings[1:]):
        for i in range(n):
            j = (i+1)%n
            face(side if isinstance(side,str) else side[i], [a[i], a[j], b[j], b[i]])
    face(top or side, rings[-1])


def block(mat,z,y,w,h,d,x=0,taper=1,lean=0,n=0,cap=None):
    outline = [(cos(i*tau/n),-sin(i*tau/n)) for i in range(n)] if n else [
        (-.7,1),(.7,1),(1,.7),(1,-.7),(.7,-1),(-.7,-1),(-1,-.7),(-1,.7)]
    solid([[(x+u*w*k/2,y+dy,z+dz+v*d*k/2) for u,v in outline]
           for dy,dz,k in [(0,0,1),(h,lean,taper)]],mat,cap)


def mast(z,y,h):
    block('slate',z,y,.075,h,.075,taper=.48)
    for f in [.62,.87]:
        block('mist',z,y+h*f,.85-f*.48,.042,.066)


def cabin(z,y,w,h,d):
    block('mist',z,y,w,h,d,taper=.91)
    block('glass',z,y+h*.96,w*1.06,.095,d)
    block('steel',z,y+h+.08,w*1.13,.048,d*1.09,cap='deck')


def hull(b,draft,free,tip,stern,rise):
    stations = [(-.5,stern),(-.43,stern*.55+.43),(-.28,.97),(-.1,1),
                (.17,1),(.31,.91+tip*.08),(.42,.49+tip*.5),(.5,tip)]
    def ring(z,f):
        a = f*b/2
        t = free+max(0,z-.28)*rise
        return [(a*u,y,z*length) for u,y in [
            (-.44,-draft),(.44,-draft),(.82,-draft*.65),(.94,-.05),
            (.95,.05),(1,t),(-1,t),(-.95,.05),(-.94,-.05),(-.82,-draft*.65)]]
    solid([ring(*s) for s in stations],['keel']*3+['stripe','steel','deck','steel','stripe','keel','keel'],'steel')


def surface(b,style):
    # Artistic proportions in ten longitudinal units
    tower, gap, rake, stacks, aft, peak = style
    hull(b,.38,.34,.025,.46,.65)
    block('steel',.22,.33,b*.72,.22,3.65,cap='deck')
    block('steel',1.34,.54,b*.58,tower,.94,taper=.69,cap='deck')
    cabin(1.44,.54+tower,b*.59,.19,.59)
    mast(1.12,.54+tower,peak)
    if tower>.51:
        block("slate",1.28,.45+tower,b*.82,.075,.56)
    if peak>1.55:
        for s in [-1,1]:
            block("mist",.77,.54,.055,peak*.67,.055,s*.12,lean=.35)
    for z in [.49,.49-gap][:stacks]:
        block('mist',z,.54,b*.33,tower+.34,.48,taper=.83,lean=-rake,n=4 if slug=="benson" else 10)
        block('stripe',z-rake,.54+tower+.33,b*.29,.12,.41,n=4 if slug=="benson" else 10)
    block('steel',-1.77,.33,b*.64,aft,1.08,cap='deck')
    mast(-1.65,.33+aft,peak*.63)
    for x in [-.39*b,.39*b]:
        block('foam',-.29,.46,.15,.16,.78,x,taper=.64,n=8,cap='sand')
    if slug in ('brooklyn','st-louis','atlanta'):
        block('steel',2.01,.54,.52,.25,.43,cap='deck')
        block('mist',2.01,.79,.35,.16,.34,taper=.8)
    if slug in ('northampton','portland','wichita'):
        block('steel',-1.32,.34,b*.84,.34,.82,cap='deck')
        for s in (-1,1):
            block('sand',-1.39,.65,.052,.61,.062,s*.38,lean=-.32)
    if slug in ('benson','gleaves'):
        block('steel',2.11,.34,b*.81,.116,1.93,cap='deck')
    if slug in ('gearing','allen-m-sumner'):
        block('slate',1.4,.86,b*.74,.075,.65)
    if slug=='buckley':
        block('steel',-.64,.53,.63,.12,.94,cap='deck')
    # Solid deck silhouettes
    for z,level in [(3.17,.34),(2.36,.55),(-2.91,.34),(-2.15,.33+aft)]:
        if z< -2 and z> -2.5 and stacks==1:
            continue
        if z==2.36:
            block('slate',z,.33,.44,.22,.61)
        block('mist',z,level-.01,b*.38,.22,.52,taper=.72,cap='steel')
        block('slate',z+(.42 if z>0 else -.42),level+.1,.105,.07,.62)


def submarine(b,style):
    z,d,h,poles = style
    rings = []
    for f,k in [(-5,.07),(-4,.48),(-2.8,.9),(-1,1),(2,1),(3.7,.8),(4.72,.42),(5,.09)]:
        rings.append([(b*.5*k*cos(t*tau/12),-.17+.44*k*sin(t*tau/12),f) for t in range(12)])
    solid(rings,['slate']*6+['deep']*6,'deep')
    block('slate',0,.1,.42,.21,7.91,taper=.82,cap='deck')
    block('steel',z,.3,.34,h,d,taper=.75,n=10,cap='deep')
    block('slate',z+.08,.28+h,.26,.17,d*.53,n=8,cap='stripe')
    for i in range(poles):
        block('deep',z+.1-i*.14,.4+h,.041,.54-i*.095,.041)
    block('slate',-4.25,-.25,1.08,.072,.38,taper=.83)
    block('deep',-4.36,-.6,.085,.73,.56,taper=.49)


def transport(b,style):
    if style=='boat':
        hull(b,.49,.31,.9,.94,0)
        for x in [-1.27,1.27]:
            block('steel',0,.29,.24,.84,9.9,x,cap='slate')
        block('mist',4.81,.29,2.58,1.12,.34)
        block('steel',-3.76,.3,2.5,.78,2.36,cap='deck')
        block('slate',-2.84,1,.91,.47,.37,.64)
        for z in range(-2,5):
            block('sand',z,.3,2.19,.045,.13)
    elif style=='lst':
        hull(b,.3,.43,.62,.8,.35)
        for x in [-.36,.36]:
            block('steel',4.95,-.04,.695,.76,.15,x,cap='slate')
        for x in [-.76,.76]:
            block('mist',.27,.42,.135,.24,6.93,x)
            for z in [-2.56,-1.41]:
                block('slate',z,.65,.26,.16,.89,x,n=8,cap='foam')
        block('deck',.64,.42,1.29,.09,7.8)
        block('steel',-3.53,.42,1.35,.41,1.57,cap='deck')
        cabin(-3.21,.82,1,.28,.68)
        mast(-3.59,.82,1.64)
    else:
        hull(b,.54,.46,.04,.37,.74)
        block('mist',-.26,.45,1.02,.4,1.64,cap='deck')
        cabin(.15,.84,.92,.31,.59)
        block('stripe',-.47,.84,.35,.77,.43,n=10)
        block('signal',-.47,1.36,.36,.12,.44,n=10)
        for z in [-3.3,-2,1.23,2.47,3.65]:
            block('sand',z,.45,.71,.14,.85,cap='slate')
        for z in [-2.65,.7,3.06]:
            mast(z,.46,1.86)
            for s in [-1,1]:
                block('sand',z+s*.041,.85,.06,.93,.06,lean=s*.88)


def export(name,scale):
    raw = bytearray()
    views,acc,mats,prims = [],[],[],[]
    def pack(rows,vertex):
        fmt = '<3f' if vertex else '<H'
        raw.extend(bytes(-len(raw)%4))
        offset = len(raw)
        for row in rows:
            raw.extend(struct.pack(fmt,*row))
        views.append(dict(buffer=0,byteOffset=offset,byteLength=len(raw)-offset,
                          target=34962 if vertex else 34963))
        a = dict(bufferView=len(views)-1,count=len(rows),type='VEC3' if vertex else 'SCALAR',
                 componentType=5126 if vertex else 5123)
        if vertex:
            data = list(struct.iter_unpack(fmt,raw[offset:]))
            a.update(min=list(map(min,zip(*data))),max=list(map(max,zip(*data))))
        acc.append(a)
        return len(acc)-1
    for mat,tris in faces.items():
        lookup = {}
        indices = [(lookup.setdefault(p,len(lookup)),) for tri in tris for p in tri]
        coords = [tuple(v*scale for v in p) for p in lookup]
        pos = pack(coords,True)
        prims.append(dict(attributes=dict(POSITION=pos),indices=pack(indices,False),material=len(mats)))
        color = [(v/255)**2.2 for v in bytes.fromhex(palette[mat])]
        mats.append(dict(name=mat,pbrMetallicRoughness=dict(baseColorFactor=color+[1],metallicFactor=0,roughnessFactor=.92)))
    uri = 'data:application/octet-stream;base64,'+base64.b64encode(raw).decode()
    obj = dict(asset=dict(version='2.0',generator='Harbor / original low poly'),scene=0,
               scenes=[dict(nodes=[0])],nodes=[dict(name=name,mesh=0)],
               meshes=[dict(name=name+'-exterior',primitives=prims)],materials=mats,
               accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(raw),uri=uri)])
    path = root/(name+'.gltf')
    path.write_text(json.dumps(obj,separators=(',',':'))+'\n')
    return path

def verify(path):
    obj = json.loads(path.read_text())
    assert obj['asset']['version']=='2.0' and len(obj['buffers'])==1
    buf = obj['buffers'][0]
    header,payload = buf['uri'].split(',')
    assert header=='data:application/octet-stream;base64'
    raw = base64.b64decode(payload,validate=True)
    assert len(raw)==buf['byteLength']
    def unpack(i,fmt):
        a = obj['accessors'][i]
        b = obj['bufferViews'][a['bufferView']]
        start = b['byteOffset']
        end = start+b['byteLength']
        assert start%4==0 and end<=len(raw) and b['buffer']==0
        assert a['componentType']==(5126 if fmt=='<3f' else 5123)
        rows = list(struct.iter_unpack(fmt,raw[start:end]))
        assert len(rows)==a['count']
        if fmt=='<3f':
            assert list(map(min,zip(*rows)))==a['min']
            assert list(map(max,zip(*rows)))==a['max']
            assert all(isfinite(v) for row in rows for v in row)
        return rows
    count = 0
    points = []
    for p in obj['meshes'][0]['primitives']:
        assert 0<=p['material']<len(obj['materials'])
        vs = unpack(p['attributes']['POSITION'],'<3f')
        points.extend(vs)
        ids = [i for i, in unpack(p['indices'],'<H')]
        assert max(ids)<len(vs) and len(ids)%3==0
        count += len(ids)//3
        for i in range(0,len(ids),3):
            a,b,c = (vs[k] for k in ids[i:i+3])
            x,y,z = sorted([dist(a,b),dist(b,c),dist(c,a)])
            assert x+y>z+1e-9
    assert all(min(axis)<0<max(axis) for axis in zip(*points))
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(path))=={'FINISHED'}
    mesh, = [o.data for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(mesh.polygons)==count and not mesh.validate()
    return count, [max(t)-min(t) for t in zip(*points)]


length = 10
fleet = [
    ('fletcher',110,1.06,surface,(.41,1.24,.14,2,.38,1.41)),
    ('cleveland',185,1.14,surface,(.53,1.37,.05,2,.52,1.54)),
    ('baltimore',205,1.19,surface,(.59,1.09,.11,2,.6,1.69)),
    ('gato',95,.88,submarine,(.12,1.62,.48,2)),
    ('lst-1',100,1.73,transport,'lst'),
    ('lcvp',11,2.8,transport,'boat'),
    ('liberty',135,1.34,transport,'cargo'),
    ('pensacola',180,1.1,surface,(.36,1.51,.2,2,.31,1.87)),
    ('northampton',185,1.09,surface,(.42,1.46,.12,2,.47,1.69)),
    ('portland',185,1.13,surface,(.47,1.26,.19,2,.41,1.74)),
    ('new-orleans',180,1.07,surface,(.51,.89,.06,2,.39,1.38)),
    ('wichita',185,1.15,surface,(.62,1.49,.16,2,.44,1.44)),
    ('brooklyn',185,1.04,surface,(.41,1.04,.04,2,.32,1.49)),
    ('st-louis',185,1.08,surface,(.49,1.38,.03,2,.49,1.33)),
    ('atlanta',165,.99,surface,(.38,.84,.09,2,.35,1.25)),
    ('allen-m-sumner',115,1.11,surface,(.49,1.02,.12,2,.43,1.32)),
    ('gearing',120,1.04,surface,(.44,1.48,.08,2,.33,1.52)),
    ('benson',105,1,surface,(.33,1.1,.13,2,.4,1.63)),
    ('gleaves',105,1.02,surface,(.34,1.25,.19,2,.3,1.36)),
    ('buckley',95,1.15,surface,(.39,0,.12,1,.27,1.42)),
    ('balao',95,.87,submarine,(.26,1.3,.38,3)),
    ('tench',95,.9,submarine,(-.09,1.1,.56,2)),
]

if __name__=='__main__':
    import sys
    report = ['# 読み込み検証','']
    if 'bpy' in sys.modules:
        import bpy
        report += [f'Blender {bpy.app.version_string} / headless。各行で新規シーンに読み込み。埋込長、境界、有限値、索引、三角形の面積、材質参照、インポート後の面数と Mesh.validate を検査。','',
                   '|モデル|三角形|ゲーム上の全長 × 幅 × 高さ（約 m）|結果|','|---|---:|---|---|']
    for slug,size,beam,build,style in fleet:
        faces = {}
        build(beam,style)
        path = export(slug,size/length)
        if 'bpy' in sys.modules:
            count,(x,y,z) = verify(path)
            report.append(f'|{slug}|{count}|{z:.1f} × {x:.1f} × {y:.1f}|OK|')
    if 'bpy' in sys.modules:
        (root/'validation.md').write_text('\n'.join(report)+'\n',encoding='utf8')
        print('Verified',len(fleet))

