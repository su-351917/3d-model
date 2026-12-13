"""Run with Python 3.10+ to rebuild the stylized in-flight models."""
from pathlib import Path
from math import sin, cos, tau, dist
import base64, json, struct, sys

root = Path(__file__).resolve().parent
colors = dict(ash='899baa', cloud='bac8d0', slate='546d80', carbon='283440',
              glass='225674', ink='14202b', rim='68747e', snow='f4efe2',
              sun='cb2e39', teal='31b8a1', gold='e5a447', deck='495562', keel='923e36', tile='36373c', ivory='e5dfce', blue='285494')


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



def slab(name,x,y,z,w,h,d,m):
    loft(name,[[(x+a*w,y+b*h,t) for a,b in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
               for t in (z-d/2,z+d/2)],m)


def line(name,x,z,u,v,width,m,y=20.06):
    k = width/2/dist((x,z),(u,v))
    a,b = k*(v-z),k*(x-u)
    p,q,r,s = (x-a,y,z-b),(u-a,y,v-b),(u+a,y,v+b),(x+a,y,z+b)
    face(name,m,p,q,r)
    face(name,m,p,r,s)


def enterprise():
    # Water plane at zero. The two deck edges have independent silhouettes.
    hull = [(-156,12),(-131,18),(-78,22),(62,22),(101,18),(144,9),(162,1)]
    for name,low,high,a,b,m in [('Keel',-10,-1,.54,.88,'keel'),
                                 ('Waterline',-1,1,.88,.92,'carbon'),
                                 ('Hull',1,16,.92,1.17,'slate')]:
        loft(name,[[(-w*a,low,z),(w*a,low,z),(w*b,high,z),(-w*b,high,z)] for z,w in hull],m)
    edges = [(-160,-20,21),(-144,-25,26),(-94,-35,29),(-46,-35,33),
             (10,-30,32),(46,-25,37),(65,-24,37),(82,-24,28),
             (118,-23,22),(152,-20,20),(165,-15,15)]
    for name,a,b,m in [('Gallery',15,18.7,'ash'),('Flight deck',18.7,20,'deck')]:
        loft(name,[[(l,a,z),(r,a,z),(r,b,z),(l,b,z)] for z,l,r in edges],m)
    for i,z in enumerate([-115,-43,28,97]):
        s = 1 if i in (1,2) else -1
        x = [-29,32,34,-23][i]
        slab('Deck ledge',x,15.8,z,9,2,19,'slate')
        slab('Edge panel',x,19.45,z,9.2,1.1,18.8,'rim')
        line('Warnings',x+4*s,z-9,x+4*s,z+9,.7,'gold')
    for side in [-1,1]:
        line('Landing edges',-6+side*12,-154,22+side*12,57,1.05,'snow')
        line('Bow lanes',side*10,70,side*10,155,1,'cloud')
        for z in range(74,126,9):
            line('Bow ticks',side*11,z,side*14,z,.65,'gold')
    for i in range(20):
        line('Center dashes',-6+i*1.33,-154+i*10,-5.2+i*1.33,-148+i*10,1,'gold')
    for i in range(5):
        z = -128+6*i
        line('Threshold',-14,z,6,z-2,.75,'cloud',20.09)
    for x,segments in [(4,'acdefg'),(-4,'acdfg')]:
        for k,(a,b,c,d) in zip('abcdefg',[(0,12,5,12),(5,12,5,6),(5,6,5,0),
                (0,0,5,0),(0,0,0,6),(0,6,0,12),(0,6,5,6)]):
            if k in segments:
                line('Deck 65',x+2.5-a,134+b,x+2.5-c,134+d,1.2,'snow')
    for y,w,h,d,m in [(26,10,12,34,'ash'),(32,13,1,39,'cloud'),(33.5,12,2,36,'glass'),
                       (35,14,1,38,'ash'),(37,10,3,26,'glass'),(39,13,1,29,'cloud'),
                       (44,12,9,14,'slate'),(49,13,1,15,'ash'),(54,1.2,10,1.2,'rim')]:
        slab('Island '+m,-24,y,-14,w,h,d,m)
    for i in range(3):
        slab('Mast bars',-24,51+i*3,-14,14-i*4,.55,.7,'cloud')
    for z in [-24,-4]:
        body('Domes',[(z-2,41,.8,.8),(z,41,2.3,2.3),(z+2,41,.8,.8)],'snow',-24,8)

def orbiter(soviet):
    skin = 'ivory' if soviet else 'snow'
    tip = 17 if soviet else 18
    aft = -15 if soviet else -14
    sections = [(aft,2.82,2.47,-2.33),(-11,3,2.95,-2.48),(5,3,2.95,-2.48),
                (8,2.92,3.37,-2.44),(10,2.78,3.24,-2.38),
                (12,2.52,2,-2.27),(14,2.02,.92,-1.99),(tip-1,1.28,.33,-1.58),
                (tip,.44,-.34,-1.04)]
    rings = []
    for z,w,h,b in sections:
        lower,upper,corner = (-1.33,.38,h*.78) if h>1 else (
            b+.18*(h-b),b+.59*(h-b),b+.86*(h-b))
        crown = h-.04*(h-b) if h<=1 else h*.96
        rings.append([(x*w,y,z) for x,y in [(1,lower),(1,upper),(.85,corner),
            (.52,crown),(0,h),(-.52,crown),(-.85,corner),(-1,upper),(-1,lower),
            (-.77,b),(.77,b)]])
    loft('Cabin',rings,[skin]*7+['tile'])
    # Dark belly facets and wraparound flight deck glazing.
    verts = parts['Cabin'][skin]
    panels = [verts[i:i+6] for i in range(0,7*11*6,6)]
    parts['Cabin'][skin] = verts[7*11*6:]
    for i,p in enumerate(panels):
        k,j = divmod(i,11)
        m = skin
        if j in (0,9,10) or (k==6 and soviet):
            m = 'tile'
        if (k==4 and j in (2,3,4,5,6,7)) or (k==3 and j in (2,7)):
            m = 'ink' if soviet else 'glass'
        parts['Cabin'].setdefault(m,[]).extend(p)
    slab('Roof join',0,2.95,-3,.09,.044,15.9,'rim')
    panel('Dorsal fin',1,[(2,0,aft-.37,-6.3,.38),(8 if soviet else 9,0,-16.4,-13.7,.22),
          (8.68 if soviet else 9.65,0,-16.46,-14.15,.18)],[skin,'tile'],True)
    for side,label in [(-1,'A'),(1,'B')]:
        span = 12.4 if soviet else 11.7
        outline = [(2.3,aft+.8,10.7),(4.7,-13.3,3.4 if soviet else 1.6),
                   (span,-12.1 if soviet else -11,-6.65)]
        for title,y,h,back,front,m in [('Thermal edge',-1.52,.48,0,0,'tile'),
                                        ('Wing',-1.3,.41,.34,-.77,skin)]:
            rings = []
            for x,tail,nose in outline:
                a,b = tail+back,nose+front
                rings.append([(side*x,y+j,z) for j,z in [(-h,a),(0,a),(0,b),(-h,b)]])
            loft(title+' '+label,rings,m,side<0)
        for z in (-10,-4,2):
            slab('Door seam '+label,2.57*side,2.24,z,.2,.14,.066,'rim')
        body('Shoulder '+label,[(aft-.6,1.31,.88,1),(-12,1.45,1.42,1.61),
              (-9,1.52,1.31,1.44),(-6.6,1.3,.67,.68)],
             ['rim',skin,skin],side*(2.23 if soviet else 2.6),8,('tile',skin))
        if soviet:
            # Red star painted directly over the flat wing.
            def star(i):
                t = tau*i/10
                r = 1.54 if i%2==0 else .69
                return (side*7.7+r*sin(t),-1.276,-8+r*cos(t))
            for i in range(10):
                face('Red stars','sun',(side*7.7,-1.276,-8),star(i),star(i+1))
        elif side==1:
            for i in range(4):
                line('Stripes',5.92,-9+.54*i,9.32,-9+.54*i,.29,'sun',-1.28)
            line('Canton',7.71,-7.64,9.32,-7.64,1.11,'blue',-1.26)
        else:
            for i in range(16):
                def disc(j):
                    return (-7.7+1.36*sin(tau*j/16),-1.28,-8+1.36*cos(tau*j/16))
                face('Blue badge','blue',(-7.7,-1.28,-8),disc(i),disc(i+1))
            line('Slash',-9,-9,-6.25,-7,.21,'sun',-1.26)
    if soviet:
        slab('Aft shield',0,-1.89,-15.7,5.46,.64,2.35,'tile')
        marks = [(-1.49,.05),(1.49,.05)]
    else:
        marks = [(-1.34,-.98),(1.34,-.98),(0,1.03)]
    for i,(x,y) in enumerate(marks):
        r = .7 if soviet else 1.11
        body('Sealed tail cap '+str(i),[(aft-(.74 if soviet else 2.32),y,r,r),
             (aft-.41,y,.73*r,.73*r),(aft+.19,y,.82*r,.82*r)],['rim','carbon'],x,10,('ink','tile'))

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
    folder = root if slug.startswith('uss-') else root.parents[1]/'space'/'orbiters'
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/(slug+'.gltf')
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
    assert 20<spans[0]<90 and 7<spans[1]<80 and 28<spans[2]<340
    print(path.name,len(doc['nodes']),total,spans)


if __name__=='__main__':
    for slug,build in [('uss-enterprise-cvn65',enterprise), ('buran',lambda:orbiter(True)),
                       ('space-shuttle',lambda:orbiter(False))]:
        if len(sys.argv)==1 or slug in sys.argv[1:]:
            parts = {}
            build()
            export(slug)

