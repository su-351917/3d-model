"""Original low-poly fictional inventory props. Run with Python 3 and NumPy."""
import base64
import json
from pathlib import Path
import sys
import numpy as np
from math import cos, sin, tau

folder = Path(__file__).resolve().parent
styles = {
    # Inventory key, trim, paint, graphic profile
    'dshk': ('78847b','df9250',0),
    'rpk': ('b77749','e1c083',1),
    'akm': ('a65433','ffbc72',2),
    'ak74': ('984d52','e69d51',3),
    'aks74u': ('655060','e5875b',4),
    'rpd': ('869457','e5c46b',5),
    'pkm': ('676941','db8552',6),
}
colors = dict(Ink="232831", Slate="475059", Edge="747973", Trim="", Paint="")
V = np.array


def part(name, origin=(0,0,0)):
    global groups, pivot
    pivot = V(origin)
    groups = {}
    parts.append((name, pivot, groups))


def face(points, mat, center):
    p = V(points, float)
    for i in range(1,len(p)-1):
        t = p[[0,i,i+1]]
        n = np.cross(t[1]-t[0],t[2]-t[0])
        if n @ (t[0]-center) < 0:
            n = -n
            t = t[::-1]
        n /= np.linalg.norm(n)
        groups.setdefault(mat, []).extend([(*v,*n) for v in t-pivot])


def loft(rings, mat, end=None):
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        mid = np.mean([a,b],axis=(0,1))
        for k in range(len(a)):
            color = mat(j,k) if callable(mat) else mat
            face([a[k-1],a[k],b[k],b[k-1]],color,mid)
        if j == 0:
            face(a,mat(0,0) if callable(mat) else mat,mid)
        if j == len(rings)-2:
            face(b,end or (mat(j,0) if callable(mat) else mat),mid)


def build(slug):
    global parts
    parts = []
    part(slug + "_Arcade")
    _,_,i = styles[slug]

    # Solid faceted graphics with exaggerated proportions in arbitrary art units.
    def stroke(color, sections, side=0):
        rings = []
        for z,y,h,w in sections:
            rings.append([V([side+w*a,y+h*b,z])/100 for a,b in
                          [(-.62,-1),(.62,-1),(1,-.55),(1,.55),
                           (.62,1),(-.62,1),(-1,.55),(-1,-.55)]])
        loft(rings,color)

    def band(c,z,end,y,h,w):
        stroke(c,[(z,y,h,w),(end,y,h,w)])

    def plaque(color,yz,width,offset=0):
        loft([[V([offset+s*width,y,z])/100 for y,z in yz] for s in (-1,1)],color)

    def coin(c,z,y,r,w,n):
        plaque(c,[(y+r*cos(k*tau/n),z+r*sin(k*tau/n)) for k in range(n)],w)

    front = [66,56,45,49,34,54,61][i]
    rear = [-31,-49,-43,-46,-32,-42,-39][i]
    depth = [9,6,5,5,5,7,8][i]
    stroke("Slate",[(-21,0,depth*.69,4),(-15,0,depth,5),
                    (9,0,depth,5),(17,1,depth*.66,3)])
    band("Ink",-14,11,depth-.6,1.5,3.9)
    stroke("Ink",[(12,1,3,3),(front-6,1,1.9,1.9),(front,1,2.3,2.3)])
    band("Paint",front-2,front+.1,1,2.6,2.6)
    end = [35,32,27,30,24,31,26][i]
    stroke("Trim",[(10,0,depth*.8,4.7),(end-4,1,4.6,4.2),(end,1,3,3)])
    for k in range(2+i%3):
        band("Ink",end-6-2*k,end-5-2*k,1,4.95,4.42)
    if i == 0:
        stroke("Ink",[(rear,-2,8,4),(rear+5,0,6,5),(-17,0,5,3)])
        band("Trim",-17,1,-11,6,8)
        band("Ink",-18,2,-16,1.6,8.6)
        for k in range(4):
            band("Edge",36+4*k,37.6+4*k,1,3.6,3.6)
    else:
        drop = [0,-4,-3,-1,-6,-5,-2][i]
        stroke("Trim",[(rear,drop,7,3.2),(rear+7,drop+1,6,3.4),
                       (-22,-1,3,2.3),(-17,0,3.9,3)])
        band("Ink",rear-1,rear+1,drop,7.3,3.5)
        if i in (3,4,6):
            band("Paint",rear+3,rear+5,drop+.5,6.9,3.6)
        plaque("Ink",[(-2,-14),(-2,-6),(-17,-11),(-16,-18)],3)
        plaque("Trim",[(-6,-14),(-6,-9),(-14,-12),(-14,-16)],3.15)
        if i == 5:
            coin("Ink",4,-10,10,6,12)
            coin("Trim",4,-10,7.7,6.4,12)
            coin("Paint",4,-10,3,6.6,8)
        elif i == 6:
            band("Trim",-3,17,-11,7,6)
            band("Ink",-4,18,-6,1.4,6.3)
            band("Edge",9,12,-11,7.3,6.25)
        else:
            sweep = [0,11,7,4,8][i]
            low = [0,-24,-20,-21,-17][i]
            plaque("Slate" if i in (1,2) else "Trim",
                   [(-3,0),(-3,9),(low+3,10+sweep),(low,sweep),(-11,.8)],3.5)
            plaque("Ink",[(low+4,sweep-1),(low+6,sweep+10),
                          (low+3,sweep+11),(low,sweep)],3.8)
    for s in (-1,1):
        plaque("Ink",[(-2,-13),(2,-11),(2,6),(-2,4)],.22,s*5)
        for k in range(i%3+1):
            z = -10+3*k
            plaque("Paint",[(-1,z),(1,z+1),(1,z+2.6),(-1,z+1.6)],.16,s*5.25)
    coin("Edge",2,0,1.4,5.4,6)
    return parts


def save(slug):
    colors["Trim"], colors["Paint"], _ = styles[slug]
    doc = dict(asset=dict(version="2.0",generator="Arcade props"),scene=0,
               scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[])
    for name,rgb in colors.items():
        c = [(x/255)**2.2 for x in bytes.fromhex(rgb)]
        doc['materials'].append(dict(name=name,pbrMetallicRoughness=dict(
            baseColorFactor=c+[1],metallicFactor=0,roughnessFactor=.92)))
    buf = bytearray()

    def access(a):
        buf.extend(bytes(-len(buf)%4))
        vec = a.ndim==2
        views = doc['bufferViews']
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=34962 if vec else 34963))
        buf.extend(a.tobytes())
        doc['accessors'].append(dict(bufferView=len(views)-1,componentType=5126 if vec else 5123,
            count=len(a),type="VEC3" if vec else "SCALAR",
            min=np.atleast_1d(a.min(0)).tolist(),max=np.atleast_1d(a.max(0)).tolist()))
        return len(views)-1

    for i,(name,pivot,groups) in enumerate(build(slug)):
        doc['scenes'][0]['nodes'].append(i)
        doc['nodes'].append(dict(name=name,mesh=i,translation=pivot.tolist()))
        primitives = []
        for mat,triangles in groups.items():
            a,idx = np.unique(V(triangles,dtype='<f4').round(6),axis=0,return_inverse=True)
            primitives.append(dict(attributes=dict(POSITION=access(a[:,:3]),NORMAL=access(a[:,3:])),
                indices=access(idx.flatten().astype('<u2')),material=list(colors).index(mat)))
        doc['meshes'].append(dict(name=name,primitives=primitives))
    doc['buffers']=[dict(byteLength=len(buf),uri='data:application/octet-stream;base64,'+
                         base64.b64encode(buf).decode())]
    path = folder/(slug+'.gltf')
    path.write_text(json.dumps(doc,separators=(',',':'),allow_nan=False)+'\n')
    check(path)


def check(path):
    d = json.loads(path.read_text())
    b, = d['buffers']
    raw = base64.b64decode(b['uri'].split(',')[1],validate=True)
    assert len(raw)==b['byteLength']
    arrays = []
    for a in d['accessors']:
        v = d['bufferViews'][a['bufferView']]
        start,size = v['byteOffset'],v['byteLength']
        assert v['buffer']==0 and start%4==0 and start+size<=len(raw)
        dtype,width = {(5126,'VEC3'):('<f4',3),(5123,'SCALAR'):('<u2',1)}[a['componentType'],a['type']]
        x = np.frombuffer(raw[start:start+size],dtype).reshape(a['count'],width)
        assert np.isfinite(x).all() and x.min(0).tolist()==a['min'] and x.max(0).tolist()==a['max']
        arrays.append(x)
    points = []
    count = 0
    for i in d['scenes'][0]['nodes']:
        node = d['nodes'][i]
        for p in d['meshes'][node['mesh']]['primitives']:
            v,n = [arrays[p['attributes'][k]] for k in ['POSITION','NORMAL']]
            ix = arrays[p['indices']].reshape(-1,3)
            assert ix.max()<len(v)==len(n)
            a,b,c = v[ix].astype(float).transpose(1,0,2)
            f = np.cross(b-a,c-a)
            lengths = np.linalg.norm(f,axis=1)
            assert lengths.min()>1e-7
            assert np.allclose(np.linalg.norm(n,axis=1),1,atol=.00001)
            assert np.allclose(f[:,None,:]/lengths[:,None,None],n[ix],atol=.0002)
            count += len(ix)
            points.extend(v+node['translation'])
    span = np.ptp(points,axis=0)
    assert np.all(span>[.08,.19,.58]) and np.all(span<[.19,.4,1.2])
    print(path.name,len(d['nodes']),count,span.round(2))


if __name__ == '__main__':
    for slug in sys.argv[1:] or styles:
        assert slug in styles
        save(slug)

