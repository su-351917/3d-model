"""Original low-poly hulls. Run with Python 3.9+."""
import math, json, struct, base64
from pathlib import Path

root = Path(__file__).resolve().parent
# Game length, beam, freeboard, bridge height, stacks, rake, mast height
specs = {
    'tenryu': (140,13,4,6,[14,1,-12],1,22),
    'kuma': (160,15,5,7,[16,2,-14],1,26),
    'nagara': (160,15,5,10,[15,2,-13],1,28),
    'sendai': (160,15,5,9,[17,6,-5,-16],1,27),
    'yubari': (140,13,4,8,[5],6,24),
    'mogami-light': (200,21,6,14,[12,-3],5,31),
    'katori': (130,17,5,10,[3],0,24),
    'agano': (175,17,5,12,[9],3,29),
    'oyodo': (190,19,6,13,[10],3,30)
}
colors = dict(oxide='793e39',boot='293137',steel='687986',silver='94a1a6',
              deck='906750',teak='bd986c',glass='223f4e',soot='30373c',canvas='dbd3bd')


def build(name, spec):
    length, beam, deck, height, stacks, rake, mast = spec
    r, half = beam/2, length/2
    buf = bytearray()
    views, access, meshes = [], [], []
    nodes = [dict(name=name,children=[])]
    groups = {}

    def face(mat, *pts):
        p, idx = groups.setdefault(mat, ([], []))
        a,b,c = pts[:3]
        u,v = [[x-y for x,y in zip(t,a)] for t in (b,c)]
        n = [u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3)]
        size = math.hypot(*n)
        assert size > 1e-6
        normal = tuple(x/size for x in n)
        for i in range(2,len(pts)):
            idx.extend([len(p),len(p)+i-1,len(p)+i])
        p.extend((xyz,normal) for xyz in pts)

    def stream(data, indices=False):
        fmt,ct,kind,target = ('H',5123,'SCALAR',34963) if indices else ('3f',5126,'VEC3',34962)
        offset = len(buf)
        for row in data:
            buf.extend(struct.pack('<'+fmt,*row))
        views.append(dict(buffer=0,byteOffset=offset,byteLength=len(buf)-offset,target=target))
        a = dict(bufferView=len(views)-1,count=len(data),componentType=ct,type=kind)
        if not indices:
            xyz = list(struct.iter_unpack('<3f',buf[offset:]))
            a.update(min=list(map(min,zip(*xyz))),max=list(map(max,zip(*xyz))))
        buf.extend(bytes(-len(buf)%4))
        access.append(a)
        return len(access)-1

    def flush(label):
        prims = []
        for mat,(verts,idx) in groups.items():
            pos,normals = zip(*verts)
            attrs = dict(POSITION=stream(pos),NORMAL=stream(normals))
            prims.append(dict(attributes=attrs,indices=stream([(i,) for i in idx],True),
                              material=list(colors).index(mat)))
        nodes[0]['children'].append(len(nodes))
        nodes.append(dict(name=label,mesh=len(meshes)))
        meshes.append(dict(name=label,primitives=prims))
        groups.clear()

    def loft(lo,hi,mat,cap=None,bottom=False):
        for i in range(len(lo)):
            face(mat,lo[i-1],hi[i-1],hi[i],lo[i])
        if bottom:
            face(mat,*lo)
        if cap:
            face(cap,*reversed(hi))

    def block(z,y,w,d,h,mat='steel',x=0,taper=1,shift=0,sides=8,cap=None):
        def ring(k,dy,dz):
            return [(x+w*k*math.cos(i*math.tau/sides)/2,y+dy,
                     z+dz+d*k*math.sin(i*math.tau/sides)/2) for i in range(sides)]
        loft(ring(1,0,0),ring(taper,h,shift),mat,cap or mat,True)

    broad = name in ('katori','oyodo','mogami-light')
    wood = 'teak' if broad else 'deck'
    stations = [(-1,.41 if broad else .21),(-.91,.69),(-.68,.91),(-.38,1),
                (.24,1),(.54,.92),(.78,.61),(.94,.21),(1,.018)]
    def hull(y,width,span,start=0):
        pts = stations[start:]
        return [(s*r*width*w,y,z*half*span) for s in (1,-1)
                for z,w in (pts if s==1 else reversed(pts))]
    last = hull(-deck,.47,.86)
    for y,w,l,m in [(-1,.91,.98,'oxide'),(.45,.96,.99,'boot'),
                    (deck-.35,1,1,'steel'),(deck,1,1,'silver')]:
        nxt = hull(y,w,l)
        loft(last,nxt,m,wood if y==deck else None,m=='oxide')
        last = nxt
    loft(hull(deck,.98,1,4),hull(deck+1.3,.98,1,4),'steel',wood)
    flush('hull-and-decks')

    bridge = half*(.36 if name!='mogami-light' else .31)
    top = deck+height
    block(bridge,deck,beam*.78,15,height-2,taper=.74)
    block(bridge,top-2,beam*.92,10,.65,'silver')
    block(bridge+.5,top-1.35,beam*.68,8,1.35,'glass',sides=12)
    block(bridge+.5,top,beam*.74,9,.55,'silver',cap='steel')
    block(bridge,top+.55,4,4,1.5)
    if name in ('nagara','sendai'):
        block(bridge+8,deck+1.3,5,12,3)
        block(bridge+10,deck+4.3,6,17,.5,'silver',cap='deck')
    if name=='katori':
        block(-21,deck,13,32,5,cap='teak')
        block(-21,deck+5,11,28,1,'glass')
        block(-21,deck+6,12,29,.65,'canvas')
    elif name=='oyodo':
        block(-29,deck,15,36,8,cap='silver')
        block(-62,deck,12,30,.8,'steel',cap='teak')
    else:
        block(-.36*half,deck,beam*.61,13,3.4,cap='silver')
        if name in ('mogami-light','agano'):
            block(-.32*half,deck+3.4,beam*.89,21,.7,'silver',cap='deck')
    flush('bridge-and-aft-house')

    for i,z in enumerate(stacks):
        d = 12 if len(stacks)==1 else 9 if len(stacks)==2 else 6
        h = height+2-i*.45
        w = min(d*.84,beam*.5)
        block(z,deck,w+2,d+2,2)
        block(z,deck+2,w,d,h-2,shift=-rake,taper=.86,sides=12)
        block(z-rake,deck+h,w*.9,d*.9,1.55,'soot',sides=12)
        block(z-rake,deck+h-.35,w*.93,d*.93,.35,'silver',sides=12)
    flush('funnels')

    for z,h in [(bridge-6,mast),(-.45*half,mast*.74)]:
        block(z,deck,1.25,1.25,h-deck,taper=.33)
        for fraction,width in [(.7,10),(.89,6)]:
            block(z,deck+(h-deck)*fraction,width,.66,.42,'silver')
    flush('masts')

    for side in (-1,1):
        for z in (0,-10):
            x=side*r*.74
            block(z,deck,1.6,7,1.1,'steel',x)
            block(z,deck+1.1,2,8,1,'canvas',x,1.25,cap='teak')
        for j in range(10):
            block(half*.14-j*3,deck-1.45,.5,.65,.53,'glass',side*r*.982,sides=4)
    flush('boats-and-hull-trim')

    pads = [(.68,1.3),(-.72,0)]
    if name=='mogami-light':
        pads = [(.76,1.3),(.62,1.3),(.48,3.6),(-.59,2.3),(-.74,0)]
    elif name=='oyodo':
        pads = [(.71,1.3),(.55,3.4)]
    elif name in ('agano','yubari','kuma'):
        pads.append((.54,3.3))
    for f,y in pads:
        w = 6.3 if name in ('mogami-light','oyodo') else 4.1
        z = f*half
        block(z,deck,w*.82,w*.82,y+.75)
        block(z,deck+y+.75,w,w*1.15,2.45,'silver',taper=.75,cap='steel')
        block(z+math.copysign(w*.81,f),deck+y+1.8,1.6 if name=='mogami-light' else .85,
              w*1.27,.65)
    flush('fixed-deck-forms')
    materials = [dict(name=k,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.94,
                 baseColorFactor=[round((b/255)**2.2,5) for b in bytes.fromhex(v)]+[1]))
                 for k,v in colors.items()]
    uri = 'data:application/octet-stream;base64,'+base64.b64encode(buf).decode()
    doc = dict(asset=dict(version='2.0',generator='Interwar cruiser collection'),
               scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=meshes,
               materials=materials,accessors=access,bufferViews=views,
               buffers=[dict(byteLength=len(buf),uri=uri)])
    (root/(name+'.gltf')).write_text(json.dumps(doc,separators=(',',':'))+'\n')


if __name__=='__main__':
    for name,spec in specs.items():
        build(name,spec)
