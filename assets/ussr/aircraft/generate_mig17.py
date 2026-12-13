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

def loft(name,rings,paint,cap=None):
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        mid=[sum(v)/(2*len(a)) for v in zip(*(a+b))]
        for i in range(len(a)):
            color=paint(j,i) if callable(paint) else paint
            face(name,color,[a[i-1],a[i],b[i],b[i-1]],mid)
        if j==0:
            face(name,color,a,mid)
        if j==len(rings)-2:
            face(name,cap or color,b,mid)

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


sides=[(-1,'Xneg'),(1,'Xpos')]
colors.update(frost='b4c6ca', ocean='54788e', slate='637480', moss='717e65')

def cockpit(z,y=0,tandem=False):
    length=1.58 if tandem else 1
    def paint(j,i):
        if j==3 or (tandem and j==1):
            return 'alloy'
        return 'sky' if 1<=i<=3 else 'glass'
    tube('Canopy',paint,[(z+a*length,b+y,w,h) for a,b,w,h in
        [(-1.28,.61,.33,.27),(-.38,.85,.51,.51),(-.29,.86,.51,.51),
         (.47,.82,.46,.45),(.55,.81,.45,.44),(1.19,.6,.25,.18)]])

def nozzle(x,z,r):
    tube('Nozzle'+str(x),lambda j,i:'dark' if j==0 else 'alloy',
         [(z,0,.8*r,.8*r),(z+.05,0,r,r),(z+.6,0,r*1.1,r*1.1)],x)

def classic(twin):
    L=6.45 if twin else 5.65
    w=1.17 if twin else .83
    trim='yellow' if twin else 'red'
    body='moss' if twin else 'belly'
    tube('Hull',lambda j,i:body if i>=6 or j<2 else 'olive',
         [(-L+.42,0,w,.63),(-3,.04,w,.79),(0,0,w+.07,.97),
          (2.73,0,.93,.94),(L-.38,0,.74,.74)])
    tube('NoseBand',lambda j,i:trim if j==0 else 'dark',
         [(L-.4,0,.75,.75),(L-.04,0,.74,.74),(L,0,.61,.61)])
    tube('Divider','alloy',[(L-.03,0,.075,.67),(L+.04,0,.07,.63)],n=6)
    cockpit(L-2.57,.11)
    wing('Fin',1,[(.4,0,-L+.42,-1.14,.18),(2.85,0,-L+.05,-L+1.43,.07)],'shade',True)
    wing('Crown',1,[(2.85,0,-L+.05,-L+1.43,.07),(3.08,0,-L,-L+1.21,.06)],trim,True)
    if not twin:
        nozzle(0,-L,.63)
    for s,k in sides:
        if twin:
            nozzle(s*.54,-L,.5)
        h=.27 if twin else 1.69
        wing('Stabilizer'+k,s,[(.015,h,-L+.22,-L+2.47,.13),
                               (2.06,h+.02,-L-.01,-L+.76,.055)],body)
        b=4.3 if twin else 4.65
        wing('Swept'+k,s,[(.6,0,-1.39,2.38,.21),(2.22,-.07,-2.16,.94,.15),
                          (b,-.2,-3.77,-2.17 if twin else -1.65,.07)],body)
        wing('Tip'+k,s,[(b,-.2,-3.77,-2.17 if twin else -1.65,.07),
                       (b+.29,-.22,-3.86,-2.63 if twin else -2.03,.05)],trim)
        for j in range(1 if twin else 2):
            x=2.22+j*.89
            wing('Ridge'+k+str(j),s,[(-.13,x,-2.04-.61*j,.85-.93*j,.035),
                                    (.17-.09*j,x,-1.92-.61*j,.69-.93*j,.023)],'shade',True)

def mig17():
    classic(False)

def mig19():
    classic(True)

def blockjet(long):
    L=11.2 if long else 10.4
    paint='moss' if long else 'slate'
    trim='ivory' if long else 'red'
    tube('Hull',skin,[(-L+1,0,1.4,.71),(-5,0,2,1.08),(1,0,1.63,1.14),
                      (4.7,.03,1.05,1.02),(L-3,0,.84,.8)])
    tube('Radome','alloy' if long else 'dark',[(L-3.04,0,.85,.81),
            (L-1.4,-.08,.52,.53),(L,-.22,.04,.04)])
    cockpit(L-4.9,.32,long)
    tube('Spine',paint,[(-7,.74,.45,.36),(1,.94,.76,.5),(L-4.9,.86,.48,.3)],n=8)
    for s,k in sides:
        x=1.16*s
        nozzle(x,-L,.99)
        tube('Pod'+k,paint,[(-L+.39,0,1.12,1.12),(-6,0,1.37,1.25),(1,0,1.3,1.19)],x,8)
        rings=[]
        for z,w,h in [(-5,1.2,1.02),(1,1.1,1.06),(4.2 if long else 3.7,.87,.99)]:
            rings.append([(s*(1.55+w*u),h*v,z+v*.48) for u,v in
                          [(-1,-1),(-1,1),(.85,1),(1,.8),(1,-.8),(.85,-1)]])
        loft('Shoulder'+k,rings,paint,'dark')
        b=6.72 if long else 6.14
        wing('Wing'+k,s,[(1.53,.73,-5.47,2.82,.27),(b,.33,-6.03,-3,.1)],paint)
        wing('Tip'+k,s,[(b,.33,-6.03,-3,.1),(b+.31,.29,-6.04,-3.31,.08)],trim)
        wing('Stabilizer'+k,s,[(1.49,.04,-L+.34,-5.21,.17),(4.51,-.13,-L+.09,-L+1.97,.08)],'olive')
        wing('Fin'+k,s,[(.53,1.71,-L+1,-4.21,.18),(4.02,1.98,-L+.74,-L+2.68,.095)],paint,True)
        wing('Crown'+k,s,[(4.02,1.98,-L+.74,-L+2.68,.095),(4.26,2,-L+.72,-L+2.45,.08)],trim,True)
        if long:
            wing('Keel'+k,s,[(-.51,1.65,-10,-6.31,.1),(-1.84,1.85,-10.3,-9.11,.045)],'shade',True)

def mig25():
    blockjet(False)

def mig31():
    blockjet(True)


def flanker(model):
    deck=model==33
    twin=model==30
    color,tip={27:('moss','red'),33:('ocean','frost'),30:('slate','yellow')}[model]
    tube('Hull',lambda j,i:'belly' if i>=7 else color,
         [(-8,.26,1.28,.52),(-3,.11,2.3,.82),(1,0,2.01,.92),
          (3.57,0,1.3,.96),(6,0,1,.94),(7.9,-.2,.79,.78)])
    tube('Nose','ivory' if not twin else 'shade',[(7.88,-.2,.8,.79),
         (9.35,-.37,.59,.53),(11,-.63,.035,.035)])
    tube('Sting',color,[(-9.55 if deck else -11,.32,.12,.14),(-8.19,.28,.53,.48),
                         (-5.82,.29,.56,.49)])
    tube('Spine','olive',[(-5,.59,.45,.36),(1.9,.77,.83,.61),(5.6,.76,.49,.31)])
    cockpit(5.43,.26,twin)
    for s,k in sides:
        x=1.45*s
        nozzle(x,-9.69,.73)
        tube('Engine'+k,lambda j,i:'dark' if j==4 else ('belly' if i>=7 else color),
            [(-9.33,0,.79,.79),(-6,0,.98,.9),(-2,-.17,1.06,.99),
             (.95,-.53,.93,.8),(2.29,-.56,.84,.73),(2.34,-.56,.74,.64)],x)
        wing('Root'+k,s,[(.74,.32,-5.41,6.12,.32),(2.7,.28,-5.67,2.18,.16)],color)
        b=7.4 if deck else 7.07
        wing('Wing'+k,s,[(1.85,.21,-5.68,3.57,.27),(4.42,.12,-5.85,.27,.17),
                        (b,-.08,-6.13,-2.06 if deck else -3.04,.085)],color)
        wing('End'+k,s,[(b,-.08,-6.13,-2.06 if deck else -3.04,.085),
                         (b+.3,-.09,-6.15,-2.51 if deck else -3.42,.073)],tip)
        wing('Tail'+k,s,[(1.34,.14,-9.77,-5.25,.19),
                          (4.88 if deck else 4.35,.07,-9.84,-8.04,.07)],'frost' if deck else color)
        wing('Fin'+k,s,[(.31,1.76,-8.59,-3.43,.16),(3.95,1.98,-8.89,-7.07,.083)],color,True)
        wing('Cap'+k,s,[(3.95,1.98,-8.89,-7.07,.083),(4.26,2,-8.94,-7.39,.061)],tip,True)
        wing('Keel'+k,s,[(-.36,1.87,-8.57,-5.41,.1),(-1.49,2.16,-8.69,-7.68,.05)],color,True)
        if deck or twin:
            wing('Foreplane'+k,s,[(1.19,.27,1.84,4.77,.145),
                                  (3.58 if deck else 3.11,.51,1.69,2.81,.057)],'frost' if deck else 'olive')

def su27():
    flanker(27)

def su33():
    flanker(33)

def su30():
    flanker(30)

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

for model in [mig17,mig19,mig25,mig31,su27,su33,su30]:
    parts,pivots={},{}
    model()
    path=Path(__file__).with_name(model.__name__+'.gltf')
    write(path)
    check(path)
