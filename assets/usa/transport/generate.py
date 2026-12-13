"""Run with Python 3 and NumPy to regenerate the three original game meshes."""
import base64, json, math
from pathlib import Path
import numpy as np

folder = Path(__file__).resolve().parent
colors = dict(olive='565d3e', shade='3a422f', trim='79805a', rubber='242629',
              steel='414446', glass='355263', lamp='ffdf99', red='ae4835',
              canvas='777651', shadow='181e20', ivory='d5d1ad')

def begin():
    global nodes, meshes, views, acc, mats, data, cache
    nodes, meshes, views, acc, mats, data, cache = [], [], [], [], [], bytearray(), {}
    part('Body')

def part(name, center=(0,0,0)):
    global groups, origin
    groups, origin = {}, np.array(center)
    nodes.append(dict(name=name, translation=list(center)))

def solid(color, rings):
    # Extrude a convex contour. Orient the two caps and each wall outward.
    a,b = np.asarray(rings) - origin
    mid = (a+b).mean(0)/2
    faces = [a,b] + [np.array([a[i-1],a[i],b[i],b[i-1]]) for i in range(len(a))]
    pos,nor,idx = groups.setdefault(color, ([],[],[]))
    for f in faces:
        n = np.cross(f[1]-f[0], f[2]-f[0])
        if n @ (f.mean(0)-mid) < 0:
            f,n = f[::-1],-n
        for i in range(2,len(f)):
            idx.extend([len(pos),len(pos)+i-1,len(pos)+i])
        pos.extend(f)
        nor.extend([n/np.linalg.norm(n)]*len(f))

def box(c,x,y,z,w,h,d,t=0,lean=0):
    w,d = w/2,d/2
    profile = [(-w,-d),(w,-d),(w,d),(-w,d)] if not t else [
        (-w+t,-d),(w-t,-d),(w,-d+t),(w,d-t),(w-t,d),(-w+t,d),(-w,d-t),(-w,-d+t)]
    solid(c, [[(x+i,y+s*h/2,z+j+s*lean/2) for i,j in profile] for s in (-1,1)])

def side(c,x,w,yz):
    solid(c,[[(x+s*w/2,y,z) for y,z in yz] for s in (-1,1)])

def disk(c,x,y,z,r,d,axis=0,k=12):
    solid(c, [[np.roll([s*d/2,r*math.cos(i*math.tau/k),r*math.sin(i*math.tau/k)],axis)
               + [x,y,z] for i in range(k)] for s in (-1,1)])

def stream(values,kind):
    f = kind=='VEC3'
    v = np.asarray(values,dtype='<f4' if f else '<u2')
    data.extend(bytes(-len(data)%4))
    views.append(dict(buffer=0,byteOffset=len(data),byteLength=v.nbytes,target=34962 if f else 34963))
    data.extend(v.tobytes())
    acc.append(dict(bufferView=len(views)-1,componentType=5126 if f else 5123,
                    count=len(v),type=kind,min=v.reshape(len(v),-1).min(0).tolist(),
                    max=v.reshape(len(v),-1).max(0).tolist()))
    return len(acc)-1

def finish():
    key = repr([(c,np.round(p,6).tobytes(),tuple(i)) for c,(p,n,i) in groups.items()])
    if key not in cache:
        prim = []
        for c,(p,n,i) in groups.items():
            if c not in mats:
                mats.append(c)
            prim.append(dict(attributes=dict(POSITION=stream(p,'VEC3'),NORMAL=stream(n,'VEC3')),
                             indices=stream(i,'SCALAR'),material=mats.index(c)))
        cache[key] = len(meshes)
        meshes.append(dict(name=nodes[-1]['name'],primitives=prim))
    nodes[-1]['mesh'] = cache[key]

def save(slug):
    materials = [dict(name=c,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.92,
                 baseColorFactor=[(v/255)**2.2 for v in bytes.fromhex(colors[c])]+[1])) for c in mats]
    doc = dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],
               nodes=nodes,meshes=meshes,materials=materials,accessors=acc,bufferViews=views,
               buffers=[dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+
                             base64.b64encode(data).decode())])
    path = folder/(slug+'.gltf')
    path.write_text(json.dumps(doc,separators=(',',':'))+'\n')
    validate(path)

def validate(path):
    g = json.loads(path.read_text())
    buf = g['buffers'][0]
    raw = base64.b64decode(buf['uri'].split(',')[1],validate=True)
    assert len(raw)==buf['byteLength']
    arrays = []
    for a in g['accessors']:
        v = g['bufferViews'][a['bufferView']]
        off,size = v['byteOffset'],v['byteLength']
        assert off%4==0 and off+size<=len(raw)
        z = np.frombuffer(raw[off:off+size],{5126:'<f4',5123:'<u2'}[a['componentType']])
        z = z.reshape(a['count'],{'VEC3':3,'SCALAR':1}[a['type']])
        assert np.isfinite(z).all() and z.min(0).tolist()==a['min'] and z.max(0).tolist()==a['max']
        arrays.append(z)
    verts, count = [],0
    for node in g['nodes']:
        for p in g['meshes'][node['mesh']]['primitives']:
            a = p['attributes']
            v,n = arrays[a['POSITION']],arrays[a['NORMAL']]
            i = arrays[p['indices']].reshape(-1,3)
            assert i.max()<len(v)==len(n) and np.allclose(np.linalg.norm(n,axis=1),1)
            A,B,C = v[i].transpose(1,0,2)
            cross = np.cross(B-A,C-A)
            length = np.linalg.norm(cross,axis=1)
            assert length.min()>1e-8 and np.allclose(n[i],(cross/length[:,None])[:,None],atol=.0001)
            verts.append(v+node['translation'])
            count += len(i)
    xyz = np.vstack(verts)
    assert abs(xyz.min(0)[1])<1e-6 and (np.ptp(xyz,0)<10).all()
    print(path.name,len(nodes),count,np.ptp(xyz,0).round(3))

def wheels(positions,x,r,w):
    for s,label in [(-1,'Right'),(1,'Left')]:
        for i,(y,z) in enumerate(positions):
            part(f'Wheel_{label}_{i+1}',(s*x,y,z))
            disk('rubber',s*x,y,z,r,w)
            disk('olive',s*x,y,z,r*.68,w+.03)
            disk('shade',s*x,y,z,r*.42,w+.05)
            disk('trim',s*x,y,z,r*.24,w+.08,k=8)
            finish()

def carrier():
    begin()
    side('olive',0,2.53,[(.47,-2.29),(.47,1.88),(1.01,2.52),(1.91,1.78),(1.91,-2.39)])
    box('trim',0,1.925,-.3,2.56,.07,4.19,.13)
    box('shade',0,1.22,-2.395,1.97,1.34,.08,lean=-.09)
    box('olive',0,1.23,-2.45,1.82,1.19,.05,lean=-.09)
    box('shade',0,1.98,-1.15,1.74,.08,1.4,.1)
    for s in [-1,1]:
        box('olive',s*.425,2.03,-1.15,.83,.05,1.34,.06)
        box('shade',s*1.29,1.126,-.08,.34,.15,4.64,.06)
        box('trim',s*1.29,1.207,-.08,.36,.045,4.62,.06)
        disk('steel',s*1.06,1.77,1.97,.13,.19,2)
        disk('lamp',s*1.06,1.77,2.07,.093,.025,2)
        disk('red',s*1.12,1.49,-2.39,.07,.09,2)
        for z in [-1.89,-.5,.89]:
            box('shade',s*1.27,1.64,z,.048,.12,.28)
    for i in range(9):
        box('shadow',.64,1.97,.48+i*.13,.79,.035,.065)
    finish()
    for i,(x,z,r) in enumerate([(-.52,.36,.42),(-.78,1.31,.31)]):
        part('Hatch_'+str(i),(x,2,z))
        disk('shade',x,2,z,r,.17,1)
        disk('olive',x,2.11,z,r*.94,.09,1)
        disk('trim',x,2.17,z,r*.8,.04,1)
        finish()
    for s in [-1,1]:
        part('Track_'+str(s))
        side('rubber',s*1.205,.43,[(0,-1.63),(0,1.63),(.45,2.3),(.98,2.25),(.98,-2.25),(.45,-2.3)])
        side('steel',s*1.205,.44,[(.09,-1.61),(.09,1.61),(.49,2.21),(.89,2.17),(.89,-2.17),(.49,-2.21)])
        finish()
    wheels([(.42,i*.726) for i in range(-2,3)]+[(.67,-1.995),(.67,1.995)],1.36,.332,.22)
    save('m113')

def truck():
    begin()
    box('steel',0,.71,0,1.34,.37,6.28,.1)
    box('olive',0,1.13,-1.18,2.35,.2,4.33,.055)
    for s in [-1,1]:
        box('olive',s*1.14,1.54,-1.18,.09,.7,4.29)
        for i in range(8):
            box('trim',s*1.197,1.53,.84-i*.58,.05,.82,.076)
        for y in [1.37,1.65]:
            box('shade',s*1.19,y,-1.18,.014,.023,4.28)
        box('olive',s*.96,1.19,2.46,.5,.13,1.33,.055)
        box('steel',s*1.02,.8,1.39,.39,.085,.8)
        box('shade',s*1.04,1.03,.57,.18,.47,.79,.06)
        box('olive',s*.953,1.54,1.46,.085,.78,.89)
        box('glass',s*.964,2.16,1.42,.045,.51,.7,lean=-.06)
        box('trim',s*1.006,1.79,1.19,.035,.046,.16)
        box('steel',s*1.05,2.12,1.81,.32,.034,.035)
        box('shade',s*1.2,2.2,1.81,.075,.26,.12)
        disk('shade',s*.947,1.38,3.04,.171,.17,2)
        disk('lamp',s*.947,1.38,3.135,.123,.03,2)
        disk('red',s*.96,1.13,-3.36,.07,.06,2)
        box('glass',s*.455,2.16,1.926,.84,.51,.049,lean=-.116)
    box('olive',0,1.47,1.5,1.9,.87,.98,.08)
    box('olive',0,2.15,1.42,1.9,.62,1.02,lean=-.14)
    box('canvas',0,2.507,1.36,2,.14,1.18,.09)
    box('olive',0,1.43,2.48,1.4,.75,1.33,.1)
    box('trim',0,1.834,2.48,1.44,.079,1.22,.09)
    box('shadow',0,1.41,3.156,1.24,.704,.041)
    for i in range(13):
        box('shade',i*.096-.576,1.41,3.185,.036,.719,.044)
    box('olive',0,.85,3.248,2.38,.25,.21,.055)
    box('olive',0,1.54,-3.29,2.28,.67,.11)
    disk('steel',-.93,1.91,.89,.071,1.83,1)
    finish()
    part('Canvas_cover')
    arch = [(-1.13,1.85),(-1.13,2.56),(-.83,2.87),(0,3),(.83,2.87),(1.13,2.56),(1.13,1.85)]
    def cover(c,z,d,scale):
        solid(c,[[(x*scale,1.85+(y-1.85)*scale,z+s*d/2) for x,y in arch] for s in (-1,1)])
    cover('canvas',-1.18,4.23,1)
    for i in range(6):
        cover('olive',.88-i*.82,.046,1.013)
    box('shade',0,2.285,-3.308,1.92,.84,.038)
    box('canvas',0,2.28,-3.333,1.8,.8,.029)
    finish()
    wheels([(.54,z) for z in [-2.57,-1.32,2.47]],.964,.54,.433)
    save('m35')

def utility():
    begin()
    box('steel',0,.57,0,1.41,.32,4.1,.11)
    box('olive',0,.834,0,1.61,.485,4.32,.12)
    box('olive',0,.85,-.12,2.09,.63,2.02,.063)
    box('olive',0,1.089,-1.55,2.12,.25,1.31,.058)
    box('shade',0,1.228,-1.59,1.77,.064,1.12)
    box('olive',0,1.125,1.485,1.61,.259,1.383,.11)
    box('shade',0,1.265,1.23,.77,.03,.47)
    for i in range(8):
        box('steel',0,1.286,1.04+i*.055,.69,.026,.022)
    box('canvas',0,1.478,-.2,1.91,.667,1.903,.055,lean=-.33)
    box('canvas',0,1.847,-.368,2.035,.102,2.088,.065)
    box('glass',0,1.52,-1.166,1.41,.39,.04,lean=-.192)
    for s in [-1,1]:
        box('glass',s*.46,1.521,.746,.859,.488,.051,lean=-.241)
        for z in [-.596,.319]:
            box('shade',s*1.04,.94,z,.051,.64,.875)
            box('olive',s*1.066,.94,z,.035,.587,.828)
            box('glass',s*.955,1.51,z-.099,.028,.436,.744,lean=-.193)
            box('steel',s*1.092,1.126,z-.25,.036,.05,.181)
            for y in [.775,1.047]:
                box('trim',s*1.09,y,z+.37,.038,.056,.114)
        box('steel',s*1.069,.553,-.134,.153,.067,1.87)
        box('olive',s*.977,1.036,1.51,.405,.136,1.377,.044)
        box('rubber',s*1.098,1.008,-1.57,.174,.114,1.26,.04)
        box('shade',s*1.08,1.387,.685,.291,.032,.042)
        box('steel',s*1.211,1.47,.682,.073,.225,.144)
        disk('shadow',s*.842,.893,2.149,.151,.148,2)
        disk('lamp',s*.842,.893,2.232,.111,.028,2)
        box('red',s*.916,.978,-2.201,.142,.151,.045)
    for i in range(7):
        box('shadow',0.176*(i-3),.908,2.181,.101,.323,.04,.013)
    for s in [-1,1]:
        box('shade',0,.593,s*2.213,2.173,.18,.168,.055)
    finish()
    wheels([(.449,z) for z in [-1.558,1.516]],.979,.449,.386)
    save('early-hmmwv')

if __name__=='__main__':
    carrier()
    truck()
    utility()
