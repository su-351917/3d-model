"""Original static low-poly vehicles. Run with Python 3.10+."""
import base64
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).parent
PALETTE = dict(Olive="71764d", Sage="85885a", Moss="525937", Shadow="353d2b",
               Rubber="292a28", Track="41413c", Edge="5d5b51", Canvas="918061",
               Lamp="efd79c", Glass="39535a", Red="984331")


def sub(a,b):
    return [x-y for x,y in zip(a,b)]


def normal(a,b,c):
    u,v = sub(b,a),sub(c,a)
    d = [u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3)]
    return [x/math.hypot(*d) for x in d]


def bridge(a,b):
    return [[a[i-1],a[i],b[i],b[i-1]] for i in range(len(a))]


def loft(rings):
    return [rings[0][::-1],rings[-1]] + [
        f for a,b in zip(rings,rings[1:]) for f in bridge(a,b)]


def oval(rows,n):
    return loft([[(w*math.cos(t*math.tau/n),y,z-d*math.sin(t*math.tau/n))
                  for t in range(n)] for y,w,d,z in rows])


def bevel(rows):
    rings = []
    for y,w,back,front,k in rows:
        rings.append([(x,y,z) for x,z in [
            (w-k,front),(w,front-k),(w,back+k),(w-k,back),
            (-w+k,back),(-w,back+k),(-w,front-k),(-w+k,front)]])
    return loft(rings)


def belt():
    def loop(x,r):
        return [(x,y*r,z*r+side) for y,z,side in [
            (-1,-2,-2),(-1,2,2),(-.1,3,2),(.6,3,2),(1,2.5,2),
            (1,-2.5,-2),(.6,-3,-2),(-.1,-3,-2)]]
    # Cross-section runs along +Z at the bottom, normal along +X.
    a,b,c,d = loop(-.5,1),loop(.5,1),loop(.5,.84),loop(-.5,.84)
    return bridge(b,a)+bridge(c,b)+bridge(d,c)+bridge(a,d)


class Scene:
    def __init__(self,slug):
        self.slug = slug
        self.data = bytearray()
        self.geo,self.ids = {},{}
        self.doc = dict(asset=dict(version="2.0",generator="Steppe low poly"),
                        scene=0,scenes=[dict(name=slug,nodes=[])],nodes=[],
                        meshes=[],materials=[],bufferViews=[],accessors=[])
        for key,color in PALETTE.items():
            rgb = [(v/255)**2.2 for v in bytes.fromhex(color)]
            self.doc['materials'].append(dict(name=key,pbrMetallicRoughness=dict(
                baseColorFactor=rgb+[1],metallicFactor=0,roughnessFactor=.94)))

    def accessor(self,values,index=False):
        payload = b''.join(struct.pack('<H' if index else '<3f',*v) for v in values)
        k = len(self.doc['accessors'])
        self.doc['bufferViews'].append(dict(buffer=0,byteOffset=len(self.data),
            byteLength=len(payload),target=34963 if index else 34962))
        self.data.extend(payload + bytes(-len(payload)%4))
        rows = list(struct.iter_unpack('<H' if index else '<3f',payload))
        self.doc['accessors'].append(dict(bufferView=k,componentType=5123 if index else 5126,
            count=len(rows),type='SCALAR' if index else 'VEC3',
            min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows)))))
        return k

    def add(self,name,color,p,s=(1,1,1),shape='box',axis=1,angle=0,faces=None):
        if shape not in self.geo:
            if shape=='box':
                faces=loft([[(.5,y,.5),(.5,y,-.5),(-.5,y,-.5),(-.5,y,.5)] for y in (-.5,.5)])
            elif isinstance(shape,int):
                faces=oval([(-.5,.5,.5,0),(.5,.5,.5,0)],shape)
            pos,nor,idx=[],[],[]
            for face in faces:
                for i in range(1,len(face)-1):
                    tri=[face[0],face[i],face[i+1]]
                    idx.extend([(len(pos)+j,) for j in range(3)])
                    pos.extend(tri)
                    nor.extend([normal(*tri)]*3)
            self.geo[shape]=dict(attributes=dict(POSITION=self.accessor(pos),
                NORMAL=self.accessor(nor)),indices=self.accessor(idx,True))
        key=(shape,color)
        if key not in self.ids:
            self.ids[key]=len(self.ids)
            self.doc['meshes'].append(dict(name=f'{shape}_{color}',primitives=[
                dict(**self.geo[shape],material=list(PALETTE).index(color))]))
        q=[0,0,0,math.cos(angle/2)]
        q[axis]=math.sin(angle/2)
        self.doc['scenes'][0]['nodes'].append(len(self.doc['nodes']))
        self.doc['nodes'].append(dict(name=name,translation=p,scale=s,rotation=q,mesh=self.ids[key]))

    def save(self):
        path=ROOT/(self.slug+'.gltf')
        self.doc['buffers']=[dict(byteLength=len(self.data),uri='data:application/octet-stream;base64,'+
                                  base64.b64encode(self.data).decode())]
        path.write_text(json.dumps(self.doc,separators=(',',':'))+'\n')
        validate(path)


def validate(path):
    doc=json.loads(path.read_text())
    buf,=doc['buffers']
    data=base64.b64decode(buf['uri'].split(',')[1],validate=True)
    assert len(data)==buf['byteLength']
    arrays=[]
    for acc in doc['accessors']:
        view=doc['bufferViews'][acc['bufferView']]
        start=view['byteOffset']
        end=start+view['byteLength']
        assert start%4==0 and 0<=start<end<=len(data)
        fmt={(5123,'SCALAR'):'<H',(5126,'VEC3'):'<3f'}[acc['componentType'],acc['type']]
        rows=list(struct.iter_unpack(fmt,data[start:end]))
        assert len(rows)==acc['count'] and all(math.isfinite(x) for row in rows for x in row)
        assert list(map(min,zip(*rows)))==acc['min'] and list(map(max,zip(*rows)))==acc['max']
        arrays.append(rows)
    points=[]
    count=0
    nodes=doc['nodes']
    assert len(set(n['name'] for n in nodes))==len(nodes)
    for n in nodes:
        prim,=doc['meshes'][n['mesh']]['primitives']
        pos,nor=[arrays[prim['attributes'][a]] for a in ('POSITION','NORMAL')]
        idx=[i for i, in arrays[prim['indices']]]
        assert len(pos)==len(nor) and max(idx)<len(pos) and len(idx)%3==0
        for i in range(0,len(idx),3):
            tri=idx[i:i+3]
            expected=normal(*(pos[j] for j in tri))
            assert all(math.dist(nor[j],expected)<.0001 for j in tri)
        count+=len(idx)//3
        q=n['rotation']
        assert abs(math.hypot(*q)-1)<1e-6 and min(n['scale'])>0
        axis=max(range(3),key=lambda j:abs(q[j]))
        a,b=axis-2,axis-1
        c,s=1-2*q[axis]**2,2*q[axis]*q[3]
        for v in pos:
            p=[x*y for x,y in zip(v,n['scale'])]
            p[a],p[b]=c*p[a]-s*p[b],s*p[a]+c*p[b]
            points.append([x+y for x,y in zip(p,n['translation'])])
    low,high=list(map(min,zip(*points))),list(map(max,zip(*points)))
    assert abs(low[1])<1e-6 and 3<high[0]-low[0]<4 and 2<high[1]<3 and 8<high[2]-low[2]<11
    print(path.name,len(nodes),count,low,high,sub(high,low))


def build(slug):
    scene=Scene(slug)
    add=scene.add
    right=math.pi/2
    zs=[-1.94,-1.03,-.12,.79,1.97]
    late=slug=='t72'
    size=.74 if late else .88
    if late:
        zs=[-2.03,-1.22,-.41,.41,1.22,2.03]
    add('Keel','Shadow',(0,.69,0),(2.45,.66,5.3))
    add('Hull','Olive',(0,0,0),shape='hull',faces=bevel([
        (.52,1.17,-2.69,2.58,.18),(1.03,1.37,-3,3.16,.14),
        (1.39,1.29,-2.94,2.41,.21)]))
    for side,k in [('L',1),('R',-1)]:
        x=1.41*k
        add(side+' belt','Track',(x,.55,0),(.55,.55,.55),'loop',faces=belt())
        for j,z in enumerate(zs+[-2.72,2.72]):
            label=f'{side} wheel {j+1}'
            end=j>=len(zs)
            d=.58 if end else size
            y=.665 if end else .55
            for part,color,dx,w,r in [(' tire','Rubber',0,.47,1),(' rim','Moss',.22,.065,.82),
                                     (' dish','Olive',.257,.035,.65),(' hub','Sage',.28,.065,.28)]:
                add(label+part,color,(x+k*dx,y,z),(d*r,w,d*r),12,2,right)
        for j in range(24):
            add(f'{side} shoe {j}','Edge',(x,.045,-2.16+.188*j),(.58,.07,.042))
        add(side+' fender','Moss',(x,1.145,0),(.69,.08,6.12))
        for j,z in enumerate([-2.32,-1.21,-.1]):
            add(f'{side} locker {j}','Olive',(x,1.29,z),(.53,.24,1.03))
            add(f'{side} lid {j}','Sage',(x,1.418,z),(.55,.035,1.05))
            add(f'{side} clasp {j}','Shadow',(x+.27*k,1.34,z),(.04,.105,.12))
        if late:
            for j in range(6):
                z=-2.4+j*.958
                add(f'{side} skirt {j}','Moss' if j%2 else 'Olive',
                    (1.78*k,.946,z),(.078,.56,.932))
                add(f'{side} hinge {j}','Sage',(1.83*k,1.16,z),(.045,.09,.38))
        add(side+' lamp' ,'Shadow',(x,1.28,2.65),(.2,.22,.2),8,0,right)
        add(side+' lens','Lamp',(x,1.28,2.77),(.145,.03,.145),8,0,right)
        add(side+' tail','Red',(x,1.17,-3.068),(.16,.085,.04))
        add(side+' drum','Moss',(.71*k,1.26,-3.24),(.54,1.28,.54),12,2,right)
        for j,offset in enumerate([.29,1.12]):
            add(f'{side} strap {j}','Shadow',(offset*k,1.26,-3.24),(.565,.063,.565),12,2,right)
    add('Deck inset','Shadow',(0,1.399,-2.13),(1.8,.035,1.21))
    for j in range(10):
        add(f'Deck rib {j}','Moss',(0,1.427,-2.66+j*.117),(1.74,.036,.063))
    add('Collar','Shadow',(0,1.435,.36),(2.22,.17,2.2),16)
    crown=[(1.45,1.07,1.15,.35),(1.63,1.26,1.36,.32),
           (1.92,1.12,1.17,.31),(2.12,.84,.85,.29),(2.21,.57,.57,.28)]
    if late:
        crown=[(1.45,1.18,1.34,.24),(1.67,1.47,1.55,.25),
               (1.98,1.32,1.36,.21),(2.16,.93,1.06,.16),(2.22,.72,.85,.1)]
        add('Basket','Moss',(0,1.78,-1.31),(1.88,.44,.48))
        for j in range(3):
            add(f'Basket rail {j}','Sage',(0,1.62+j*.17,-1.562),(1.93,.046,.049))
        for side,k in [('L',1),('R',-1)]:
            add(side+' pouch','Canvas',(k*1.31,1.8,-.36),(.34,1.03,.36),8,0,right)
            for j,z in enumerate([-.65,-.04]):
                add(f'{side} tie {j}','Shadow',(k*1.31,1.8,z),(.36,.062,.38),8,0,right)
        add('Roof box','Olive',(-.62,2.24,.77),(.43,.24,.28))
        add('Tint','Glass',(-.62,2.26,.918),(.34,.109,.02))
    add('Turret' ,'Olive',(0,0,0),shape='cast',faces=oval(crown,12 if late else 16))
    for j,x in enumerate([-.42,.42]):
        add(f'Hatch {j}','Moss',(x,2.2,.24),(.63,.16,.64),12)
        add(f'Hatch cap {j}','Sage',(x,2.29,.24),(.56,.05,.57),12)
    add('Cupola','Olive',(.42,2.36,.24),(.37,.15,.44),10)
    add('Cover','Canvas',(0,1.79,1.59),(.51,.54,.46),10,0,right)
    if late:
        add('Sleeve','Olive',(0,1.79,2.39),(.26,1.44,.26),10,0,right)
        for j in range(4):
            add(f'Sleeve seam {j}','Shadow',(0,1.79,1.94+.36*j),(.28,.057,.28),10,0,right)
    add('Barrel silhouette' ,'Moss',(0,1.79,3.92 if late else 3.52),(.16,4.52 if late else 3.72,.16),10,0,right)
    add('Band','Olive',(0,1.79,3.83 if late else 4.98),(.23,.51,.23),10,0,right)
    add('End paint','Shadow',(0,1.79,6.18 if late else 5.38),(.13,.01,.13),10,0,right)
    scene.save()


if __name__=='__main__':
    build('t55')
    build('t72')
