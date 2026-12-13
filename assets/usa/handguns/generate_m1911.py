"""Generate five stylized static game tokens in the current directory with NumPy."""
import json, base64
from pathlib import Path
import numpy as np
V = np.array

def face(mat, *verts):
    for i in range(1,len(verts)-1):
        faces.setdefault(mat,[]).append(V([verts[0],verts[i],verts[i+1]])-origin)

def join(a,b,m):
    face(m,*a[::-1])
    for i in range(len(a)):
        face(m,a[i-1],a[i],b[i],b[i-1])
    face(m,*b)

def export(name):
    doc = dict(asset={'version':'2.0'},scene=0,scenes=[dict(nodes=list(range(len(parts))))],
               nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[])
    data = bytearray()
    def add(arr,index=False):
        data.extend(bytes(-len(data)%4))
        k = len(doc['accessors'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=arr.nbytes,target=34963 if index else 34962))
        data.extend(arr.tobytes())
        doc['accessors'].append(dict(bufferView=k,componentType=5123 if index else 5126,
           type='SCALAR' if index else 'VEC3',count=len(arr),min=arr.min(0).reshape(-1).tolist(),max=arr.max(0).reshape(-1).tolist()))
        return k
    for mat,col in palette.items():
        rgb = [(i/255)**2.2 for i in bytes.fromhex(col)]
        doc['materials'].append(dict(name=mat,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],roughnessFactor=.9,metallicFactor=0)))
    for label,(pivot,groups) in parts.items():
        primitives = []
        doc['nodes'].append(dict(name=label,translation=pivot.tolist(),mesh=len(doc['meshes'])))
        doc['meshes'].append(dict(name=label,primitives=primitives))
        for mat,tri in groups.items():
            a,b,c = V(tri,dtype='<f4').transpose(1,0,2)
            n = np.cross(b-a,c-a)
            n /= np.linalg.norm(n,axis=1)[:,None]
            p = V(tri,dtype='<f4').reshape(-1,3)
            primitives.append(dict(material=list(palette).index(mat),attributes=dict(POSITION=add(p),NORMAL=add(n.repeat(3,0))),
                              indices=add(np.arange(len(p),dtype='<u2'),True)))
    doc['buffers'] = [dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+base64.b64encode(data).decode())]
    path = Path(name+'.gltf')
    path.write_text(json.dumps(doc,separators=(',',':'),allow_nan=False)+'\n')
    verify(path)

def verify(path):
    d = json.loads(path.read_text())
    buf = d['buffers'][0]
    raw = base64.b64decode(buf['uri'].split(',')[1],validate=True)
    assert len(raw)==buf['byteLength']
    arrays, points = [], []
    for a in d['accessors']:
        v = d['bufferViews'][a['bufferView']]
        start,length = v['byteOffset'],v['byteLength']
        assert start%4==0 and 0<=start<start+length<=len(raw)
        arr = np.frombuffer(raw[start:start+length],{5126:'<f4',5123:'<u2'}[a['componentType']]).reshape(a['count'],{'SCALAR':1,'VEC3':3}[a['type']])
        assert np.isfinite(arr).all() and np.array_equal(arr.min(0),a['min']) and np.array_equal(arr.max(0),a['max'])
        arrays.append(arr)
    for node in d['nodes']:
        for prim in d['meshes'][node['mesh']]['primitives']:
            p,n = [arrays[prim['attributes'][key]] for key in ('POSITION','NORMAL')]
            idx = arrays[prim['indices']].reshape(-1,3)
            assert idx.max()<len(p)==len(n)
            a,b,c = p[idx].transpose(1,0,2)
            normal = np.cross(b-a,c-a)
            assert np.allclose(np.linalg.norm(n,axis=1),1)
            assert np.allclose(n[idx],(normal/np.linalg.norm(normal,axis=1)[:,None])[:,None,:])
            points.extend(p[idx.flatten()]+node['translation'])
    size = np.ptp(points,axis=0)
    assert np.all(size>0) and np.all(size<1)
    print(path,len(d['nodes']),len(points)//3,size.round(3))



def tile(mat,outline,width,bevel=.12):
    # Convex artwork in side view, with shallow faceted edges
    q = V(outline,dtype=float)
    if sum(z*y2-y*z2 for (z,y),(z2,y2) in zip(q,np.roll(q,-1,axis=0)))>0:
        q = q[::-1]
    def ring(x,k):
        return [V([x,y,z])*.012 for z,y in q*(1-k)+q.mean(0)*k]
    a,b,c,d = ring(-width,bevel),ring(-width*.72,0),ring(width*.72,0),ring(width,bevel)
    face(mat,*a[::-1])
    face(mat,*d)
    for p,r in ((a,b),(b,c),(c,d)):
        for i in range(len(q)):
            face(mat,p[i-1],p[i],r[i],r[i-1])

styles = {
    'm1911': (10,2.4,1.1,1.5,3,'576675 303743 914e32 dcaa63'),
    'm9': (9,3.2,2.1,2.5,4,'88929b 394051 242734 c2d3dc'),
    'm17': (9.6,3.7,.9,1.3,3,'d6ad75 946c4d 634d43 f4da98'),
    'm18': (6.8,3.5,1.6,1,2,'b99269 79543a 423833 f5ba52'),
    'vp9': (7.8,3.1,2.3,2.8,5,'394253 242735 596576 56c6b3')
}

for name,(end,top,cut,lean,bars,colors) in styles.items():
    palette = dict(zip(('Crown','Shadow','Inset','Trim'),colors.split()))
    A,B,C,D = palette
    origin = V([0,0,0])
    faces = {}
    parts = {name+' static prop':(origin,faces)}
    tile(A,[(-8,0),(-8,top-.4),(-7.1,top),(end-cut,top),(end,top-cut*.68),(end,0)],1.72,.09)
    tile(B,[(-7.7,.35),(end-.3,.35),(end-1,-1.45),(1.3,-1.45),(-.3,-3.6),(-6,-3.6)],1.54)
    tile(B,[(-7,-.8),(-1.4,-.8),(-1.4-lean,-8.6),(-7-lean,-8.6)],1.66)
    tile(C,[(-6.7,-1.6),(-2.6,-1.6),(-2.4-lean,-7.9),(-6.6-lean,-7.9)],1.78)
    tile(B,[(-7.3-lean,-8),(-1.4-lean,-8),(-1-lean,-9),(-7.5-lean,-9)],1.83)
    for j in range(bars):
        z = -6.8+j*.79
        tile(B,[(z,.48),(z+.32,.48),(z+.84,top-.45),(z+.52,top-.45)],1.77)
    tile(D,[(end-3.5,.62),(end-1.2,.62),(end-1.5,1.03),(end-3.8,1.03)],1.76)
    z = -4.6-lean*.52
    tile(D,[(z-1,-4.7),(z,-3.4),(z+1,-4.7),(z,-6)],1.86)
    tile(B,[(z-.54,-4.7),(z,-4),(z+.54,-4.7),(z,-5.4)],1.89)
    export(name)
