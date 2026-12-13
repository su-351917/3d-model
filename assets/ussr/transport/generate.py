"""Generate original, stylized static vehicle exteriors. Python 3 + NumPy."""
import json, base64
from pathlib import Path
from math import sin, cos, tau
import numpy as np

folder = Path(__file__).resolve().parent
paint = dict(olive='767950', shade='50583d', edge='92936a', rubber='272929',
             steel='414542', glass='334953', light='ffe3a2', red='ae4634',
             cloth='918263', seam='6f634e', stripe='e6ddbb')

def start():
    global g, data, shapes, meshes, mats
    g = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[])],
             nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[])
    data, shapes, meshes, mats = bytearray(), {}, {}, {}

def accessor(a):
    i = len(g['accessors'])
    index = a.ndim == 1
    data.extend(bytes(-len(data)%4))
    g['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes,
                                 target=34963 if index else 34962))
    data.extend(a.tobytes())
    item = dict(bufferView=i, componentType=5123 if index else 5126,
                type='SCALAR' if index else 'VEC3', count=len(a))
    if not index:
        item.update(min=a.min(0).tolist(), max=a.max(0).tolist())
    g['accessors'].append(item)
    return i

def solid(rings):
    p, n, ids = [], [], []
    center = np.mean(rings, axis=(0,1))
    def face(f):
        a,b,c = np.array(f[:3])
        normal = np.cross(b-a,c-a)
        if normal @ (a-center) < 0:
            f = f[::-1]
            normal = -normal
        normal /= np.linalg.norm(normal)
        for j in range(2,len(f)):
            ids.extend([len(p),len(p)+j-1,len(p)+j])
        p.extend(f)
        n.extend([normal]*len(f))
    face(rings[0])
    face(rings[-1])
    for low,high in zip(rings,rings[1:]):
        for j in range(len(low)):
            quad = [low[j-1],low[j],high[j],high[j-1]]
            face(quad[:3])
            face([quad[0],quad[2],quad[3]])
    return dict(attributes=dict(POSITION=accessor(np.array(p,'<f4')),
                                NORMAL=accessor(np.array(n,'<f4'))),
                indices=accessor(np.array(ids,'<u2')))

def part(name, color, pos, size, shape='box', tilt=0):
    if shape not in shapes:
        if shape == 'box':
            rings = [[(x,y,z) for x,z in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
                     for y in [-.5,.5]]
        elif isinstance(shape,str):
            axis = 'xyz'.index(shape[0])
            profile = {'disk':[(-.5,.5),(.5,.5)],'cone':[(-.5,.5),(.5,.34)],
                       'tire':[(-.5,.41),(-.34,.5),(.34,.5),(.5,.41)]}[shape[1:]]
            rings = [[np.roll([d,r*cos(i*tau/12),r*sin(i*tau/12)],axis)
                      for i in range(12)] for d,r in profile]
        else:
            rings = []
            for y,w,b,f,k in shape:
                rings.append([(x,float(y),z) for x,z in [
                    (-w+k,b),(w-k,b),(w,b+k),(w,f-k),
                    (w-k,f),(-w+k,f),(-w,f-k),(-w,b+k)]])
        shapes[shape] = solid(rings)
    if color not in mats:
        mats[color] = len(mats)
        rgb = [(v/255)**2.2 for v in bytes.fromhex(paint[color])]
        g['materials'].append(dict(name=color,pbrMetallicRoughness=dict(
            baseColorFactor=rgb+[1], metallicFactor=0, roughnessFactor=.94)))
    key = shape,color
    if key not in meshes:
        meshes[key] = len(meshes)
        g['meshes'].append(dict(name=name,primitives=[dict(shapes[shape],material=mats[color])]))
    i = len(g['nodes'])
    node = dict(name=f'{name}_{i:03}',mesh=meshes[key],translation=pos,scale=size)
    if tilt:
        node['rotation'] = [sin(tilt/2),0,0,cos(tilt/2)]
    g['nodes'].append(node)
    g['scenes'][0]['nodes'].append(i)

def hull(name,color,*levels):
    part(name,color,(0,0,0),(1,1,1),levels)

def wheels(x,zs,d,w):
    for side in [-1,1]:
        for z in zs:
            for label,c,offset,width,r in [('Wheel','rubber',0,1,1),
                    ('Rim','olive',.49,.10,.64),('Recess','shade',.55,.06,.48),
                    ('Cap','edge',.60,.12,.24)]:
                part(label,c,(side*(x+w*offset),d/2,z),(width*w,r*d,r*d),
                     'xtire' if label=='Wheel' else 'xdisk')

def crown(y,z,r):
    part('Collar','shade',(0,y,z),(r,.12,r),'ydisk')
    part('Dome','olive',(0,y+.23,z),(r,.4,r),'ycone')
    part('Lid','edge',(0,y+.45,z),(.48,.06,.48),'ydisk')
    part('FrontTrim','shade',(0,y+.23,z+r*.38),(.35,.23,.32))
    part('Silhouette','olive',(0,y+.23,z+r*.38+.85),(.105,.105,1.6),'zdisk')
    part('EndBand','steel',(0,y+.23,z+r*.38+1.60),(.135,.135,.14),'zdisk')

def bmp():
    hull('Tub','shade',(.35,1,-2.84,2.56,.18),(1.04,1.36,-3.13,3.28,.25))
    hull('Deck','olive',(.98,1.47,-3.17,3.3,.19),(1.52,1.28,-3.05,1.89,.18))
    wheels(1.23,[-2.3,-1.4,-.5,.4,1.3,2.2],.78,.39)
    for s in [-1,1]:
        x=s*1.23
        part('Track','steel',(x,.46,-.03),(.31,.92,4.74))
        for z in [-2.66,2.61]:
            part('TrackEnd','steel',(x,.56,z),(.47,.72,.72),'xdisk')
            part('EndHub','shade',(s*1.48,.56,z),(.09,.49,.49),'xdisk')
            part('Link','steel',(x,.172,z*.95),(.46,.10,.60),'box',-.43*np.sign(z))
        for i in range(6):
            part('Skirt','shade',(s*1.45,.94,i-.51*5),(.14,.31,.975))
            part('Lip','edge',(s*1.45,1.1,i-.51*5),(.16,.04,.975))
        part('RearPanel','shade',(.56*s,1,-3.15),(1,.85,.1))
        part('RoofPanel','edge',(.65*s,1.54,-1.92),(1,.06,1.28))
        part('Lamp','light',(1.12*s,1.21,2.72),(.16,.16,.16),'zdisk')
    for i in range(7):
        part('Vent','steel',(.72,1.54,.82+i*.14),(.75,.04,.074))
    part('Hatch','shade',(-.71,1.57,1.23),(.71,.11,.71),'ydisk')
    crown(1.54,-.26,1.43)

def btr():
    hull('Keel','shade',(.42,.86,-3,2.53,.33),(1.18,1.32,-3.7,3.69,.38))
    hull('Body','olive',(1.18,1.42,-3.7,3.69,.4),(1.49,1.32,-3.6,3.25,.38),
         (1.94,1.03,-3.12,2.37,.29))
    wheels(1.19,[-2.53,-1.15,1.12,2.52],1.12,.44)
    for s in [-1,1]:
        part('Windshield', 'glass',(s*.46,1.73,2.80),(.76,.048,.64),'box',.47)
        part('Brow','edge',(s*.46,1.91,2.51),(.83,.07,.12),'box',.47)
        part('Headlamp','light',(s*.92,1.37,3.43),(.2,.2,.18),'zdisk')
        part('Fender','shade',(s*1.36,1.21,0),(.21,.16,6.38))
        part('Step','steel',(s*1.22,.76,0),(.32,.08,.96))
        part('Door','shade',(s*1.32,1.29,0),(.18,.53,.86))
        part('DoorInset','olive',(s*1.42,1.32,0),(.035,.39,.76))
        part('Handle','edge',(s*1.45,1.42,-.21),(.06,.04,.24))
        for z in [-1.64,-.89,.86,1.64]:
            part('PortFrame','shade',(s*1.20,1.71,z),(.14,.15,.34))
            part('Port','glass',(s*1.28,1.71,z),(.03,.078,.25))
        part('RearPipe','steel',(s*1.27,1.58,-2.69),(.21,.21,1.52),'zdisk')
        part('BackLight','red',(s*.79,1.31,-3.67),(.21,.12,.08))
        part('Hatch','edge',(s*.5,1.965,-.96),(.66,.07,.66),'ydisk')
        for j in range(8):
            part('Grille','steel',(s*.48,1.95,-1.68-.16*j),(.78,.04,.09))
    crown(1.96,.63,1.16)

def ural():
    part('Frame','steel',(0,.85,0),(1.37,.39,6.72))
    wheels(1,[-2.62,-1.16,2.42],1.19,.46)
    for z in [-2.62,-1.16,2.42]:
        part('Axle','steel',(0,.60,z),(2,.25,.25),'xdisk')
    part('Bed','shade',(0,1.30,-1.49),(2.48,.24,4.26))
    for j in range(3):
        y = 1.49+j*.19
        part('Tailgate','olive',(0,y,-3.57),(2.43,.17,.12))
        for s in [-1,1]:
            part('Sideboard','olive',(s*1.18,y,-1.48),(.12,.17,4.22))
    hull('Canvas','cloth',(1.92,1.2,-3.55,.58,.06),(2.82,1.18,-3.55,.58,.06),
         (3.13,.91,-3.55,.58,.06),(3.23,.36,-3.55,.58,.06))
    part('CanvasFlap','seam',(0,2.41,-3.56),(1.74,.93,.04))
    part('FlapInset','cloth',(0,2.40,-3.59),(1.65,.90,.03))
    for j in range(6):
        z = -3.43+j*.77
        for s in [-1,1]:
            part('Stake','shade',(1.249*s,1.65,z),(.065,.58,.083))
            part('Tie','seam',(1.19*s,2.38,z),(.041,.92,.054))
    hull('Cab','olive',(.99,1.01,.74,2.05,.1),(1.92,1.06,.74,2.05,.12),
         (2.61,.97,.74,1.91,.11))
    hull('Roof','edge',(2.6,1.06,.69,1.98,.14),(2.71,.97,.76,1.91,.11))
    hull('Hood','olive',(1.07,.74,1.99,3.5,.15),(1.75,.74,1.99,3.5,.15),
         (1.92,.59,1.99,3.44,.1))
    part('Grille','rubber',(0,1.44,3.51),(1.17,.68,.07))
    for i in range(-5,6):
        part('GrilleFin','edge',(.101*i,1.44,3.56),(.042,.67,.047))
    part('Bumper','shade',(0,.97,3.61),(2.39,.25,.23))
    for s in [-1,1]:
        part('Windscreen','glass',(.435*s,2.267,2.0),(.806,.56,.066),'box',-.20)
        part('SideWindow','glass',(s*1.029,2.266,1.34),(.08,.54,.85))
        part('Door','olive',(s*1.046,1.51,1.32),(.061,.8,.92))
        part('Handle','steel',(s*1.09,1.81,1.06),(.065,.05,.19))
        part('MirrorBar','steel',(s*1.19,2.22,1.81),(.44,.042,.042))
        part('Mirror','shade',(s*1.38,2.25,1.81),(.18,.29,.078))
        part('Step','steel',(s*1.03,.90,1.24),(.48,.10,1.03))
        part('Wing','olive',(s*.99,1.32,2.69),(.57,.19,1.51))
        part('LampMount','shade',(s*.98,1.49,3.28),(.39,.4,.32),'zdisk')
        part('Lamp','light',(s*.98,1.49,3.46),(.27,.27,.05),'zdisk')
        part('BackLight','red',(s*.98,1.28,-3.64),(.24,.12,.06))
        part('Mudflap','rubber',(s*1.0,.81,-3.31),(.51,.79,.07))
        part('Box','shade',(s*.93,.87,-.04),(.52,.56,.9))

def check(path):
    doc = json.loads(path.read_text())
    buf = doc['buffers'][0]
    binary = base64.b64decode(buf['uri'].split(',')[1],validate=True)
    assert len(binary)==buf['byteLength']
    arrays = []
    for a in doc['accessors']:
        view = doc['bufferViews'][a['bufferView']]
        offset = view['byteOffset']
        assert offset%4==0 and offset+view['byteLength']<=len(binary)
        scalar = a['type']=='SCALAR'
        arr = np.frombuffer(binary,'<u2' if scalar else '<f4',
                            a['count']*(1 if scalar else 3),offset)
        assert arr.nbytes==view['byteLength'] and np.isfinite(arr).all()
        if not scalar:
            arr = arr.reshape(-1,3)
            assert np.array_equal(arr.min(0),a['min']) and np.array_equal(arr.max(0),a['max'])
        arrays.append(arr)
    pts = []
    total = 0
    for i in doc['scenes'][0]['nodes']:
        node = doc['nodes'][i]
        prim = doc['meshes'][node['mesh']]['primitives'][0]
        p,n = [arrays[prim['attributes'][key]] for key in ('POSITION','NORMAL')]
        ids = arrays[prim['indices']].reshape(-1,3)
        assert ids.max()<len(p)==len(n) and np.allclose(np.linalg.norm(n,axis=1),1)
        a,b,c = p[ids].transpose(1,0,2)
        cross = np.cross(b-a,c-a)
        assert np.all(np.linalg.norm(cross,axis=1)>1e-7)
        assert np.allclose((cross/np.linalg.norm(cross,axis=1)[:,None])[:,None,:],n[ids],atol=1e-5)
        total += len(ids)
        x,_,_,w = node.get('rotation',[0,0,0,1])
        co,si = 1-2*x*x,2*x*w
        pts.extend((p*node['scale'])@[[1,0,0],[0,co,si],[0,-si,co]]+node['translation'])
    dims = np.ptp(pts,axis=0)
    assert abs(np.min(pts,axis=0)[1])<1e-6 and np.all((dims>[2,1.8,6])&(dims<[4,4,9]))
    print(path.name,total,len(doc['nodes']),dims.round(3))

def build(name,model):
    start()
    model()
    g['buffers'] = [dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+
                         base64.b64encode(data).decode())]
    path = folder/(name+'.gltf')
    path.write_text(json.dumps(g,separators=(',',':'))+'\n')
    check(path)

build('bmp1',bmp)
build('btr80',btr)
build('ural375d',ural)

