"""Original, stylized static game props. Run with Python 3 and NumPy."""
import base64
import json
import math
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
palette = dict(ink='272b34', gunmetal='46505b', edge='747e84', moss='585e47',
               walnut='985533', honey='ce8e51', plum='694552', mint='71d3bb')


def start(name):
    global doc, data, cache
    data, cache = bytearray(), {}
    doc = dict(asset=dict(version='2.0', generator='Arcade props'),
               scene=0, scenes=[dict(name=name, nodes=[0])], nodes=[dict(name=name,mesh=0)],
               meshes=[dict(name=name,primitives=[])],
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


def shape(color, rings):
    # Face normals and vertices baked into a single static prop in arcade units.
    vertices, normals, indices = cache.setdefault(color, ([], [], []))
    origin = np.mean(rings, axis=(0, 1))

    def face(points):
        p = np.array(points, float)
        n = np.cross(p[1]-p[0], p[2]-p[0])
        n /= np.linalg.norm(n)
        if np.dot(n, p.mean(0)-origin) < 0:
            p, n = p[::-1], -n
        k = len(vertices)
        vertices.extend(p / 100)
        normals.extend([n]*len(p))
        for i in range(2, len(p)):
            indices.extend((k, k+i-1, k+i))

    face(rings[0])
    face(rings[-1])
    for a,b in zip(rings, rings[1:]):
        for i in range(len(a)):
            face([a[i-1],a[i],b[i]])
            face([a[i-1],b[i],b[i-1]])


def slab(color, width, coords, x=0):
    shape(color, [[(x+dx,y,z) for z,y in coords] for dx in (-width/2,width/2)])


def panel(c,w,z,y,l,h,x=0):
    slab(c,w,[(z,y),(z+l,y),(z+l,y+h),(z,y+h)],x)


def roundel(c, low, high, y, r):
    shape(c, [[(r*math.cos(i*math.pi/5),y+r*math.sin(i*math.pi/5),z)
               for i in range(10)] for z in (low, high)])


def paint(name):
    start(name)
    vintage = name == 'stg44'
    long = name == 'an94'
    twin = name in ('as-val','vss')
    trim = dict(vss='walnut', **{'as-val':'plum'}, an94='moss', stg44='walnut')[name]
    base = 'ink' if long else 'gunmetal'
    slab(base,7,[(-21,-4),(9,-4),(13,0),(10,5),(-17,5),(-21,3)])
    panel('edge',7.25,-17,2.6,24,.65)
    panel('ink',7.3,-16,-2.6,17,3.6)
    for s in [-1,1]:
        for i in range(3):
            panel('mint' if i==0 else 'edge',.36,-14+i*2,-1.85,1,2,s*3.65)
    slab(trim,5.8,[(-17,-3),(-10,-3),(-14,-16),(-21,-16)])
    slab('ink',6,[(-20.8,-15),(-14,-15),(-14,-17),(-21.4,-17)])
    if name == 'as-val':
        panel('gunmetal',3,-46,.4,26,2.6)
        slab('edge',2.7,[(-46,-10),(-20,-3),(-20,-1),(-46,-7)])
        panel('ink',5,-48,-11,4,15)
    elif name == 'vss':
        slab('walnut',6,[(-48,-4),(-19,-3),(-19,3),(-43,5),(-48,3)])
        slab('walnut',5,[(-48,-12),(-17,-16),(-17,-12),(-48,-8)])
        panel('walnut',6,-48,-11,8,12)
        panel('ink',6.5,-50,-12,3,15)
        slab('honey',6.2,[(-44,1),(-28,0),(-30,3),(-43,4)])
        panel('ink',6,-21,-7,5,9)
    elif long:
        slab('moss',6,[(-49,-11),(-21,-3),(-20,4),(-47,4)])
        slab('ink',6.3,[(-45,-7),(-26,-2),(-27,1),(-44,1)])
        panel('gunmetal',7,-50,-12,4,17)
        panel('moss',7.3,-17,4,31,2)
    else:
        slab('walnut',6,[(-50,-11),(-28,-5),(-19,2),(-39,4),(-49,2)])
        slab('honey',6.25,[(-47,-5),(-30,-2),(-39,1),(-47,0)])
        panel('ink',6.5,-51,-12,3,15)
        roundel('gunmetal',-22,32,3,2.8)
    if twin:
        roundel('ink',6,49,1,3.25)
        roundel('gunmetal',21,46,1,3.35)
        for z in (22,42,45):
            roundel('edge',z,z+.9,1,3.55)
        panel('plum' if name=='as-val' else 'ink',7.6,7,-4,13,8)
        for i in range(4):
            panel('gunmetal',8,8+i*3,-3,1.4,6)
    else:
        roundel('ink',22,51,.6,1.8)
        roundel('gunmetal',44,52,.6,2.65)
        panel('edge' if vintage else trim,7.6,7,-4,23 if long else 19,7)
        for i in range(6):
            panel('ink',7.9,9+i*2.7,-2.3,1.2,3.9)
        if long:
            slab('gunmetal',6,[(25,-3),(35,-1),(35,2),(24,4)])
    extent = {'vss':11,'as-val':16,'an94':22,'stg44':26}[name]
    sweep = extent*.36
    slab('gunmetal' if vintage else 'ink',5.8,
         [(-3,-3), (6,-3), (7+sweep,-extent+3), (sweep,-extent)])
    slab('ink',6.2,[(sweep-1,-extent),(sweep+7,-extent+3),
                    (sweep+8,-extent+1),(sweep,-extent-2)])
    for i in range(3):
        a = -1+i*2.4
        b = sweep+1+i*1.8
        slab('ink' if vintage else 'gunmetal',6,
             [(a,-5),(a+.8,-5),(b+.8,-extent+2+i*.7),(b,-extent+2+i*.7)])
    for c,(v,n,t) in cache.items():
        attrs = dict(POSITION=accessor(v), NORMAL=accessor(n))
        doc['meshes'][0]['primitives'].append(dict(attributes=attrs,
            indices=accessor(t,True), material=list(palette).index(c)))
    finish()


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
    for p in g['meshes'][0]['primitives']:
        xyz, n = [arrays[p['attributes'][k]] for k in ('POSITION','NORMAL')]
        tri = arrays[p['indices']].reshape(-1,3)
        assert tri.max() < len(xyz) == len(n) and np.allclose(np.linalg.norm(n,axis=1),1)
        a,b,c = xyz[tri].transpose(1,0,2)
        normal = np.cross(b-a,c-a)
        lengths = np.linalg.norm(normal,axis=1)
        assert lengths.min() > 1e-8
        assert np.allclose(normal[:,None,:]/lengths[:,None,None], n[tri], atol=1e-5)
        pts.extend(xyz)
        total += len(tri)
    dims = np.ptp(pts,axis=0)
    assert (dims > [.04,.1,.85]).all() and (dims < [.14,.45,1.1]).all()
    print(path.name, len(g['nodes']), total, dims.round(3), len(raw))


def finish():
    slug = doc['scenes'][0]['name']
    region = {'an94':'russia','stg44':'germany'}.get(slug,'ussr')
    path = OUT.parents[1] / region / 'small-arms' / (slug+'.gltf')
    path.parent.mkdir(parents=True, exist_ok=True)
    uri = 'data:application/octet-stream;base64,'+base64.b64encode(data).decode()
    doc['buffers'] = [dict(byteLength=len(data), uri=uri)]
    path.write_text(json.dumps(doc, separators=(',',':'))+'\n')
    validate(path)


if __name__ == '__main__':
    for slug in ['as-val','vss','an94','stg44']:
        paint(slug)

