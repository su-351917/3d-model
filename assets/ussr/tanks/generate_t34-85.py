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
    assert abs(low[1])<1e-6 and 3<high[0]-low[0]<4 and 2<high[1]<3 and 6<high[2]-low[2]<11
    print(path.name,len(nodes),count,low,high,sub(high,low))


def build(slug):
    # Each profile is a stylized stack of polygon rings.
    early=slug.startswith('t34')
    short=slug=='t34-76'
    wide=slug=='t62'
    PALETTE['Olive']={'t34-85':'727e50','t34-76':'777645',
                      't44':'576b47','t62':'737952'}[slug]
    PALETTE['Chalk']='c8c6a3'
    sc=Scene(slug)
    add=sc.add
    turn=math.pi/2
    offset=1.41 if wide else 1.29
    stretch=1.07 if wide else 1
    height=1.54 if early else 1.36
    add('Base','Shadow',(0,.72,0),(offset*1.8,.7,5*stretch))
    add('Body','Olive',(0,0,0),(1,1,stretch),'body',faces=bevel([
        (.48,1.05,-2.53,2.41,.18),(1.02,offset,-2.98,3.1,.12),
        (height,.96 if early else 1.2,-2.55 if early else -2.9,2.15,.18)]))
    for side,k in [('L',1),('R',-1)]:
        x=k*offset
        add(side+' track','Track',(x,.55,0),(.53,.55,.55*stretch),'belt',faces=belt())
        wheels=[-1.95,-.99,.035,1.04,2.02] if wide else [-1.88,-.94,0,.94,1.88]
        for i,z in enumerate(wheels+[-2.7,2.7]):
            end=i>=5
            y=.67 if end else .55
            d=.58 if end else .91
            key=f'{side} wheel {i+1}'
            for part,col,r,dx,width in [(' tread','Rubber',1,0,.46),
                (' rim','Olive',.84,.23,.054),(' recess','Moss',.67,.26,.031),
                (' center','Sage',.31,.29,.065)]:
                add(key+part,col,(x+k*dx,y,z*stretch),(r*d,width,r*d),12,2,turn)
            if early and not end:
                for j in range(6):
                    a=j*math.tau/6
                    add(key+f' stamp {j}','Shadow',(x+k*.278,y+.218*math.cos(a),
                        z+.218*math.sin(a)),(.102,.014,.102),6,2,turn)
        for j in range(25):
            add(f'{side} cleat {j}','Edge',(x,.039,(j-12)*.184*stretch),(.56,.068,.054))
        add(side+' mudguard','Sage',(x,1.14,0),(.63,.072,5.98*stretch))
        add(side+' mudguard lip','Moss',(x,1.054,3.02*stretch),(.61,.065,.27),axis=0,angle=.82)
        if early:
            for j,z in enumerate(([-1.88,-.84] if not short else [-1.87])):
                add(f'{side} can {j}','Moss',(x,1.388,z),(.418,.977,.418),10,0,turn)
                for n,dz in enumerate([-.31,.31]):
                    add(f'{side} tie {j} {n}','Edge',(x,1.388,z+dz),(.44,.051,.44),10,0,turn)
        if not early or short:
            for j,z in enumerate(([-.65,.51] if short else [-2.31,-1.23,-.15,1.03])):
                add(f'{side} box {j}','Olive',(x,1.29,z),(.435,.24,1))
                add(f'{side} lid {j}','Sage',(x,1.41,z),(.455,.037,1.02))
                add(f'{side} catch {j}','Shadow',(x+k*.224,1.34,z),(.03,.091,.13))
        if wide:
            add(side+' rear roll','Moss',(.696*k,1.29,-3.32),(.542,1.34,.542),12,2,turn)
            for j,v in enumerate([.29,1.08]):
                add(f'{side} strap {j}','Shadow',(v*k,1.29,-3.32),(.56,.06,.56),12,2,turn)
        add(side+' light','Shadow',(x,1.27,2.57),(.19,.19,.19),8,0,turn)
        add(side+' lens','Lamp',(x,1.27,2.67),(.136,.029,.136),8,0,turn)
    add('Deck','Shadow',(0,height,-1.96),(1.54,.035,1.04))
    for j in range(9):
        add(f'Grille {j}','Moss',(0,height+.03,-2.42+j*.114),(1.49,.037,.061))
    if early:
        add('Front plate','Sage',(.39,1.323,2.59),(.67,.069,.58),axis=0,angle=.5)
        add('Plate trim','Moss',(.39,1.46,2.424),(.5,.046,.078),axis=0,angle=.5)
    elif not wide:
        add('Rear bundle','Canvas',(0,1.52,-2.61),(.344,1.84,.344),10,2,turn)
        for i,x in enumerate([-.61,.61]):
            add(f'Binding {i}','Shadow',(x,1.52,-2.61),(.369,.086,.369),10,2,turn)
    profiles={
        't34-85':(.86,5.04,10,[(0,.98,1.06,0),(.21,1.15,1.43,-.19),
            (.69,1.035,1.33,-.23),(.87,.856,1.17,-.24)]),
        't34-76':(.91,3.97,6,[(0,.83,.93,0),(.16,1.04,1.22,-.08),(.73,.86,1.04,-.06)]),
        't44':(.18,5.19,12,[(0,.99,1.08,0),(.18,1.15,1.32,-.12),
            (.51,1.08,1.25,-.14),(.73,.8,.91,-.11)]),
        't62':(.35,5.98,16,[(0,1.12,1.19,0),(.15,1.395,1.46,-.03),
            (.43,1.31,1.32,-.05),(.71,.985,.98,-.05),(.82,.62,.65,-.05)])}
    z,tip,n,rings=profiles[slug]
    base=height+.093
    roof=base+rings[-1][0]
    center=base+.383
    add('Lower rim','Shadow',(0,height+.047,z),(1.76,.131,1.81),14)
    add('Crown','Olive',(0,base,z),shape='profile',faces=oval(rings,n))
    for i,x in enumerate([-.388,.388]):
        y=roof+.04
        add(f'Hatch {i}','Moss',(x,y,z-.19),(.547,.127,.551),12)
        if i and not short:
            y+=.122
            add('Raised cap','Olive',(x,y,z-.19),(.51,.152,.514),10)
        add(f'Lid {i}','Sage',(x,y+.076,z-.19),(.492,.051,.492),12)
    if not short:
        add('Rear trim','Moss',(0,roof-.13,z-rings[-1][2]+rings[-1][3]),(.89,.123,.115))
    if wide:
        add('Stowage','Canvas',(0,base+.33,-1.094),(.35,1.51,.35),10,2,turn)
    if early:
        for k in [-1,1]:
            for j in range(2):
                add(f'Paint {k} {j}','Chalk',(k*(.903 if short else 1.066),
                    base+.43,z-.21+.17*j),(.118,.231,.084),axis=2,angle=.23*k)
    start=z+(1.34 if wide else 1.02)
    add('Front shroud','Moss',(0,center,start),(.56,.58,.509),10,0,turn)
    add('Solid prop','Olive',(0,center,(tip+start)/2),(.165,tip-start,.165),10,0,turn)
    add('Trim','Moss',(0,center,start+.4),(.207,.31,.207),10,0,turn)
    if wide:
        add('Raised band','Moss',(0,center,4.2),(.242,.69,.242),10,0,turn)
    sc.save()


if __name__=='__main__':
    for name in ('t34-85','t34-76','t44','t62'):
        build(name)
