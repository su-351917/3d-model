"""Run with Python 3 and NumPy to regenerate the stylized static props."""
import base64, json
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
    assert (np.ptp(xyz,0)>0).all() and (np.ptp(xyz,0)<10).all()
    print(path.name,len(nodes),count,np.ptp(xyz,0).round(3))

colors.update(walnut='865339', copper='c78a53', slate='455260', graphite='303742',
              sage='849070', fern='495c47', sand='b1a27d', gold='e7b65d')

# Decorative silhouette studies on a common, arbitrary graphic grid.
def draw(slug,tail,crest,reach,bulk,drop,tone,edge,stripes):
    begin()
    nodes[0]['name'] = slug+'-static'
    scale = .01
    def poly(c,w,points):
        side(c,0,w*scale,[(y*scale,z*scale) for z,y in points])
    def panel(c,a,b,low,high,w,tilt=0):
        poly(c,w,[(a,low),(b,low),(b+tilt,high),(a+tilt,high)])
    if tail:
        poly(tone,8,[(-tail,-12),(-tail,0),(-tail+4,3),(-12,3),(-10,-4),(-tail+6,-12)])
        panel('rubber',-tail-1,-tail+2,-12,1,8.5)
        poly(edge,8.4,[(-tail+6,-6),(-tail+6,-2),(-18,-2),(-23,-5)])
        if tail!=53:
            panel('graphite',-21,-13,-19,-3,7,6)
            panel(tone,-20,-14,-17,-9,7.4,3)
    else:
        panel('rubber',-34,-16,-12,6,15)
        panel(edge,-31,-29,-10,4,15.3)
    poly('graphite',bulk,[(-18,-5),(-18,4),(-14,7),(11,7),(16,3),(16,-5),(12,-8),(-12,-8)])
    if crest:
        poly('slate',bulk-1,[(-15,5),(-12,crest),(3,crest),(8,5)])
        panel(edge,-10,2,7,crest-1,bulk-.6)
    panel('slate',-15,13,-4,4,bulk+.4)
    panel('shadow',-10,9,-1,2,bulk+.7)
    for i in range(3):
        panel(edge,-9+i*3,-7+i*3,-1,2,bulk+1,1)
    if drop:
        panel('rubber',1+drop,11+drop,-22,-6,8,-drop)
        panel('steel',2+drop,10+drop,-20,-9,8.4,-drop*.69)
        panel(edge,1+drop,11+drop,-22,-20,8.7)
    if bulk>=14:
        panel(tone,-12,7,-15,-6,bulk+2)
        panel(edge,-10,5,-13,-11,bulk+2.4)
        panel('steel',-21,12,5,9,bulk-2)
    poly(tone,bulk-.5,[(13,-5),(13,6),(reach-3,4),(reach,2),(reach,-2),(reach-4,-4)])
    for i in range(stripes):
        z=16+i*(reach-20)/stripes
        panel(edge,z,z+1,-2,3,bulk,.8)
    end = reach+(24 if bulk>=14 else 13)
    box('steel',0,.006,(end+reach-1)*.005,.054,.05,(end-reach+2)*scale,.01)
    box('rubber',0,.006,end*scale,.073,.071,.065,.012)
    box(edge,0,.006,(end-2)*scale,.076,.074,.013)
    finish()
    save(slug)

if __name__=='__main__':
    draw('type20-rifle',36,0,33,11,3,'sand','graphite',5)
    draw('type64-rifle',48,10,34,10,1,'walnut','sand',3)
    draw('type89-rifle',43,0,40,9,7,'fern','sage',7)
    draw('type62-mg',40,12,36,14,0,'olive','copper',6)
    draw('type74-mg',0,0,40,16,0,'fern','sage',8)

