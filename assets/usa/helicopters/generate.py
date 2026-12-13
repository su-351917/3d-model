"""Run with Python 3 and NumPy in the asset directory."""
import json, base64
from pathlib import Path
from math import sin, cos, tau
import numpy as np

V = np.array
palette = {'Olive':'596043','Shadow':'394034','Canopy':'395566','Rubber':'212728',
           'Metal':'727974','Ochre':'e3ab42','Beacon':'d43c29','Light':'e6e1c8'}
O,D,G,B,M,Y,R,W = palette

def part(name, pivot=(0,0,0)):
    global faces, origin
    origin = V(pivot)
    faces = {}
    parts[name] = origin, faces

def face(mat, *verts):
    for i in range(1,len(verts)-1):
        faces.setdefault(mat,[]).append(V([verts[0],verts[i],verts[i+1]])-origin)

def join(a,b,m):
    face(m,*a[::-1])
    for i in range(len(a)):
        face(m,a[i-1],a[i],b[i],b[i-1])
    face(m,*b)

def box(m,c,size):
    x,y,z = V(size)/2
    join(*[[V(c)+[a,b,d] for a,b in ((x,y),(-x,y),(-x,-y),(x,-y))] for d in (-z,z)],m)

def rod(m,a,b,r,n=8):
    v = V(b)-a
    v = v/np.linalg.norm(v)
    u = np.cross(v,np.eye(3)[abs(v).argmin()])
    u /= np.linalg.norm(u)
    w = np.cross(v,u)
    join(*[[p+r*(u*cos(t)+w*sin(t)) for t in np.arange(n)*tau/n] for p in (V(a),V(b))],m)

def hull(sections,mat=O,offset=0,window=None):
    prev = None
    for j,(z,y,w,h) in enumerate(sections):
        ring = [(offset+w*x,y+h*b,z) for x,b in
                [(1,.54),(.68,1),(-.68,1),(-1,.54),(-1,-.58),(-.66,-1),(.66,-1),(1,-.58)]]
        if prev is None:
            face(mat,*ring[::-1])
        else:
            for i in range(8):
                paint = G if window and j in window and i in window[j] else mat
                face(paint,prev[i-1],prev[i],ring[i],ring[i-1])
        prev = ring
    face(mat,*prev)

def finish(tail,height,radius,blades,skids,wide,boom):
    part('Tail')
    hull([(-tail,.59,.14,.16),(-tail+.8,.55,.21,.22),(-3,.31,.37,.39),(-2,.24,.54,.51)])
    rod(O,(0,.52,-tail+.36),(0,boom,-tail-.25),.27)
    box(D,(0,.48,-tail+1.45),(wide,.105,.54))
    for s in (-1,1):
        box(Y,(s*(wide/2-.06),.48,-tail+1.45),(.12,.11,.55))
    rod(M,(-.23,boom,-tail-.25),(.42,boom,-tail-.25),.093)
    box(R,(0,boom+.24,-tail-.25),(.12,.11,.14))
    part('Mast')
    rod(M,(0,.8,0),(0,height,0),.115)
    rod(D,(0,height-.21,0),(0,height-.04,0),.23)
    for tailrot in (False,True):
        center = V([.43,boom,-tail-.25] if tailrot else [0,height,0])
        part('TailRotor' if tailrot else 'MainRotor',center)
        scale = .28 if tailrot else 1
        length = 1.15 if tailrot else radius
        axis = V([1,0,0] if tailrot else [0,1,0])
        rod(M,center-axis*.13*scale,center+axis*.13*scale,.31*scale)
        for t in np.arange(blades)*tau/blades+(.61 if tailrot else .68):
            v = V([0,cos(t),sin(t)] if tailrot else [cos(t),0,sin(t)])
            w = np.cross(v,axis)
            for a,b,m in [(.14*scale,.78*scale,M),(.78*scale,length-.22*scale,B),(length-.22*scale,length,Y)]:
                width = (.09 if m==M else .24)*scale
                join(*[[center+d*v+scale*h*axis+f*width*w for h,f in
                      [(-.04,-1),(.04,-1),(.04,1),(-.04,1)]] for d in (a,b)],m)
    if skids:
        for s,label in [(-1,'Left'),(1,'Right')]:
            x = s*skids
            part('Skid_'+label)
            rod(B,(x,-1.47,-2),(x,-1.47,2.08),.081)
            rod(B,(x,-1.47,2.05),(x,-1.23,2.52),.081)
            for z in (-1.16,1.21):
                rod(D,(x*.45,-.64,z),(x,-1.46,z),.065)

def cabin(x,windows):
    for s,label in [(-1,'Left'),(1,'Right')]:
        part('Doors_'+label)
        for z,width in windows:
            box(B,(s*x,.125,z),(.04,.83,width))
            box(G,(s*(x+.02),.125,z),(.028,.72,width-.09))
            box(M,(s*(x+.02),-.38,z-width*.31),(.043,.056,.19))
        box(D,(s*x,-.51,.16),(.06,.057,3.7))
        box(R if s<0 else W,(s*(x+.04),-.48,-1.55),(.08,.11,.15))

def huey():
    part('Cabin')
    hull([(-2.7,.2,.49,.55),(-1.83,0,1.07,1), (1.98,0,1.07,1),
          (2.46,-.08,.94,.9),(3.18,-.32,.68,.53),(3.33,-.42,.46,.26)],
         window={3:[0,1,3,4],4:[0,1,2,3,4]})
    rod(D,(0,.82,2.46),(0,.21,3.18),.038)
    rod(D,(-.66,.21,3.18),(.66,.21,3.18),.036)
    cabin(1.07,[(-1.03,1.1),(.21,1.1),(1.48,.93)])
    part('Cowling')
    hull([(-2.59,.96,.41,.33),(-1.93,1.14,.64,.48),(.32,1.14,.61,.44),(.94,.93,.43,.21)])
    rod(B,(0,1.1,-2.94),(0,1.1,-2.24),.29)
    for s in (-1,1):
        for i in range(6):
            box(D,(s*.63,1.17,-.63-.14*i),(.06,.38,.072))
    finish(9.1,2.08,7.25,2,1.21,2.97,2.03)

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
    assert np.all(size>[9,3,13]) and np.all(size<[19,6,21])
    print(path,len(d['nodes']),len(points)//3,size.round(3))


def hawk():
    part('Fuselage')
    hull([(-3.85,.37,.38,.38),(-2.91,.08,.91,.76),(-1.96,0,1.17,1),
          (2,0,1.17,1),(2.72,-.08,1.04,.9),(3.53,-.35,.84,.52),
          (4.26,-.44,.48,.31),(4.42,-.47,.29,.17)],
          window={4:[0,1,3,4],5:[0,1,2,3,4]})
    rod(D,(0,.82,2.72),(0,.17,3.53),.05)
    cabin(1.17,[(-1.36,.74),(-.35,.78),(.55,.78),(1.57,.78)])
    part('Roof')
    hull([(-2,.75,.66,.38),(-1,1,.86,.45),(.87,1,.83,.48),(1.78,.89,.57,.15)],D)
    for s,label in [(-1,'Left'),(1,'Right')]:
        part('Nacelle_'+label)
        hull([(-2.75,1.18,.31,.3),(-1.85,1.16,.49,.46),(.55,1.16,.49,.45),(1.04,1.13,.34,.34)],D,s*.91)
        rod(B,(s*.91,1.14,.99),(s*.91,1.14,1.1),.285)
        rod(B,(s*.91,1.18,-2.64),(s*1.19,1.29,-2.99),.28)
        part('Strut_'+label)
        rod(D,(s*.91,-.49,1.68),(s*1.58,-1.23,1.44),.11)
        rod(M,(s*1.12,-.24,.87),(s*1.58,-1.23,1.44),.06)
    part('RearStrut')
    rod(D,(0,.2,-6.7),(0,-.86,-7.33),.08)
    rod(M,(0,.28,-7.48),(0,-.86,-7.33),.06)
    for x,y,z,r,label in [(-1.6,-1.23,1.44,.36,'Left'),(1.6,-1.23,1.44,.36,'Right'),(0,-.86,-7.33,.26,'Rear')]:
        part('Wheel_'+label,(x,y,z))
        rod(B,(x-.13,y,z),(x+.13,y,z),r,12)
        rod(M,(x-.14,y,z),(x+.14,y,z),r*.5,10)
    finish(10.1,2.12,8.1,4,0,4.04,2.46)


def cobra():
    part('Fuselage')
    hull([(-2.95,.27,.37,.42),(-1.9,.04,.62,.88),(-.1,0,.62,.89),
          (1,-.21,.56,.66),(2.92,-.3,.49,.54),(3.67,-.4,.31,.32),(3.92,-.4,.11,.15)])
    part('TandemCanopy')
    hull([(.03,.48,.41,.38),(.61,.57,.5,.71),(1.29,.53,.49,.68),
          (1.96,.31,.47,.51),(2.59,.25,.45,.48),(3.33,-.02,.34,.12)],
          window={j:[0,1,2,3,4] for j in range(2,6)})
    for z,y,w,h in [(.61,.57,.5,.71),(1.29,.53,.49,.68),(1.96,.31,.47,.51),(2.59,.25,.45,.48)]:
        hull([(z-.031,y,w+.017,h+.016),(z+.031,y,w+.017,h+.016)],D)
    part('Fairing')
    hull([(-2.53,.85,.31,.28),(-1.83,1,.56,.48),(-.17,1,.56,.5),(.54,.88,.38,.32)])
    rod(B,(0,.99,-2.92),(0,.99,-2.37),.285)
    for s,label in [(-1,'Left'),(1,'Right')]:
        part('Wing_'+label)
        hull([(-1.19,-.16,.19,.046),(-.84,-.16,.72,.067),(-.37,-.16,.72,.094),
              (.03,-.16,.19,.04)],O,s*1.21)
        box(D,(s*1.91,-.16,-.61),(.086,.17,.48))
        box(R if s<0 else W,(s*1.95,-.12,-.53),(.07,.09,.14))
        for i in range(5):
            box(D,(s*.57,1,-.41-.14*i),(.055,.34,.078))
    finish(9.38,1.97,6.73,2,.92,2.55,1.91)

for slug,fn in [('uh1h',huey),('uh60a',hawk),('ah1g',cobra)]:
    parts = {}
    fn()
    export(slug)
