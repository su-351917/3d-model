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

def solid(rings, ordered=False):
    p, n, ids = [], [], []
    center = np.mean(rings, axis=(0,1))
    def face(f):
        a,b,c = np.array(f[:3])
        normal = np.cross(b-a,c-a)
        if not ordered and normal @ (a-center) < 0:
            f = f[::-1]
            normal = -normal
        normal /= np.linalg.norm(normal)
        for j in range(2,len(f)):
            ids.extend([len(p),len(p)+j-1,len(p)+j])
        p.extend(f)
        n.extend([normal]*len(f))
    face(rings[0][::-1] if ordered else rings[0])
    face(rings[-1])
    for low,high in zip(rings,rings[1:]):
        for j in range(len(low)):
            quad = [low[j-1],low[j],high[j],high[j-1]]
            face(quad[:3])
            face([quad[0],quad[2],quad[3]])
    return dict(attributes=dict(POSITION=accessor(np.array(p,'<f4')),
                                NORMAL=accessor(np.array(n,'<f4'))),
                indices=accessor(np.array(ids,'<u2')))

def material(color):
    if color not in mats:
        mats[color] = len(mats)
        rgb = [(v/255)**2.2 for v in bytes.fromhex(paint[color])]
        g['materials'].append(dict(name=color,pbrMetallicRoughness=dict(
            baseColorFactor=rgb+[1], metallicFactor=0, roughnessFactor=.94)))
    return mats[color]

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
    material(color)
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

def tracked(late):
    h = 1.68 if late else 1.53
    z = .16 if late else -.42
    if late:
        paint.update(olive='6b7955',shade='48573c',edge='99a073')
        hull('BoatDeck','olive',(.99,1.56,-3.45,3.48,.36),
             (1.44,1.54,-3.41,3.37,.29),(h,1.29,-3.27,2.33,.2))
        hull('Crown','olive',(h,1.03,-.97,1.13,.54),
             (h+.42,.72,-.69,.81,.4))
        part('BowBand','edge',(0,1.54,2.97),(2.48,.07,.28),'box',.23)
    else:
        hull('Wedge','olive',(.99,1.48,-3.21,3.34,.19),(h,1.29,-3.08,1.86,.21))
        part('Crown','olive',(0,h+.24,z),(1.91,.51,1.91),'ycone')
        part('HighLid','shade',(-.31,h+.57,z),(.53,.17,.53),'ydisk')
        part('Brow','edge',(-.31,h+.67,z),(.56,.05,.56),'ydisk')
    hull('Tub','shade',(.32,1,-2.85,2.55,.18),(1.05,1.34,-3.1,3.26,.23))
    wheels(1.25,[-2.3,-1.38,-.46,.46,1.38,2.3],.83,.39)
    for s in [-1,1]:
        x = 1.25*s
        part('Track','steel',(x,.47,0),(.31,.94,4.75))
        for end in [-1,1]:
            part('TrackEnd','steel',(x,.58,end*2.67),(.44,.75,.75),'xdisk')
            part('Disc','shade',(s*1.49,.58,end*2.67),(.07,.49,.49),'xdisk')
            part('Link','steel',(x,.18,end*2.52),(.44,.11,.65),'box',-.39*end)
        for i in range(6):
            p = i-2.5
            part('Apron','olive' if late else 'shade',(s*1.47,.99,p),(.18,.39,.975))
            part('Rib','edge',(s*1.57,1.09,p),(.035,.044,.87))
            if late:
                part('Stowage','shade',(s*1.54,1.35,p),(.17,.29,.94))
                part('Clasp','edge',(s*1.64,1.4,p),(.04,.07,.11))
        part('RearDoor','shade',(.54*s,1.12,-3.4 if late else -3.2),(1,.94,.16))
        part('Marker','red',(1.22*s,1.08,-3.42 if late else -3.22),(.2,.1,.08))
        part('Lamp','light',(1.12*s,1.47 if late else 1.22,3.26 if late else 2.74),
             (.18,.18,.22),'zdisk')
        part('DeckLid','edge',(.6*s,h+.02,-1.99),(.98,.06,1.22))
        part('FrontLid','shade',(.74*s,h+.045,1.41),(.63,.1,.63),'ydisk')
        part('SidePack','shade',(.82*s,h+.23,z-.05),(.28,.24,.61))
    for i in range(7):
        part('Louvre','steel',(.66,h+.065,-2.9+i*.101 if late else .53+i*.099),(.84,.05,.05))
    part('Lid','edge',(.31,h+.49,z),(.56,.12,.56),'ydisk')
    part('Trim','shade',(0,h+.24,z+.76),(.54,.32,.44))
    part('Profile','olive',(0,h+.24,z+1.98),(.19 if late else .09,)*2+(2.21,),'zdisk')
    if late:
        part('Accent','steel',(.17,h+.21,z+1.76),(.08,.08,1.87),'zdisk')
        part('Band','shade',(0,h+.24,z+2.38),(.23,.23,.16),'zdisk')
    else:
        part('Tip','steel',(0,h+.24,z+3.05),(.135,.135,.22),'zdisk')

def mrap():
    paint.update(olive='77765b',shade='484b3d',edge='a6a485',glass='283e46')
    wheels(1.02,[-1.9,2.06],1.31,.47)
    hull('Base','steel',(.49,.56,-2.81,2.65,.28),(1.26,1.19,-3.19,2.92,.19))
    hull('Cab','olive',(1.22,1.22,-3.16,1.37,.17),(2.05,1.22,-3.16,1.37,.17),
         (2.98,1.18,-3.11,1.02,.16))
    hull('Bonnet','olive',(1.21,.81,1.29,3.1,.16),(1.74,.82,1.26,3.05,.14),
         (1.98,.71,1.26,2.91,.15))
    part('Roof','shade',(0,3,-1.05),(2.45,.12,4.19))
    part('RoofLid','edge',(0,3.11,-.56),(1.12,.13,1.12),'ydisk')
    part('Grille','rubber',(0,1.52,3.09),(1.26,.6,.11))
    for j in range(9):
        part('GrilleBar','shade',((j-4)*.14,1.51,3.16),(.071,.57,.05))
    part('Bumper','steel',(0,1,3.18),(2.57,.33,.29))
    part('RearDoor','shade',(0,2.09,-3.16),(1.32,1.68,.09))
    part('RearPane','glass',(0,2.51,-3.22),(.81,.46,.04))
    for s in [-1,1]:
        part('WindFrame','shade',(.536*s,2.52,1.21),(1.04,.8,.12),'box',-.36)
        part('WindGlass','glass',(.536*s,2.54,1.27),(.9,.66,.08),'box',-.36)
        part('Step','steel',(s*1.21,.91,.06),(.39,.13,2.39))
        part('MirrorArm','steel',(s*1.32,2.31,.84),(.4,.06,.07))
        part('Mirror','shade',(s*1.49,2.42,.84),(.18,.42,.12))
        for z in [-1.9,2.06]:
            part('Arch','shade',(1.09*s,1.43,z),(.53,.21,1.63))
        part('Light','light',(s*.98,1.39,2.90),(.36,.18,.25))
        part('Stripe','stripe',(s*.96,1.04,3.34),(.36,.11,.04))
        part('Tail','red',(.92*s,1.41,-3.17),(.19,.14,.07))
        for z in [-2.43,-1.45,-.47,.51]:
            part('Panel','shade',(1.21*s,2.11,z),(.12,1.57,.93))
            part('Inset','olive',(1.28*s,1.79,z),(.05,.81,.84))
            part('Window','glass',(1.28*s,2.55,z),(.06,.47,.65))
            part('Latch','edge',(1.32*s,2.07,z-.24),(.05,.06,.24))

def prop():
    # Fictional display token in arbitrary game units, with painted bands.
    profile = [(-1,.18),(-.94,.235),(-.83,.235),(-.78,.21),
               (-.72,.21),(-.66,.21),(.29,.21),(.34,.21),
               (.39,.21),(.59,.185),(.86,.093),(1,.022)]
    rings = [[(r*cos(a*tau/12),r*sin(a*tau/12),z) for a in range(12)]
             for z,r in profile]
    primitive = solid(rings,ordered=True)
    palette = ['steel','edge','shade','stripe','shade','olive','stripe','red','shade','edge','edge']
    colors = ['steel']*12 + ['edge']*12
    for color in palette:
        colors.extend([color]*72)
    rgb = np.array([list(bytes.fromhex(paint[c])) for c in colors],dtype='<f4')
    primitive['attributes']['COLOR_0'] = accessor((rgb/255)**2.2)
    paint['white'] = 'ffffff'
    primitive['material'] = material('white')
    g['meshes'].append(dict(name='Display',primitives=[primitive]))
    g['nodes'].append(dict(name='Display',mesh=0,translation=[0,0,0],scale=[1,1,1]))
    g['scenes'][0]['nodes'].append(0)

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
    if 'prop' in path.name:
        assert len(doc['nodes'])==1 and np.allclose(dims,[.47,.47,2])
        assert len(arrays[prim['attributes']['COLOR_0']])==len(p)
        from collections import Counter
        edges = Counter((tuple(p[t[k-1]]),tuple(p[t[k]])) for t in ids for k in range(3))
        assert all(v==1 and edges[b,a]==1 for (a,b),v in edges.items())
    else:
        assert abs(np.min(pts,axis=0)[1])<1e-6 and np.all((dims>[2,1.8,6])&(dims<[4,4,9]))
    print(path.name,total,len(doc['nodes']),dims.round(3))

def build(name,model):
    start()
    model()
    g['buffers'] = [dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+
                         base64.b64encode(data).decode())]
    path = folder.parents[1]/(name+'.gltf')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(g,separators=(',',':'))+'\n')
    check(path)

if __name__ == '__main__':
    build('ussr/transport/bmp2',lambda: tracked(False))
    build('ussr/transport/bmp3',lambda: tracked(True))
    build('usa/transport/mrap',mrap)
    build('russia/props/iskander-missile-prop',prop)

