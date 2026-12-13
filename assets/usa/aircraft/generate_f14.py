"""Generate original, static flight silhouettes. Python 3.9+, standard library."""
import base64
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PALETTE = {
    'Olive': [.145,.175,.102], 'Shade': [.077,.102,.076],
    'Charcoal': [.039,.05,.053], 'Ash': [.31,.34,.32],
    'Glass': [.044,.129,.182], 'Steel': [.142,.159,.18],
    'Black': [.009,.013,.016], 'Amber': [.86,.49,.068],
    'Red': [.63,.048,.023], 'Green': [.018,.46,.26],
}


def normal(a,b,c):
    x,y,z = (v-u for u,v in zip(a,b))
    i,j,k = (v-u for u,v in zip(a,c))
    n = (y*k-z*j,z*i-x*k,x*j-y*i)
    length = math.hypot(*n)
    assert length > 1e-7
    return tuple(v/length for v in n)


class Plane:
    def __init__(self):
        self.bin = bytearray()
        self.colors = []
        self.doc = dict(asset=dict(version='2.0', generator='Static flight miniatures'),
                        scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[],
                        materials=[], accessors=[], bufferViews=[])

    def pack(self, data, index=False):
        fmt = 'H' if index else 'f'
        raw = struct.pack('<'+str(len(data))+fmt,*data)
        view = dict(buffer=0,byteOffset=len(self.bin),byteLength=len(raw),
                    target=34963 if index else 34962)
        self.bin.extend(raw)
        self.bin.extend(bytes(-len(self.bin)%4))
        a = dict(bufferView=len(self.doc['bufferViews']),componentType=5123 if index else 5126,
                 type='SCALAR' if index else 'VEC3', count=len(data) if index else len(data)//3)
        if not index:
            values = struct.unpack('<'+str(len(data))+fmt,raw)
            for func in [min,max]:
                a[func.__name__] = [func(values[i::3]) for i in range(3)]
        self.doc['bufferViews'].append(view)
        self.doc['accessors'].append(a)
        return a['bufferView']

    def part(self,name,color,faces,pivot=(0,0,0)):
        if color not in self.colors:
            self.colors.append(color)
            mat = dict(baseColorFactor=PALETTE[color]+[1],roughnessFactor=.89,metallicFactor=0)
            self.doc['materials'].append(dict(name=color,pbrMetallicRoughness=mat))
        pos,norm,idx,lookup = [],[],[],{}
        for face in faces:
            for j in range(1,len(face)-1):
                tri = face[0],face[j],face[j+1]
                n = normal(*tri)
                for p in tri:
                    key = (*p,*[round(v,6) for v in n])
                    if key not in lookup:
                        lookup[key] = len(lookup)
                        pos.extend(v-u for v,u in zip(p,pivot))
                        norm.extend(n)
                    idx.append(lookup[key])
        attrs = dict(POSITION=self.pack(pos),NORMAL=self.pack(norm))
        primitive = dict(attributes=attrs,indices=self.pack(idx,True),material=self.colors.index(color))
        i = len(self.doc['nodes'])
        self.doc['meshes'].append(dict(name=name,primitives=[primitive]))
        self.doc['nodes'].append(dict(mesh=i,name=name,translation=pivot))
        self.doc['scenes'][0]['nodes'].append(i)

    def loft(self,name,color,rings,n=10,x=0):
        sections = []
        for z,y,w,h in rings:
            angles = [math.tau*(i+.5)/n for i in range(n)]
            sections.append([(x+w*math.cos(t),y+h*math.sin(t),z) for t in angles])
        self.part(name,color,skin(sections))

    def foil(self,name,color,rows,side=1,vertical=False):
        # Stations along the span with beveled leading and trailing edges.
        rings = []
        for span,y,back,front,h in rows:
            chord = front-back
            profile = [(back,0),(back+.21*chord,-h),(front-.22*chord,-h),
                       (front,0),(front-.22*chord,h),(back+.21*chord,h)]
            ring = [(y+dy,span,z) if vertical else (span*side,y+dy,z) for z,dy in profile]
            rings.append(ring if vertical or side<0 else ring[::-1])
        self.part(name,color,skin(rings))

    def save(self,slug):
        uri = 'data:application/octet-stream;base64,'+base64.b64encode(self.bin).decode()
        self.doc['buffers'] = [dict(byteLength=len(self.bin),uri=uri)]
        folder = ROOT.parent/'helicopters' if slug=='ah64' else ROOT
        folder.mkdir(exist_ok=True)
        path = folder/(slug+'.gltf')
        path.write_text(json.dumps(self.doc,separators=(',',':'))+'\n',encoding='utf8')
        validate(path)


def skin(rings):
    faces = [rings[0][::-1],rings[-1]]
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            faces.append([a[i-1],a[i],b[i],b[i-1]])
    return faces


def validate(path):
    d = json.loads(path.read_bytes())
    b, = d['buffers']
    buf = base64.b64decode(b['uri'].split(',')[1],validate=True)
    assert len(buf)==b['byteLength']
    arrays = []
    for a in d['accessors']:
        view = d['bufferViews'][a['bufferView']]
        start,size = view['byteOffset'],view['byteLength']
        assert start%4==0 and 0<=start<start+size<=len(buf)
        fmt = {(5123,'SCALAR'):'<H',(5126,'VEC3'):'<3f'}[a['componentType'],a['type']]
        data = list(struct.iter_unpack(fmt,buf[start:start+size]))
        assert len(data)==a['count'] and all(math.isfinite(x) for row in data for x in row)
        if fmt=='<3f':
            assert list(map(min,zip(*data)))==a['min'] and list(map(max,zip(*data)))==a['max']
        arrays.append(data)
    pts = []
    count = 0
    assert len(set(n['name'] for n in d['nodes']))==len(d['nodes'])
    offsets = {}
    def visit(i, parent):
        assert i not in offsets
        node = d['nodes'][i]
        offsets[i] = tuple(x+y for x,y in zip(parent,node['translation']))
        for child in node.get('children',[]):
            visit(child,offsets[i])
    for i in d['scenes'][0]['nodes']:
        visit(i,(0,0,0))
    assert len(offsets)==len(d['nodes'])
    for i,node in enumerate(d['nodes']):
        p, = d['meshes'][node['mesh']]['primitives']
        v,n = [arrays[p['attributes'][k]] for k in ('POSITION','NORMAL')]
        ids = [r[0] for r in arrays[p['indices']]]
        assert len(ids)%3==0 and max(ids)<len(v)==len(n)
        pts.extend(tuple(x+y for x,y in zip(q,offsets[i])) for q in v)
        for j in range(0,len(ids),3):
            tri = ids[j:j+3]
            ref = normal(*(v[k] for k in tri))
            assert all(math.dist(n[k],ref)<.0001 for k in tri)
            count += 1
    dims = [round(max(axis)-min(axis),2) for axis in zip(*pts)]
    assert 8<dims[0]<45 and 2<dims[1]<14 and 12<dims[2]<35
    assert all(min(a)<0<max(a) for a in zip(*pts))
    print(path.name,len(d['nodes']),count,dims)


SIDES = [(1,'Port','Red'),(-1,'Starboard','Green')]


def propeller(a,x,label,angle):
    blades = []
    tips = []
    for k in range(4):
        t = angle+k*math.pi/2
        rings = []
        for radius,width,sweep in [(.21,.11,0),(.73,.22,.04),(1.86,.14,.18),(2,.11,.22)]:
            ring = []
            for dy,dz in [(-width,0),(0,-.065),(width,0),(0,.065)]:
                ring.append((x+radius*math.cos(t)-(dy+sweep)*math.sin(t),
                             1.17+radius*math.sin(t)+(dy+sweep)*math.cos(t),5.88+dz))
            rings.append(ring)
        blades.extend(skin(rings[:3]))
        tip = skin(rings[2:])
        tips.extend(tip[1:])
    pivot = (x,1.17,5.88)
    a.part(label+' propeller','Charcoal',blades,pivot)
    parent = len(a.doc['nodes'])-1
    a.part(label+' tip paint','Amber',tips,pivot)
    child = a.doc['scenes'][0]['nodes'].pop()
    a.doc['nodes'][child]['translation'] = (0,0,0)
    a.doc['nodes'][parent]['children'] = [child]


def fighter(slug):
    a = Plane()
    # Length, nacelle spacing, fin cant, livery and swept wing profiles.
    length,x,cant,paint,trim,wing = {
        'f14':(9.6,1.57,.43,'Ash','Red',[(1,.34,-3.5,3.8,.31),(2.9,.39,-2,1.62,.22),
                                         (7.7,.26,-5.15,-3.9,.075)]),
        'f15':(9.4,.96,.06,'Steel','Amber',[(.76,.18,-4.96,3.1,.27),(5.4,.18,-4.05,-1.24,.12),
                                           (6.5,.13,-3.49,-2.4,.055)]),
        'fa18':(8.4,.81,.98,'Ash','Charcoal',[(.6,.21,-3.72,1.7,.24),(5.52,.14,-3.29,-1.34,.078)])
    }[slug]
    end = 1-length
    a.loft('Hull',paint,[(end,.1,.48,.32),(-4,.09,1.26,.68),(.8,0,1.31,.96),
             (3,.04,.88,.89),(length-3,0,.72,.7)],12)
    a.loft('Nose','Charcoal' if slug=='f14' else 'Steel' if slug=='fa18' else 'Ash',
           [(length-3.04,0,.73,.71),(length-1.76,-.08,.57,.55),(length,-.24,.045,.05)])
    rear = 1.78 if slug=='f14' else 2.74
    a.loft('Canopy','Glass',[(rear,.76,.41,.25),(rear+.91,.86,.6,.73),
             (length-4.28,.85,.53,.66),(length-3.23,.54,.36,.19)],12)
    a.loft('Bow','Charcoal',[(z,.86,.62,.75) for z in [rear+.91,rear+1.03]],12)
    for s,label,light in SIDES:
        p = label+' '
        a.foil(p+'wing',paint,wing,s)
        span,y,b,f,h = wing[-1]
        a.foil(p+'tip',light,[(span-.01,y,b,f,h),(span+.13,y,b+.1,f-.16,.05)],s)
        if slug=='f14':
            a.foil(p+'glove','Steel',[(.69,.39,-2,4,.27),(3,.39,-1.1,1.65,.2)],s)
        if slug=='fa18':
            a.foil(p+'extension','Steel',[(.52,.24,-1,5,.17),(1.78,.23,-.64,1.39,.085)],s)
            a.loft(p+'edge','Charcoal',[(z,y,.072,.09) for z in [b-.24,f+.34]],6,s*span)
        reach = 2.19 if slug=='fa18' else 3.02
        a.loft(p+'pod',paint,[(end,-.32,.68,.67),(-4,-.24,.93,.88),
               (.5,-.28,.91,.85),(reach,-.31,.82,.74)],8,x*s)
        a.loft(p+'inset','Black',[(z,-.31,.72,.63) for z in [reach-.01,reach+.05]],8,x*s)
        a.loft(p+'collar','Charcoal',[(end-.83,-.32,.56,.56),(end+.16,-.32,.7,.7)],12,x*s)
        a.loft(p+'shadow','Black',[(z,-.32,.49,.49) for z in [end-.85,end-.82]],12,x*s)
        a.foil(p+'tail',paint,[(x,0,end-.68,end+3.66,.15),(4.05,-.41,end-.86,end+.75,.067)],s)
        root = max(x,1.39)
        top = 3.93 if slug=='f15' else 3.33
        a.foil(p+'fin','Charcoal' if slug=='f14' else paint,
               [(.1,s*root,end-.18,end+4.2,.18),(top,s*(root+cant),end-.62,end+1.1,.081)],vertical=True)
        a.foil(p+'band',trim,[(top-.03,s*(root+cant),end-.62,end+1.13,.085),
               (top+.24,s*(root+cant),end-.65,end+.9,.072)],vertical=True)
    a.save(slug)


def attack(slug):
    a = Plane()
    naval = slug=='a6'
    paint = 'Ash' if naval else 'Olive'
    a.loft('Fuselage',paint,[(-8,.52,.25,.36),(-6,.4,.66,.76),(-2,0,1.06,1.12),
           (2,0,1.18,1.2),(4.8,.04,1.06,1.08),(6.42,-.13,.84,.8)],12)
    a.loft('Chin','Steel' if naval else 'Shade',[(6.36,-.13,.87,.84),
           (7.36,-.2,.77 if naval else .58,.66),(8,-.29,.29 if naval else .2,.28)],12)
    width = 1.04 if naval else .57
    a.loft('Cabin','Glass',[(2.58,.84,width*.64,.32),(3.84,1,width,.86),
           (5.08,.96,width*.96,.79),(6.25,.57,width*.58,.26)],12)
    a.loft('Frame','Charcoal',[(z,1,width+.03,.88) for z in (3.84,3.96)],12)
    if naval:
        a.loft('Center arch','Steel',[(3.8,1.67,.064,.23),(5.1,1.59,.064,.2),(6.31,.71,.06,.15)],6)
        a.foil('Fin','Steel',[(.74,0,-7.81,-3.12,.22),(4.3,0,-8.22,-6.55,.09)],vertical=True)
        a.foil('Flash','Amber',[(4.26,0,-8.22,-6.52,.1),(4.5,0,-8.23,-6.68,.08)],vertical=True)
    for s,label,light in SIDES:
        p = label+' '
        if naval:
            a.foil(p+'wing',paint,[(.68,.28,-2.56,2.89,.32),(4.61,.18,-2.73,.38,.19),
                   (7.91,-.09,-3.32,-1.78,.08)],s)
            a.loft(p+'fairing','Steel',[(-3.6,-.49,.43,.44),(-1,-.46,.75,.82),
                   (2.91,-.23,.68,.82),(3.41,-.19,.59,.69)],10,s*1.05)
            a.loft(p+'inlet','Black',[(z,-.19,.51,.59) for z in (3.4,3.45)],10,s*1.05)
            a.foil(p+'tail',paint,[(.22,1,-7.87,-4.52,.14),(3.66,.77,-8.12,-6.85,.08)],s)
            a.loft(p+'lamp',light,[(-2.79,-.08,.099,.12),(-1.75,-.08,.095,.09)],6,s*7.88)
        else:
            a.foil(p+'wing',paint,[(.45,-.63,-1.73,2.55,.26),(4.5,-.63,-1.78,2.55,.22),
                   (8.83,-.17,-1.23,1.16,.094)],s)
            a.loft(p+'sponson','Shade',[(-1.53,-.75,.3,.34),(1.94,-.75,.55,.62),
                   (2.93,-.74,.39,.43)],10,s*3.38)
            a.foil(p+'pylon','Shade',[(.26,.53,-5.88,-2.33,.23),(2,1.18,-5.39,-2.74,.19)],s)
            a.loft(p+'engine','Shade',[(-6.37,1.18,.68,.68),(-5.38,1.18,.98,.98),
                   (-2.36,1.18,1,1),(-2.02,1.18,.95,.95)],14,s*1.96)
            a.loft(p+'rim','Steel',[(z,1.18,.96,.96) for z in (-2.12,-1.89)],14,s*1.96)
            a.loft(p+'inset','Black',[(z,1.18,.82,.82) for z in (-1.91,-1.85)],14,s*1.96)
            a.foil(p+'tail',paint,[(.12,.49,-8.22,-6.05,.155),(3.61,.49,-8.22,-6.29,.088)],s)
            a.foil(p+'fin','Shade',[(-.24,s*3.42,-8.18,-6.54,.087),
                   (.58,s*3.42,-8.33,-5.92,.14),(2.97,s*3.42,-8.23,-6.73,.08)],vertical=True)
            a.loft(p+'lamp',light,[(-.84,-.17,.11,.12),(1.1,-.17,.095,.09)],6,s*8.8)
    a.save(slug)


def disc(a,name,color,x,y,z,profile,axis='y',n=16):
    rings = []
    for d,r in profile:
        ring = []
        for i in range(n):
            t = i*math.tau/n
            u,v = r*math.cos(t),r*math.sin(t)
            ring.append((x+v,y+d,z+u) if axis=='y' else (x+d,y+u,z+v))
        rings.append(ring)
    a.part(name,color,skin(rings),(x,y,z))


def hawkeye():
    a = Plane()
    a.loft('Hull','Ash',[(-8.94,.81,.28,.28),(-6,.57,.75,.76),(-2,.07,1.24,1.32),
           (4,0,1.28,1.36),(6.48,-.09,1.14,1.17),(8,-.28,.82,.79),(8.86,-.33,.25,.21)],12)
    a.loft('Bridge','Glass',[(4.83,.72,1.13,.62),(5.99,.64,1.16,.66),(7.28,.32,.86,.39)],10)
    a.loft('Roof','Steel',[(4.53,1.19,.85,.24),(6.04,1.13,.74,.19)],10)
    a.loft('Frame','Ash',[(5.89,1.03,.08,.3),(7.4,.51,.08,.22)],6)
    for s,label,light in SIDES:
        p = label+' '
        a.foil(p+'wing','Ash',[(0,1.34,-.97,3.11,.28),(4.85,1.35,-.94,3,.25),
               (12.04,1.57,-.64,1.11,.092)],s)
        a.foil(p+'edge','Charcoal',[(4.71,1.35,2.62,3.05,.13),(12.03,1.57,.9,1.16,.071)],s)
        a.foil(p+'lamp',light,[(12,1.57,-.64,1.13,.098),(12.25,1.58,-.51,.91,.065)],s)
        x = s*3.57
        a.loft(p+'engine','Steel',[(-2.54,.69,.34,.43),(.81,.84,.92,.96),
               (4.54,1,.79,.89),(5.49,1.12,.56,.67)],10,x)
        a.loft(p+'cap','Charcoal',[(5.39,1.17,.43,.43),(5.99,1.17,.38,.38),(6.44,1.17,.09,.09)],10,x)
        propeller(a,x,label,.37*s)
        a.foil(p+'tail','Ash',[(.12,.82,-8.98,-6.19,.18),(4.79,.82,-8.8,-6.94,.07)],s)
        for i,r in enumerate([1.42,4.42]):
            a.foil(p+'fin '+str(i),'Steel' if i else 'Ash',
                   [(-.32,s*r,-8.77,-7.43,.089),(.81,s*r,-8.96,-6.59,.16),
                    (2.56,s*r,-8.82,-7.61,.084)],vertical=True)
        a.foil(p+'support','Steel',[(.78,.58*s,-3.56,-.31,.16),(2.71,1.24*s,-3.16,-1.04,.13)],vertical=True)
    disc(a,'Saucer','Ash',0,3,-2.12,[(-.56,.64),(-.29,3.41),(0,3.98),(.32,3.38),(.63,1.29)],n=24)
    disc(a,'Stripe','Charcoal',0,3,-2.12,[(-.085,3.87),(0,4.02),(.087,3.87)],n=24)
    a.save('e2')


def rotor(a,name,pivot,radius,tail=False):
    faces = []
    x,y,z = pivot
    for j in range(4):
        t = j*math.pi/2+.26
        rings = []
        for r,w,b in [(.02,.009,0),(.19,.034,0),(.89,.03,.026),(1,.019,.068)]:
            ring = []
            for dy,dz in [(0,-w),(.007,0),(0,w),(-.007,0)]:
                u = radius*(r*math.cos(t)-(b+dz)*math.sin(t))
                v = radius*(r*math.sin(t)+(b+dz)*math.cos(t))
                h = radius*dy
                ring.append((x+h,y+v,z+u) if tail else (x+u,y+h,z+v))
            rings.append(ring)
        faces.extend(skin(rings))
    a.part(name,'Charcoal',faces,pivot)


def apache():
    a = Plane()
    a.loft('Hull','Olive',[(-7.76,.69,.18,.21),(-3,.15,.54,.6),(-1,0,.98,1.04),
           (2,-.15,.93,1.09),(4.78,-.39,.75,.84),(5.97,-.48,.49,.52)],8)
    a.loft('Chin','Shade',[(5.73,-.53,.55,.57),(6.49,-.58,.44,.38),(6.83,-.58,.23,.23)],8)
    a.loft('Rear glazing','Glass',[(.49,.76,.58,.36),(1.38,.87,.84,.87),(2.47,.79,.79,.8),
           (3.41,.43,.71,.51)],8)
    a.loft('Forward glazing','Glass',[(2.87,.43,.71,.52),(4.08,.45,.78,.72),(5.34,.06,.56,.31)],8)
    for i,(z,y,w,h) in enumerate([(1.41,.87,.87,.89),(2.42,.79,.84,.85),(4,.45,.81,.75)]):
        a.loft('Rib '+str(i),'Shade',[(k,y,w,h) for k in (z,z+.13)],8)
    a.foil('Fin','Shade',[(.48,0,-7.96,-6.02,.19),(2.87,0,-8.46,-7.51,.104)],vertical=True)
    a.loft('Cowl','Shade',[(-2,.61,.56,.51),(-.36,.97,.77,.64),(.87,.77,.66,.63)],8)
    disc(a,'Crown','Steel',0,1.98,0,[(-.71,.34),(.18,.24),(.35,.48),(.56,.34)])
    rotor(a,'Main rotor',(0,2.39,0),7.84)
    disc(a,'Tail cap','Steel',.18,2.24,-7.84,[(-.2,.18),(.31,.15)],'x')
    rotor(a,'Tail rotor',(.4,2.24,-7.84),1.36,True)
    for s,label,light in SIDES:
        p = label+' '
        a.loft(p+'pod','Shade',[(-2.54,.35,.36,.36),(-1.29,.4,.62,.63),
               (.93,.43,.59,.61),(1.61,.42,.44,.49)],8,s*1.04)
        a.loft(p+'inset','Black',[(k,.42,.37,.41) for k in (1.59,1.66)],8,s*1.04)
        a.foil(p+'stub','Olive',[(.58,-.14,-1.09,1.26,.21),(2.93,-.41,-1.28,.12,.09)],s)
        a.foil(p+'tip',light,[(2.9,-.4,-1.28,.12,.094),(3.01,-.42,-1.24,.07,.07)],s)
        a.foil(p+'tail','Olive',[(.06,.54,-7.58,-5.94,.11),(2.01,.54,-7.59,-6.52,.06)],s)
        a.foil(p+'leg','Steel',[(-1.91,1.36*s,1.9,2.24,.08),(-.62,.48*s,1.3,2.12,.16)],vertical=True)
        disc(a,p+'wheel','Black',1.35*s,-1.9,2.08,[(-.17,.34),(-.11,.42),(.11,.42),(.17,.34)],'x')
        disc(a,p+'hub','Steel',1.35*s,-1.9,2.08,[(-.18,.21),(.18,.21)],'x')
    a.foil('Tail leg','Steel',[(-.81,0,-7.47,-7.23,.065),(.62,0,-7.1,-6.73,.11)],vertical=True)
    disc(a,'Tail wheel','Black',0,-.8,-7.36,[(-.11,.24),(.11,.24)],'x')
    a.save('ah64')


if __name__=='__main__':
    fighter('f14')
    attack('a6')
    hawkeye()
    fighter('f15')
    fighter('fa18')
    attack('a10')
    apache()

