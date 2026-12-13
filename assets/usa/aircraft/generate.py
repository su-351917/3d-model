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
        path = ROOT/(slug+'.gltf')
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


def phantom():
    a = Plane()
    a.loft('Spine','Olive',[(-9.35,.46,.19,.26),(-7,.23,.68,.64),(-3,.13,1.13,1.01),
           (2,.05,1.12,1.08),(5,0,.87,.88),(7,-.13,.7,.68)],12)
    a.loft('Radome','Charcoal',[(6.96,-.13,.71,.69),(8.15,-.23,.52,.5),(9.5,-.39,.045,.05)])
    a.loft('Tandem canopy','Glass',[(1.53,.87,.38,.21),(2.75,1,.62,.67),
           (4.62,.91,.59,.73),(5.4,.82,.47,.48),(6.13,.64,.35,.1)])
    for i,z in enumerate([2.73,3.72,4.6]):
        y = 1-(z-2.75)*.048
        a.loft('Arch '+str(i),'Shade',[(k,y,.647,.71+i*.029) for k in (z,z+.1)])
    a.foil('Fin','Shade',[(.45,0,-9,-3.2,.22),(1.4,0,-9,-5.2,.16),(4.03,0,-9.27,-7.63,.08)],vertical=True)
    a.foil('Fin band','Amber',[(3.99,0,-9.27,-7.61,.09),(4.2,0,-9.29,-7.82,.07)],vertical=True)
    for s,label,light in SIDES:
        x = s*.85
        a.loft(label+' nacelle','Shade',[(-7.54,-.28,.55,.56),(-5,-.22,.73,.75),
               (1,-.12,.81,.87),(2.81,-.08,.67,.78)],8,x)
        a.loft(label+' inlet','Black',[(2.8,-.08,.59,.7),(2.86,-.08,.58,.69)],8,x)
        a.loft(label+' lip','Olive',[(2,-.1,.105,.81),(3.22,.02,.065,.65)],6,1.48*s)
        a.loft(label+' exhaust','Steel',[(-8.19,-.28,.48,.48),(-7.5,-.28,.57,.57)],12,x)
        a.loft(label+' recess','Black',[(-8.21,-.28,.42,.42),(-8.18,-.28,.42,.42)],12,x)
        a.foil(label+' wing','Olive',[(.7,-.35,-4.65,2,.25),(4,-.36,-4.43,-1.6,.136)],s)
        a.foil(label+' outer wing','Shade',[(4,-.36,-4.43,-1.6,.136),(5.85,.13,-4.55,-3.54,.065)],s)
        a.foil(label+' tip',light,[(5.84,.13,-4.55,-3.54,.066),(5.95,.16,-4.55,-3.7,.05)],s)
        a.foil(label+' tailplane','Steel',[(.32,.41,-9.11,-5.64,.135),(3.24,-.68,-9.44,-8.31,.05)],s)
    a.save('f4-phantom-ii')


def falcon():
    a = Plane()
    a.loft('Body','Shade',[(-6.37,0,.64,.65),(-4,0,.89,.86),(-1,0,1,.93),
           (1.5,.12,.79,.71),(4.3,.07,.66,.59),(5,.01,.59,.52)],12)
    a.loft('Radome','Steel',[(4.98,.01,.60,.53),(6.19,-.08,.42,.41),(7.5,-.22,.04,.04)])
    a.loft('Bubble','Glass',[(1,.69,.28,.19),(2,.85,.54,.65),
           (3.27,.88,.52,.66),(4.32,.58,.32,.14)],12)
    a.loft('Canopy frame','Charcoal',[(z,.86,.56,.67) for z in (2.15,2.24)],12)
    a.loft('Chin','Olive',[(-2,-.44,.76,.58),(1.36,-.65,.74,.52),(2.45,-.71,.67,.43)],12)
    a.loft('Duct face','Black',[(2.44,-.7,.6,.36),(2.49,-.7,.6,.36)],12)
    a.loft('Nozzle','Steel',[(-7.5,0,.49,.49),(-6.7,0,.68,.68),(-6.32,0,.66,.66)],16)
    a.loft('Exhaust shadow','Black',[(-7.53,0,.43,.43),(-7.48,0,.43,.43)],16)
    a.foil('Dorsal fairing','Olive',[(.43,0,-6.64,-.65,.36),(1.18,0,-6.5,-2.94,.22)],vertical=True)
    a.foil('Fin','Charcoal',[(1,0,-6.28,-2.95,.18),(3.56,0,-7.21,-5.89,.08)],vertical=True)
    a.foil('Fin flash','Amber',[(3.54,0,-7.21,-5.86,.085),(3.77,0,-7.27,-6.14,.06)],vertical=True)
    for s,label,light in SIDES:
        a.foil(label+' wing','Olive',[(.53,.19,-3.82,1.34,.19),(4.87,.14,-3.8,-2.5,.064)],s)
        a.foil(label+' strake','Shade',[(.45,.19,-1,3.77,.155),(1.59,.21,-1,.29,.068)],s)
        a.foil(label+' trailing panel','Steel',[(1,.19,-4,-3.61,.066),(3.7,.14,-3.96,-3.63,.038)],s)
        a.loft(label+' tip', 'Charcoal',[(-4,.14,.083,.09),(-2.27,.14,.083,.09)],6,4.86*s)
        a.loft(label+' light',light,[(-2.28,.14,.08,.09),(-2.09,.14,.036,.04)],6,4.86*s)
        a.foil(label+' tailplane','Shade',[(.44,0,-7.1,-3.8,.127),(2.84,-.28,-7.31,-6.08,.048)],s)
        a.foil(label+' ventral fin','Charcoal',[(-1.33,s*.93,-5.85,-5,.044),(-.43,s*.65,-5.37,-3.4,.09)],vertical=True)
    a.save('f16a')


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


def hercules():
    a = Plane()
    a.loft('Cabin','Olive',[(-14.7,2.17,.28,.29),(-11,1.73,.98,.83),
           (-7,.59,1.78,1.58),(-4,.03,2,2.14),(8.72,.03,2,2.14),
           (10.34,-.06,1.83,1.93),(12.3,-.39,1.43,1.35),(13.49,-.55,.97,.95)],12)
    a.loft('Nose','Charcoal',[(13.47,-.55,.98,.97),(14.23,-.59,.71,.69),(14.8,-.61,.28,.31)])
    a.loft('Flight deck','Glass',[(9.68,1.12,1.67,.8),(10.8,1,1.62,.79),(12.52,.52,1.2,.52)],8)
    a.loft('Roof','Shade',[(8.99,1.78,1.14,.35),(10.78,1.6,1.21,.32),(12.26,1,1,.19)],8)
    a.loft('Windshield divider','Shade',[(10.66,1.52,.062,.28),(12.62,.77,.058,.32)],6)
    a.foil('Fin','Shade',[(1.94,0,-13.7,-4.3,.46),(3.6,0,-13.9,-8.42,.33),
           (8.74,0,-14.95,-11.78,.18)],vertical=True)
    a.foil('Tail cap','Charcoal',[(8.72,0,-14.95,-11.76,.19),(9.15,0,-14.92,-12,.17)],vertical=True)
    for s,label,light in SIDES:
        a.loft(label+' sponson','Shade',[(-4.79,-1,.24,.28),(-3.2,-1.14,.68,.74),
               (2,-1.14,.68,.74),(3.57,-1,.22,.32)],8,s*1.67)
        a.foil(label+' stabilizer','Olive',[(.43,2.32,-14.45,-9.19,.28),(8.04,2.54,-14.52,-11.83,.1)],s)
        a.foil(label+' wing','Olive',[(0,1.83,-2.05,3.58,.44),(7.88,1.83,-2.05,3.58,.44),
               (19.92,2.17,-1.08,1.46,.13)],s)
        a.foil(label+' edge','Charcoal',[(.6,1.83,3.19,3.72,.18),(7.88,1.83,3.19,3.72,.18),
               (19.92,2.17,1.29,1.53,.058)],s)
        a.foil(label+' tip',light,[(19.91,2.17,-1.08,1.53,.14),(20.17,2.18,-.85,1.31,.081)],s)
        for i,z in enumerate([-5,-2.85,1.1,5.3,7.6]):
            a.loft(label+' window '+str(i),'Glass',[(z-.22,.32,.075,.12),(z,.32,.081,.255),
                   (z+.22,.32,.075,.12)],8,s*(1.84 if i==0 else 1.92))
        for distance,angle in [(4.62,.23),(9.86,.88)]:
            x = s*distance
            name = label+(' inner' if distance<6 else ' outer')
            a.loft(name+' nacelle','Shade',[(-1.68,1.61,.42,.48),(1.32,1.35,.82,.98),
                   (4.9,1.12,.75,.85),(5.54,1.05,.65,.72)],10,x)
            a.loft(name+' vent','Black',[(5.52,.73,.48,.31),(5.59,.73,.44,.29)],8,x)
            a.loft(name+' hub','Steel',[(5.44,1.17,.4,.4),(5.97,1.17,.39,.39),(6.43,1.17,.14,.14)],10,x)
            propeller(a,x,name,angle*s)
    a.save('c130h')


if __name__=='__main__':
    phantom()
    falcon()
    hercules()

