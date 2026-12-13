"""Original, stylized static vehicles. Run with Python 3 and NumPy."""
import base64
import json
import math
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
palette = dict(fern='536045', bark='70553e', sage='798260', deep='353e32',
               tire='232523', steel='424440', glass='314953', canvas='767052',
               amber='f3a645', red='bd4638', ivory='e4dfbc')


def start(name):
    global doc, data, cache
    data, cache = bytearray(), {}
    doc = dict(asset=dict(version='2.0', generator='Field collection JP'),
               scene=0, scenes=[dict(name=name, nodes=[])], nodes=[], meshes=[],
               accessors=[], bufferViews=[], materials=[])
    for key, color in palette.items():
        rgb = [(c/255)**2.2 for c in bytes.fromhex(color)]
        doc['materials'].append(dict(name=key, pbrMetallicRoughness=dict(
            baseColorFactor=rgb+[1], metallicFactor=0, roughnessFactor=.93)))


def accessor(values, index=False):
    a = np.asarray(values, dtype='<u2' if index else '<f4').reshape(-1, 1 if index else 3)
    data.extend(bytes(-len(data) % 4))
    n = len(doc['accessors'])
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes,
                                   target=34963 if index else 34962))
    data.extend(a.tobytes())
    doc['accessors'].append(dict(bufferView=n, componentType=5123 if index else 5126,
                                 type='SCALAR' if index else 'VEC3', count=len(a),
                                 min=a.min(0).tolist(), max=a.max(0).tolist()))
    return n


def part(name, center, color, rings, scale=(1, 1, 1)):
    # Convex lofts. Triangulate gently twisted side panels separately.
    key = (str(rings), color)
    if key not in cache:
        vertices, normals, indices = [], [], []
        origin = np.mean(rings, axis=(0, 1))

        def face(points):
            p = np.array(points, float)
            norm = np.cross(p[1]-p[0], p[2]-p[0])
            norm /= np.linalg.norm(norm)
            if np.dot(norm, p.mean(0)-origin) < 0:
                p, norm = p[::-1], -norm
            k = len(vertices)
            vertices.extend(p)
            normals.extend([norm]*len(p))
            for i in range(2, len(p)):
                indices.extend((k, k+i-1, k+i))

        face(rings[0])
        face(rings[-1])
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)):
                face([a[i-1], a[i], b[i]])
                face([a[i-1], b[i], b[i-1]])
        attrs = dict(POSITION=accessor(vertices), NORMAL=accessor(normals))
        prim = dict(attributes=attrs, indices=accessor(indices, True),
                    material=list(palette).index(color))
        cache[key] = len(doc['meshes'])
        doc['meshes'].append(dict(name=name, primitives=[prim]))
    doc['scenes'][0]['nodes'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name=name, translation=center, scale=scale, mesh=cache[key]))


def box(name, xyz, size, color):
    part(name, xyz, color, [[(x, y, z) for x, z in
         [(-.5,-.5), (.5,-.5), (.5,.5), (-.5,.5)]] for y in [-.5,.5]], size)


def drum(name, xyz, size, color, axis=0, count=12):
    rings = []
    for h in [-.5, .5]:
        ring = []
        for i in range(count):
            a = math.tau*i/count
            p = [.5*math.sin(a), .5*math.cos(a)]
            p.insert(axis, h)
            ring.append(p)
        rings.append(ring)
    part(name, xyz, color, rings, size)


def shell(name, color, levels, cut=.14):
    rings = []
    for y, w, rear, front in levels:
        x = w/2
        rings.append([(u,y,v) for u,v in [(-x+cut,rear),(x-cut,rear),(x,rear+cut),
                      (x,front-cut),(x-cut,front),(-x+cut,front),(-x,front-cut),(-x,rear+cut)]])
    part(name, (0,0,0), color, rings)


def validate(path):
    g = json.loads(path.read_text())
    buf, = g['buffers']
    raw = base64.b64decode(buf['uri'].split(',')[1], validate=True)
    assert len(raw) == buf['byteLength']
    arrays = []
    for a in g['accessors']:
        v = g['bufferViews'][a['bufferView']]
        off, length = v['byteOffset'], v['byteLength']
        assert off % 4 == 0 and off+length <= len(raw)
        arr = np.frombuffer(raw[off:off+length], {5123:'<u2',5126:'<f4'}[a['componentType']])
        arr = arr.reshape(a['count'], {'SCALAR':1,'VEC3':3}[a['type']])
        assert np.isfinite(arr).all()
        assert np.array_equal(arr.min(0), a['min']) and np.array_equal(arr.max(0), a['max'])
        arrays.append(arr)
    pts, total = [], 0
    for node in g['nodes']:
        p, = g['meshes'][node['mesh']]['primitives']
        xyz, n = [arrays[p['attributes'][k]] for k in ('POSITION','NORMAL')]
        tri = arrays[p['indices']].reshape(-1,3)
        assert tri.max() < len(xyz) == len(n) and np.allclose(np.linalg.norm(n,axis=1),1)
        a,b,c = xyz[tri].transpose(1,0,2)
        normal = np.cross(b-a,c-a)
        lengths = np.linalg.norm(normal,axis=1)
        assert lengths.min() > 1e-8
        assert np.allclose(normal[:,None,:]/lengths[:,None,None], n[tri], atol=1e-5)
        assert min(node['scale']) > 0
        pts.extend(xyz*node['scale']+node['translation'])
        total += len(tri)
    dims = np.ptp(pts,axis=0)
    assert abs(np.min(pts,axis=0)[1]) < 1e-6
    assert (dims > [2,2,6]).all() and (dims < [4,4,11]).all()
    print(path.name, len(g['nodes']), total, dims.round(3), len(raw))


def finish():
    path = OUT / (doc['scenes'][0]['name']+'.gltf')
    uri = 'data:application/octet-stream;base64,'+base64.b64encode(data).decode()
    doc['buffers'] = [dict(byteLength=len(data), uri=uri)]
    path.write_text(json.dumps(doc, separators=(',',':'))+'\n')
    validate(path)


def tracked(late=False):
    start('type74' if late else 'type61')
    top = 1.39 if late else 1.57
    shell('Keel','deep',[(.36,2,-2.62,2.48),(.95,2.29,-3.05,3.08)])
    shell('Deck','fern',[(.89,2.4,-3.04,3.04),(1.14,2.65,-3.18,3.27),
                         (top,2.37,-3,2.38 if late else 2.72)],.25)
    for s, side in [(-1,'L'),(1,'R')]:
        belt = [(-2.31,0),(2.31,0),(3.01,.58),(2.91,1.01),(-2.91,1.01),(-3.01,.58)]
        part(side+' track', (s*1.31,0,0),'tire',[[(x,y,z) for z,y in belt] for x in [-.23,.23]])
        count = 5 if late else 6
        for i in range(count+2):
            edge = i >= count
            z = (2.63 if i==count else -2.63) if edge else (i-(count-1)/2)*(.94 if late else .79)
            d = .55 if edge else (.9 if late else .76)
            y = .73 if edge else .07+d/2
            label = f'{side} wheel {i+1}'
            drum(label,(s*1.48,y,z),(.19,d,d),'steel')
            drum(label+' rim',(s*1.58,y,z),(.06,d*.8,d*.8),'fern' if i%3 else 'bark')
            drum(label+' hub',(s*1.62,y,z),(.07,d*.35,d*.35),'sage',0,8)
        for i in range(16):
            box(f'{side} tread {i}',(s*1.54,.065,(i-7.5)*.296),(.065,.11,.19),'steel')
        box(side+' fender',(s*1.39,1.09,0),(.55,.11,6.16),'fern')
        for i in range(5):
            box(f'{side} locker {i}',(s*1.43,1.25,-2.35+i*.93),(.46,.23,.9),
                'bark' if i in [1,2,4] else 'fern')
        drum(side+' light',(s*1.38,1.235,2.83),(.17,.17,.14),'ivory',2,8)
        box(side+' tail',(s*1.42,1.13,-3.1),(.22,.095,.06),'red')
    for i in range(8):
        box(f'Deck slat {i}',(0,top+.018,-2.72+i*.115),(1.6,.045,.066),'deep')
    drum('Collar',(0,top+.045,.12),(1.93,.14,1.93),'deep',1)
    h = .78 if late else 1.01
    rings = []
    for y,w,l,z in [(0,1.08,1.34,.18),(.32,1.34,1.63,.08),
                    (.72,1.12 if late else 1.21,1.38,.02),(1,.74 if late else .93,1.02,-.04)]:
        rings.append([(w*math.cos(i*math.pi/7),h*y,z+l*math.sin(i*math.pi/7)) for i in range(14)])
    part('Crown',(0,top+.08,0),'fern',rings)
    roof = top+h+.08
    for s in [-1,1]:
        box(f'Storage {s}',(s*1.14,top+.48,-.54),(.35,.32,.94),'bark')
        drum(f'Cover {s}',(s*.42,roof+.045,-.18),(.55,.13,.55),'sage',1)
    if not late:
        drum('Raised cap',(.42,roof+.2,-.18),(.5,.23,.5),'fern',1)
        box('Rear rack',(0,top+.52,-1.49),(1.53,.41,.5),'bark')
    else:
        drum('Stowed canvas',(0,top+.44,-1.48),(1.87,.38,.38),'canvas')
    y = top+.08+h*.45
    drum('Front fairing',(0,y,1.57),(.77,.56,.6),'bark',2,8)
    drum('Silhouette',(0,y,3.73 if late else 3.52),(.174,.174,4.12 if late else 3.7),'fern',2,8)
    drum('Trim',(0,y,3.37 if late else 5.18),(.27,.27,.47),'deep',2,8)
    finish()


def truck():
    start('type73-heavy-truck')
    box('Frame',(0,.82,0),(1.55,.38,6.83),'deep')
    for s, side in [(-1,'L'),(1,'R')]:
        for i,z in enumerate([-2.48,-1.18,2.22]):
            label = f'{side} wheel {i+1}'
            drum(label,(s*.99,.55,z),(.44,1.1,1.1),'tire',0,16)
            drum(label+' rim',(s*1.21,.55,z),(.055,.66,.66),'sage')
            drum(label+' recess',(s*1.24,.55,z),(.055,.49,.49),'deep')
            drum(label+' hub',(s*1.28,.55,z),(.065,.27,.27),'fern',0,8)
            box(label+' flap',(s*.99,.67,z-.59),(.46,.77,.065),'tire')
        box(side+' step',(s*1.08,.785,1.3),(.42,.12,.64),'steel')
        box(side+' battery',(s*.98,.79,.025),(.49,.56,.96),'fern')
    box('Bed',(0,1.205,-1.34),(2.49,.17,4.86),'deep')
    box('Tailgate',(0,1.587,-1.34),(2.42,.63,4.82),'fern')
    for s in [-1,1]:
        for i in range(6):
            z = -3.35+i*.79
            box(f'Side panel {s} {i}',(s*1.217,1.59,z),(.045,.54,.735),
                'fern' if i in [0,3,4] else 'bark')
            box(f'Stake {s} {i}',(s*1.25,1.59,z-.38),(.065,.67,.065),'sage')
        box(f'Rear lamp {s}',(s*.95,1.05,-3.76),(.28,.13,.09),'red')
    profile = [(-1.2,1.9),(1.2,1.9),(1.2,2.79),(.94,3.09),
               (.44,3.22),(-.44,3.22),(-.94,3.09),(-1.2,2.79)]
    for i in range(6):
        z = -3.75+i*.8
        part(f'Canvas bay {i}',(0,0,z),'canvas',
             [[(x*k,1.9+(y-1.9)*k,h) for x,y in profile]
              for h,k in [(0,1),(.4,.974),(.8,1)]])
        for s in [-1,1]:
            box(f'Tie {s} {i}',(s*1.206,2.19,z+.02),(.035,.91,.052),'deep')
    box('Rear curtain',(0,2.362,-3.767),(1.85,.902,.04),'bark')
    shell('Cab','fern',[(1.13,2.28,1.19,3.64),(1.92,2.42,1.15,3.66)],.12)
    shell('Windshield','glass',[(1.92,2.29,1.26,3.28),(2.67,2.19,1.3,3.17)],.12)
    shell('Roof','fern',[(2.655,2.42,1.15,3.31),(2.82,2.23,1.22,3.22)],.14)
    box('Divider',(0,2.3,3.227),(.068,.77,.14),'fern')
    box('Front bumper',(0,.915,3.681),(2.48,.24,.29),'steel')
    box('Grille',(0,1.52,3.67),(1.41,.62,.055),'deep')
    for i in range(5):
        box(f'Grille bar {i}',(0,1.29+.11*i,3.71),(1.41,.04,.06),'sage')
    for s in [-1,1]:
        for i,z in enumerate([1.39,2.04,3.12]):
            box(f'Pillar {s} {i}',(s*1.105,2.3,z),(.103,.76,.146),'fern')
        box(f'Door {s}',(s*1.2,1.575,2.56),(.07,.615,1.19),'bark')
        box(f'Handle {s}',(s*1.25,1.78,2.17),(.052,.068,.23),'deep')
        box(f'Arm {s}',(s*1.26,2.27,3.03),(.35,.055,.055),'deep')
        box(f'Mirror {s}',(s*1.419,2.29,3.03),(.105,.34,.19),'steel')
        drum(f'Lamp {s}',(s*.932,1.38,3.68),(.27,.27,.11),'ivory',2,12)
        box(f'Indicator {s}',(s*.932,1.73,3.68),(.25,.089,.07),'amber')
    finish()


if __name__ == '__main__':
    tracked()
    tracked(True)
    truck()
