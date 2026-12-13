"""Original stylized flight models. Run with Python 3.10+."""
import math as m, struct, json, base64
from pathlib import Path

colors = dict(olive='80845c', shade='525f43', sand='a7a079', belly='95a9ac',
              glass='264453', sky='477588', alloy='636968', dark='262b30',
              red='cf4234', ivory='e8ddbc', yellow='e5ac43')

def sub(a,b):
    return [x-y for x,y in zip(a,b)]

def normal(a,b,c):
    x,y,z=sub(b,a)
    i,j,k=sub(c,a)
    v=[y*k-z*j,z*i-x*k,x*j-y*i]
    assert m.hypot(*v)>1e-7
    return [u/m.hypot(*v) for u in v]

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def face(name,color,points,inside):
    for i in range(1,len(points)-1):
        a,b,c=points[0],points[i],points[i+1]
        if dot(normal(a,b,c),sub(a,inside))<0:
            b,c=c,b
        parts.setdefault(name,{}).setdefault(color,[]).extend((a,b,c))

def loft(name,rings,paint):
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        mid=[sum(v)/(2*len(a)) for v in zip(*(a+b))]
        for i in range(len(a)):
            color=paint(j,i) if callable(paint) else paint
            face(name,color,[a[i-1],a[i],b[i],b[i-1]],mid)
        if j==0:
            face(name,color,a,mid)
        if j==len(rings)-2:
            face(name,color,b,mid)

def tube(name,color,sections,x=0,n=12):
    angles=[m.tau*(i+.5)/n for i in range(n)]
    loft(name,[[(x+w*m.cos(t),y+h*m.sin(t),z) for t in angles]
               for z,y,w,h in sections],color)

def skin(j,i):
    if i>=7:
        return 'belly'
    return ['olive','olive','sand','shade','olive','shade'][(j+i//3)%6]

def wing(name,s,stations,paint='olive',vertical=False):
    rings=[]
    for span,height,back,front,t in stations:
        section=[(back,0),(.35*front+.65*back,t),(front,0),(.35*front+.65*back,-t)]
        rings.append([(s*(height+d),span,z) if vertical else (s*span,height+d,z)
                      for z,d in section])
    loft(name,rings,lambda j,i: paint if vertical or i in (1,2) else 'belly')

def canopy(z):
    tube('Canopy',lambda j,i:'alloy' if j==1 or i>=7 else ('sky' if i<4 else 'glass'),
         [(z+a,y,w,h) for a,y,w,h in [(-1.35,.62,.27,.22),(-.3,.79,.51,.51),
          (-.21,.79,.51,.51),(.58,.74,.44,.43),(1.22,.52,.18,.14)]])

def exhaust(x,z):
    tube('Exhaust'+str(x),lambda j,i:['dark','alloy','alloy'][j],
         [(z,0,.44,.44),(z+.04,0,.56,.56),(z+.42,0,.63,.63),(z+1,0,.66,.66)],x)

sides=[(-1,'Xneg'),(1,'Xpos')]

def mig21():
    tube('Fuselage',skin,[(-6.38,0,.64,.64),(-4,.05,.82,.84),(-1,0,.9,.92),
                          (2,0,.85,.85),(4.4,0,.72,.73),(6.1,0,.6,.6)])
    tube('Intake',lambda j,i:['alloy','dark'][j],[(6,0,.61,.61),(6.22,0,.61,.61),(6.24,0,.53,.53)])
    tube('Cone','shade',[(6.21,0,.34,.34),(7,0,.025,.025)])
    exhaust(0,-7)
    tube('Spine','olive',[(-5,.6,.15,.19),(-1,.86,.39,.26),(2.8,.67,.38,.31)],n=8)
    canopy(3.1)
    wing('Fin',1,[(.47,0,-6.19,-1.47,.16),(2.91,0,-6.29,-5.23,.068)],'shade',True)
    wing('FinCap',1,[(2.91,0,-6.29,-5.23,.068),(3.07,0,-6.3,-5.42,.05)],'red',True)
    for s,k in sides:
        wing('Delta'+k,s,[(.52,-.2,-3.15,2.8,.18),(3.48,-.28,-3,-1.79,.08)])
        wing('Tip'+k,s,[(3.48,-.28,-3,-1.79,.08),(3.67,-.29,-2.96,-2.14,.056)],'shade')
        wing('Tail'+k,s,[(.44,0,-6.6,-4,.1),(1.94,-.14,-6.89,-6.18,.05)],'sand')

def mig29():
    tube('Fuselage',skin,[(-7.2,.13,.38,.35),(-4,.08,1.52,.58),(-1,0,1.9,.71),
                         (1,.02,1.54,.78),(3,.06,.87,.84),(5.95,-.04,.69,.68)])
    tube('Nose','shade',[(5.91,-.04,.69,.68),(7.38,-.13,.48,.49),(8.6,-.32,.03,.03)])
    canopy(4.36)
    tube('Spine','olive',[(-5,.34,.32,.23),(1,.64,.66,.47),(3.84,.71,.5,.46)])
    for s,k in sides:
        x=s*1.05
        tube('Nacelle'+k,lambda j,i:'dark' if j==4 else skin(j,i),
             [(-7.88,0,.67,.67),(-5,-.1,.83,.79),(-1,-.36,.79,.7),
              (1.2,-.49,.74,.57),(1.82,-.45,.69,.52),(1.86,-.45,.61,.45)],x,8)
        exhaust(x,-8.6)
        wing('Shoulder'+k,s,[(.61,.12,-3.4,4.91,.29),(2.14,.15,-3.62,.95,.14)],'shade')
        wing('Wing'+k,s,[(1.45,.06,-3.82,2.07,.23),(4.45,.04,-4.11,-.85,.13),
                         (5.84,0,-4.27,-2.51,.059)])
        wing('Tip'+k,s,[(5.84,0,-4.27,-2.51,.059),(6,0,-4.29,-2.72,.055)],'sand')
        wing('Tail'+k,s,[(1.2,0,-8.15,-4.8,.14),(3.79,-.16,-8.44,-7.22,.055)],'shade')
        wing('Fin'+k,s,[(.21,1.19,-7.64,-3.24,.17),(2.98,1.64,-7.85,-6.35,.07)],'olive',True)
        wing('FinCap'+k,s,[(2.98,1.64,-7.85,-6.35,.07),(3.18,1.67,-7.87,-6.62,.06)],'red',True)

def an26():
    tube('CargoHull',skin,[(-11.97,1.24,.13,.19),(-8,1,.81,.74),(-5,.45,1.3,1.14),
                          (-3,0,1.55,1.55),(7.59,0,1.55,1.55),(9.11,-.06,1.42,1.39),
                          (10.41,-.25,1.02,.91),(11.61,-.43,.63,.54),(11.97,-.43,.21,.19)])
    tube('Cockpit',lambda j,i:'glass' if i%3 else 'sky',
         [(8.79,.56,1.3,.73),(9.36,.56,1.27,.68),(10.59,.27,.91,.32)])
    tube('Chin','alloy',[(10.04,-.82,.63,.51),(11.14,-.83,.65,.48),(11.6,-.72,.36,.34)])
    wing('Fin',1,[(1.25,0,-11.12,-4.45,.25),(5.21,0,-11.39,-9.42,.1)],'shade',True)
    wing('FinCap',1,[(5.21,0,-11.39,-9.42,.1),(5.53,0,-11.39,-9.66,.08)],'red',True)
    for s,k in sides:
        wing('Tail'+k,s,[(.21,1.25,-11.28,-7.85,.17),(5.01,1.62,-11.69,-9.96,.08)])
        wing('Inner'+k,s,[(0,1.27,-2.35,2.53,.35),(5.52,1.27,-2.12,2.47,.31)],'shade')
        wing('Outer'+k,s,[(5.52,1.27,-2.12,2.47,.31),(13.63,.83,-.69,1.38,.13)])
        wing('Tip'+k,s,[(13.63,.83,-.69,1.38,.13),(14.35,.78,-.42,1.14,.074)],'red')
        for i in range(7):
            z=-2.45+1.45*i
            tube('Window'+k+str(i),'glass',[(z-.23,.28,.07,.08),(z-.14,.28,.14,.22),
                 (z+.14,.28,.14,.22),(z+.23,.28,.07,.08)],s*1.42,8)
        x=s*4.39
        tube('Engine'+k,skin,[(-3.53,.85,.27,.29),(-2,.72,.71,.81),(1,.8,.92,1),
                              (3.57,.82,.75,.81),(4.16,.91,.62,.68)],x)
        tube('Spinner'+k,'alloy',[(4.15,.99,.46,.46),(4.69,.99,.37,.37),(5,.99,.1,.1)],x)
        name='Propeller'+k
        pivots[name]=[x,.99,4.45]
        for j in range(4):
            a=j*m.pi/2+.45
            rings=[]
            for r,w in [(.23,.12),(1.42,.21),(1.98,.14),(2.16,.1)]:
                rings.append([(x+r*m.cos(a)-t*m.sin(a),.99+r*m.sin(a)+t*m.cos(a),4.45+h)
                              for t,h in [(-w,0),(0,.055),(w,0),(0,-.055)]])
            loft(name,rings,lambda j,i:'yellow' if j==2 else 'dark')

def write(path):
    data=bytearray()
    views,acc,nodes,meshes,mats=[],[],[],[],[]
    def add(rows,idx=False):
        start=len(data)
        fmt='<H' if idx else '<3f'
        for row in rows:
            data.extend(struct.pack(fmt,*row))
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(data)-start,
                          target=34963 if idx else 34962))
        data.extend(bytes(-len(data)%4))
        vals=list(struct.iter_unpack(fmt,data[start:start+len(rows)*struct.calcsize(fmt)]))
        acc.append(dict(bufferView=len(views)-1,count=len(rows),type='SCALAR' if idx else 'VEC3',
                        componentType=5123 if idx else 5126,min=list(map(min,zip(*vals))),
                        max=list(map(max,zip(*vals)))))
        return len(acc)-1
    palette={}
    for name,groups in parts.items():
        prim=[]
        pivot=pivots.get(name,[0,0,0])
        for color,points in groups.items():
            if color not in palette:
                palette[color]=len(mats)
                rgb=[(v/255)**2.2 for v in bytes.fromhex(colors[color])]
                mats.append(dict(name=color,pbrMetallicRoughness=dict(
                    baseColorFactor=rgb+[1],metallicFactor=0,roughnessFactor=.94)))
            verts={}
            ids=[]
            for i in range(0,len(points),3):
                tri=points[i:i+3]
                n=normal(*tri)
                for p in tri:
                    ids.append((verts.setdefault(tuple(sub(p,pivot)+n),len(verts)),))
            prim.append(dict(attributes=dict(POSITION=add([p[:3] for p in verts]),
                                             NORMAL=add([p[3:] for p in verts])),
                             indices=add(ids,True),material=palette[color]))
        nodes.append(dict(name=name,mesh=len(meshes),translation=pivot))
        meshes.append(dict(name=name,primitives=prim))
    uri='data:application/octet-stream;base64,'+base64.b64encode(data).decode()
    doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],
             nodes=nodes,meshes=meshes,materials=mats,buffers=[dict(uri=uri,byteLength=len(data))],
             bufferViews=views,accessors=acc)
    path.write_text(json.dumps(doc,separators=(',',':'))+'\n',encoding='utf-8')

def check(path):
    d=json.loads(path.read_text())
    buf=d['buffers'][0]
    raw=base64.b64decode(buf['uri'].split(',')[1],validate=True)
    assert len(raw)==buf['byteLength']
    arrays=[]
    for a in d['accessors']:
        v=d['bufferViews'][a['bufferView']]
        start=v['byteOffset']
        end=start+v['byteLength']
        assert start%4==0 and 0<=start<end<=len(raw)
        fmt={(5126,'VEC3'):'<3f',(5123,'SCALAR'):'<H'}[a['componentType'],a['type']]
        values=list(struct.iter_unpack(fmt,raw[start:end]))
        assert len(values)==a['count']
        assert all(m.isfinite(x) for row in values for x in row)
        assert list(map(min,zip(*values)))==a['min'] and list(map(max,zip(*values)))==a['max']
        arrays.append(values)
    points=[]
    count=0
    for node in d['nodes']:
        for p in d['meshes'][node['mesh']]['primitives']:
            pos,norm=[arrays[p['attributes'][k]] for k in ('POSITION','NORMAL')]
            ids=[i for i, in arrays[p['indices']]]
            assert len(pos)==len(norm) and max(ids)<len(pos) and len(ids)%3==0
            points.extend([[x+y for x,y in zip(v,node['translation'])] for v in pos])
            for i in range(0,len(ids),3):
                tri=ids[i:i+3]
                n=normal(*(pos[k] for k in tri))
                assert all(m.dist(norm[k],n)<1e-4 for k in tri)
                count+=1
    dims=[round(max(axis)-min(axis),2) for axis in zip(*points)]
    assert all(1<x<35 for x in dims)
    print(path.name,len(d['nodes']),count,dims)

for model in [mig21,mig29,an26]:
    parts,pivots={},{}
    model()
    path=Path(__file__).with_name(model.__name__+'.gltf')
    write(path)
    check(path)
