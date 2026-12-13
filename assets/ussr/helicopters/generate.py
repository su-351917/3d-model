"""Original low-poly Soviet helicopter silhouettes. Run with Python 3 and NumPy."""
import base64
import json
from pathlib import Path
import sys
import numpy as np
from math import cos, sin, tau

folder = Path(__file__).resolve().parent
colors = dict(Olive="858453", Shadow="555941", Lichen="a4a171", Belly="849594",
              Glass="294656", Sky="497384", Graphite="252c30", Alloy="687171",
              Ochre="efb64a", Red="c34032", Ivory="e7deb8")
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


def body(rows, mat, x=0, n=12, end=None):
    rings = [[(x+w*cos(t),y+h*sin(t),z) for t in angles(n)] for z,y,w,h in rows]
    loft(rings,mat,end)


def angles(n):
    return [(i+.5)*tau/n for i in range(n)]


def rod(a,b,r,mat,n=8,end=None):
    axis = V(b)-V(a)
    axis = axis/np.linalg.norm(axis)
    u = np.cross(axis,np.eye(3)[np.argmin(abs(axis))])
    u /= np.linalg.norm(u)
    v = np.cross(axis,u)
    loft([[p+r*(u*cos(t)+v*sin(t)) for t in angles(n)] for p in (a,b)],mat,end)


def panel(rows, mat):
    loft([[(x,y+h*i,z+w*j) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
          for x,y,z,h,w in rows],mat)


def build(hind):
    global parts
    parts = []
    part("Fuselage")
    if not hind:
        def paint(j,k):
            if k in [8,9,10]:
                return "Belly"
            if j in [4,5] and k in [0,1,2,4,5,6]:
                return "Sky" if k in [2,4] else "Glass"
            return "Lichen" if k==3 else "Olive"
        body([(-5.3,.6,.48,.52),(-4,.14,1.16,1.11),(-2.8,0,1.32,1.3),
              (2.4,0,1.32,1.3),(3.25,0,1.28,1.28),(4.4,-.12,1.04,1.05),
              (4.94,-.25,.55,.58),(5.06,-.39,.28,.28)],paint)
        for s in [-1,1]:
            for z in [-2.43,-1.49,-.55,.39,1.33,2.27]:
                rod((1.25*s,.09,z),(1.30*s,.09,z),.284,"Shadow",10,"Glass")
                rod((1.29*s,.09,z),(1.31*s,.09,z),.216,"Sky",10)
            body([(-3.4,-.68,.12,.13),(-3,-.68,.34,.36),(1.8,-.68,.34,.36),
                  (2.25,-.68,.11,.12)],"Olive",1.24*s,8)
            for z in [1.83,2.86]:
                rod((1.28*s,-.32,z),(1.28*s,.73,z),.03,"Shadow",5)
            rod((1.28*s,.73,1.83),(1.28*s,.73,2.86),.04,"Lichen",5)
            rod((1.24*s,.19,3.26),(.98*s,.148,4.41),.05,"Olive",5)
            rod((.98*s,.148,4.41),(.52*s,-.1,4.95),.05,"Olive",5)
        rod((0,1.24,3.22),(0,.91,4.41),.06,"Olive")
        rod((0,.91,4.41),(0,.25,4.96),.06,"Olive")
    else:
        body([(-5.1,.56,.48,.5),(-3.1,.08,1.02,1),(-2.4,0,1.16,1.21),
              (1.86,0,1.16,1.21),(3.45,-.27,.92,.87),(4.92,-.46,.72,.61),
              (5.7,-.59,.46,.44),(5.95,-.59,.21,.21)],
             lambda j,k:"Belly" if k in [8,9,10] else "Shadow" if k in [2,3,4] else "Olive")
        for s in [-1,1]:
            for z in [-1.76,-.74,.28,1.3]:
                panel([(1.1*s,.19,z,.241,.386),(1.135*s,.19,z,.241,.386)],"Glass")
            panel([(s*.88,.46,-.27,.19,1.03),(s*2.4,.06,-.58,.139,.8),
                   (s*3.45,-.34,-.83,.07,.46)],"Olive")
            panel([(s*3.42,-.49,-.86,.25,.48),(s*3.55,-.49,-.86,.25,.48)],"Shadow")
        for z,y,r in [(2.85,.61,.9),(4.39,.08,.755)]:
            body([(z+r*d,y,r*w,r*w) for d,w in
                  [(-1,.42),(-.5,.88),(.13,1),(.66,.81),(1,.39)]],
                 lambda j,k:"Lichen" if k in [7,8,9,10,11] else "Sky" if k in [2,3,4] else "Glass")
            body([(z+r*d,y,r*w,r*w) for d,w in [(.08,1.024),(.18,1.024)]],"Shadow")
            rod((0,y+r*.99,z+.13*r),(0,y+r*.8,z+.66*r),.048,"Shadow",6)
            rod((0,y+r*.8,z+.66*r),(0,y+r*.38,z+r),.048,"Shadow",6)
    part("Tail")
    body([(-12.8,1.26,.17,.22),(-11.25,1.14,.29,.31),(-4.1,.57,.64,.59)],"Olive",n=8)
    panel([(-.11,1.39,-12.1,.25,.66),(.11,1.39,-12.1,.25,.66)],"Shadow")
    loft([[(i*w,y,z+j*d) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
          for w,y,z,d in [(.23,1,-12,.66),(.14,2.8,-13,.38),(.12,3,-13.06,.35)]],
          lambda j,k:"Ochre" if j else "Olive")
    for s in [-1,1]:
        panel([(0,1,-10.7,.10,.54),(s*1.89,1,-10.95,.05,.28)],"Shadow")
        # Two-tone painted star
        for size,x,mat in [(.425,.532,"Ivory"),(.362,.542,"Red")]:
            for i in range(10):
                def tip(k):
                    t = k*tau/10
                    r = size*(.44 if k%2 else 1)
                    return (x*s,.68+r*cos(t),-6+r*sin(t))
                face([(x*s,.68,-6),tip(i),tip(i+1)],mat,V([0,.68,-6]))
    part("UpperDeck")
    body([(-3.3,.99,.41,.25),(-1.55,1.28,1.09,.66),(1.7,1.33,1.04,.51),
          (2.3,1.25,.56,.26)],"Shadow")
    for s in [-1,1]:
        body([(-1.93,1.44,.28,.3),(-.8,1.5,.56,.54),(2.14,1.56,.56,.49),
              (2.46,1.56,.44,.41)],"Olive",.615*s,10,"Graphite")
        rod((.615*s,1.56,2.45),(.615*s,1.56,2.5),.24,"Alloy")
        rod((.84*s,1.54,-.59),(1.48*s,1.47,-1.18),.29,"Alloy",8,"Graphite")
    rod((0,1.71,0),(0,2.59,0),.17,"Alloy")
    rod((0,2.61,-12.91),(.42,2.61,-12.91),.105,"Alloy")
    for x,y,z,r,label in [(-1.98,-1.79,-1.59,.4,"Port"),(1.98,-1.79,-1.59,.4,"Starboard"),
                           (-.16,-1.91,3.07,.28,"NoseA"),(.16,-1.91,3.07,.28,"NoseB")]:
        part("Bracing_"+label)
        rod((x*.52,-.63,z+.43),(x,y,z),.085,"Alloy")
        if r>.3:
            rod((x*.52,-.55,z-1.02),(x,y,z),.059,"Shadow")
        part("Wheel_"+label,(x,y,z))
        rod((x-.12,y,z),(x+.12,y,z),r,"Graphite",10)
        rod((x-.13,y,z),(x+.13,y,z),r*.51,"Shadow",8)
    for tail in [False,True]:
        o = V([.42,2.61,-12.91] if tail else [0,2.58,0])
        part("TailRotor" if tail else "MainRotor",o)
        axis = V([1,0,0] if tail else [0,1,0])
        length = 1.53 if tail else 8.65 if hind else 10.4
        rod(o-axis*.11,o+axis*.13,.16 if tail else .41,"Shadow")
        for t in angles(3 if tail else 5):
            u = V([0,cos(t),sin(t)] if tail else [cos(t),0,sin(t)])
            v = np.cross(axis,u)
            w = .098 if tail else .245
            loft([[o+u*length*l+axis*w*.14*i+v*w*j*b
                   for i,j in [(-1,-1),(-1,1),(1,1),(1,-1)]]
                  for l,b in [(.024,.44),(.14,1),(.945,.78),(1,.73)]],
                 lambda j,k:["Alloy","Graphite","Ochre"][j])
    return parts


def save(slug):
    doc = dict(asset=dict(version="2.0",generator="Soviet silhouettes"),scene=0,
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

    for i,(name,pivot,groups) in enumerate(build(slug=="mi24")):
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
    assert np.all(span>[15,5,19]) and np.all(span<[22,8,26])
    print(path.name,len(d['nodes']),count,span.round(2))


if __name__ == '__main__':
    for slug in sys.argv[1:] or ['mi8','mi24']:
        assert slug in ['mi8','mi24']
        save(slug)

