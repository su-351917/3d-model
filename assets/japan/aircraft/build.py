"""Run with Python 3.10+ to rebuild the stylized in-flight models."""
from pathlib import Path
from math import sin, cos, tau, dist
import base64, json, struct, sys

root = Path(__file__).resolve().parent
colors = dict(ash='899baa', cloud='bac8d0', slate='546d80', carbon='283440',
              glass='225674', ink='14202b', rim='68747e', snow='f4efe2',
              sun='cb2e39', teal='31b8a1', gold='e5a447')


def normal(a,b,c):
    x,y,z = [p-q for p,q in zip(b,a)]
    u,v,w = [p-q for p,q in zip(c,a)]
    n = (y*w-z*v,z*u-x*w,x*v-y*u)
    d = dist(n,(0,0,0))
    assert d > 1e-8
    return tuple(i/d for i in n)


def face(name, paint, a,b,c):
    group = parts.setdefault(name,{}).setdefault(paint,[])
    n = normal(a,b,c)
    group.extend((v,n) for v in (a,b,c))


def loft(name, rings, paint, flip=False, ends=None):
    # Cross sections run counterclockwise about the positive sweep axis.
    def tri(m,a,b,c):
        face(name,m,a,c,b) if flip else face(name,m,a,b,c)
    for k,(r,s) in enumerate(zip(rings,rings[1:])):
        m = paint if isinstance(paint,str) else paint[k]
        for i in range(len(r)):
            tri(m,r[i-1],r[i],s[i])
            tri(m,r[i-1],s[i],s[i-1])
    if not ends:
        ends = (paint,paint) if isinstance(paint,str) else (paint[0],paint[-1])
    for r,m in zip((rings[0][::-1],rings[-1]),ends):
        for i in range(2,len(r)):
            tri(m,r[0],r[i-1],r[i])


def body(name, sections, paint='ash', x=0, count=12, ends=None):
    angles = [tau*(i+.5)/count for i in range(count)]
    loft(name,[[(x+w*cos(t),y+h*sin(t),z) for t in angles]
               for z,y,w,h in sections],paint,ends=ends)


def panel(name, side, stations, paint='ash', vertical=False):
    rings = []
    for u,y,back,front,h in stations:
        chord = front-back
        ring = [(y,back),(y+h,back+.62*chord),(y+.45*h,front-.06*chord),
                (y,front),(y-.55*h,front-.08*chord),(y-.62*h,back+.62*chord)]
        rings.append([(a,u,b) if vertical else (side*u,a,b) for a,b in ring])
    loft(name,rings,paint,vertical or side<0)


def badge(label,x,z,r):
    # Sample the top of the wing so the marking follows the swept surface.
    def height(u,v):
        hits = []
        for verts in parts['Wing '+label].values():
            for i in range(0,len(verts),3):
                (a,h,b),(c,j,d),(e,k,f) = [q for q,n in verts[i:i+3]]
                det = (c-a)*(f-b)-(e-a)*(d-b)
                if abs(det)<1e-7:
                    continue
                p = ((u-a)*(f-b)-(v-b)*(e-a))/det
                q = ((v-b)*(c-a)-(u-a)*(d-b))/det
                if min(p,q,1-p-q)>=-1e-6:
                    hits.append(h+(j-h)*p+(k-h)*q)
        return max(hits)
    for k,(scale,m) in enumerate(((1,'snow'),(.83,'sun'))):
        def pt(a,b):
            return (x+b,height(x+b,z+a)+.012+.007*k,z+a)
        circle = [pt(r*scale*cos(t*tau/16),r*scale*sin(t*tau/16)) for t in range(16)]
        for i in range(16):
            face('Roundel '+label,m,pt(0,0),circle[i-1],circle[i])


def f1():
    body('Fuselage',[(-7.3,.25,.22,.24),(-5,.04,.78,.57),(-2,0,.95,.84),
         (1,0,.84,.8),(3.7,0,.63,.68),(5.9,-.08,.46,.47),(7.8,-.23,.035,.04)],
         ['slate','ash','ash','ash','cloud','carbon'])
    body('Hood',[(-3,.57,.19,.12),(2,.73,.39,.25),(3.3,.74,.43,.36),
         (3.39,.74,.43,.36),(4.5,.68,.39,.4),(5.3,.48,.2,.13)],
         ['slate','ash','carbon','glass','glass'])
    panel('Fin',1,[(.45,0,-6.8,-2,.14),(2.8,0,-7.5,-6,.07),
          (3,0,-7.55,-6.2,.055)],['slate','gold'],True)
    for s,label,light in [(-1,'A','teal'),(1,'B','sun')]:
        panel('Wing '+label,s,[(.52,.4,-3,1.55,.155),(3.7,.26,-3.55,-2,.085),
             (3.87,.25,-3.57,-2.14,.07)],['ash',light])
        panel('Tail '+label,s,[(.28,.12,-7,-4,.11),(2.45,-.36,-7.65,-6.52,.045)],'slate')
        body('Fairing '+label,[(-6.8,-.22,.33,.33),(-6.38,-.2,.39,.39),
             (-5,-.13,.45,.45),(-1,0,.58,.61),(2.52,.07,.43,.51)],
             ['carbon','rim','ash','slate'],s*.65,8,('ink','ink'))
        badge(label,s*2.39,-1.85,.41)

def phantom():
    body('Spine',[(-9.1,.59,.18,.22),(-6,.35,.77,.56),(-3,0,1.43,1.05),
         (1,0,1.26,1),(3.7,.12,.8,.86),(6.2,.07,.66,.67),
         (7.4,-.1,.57,.57),(9.45,-.42,.07,.07)],
         ['rim','slate','ash','ash','cloud','carbon','carbon'])
    body('Tandem hood',[(-2,.83,.57,.32),(2,1,.54,.39),(2.14,1,.54,.4),
         (3.49,1,.54,.51),(3.65,1,.54,.51),(5,1,.495,.49),(5.14,1,.49,.48),
         (6.3,.61,.32,.18)],['slate','carbon','glass','carbon','glass','carbon','glass'])
    panel('Fin',1,[(.77,0,-8.2,-2.7,.16),(3.77,0,-9.27,-7,.085),
          (4,0,-9.32,-7.27,.06)],['ash','sun'],True)
    for s,label,light in [(-1,'A','teal'),(1,'B','sun')]:
        panel('Wing '+label,s,[(.88,-.36,-4.22,2.48,.27),(3.78,-.36,-4.6,-.85,.15),
              (5.69,.19,-4.44,-3.13,.07),(5.84,.24,-4.42,-3.36,.05)],['ash','cloud',light])
        panel('Tail '+label,s,[(.35,.42,-8.8,-5.14,.13),(3.62,-.9,-9.2,-8.24,.045)],'slate')
        body('Fairing '+label,[(-7.13,-.32,.49,.49),(-6.46,-.32,.57,.57),
              (-5,-.29,.65,.69),(-2,-.14,.76,.87),(2.92,.09,.64,.77),
              (3.15,.09,.65,.78)],['carbon','rim','slate','ash','cloud'],.88*s,10,('ink','ink'))
        panel('Cheek '+label,1,[(-.59,s*.95,1.68,3.46,.07),(.8,s*.99,1.61,3.87,.065)],'slate',True)
        badge(label,s*2.79,-2.17,.57)

def cargo():
    body('Hull',[(-14.1,1.92,.21,.25),(-10,1.28,1.19,1.06),(-5,0,1.89,2.1),
         (8,0,1.89,2.1),(10.8,0,1.79,1.89),(12.45,-.18,1.46,1.46),
         (13.9,-.38,.83,.89),(14.47,-.39,.27,.35)],
         ['slate','ash','ash','cloud','cloud','ash','carbon'],count=16)
    body('Flight deck',[(10.4,.93,1.25,.71),(11.47,.84,1.56,.82),
         (12.28,.8,1.42,.61),(13.28,.47,1,.23)],['cloud','glass','glass'],count=10)
    panel('Fin',1,[(1.5,0,-13.74,-6,.32),(6.3,0,-14.37,-11,.19),
          (6.55,0,-14.37,-11.15,.16)],['slate','sun'],True)
    for s,label,light in [(-1,'A','teal'),(1,'B','sun')]:
        panel('Wing '+label,s,[(.15,1.77,-2.6,4.45,.61),(5.7,1.45,-3.12,2.39,.39),
              (15.02,.49,-4.85,-3.02,.12),(15.32,.46,-4.9,-3.23,.09)],['ash','ash',light])
        panel('High tail '+label,s,[(.03,6.34,-14.2,-10.6,.23),
              (6.21,6.67,-14.65,-13,.1)],'cloud')
        panel('Pylon '+label,1,[(.02,5.44*s,-.9,3.39,.24),(1.57,5.44*s,-1.95,2,.17)],'slate',True)
        body('Nacelle '+label,[(-.98,-.22,.53,.53),(.12,-.22,.81,.81),
             (1,-.22,1.02,1.02),(3.85,-.22,1,1),(4.18,-.22,.91,.91)],
             ['rim','slate','cloud','rim'],5.44*s,12,('ink','ink'))
        body('Sponson '+label,[(-5,-1.03,.2,.19),(-3,-1.15,.81,.72),
             (2,-1.15,.81,.72),(4,-1.08,.21,.19)],'slate',1.67*s,8)
        for i,z in enumerate([-4,-2.75,2.8,4.05,5.3,6.55]):
            body(f'Window {label}{i}',[(z-.18,.13,.05,.135),(z+.18,.13,.05,.135)],
                 'ink',1.849*s,8)
        badge(label,s*10.31,-1.72,.81)

def export(slug):
    data = bytearray()
    doc = dict(asset=dict(version='2.0',generator='Sky / low poly'),scene=0,
               scenes=[dict(name=slug,nodes=list(range(len(parts))))],
               nodes=[],meshes=[],accessors=[],bufferViews=[],materials=[])
    paints = list(dict.fromkeys(m for part in parts.values() for m in part))
    for m in paints:
        rgb = [(c/255)**2.2 for c in bytes.fromhex(colors[m])]
        doc['materials'].append(dict(name=m,pbrMetallicRoughness=dict(
            baseColorFactor=rgb+[1],metallicFactor=0,roughnessFactor=.94)))

    def pack(values, index=False):
        data.extend(bytes(-len(data)%4))
        start = len(data)
        for v in values:
            data.extend(struct.pack('<H' if index else '<3f',*v))
        doc['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(data)-start,
                                       target=34963 if index else 34962))
        doc['accessors'].append(dict(bufferView=len(doc['bufferViews'])-1,
            componentType=5123 if index else 5126,count=len(values),type='SCALAR' if index else 'VEC3',
            min=list(map(min,zip(*values))),max=list(map(max,zip(*values)))))
        return len(doc['accessors'])-1

    for name,groups in parts.items():
        prims = []
        doc['nodes'].append(dict(name=name,mesh=len(doc['meshes'])))
        doc['meshes'].append(dict(name=name,primitives=prims))
        for paint,verts in groups.items():
            lookup = {}
            ids = [(lookup.setdefault(v,len(lookup)),) for v in verts]
            p,n = zip(*lookup)
            prims.append(dict(attributes=dict(POSITION=pack(p),NORMAL=pack(n)),
                              indices=pack(ids,True),material=paints.index(paint)))
    doc['buffers'] = [dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+
                           base64.b64encode(data).decode())]
    path = root/(slug+'.gltf')
    path.write_text(json.dumps(doc,separators=(',',':'))+'\n')
    verify(path)


def verify(path):
    doc = json.loads(path.read_text())
    buf, = doc['buffers']
    data = base64.b64decode(buf['uri'].split(',')[1],validate=True)
    assert len(data)==buf['byteLength']
    arrays = []
    for a in doc['accessors']:
        view = doc['bufferViews'][a['bufferView']]
        off,size = view['byteOffset'],view['byteLength']
        assert off%4==0 and 0<=off<off+size<=len(data)
        fmt = {(5126,'VEC3'):'<3f',(5123,'SCALAR'):'<H'}[a['componentType'],a['type']]
        rows = list(struct.iter_unpack(fmt,data[off:off+size]))
        assert len(rows)==a['count']
        for field,func in [('min',min),('max',max)]:
            assert dist(list(map(func,zip(*rows))),a[field])<1e-5
        arrays.append(rows)
    points = []
    total = 0
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            p,n = (arrays[prim['attributes'][attr]] for attr in ('POSITION','NORMAL'))
            ids = [i for i, in arrays[prim['indices']]]
            assert len(ids)%3==0 and set(ids)==set(range(len(p)))==set(range(len(n)))
            for i in range(0,len(ids),3):
                tri = ids[i:i+3]
                norm = normal(*(p[j] for j in tri))
                assert all(dist(n[j],norm)<1e-4 for j in tri)
                total += 1
            points.extend(p)
    spans = [round(max(t)-min(t),3) for t in zip(*points)]
    assert 7<spans[0]<35 and 3<spans[1]<12 and 14<spans[2]<33
    print(path.name,len(doc['nodes']),total,spans)


if __name__=='__main__':
    for slug,build in [('mitsubishi-f1',f1),('f4ej',phantom),('kawasaki-c1',cargo)]:
        if len(sys.argv)==1 or slug in sys.argv[1:]:
            parts = {}
            build()
            export(slug)

