"""Original static low-poly game silhouettes. Run with Python 3.10+."""
import base64, json, math, struct, sys
from pathlib import Path

def sub(a,b):
    return [x-y for x,y in zip(a,b)]

def normal(a,b,c):
    x,y,z=sub(b,a)
    u,v,w=sub(c,a)
    d=(y*w-z*v,z*u-x*w,x*v-y*u)
    assert math.hypot(*d)>1e-9
    return [t/math.hypot(*d) for t in d]

def build(slug):
    modern=slug=='m1-abrams'
    buf=bytearray()
    views,acc,nodes,meshes=[],[],[],[]
    cache={}
    mats=[dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[*rgb,1],metallicFactor=0,roughnessFactor=.94))
          for n,rgb in [('Olive',(.12,.15,.082) if modern else (.18,.19,.09)),
                        ('Sage',(.225,.245,.145)),('Charcoal',(.029,.035,.037)),
                        ('Iron',(.079,.086,.08)),('Shadow',(.064,.081,.049)),
                        ('Glass',(.065,.154,.18)),('Ivory',(.74,.68,.43)),('Red',(.46,.055,.025))]]
    def add(data,index=False):
        while len(buf)%4: buf.append(0)
        start=len(buf)
        for row in data: buf.extend(struct.pack('<H' if index else '<3f',*row))
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(buf)-start,target=34963 if index else 34962))
        acc.append(dict(bufferView=len(views)-1,count=len(data),componentType=5123 if index else 5126,
                        type='SCALAR' if index else 'VEC3',min=list(map(min,zip(*data))),max=list(map(max,zip(*data)))))
        return len(acc)-1
    def piece(name,m,pos,rings):
        key=(m,str(rings))
        if key not in cache:
            p,n,i=[],[],[]
            def face(a,b,c):
                k=len(p)
                p.extend([a,b,c])
                n.extend([normal(a,b,c)]*3)
                i.extend([(k,),(k+1,),(k+2,)])
            for lo,hi in zip(rings,rings[1:]):
                for j in range(len(lo)):
                    face(lo[j-1],hi[j-1],hi[j])
                    face(lo[j-1],hi[j],lo[j])
            for cap in (rings[0],rings[-1][::-1]):
                for j in range(2,len(cap)): face(cap[0],cap[j-1],cap[j])
            cache[key]=len(meshes)
            meshes.append(dict(name=name,primitives=[dict(attributes=dict(POSITION=add(p),NORMAL=add(n)),indices=add(i,True),material=m)]))
        nodes.append(dict(name=name,translation=pos,mesh=cache[key]))
    def shell(name,m,pos,*layers):
        rings=[]
        for y,w,l,z,c in layers:
            a,b=w/2,l/2
            poly=[(-a,-b),(a,-b),(a,b),(-a,b)] if not c else [
                (-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
            rings.append([(x,y,t+z) for x,t in poly])
        piece(name,m,pos,rings)
    def box(name,m,pos,w,h,l,c=0):
        shell(name,m,pos,(-h/2,w,l,0,c),(h/2,w,l,0,c))
    def disc(name,m,pos,r,d,axis=1,count=12):
        def point(j,y):
            a=j*math.tau/count
            x,z=r*math.cos(a),r*math.sin(a)
            return [(y,z,x),(x,y,z),(z,x,y)][axis]
        piece(name,m,pos,[[point(j,y) for j in range(count)] for y in (-d/2,d/2)])
    L=7.6 if modern else 6.9
    shell('Hull',0,(0,0,0),(.38,2.15,L-1.7,-.15,.3),(1.13,2.75,L,.04,.34),
          (1.54,2.67,L-1.22,-.38,.35))
    for s,side in [(-1,'A'),(1,'B')]:
        x=1.42*s
        box(side+' running board',4,(x,1.27,0),.74,.13,L,.11)
        box(side+' tread',2,(x,.08,0),.61,.16,L-1.55)
        box(side+' upper band',2,(x,1.12,0),.61,.18,L-.55)
        for e in (-1,1):
            disc(f'{side} end {e}',2,(x,.77,e*(L/2-.55)),.44,.61,0)
            disc(f'{side} end hub {e}',4,(x+s*.31,.77,e*(L/2-.55)),.31,.045,0)
            for j in range(5):
                box(f'{side} link {e}.{j}',3,(x,.13+j*.096,e*(L/2-.78+j*.17)),.62,.18,.23)
        count=7 if modern else 6
        for j in range(count):
            z=(j-(count-1)/2)*.85
            for label,m,r,offset,d in [('wheel',2,.41,0,.52),('rim',0,.334,.276,.056),('hub',1,.146,.32,.055)]:
                disc(f'{side} {label} {j+1}',m,(x+s*offset,.56,z),r,d,0)
        for j in range(6):
            z=(j-2.5)*(L-.48)/6
            if modern:
                box(f'{side} skirt {j}',4 if j in (1,4) else 0,(s*1.77,1.06,z),.12,.83,(L-.62)/6,.025)
                box(f'{side} tab {j}',1,(s*1.84,1.34,z),.04,.064,.22)
            else:
                box(f'{side} bin {j}',0 if j%2 else 1,(x,1.455,z),.66,.26,1.035,.06)
                box(f'{side} latch {j}',3,(s*1.755,1.48,z),.04,.115,.1)
        box(side+' lamp frame',3,(x,1.414,L/2-.16),.32,.19,.23)
        box(side+' lamp',6,(x,1.42,L/2-.04),.21,.104,.04)
        box(side+' tail',7,(x,1.36,-L/2),.22,.09,.05)
    for j in range(8):
        box(f'Deck rib {j}',3,(0,1.55,-L/2+.42+.13*j),1.93,.055,.068)
    disc('Collar',4,(0,1.59,0),1.13,.25,1,16)
    if modern:
        shell('Faceted crown',0,(0,0,0),(1.63,2.86,4.3,-.38,.64),(1.94,3.27,4.62,-.38,.75),
              (2.46,2.87,3.75,-.58,.63))
        box('Rear rack',4,(0,2.06,-2.85),2.68,.43,.66,.18)
        for j in range(5):
            box(f'Rack strap {j}',3,((j-2)*.47,2.06,-2.87),.055,.51,.69)
        top=2.46
    else:
        piece('Cast crown',0,(0,0,0),[[(w*math.cos(j*math.pi/8),y,z+l*math.sin(j*math.pi/8))
              for j in range(16)] for y,w,l,z in [(1.62,1.14,1.62,0),(1.95,1.47,1.98,-.12),
              (2.35,1.32,1.76,-.18),(2.64,.99,1.19,-.29)]])
        box('Bustle',4,(0,2.11,-2.06),2.1,.44,.64,.19)
        top=2.64
    for s in (-1,1):
        disc(f'Lid {s}',4,(s*.57,top+.045,-.43),.38,.11)
        disc(f'Cap {s}',1,(s*.57,top+.112,-.43),.32,.05)
        box(f'Visor {s}',5,(s*.58,top+.067,.065),.36,.135,.14)
        for j in range(3):
            box(f'Side pack {s}.{j}',1 if j==1 else 4,(s*(1.57 if modern else 1.37),2.13,-1.05+j*.56),.25,.36,.51,.065)
    if not modern:
        disc('Raised cupola',0,(.57,2.89,-.43),.405,.3)
        disc('Cupola band',5,(.57,3.04,-.43),.36,.1)
        disc('Cupola roof',1,(.57,3.13,-.43),.38,.095)
    box('Front shroud',4,(0,2.07,1.74),.84,.6,.84,.165)
    disc('Forward silhouette',0,(0,2.07,3.9),.095,3.8,2)
    for j,(z,r,d,m) in enumerate([(2.27,.18,.48,3),(3.78,.147,.63,4),(5.74,.114,.19,3),(5.84,.079,.018,2)]):
        disc(f'Trim {j}',m,(0,2.07,z),r,d,2)
    doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(name=slug,nodes=list(range(len(nodes))))],
             meshes=meshes,nodes=nodes,materials=mats,bufferViews=views,accessors=acc,
             buffers=[dict(byteLength=len(buf),uri='data:application/octet-stream;base64,'+base64.b64encode(buf).decode())])
    path=Path(__file__).with_name(slug+'.gltf')
    path.write_text(json.dumps(doc,separators=(',',':'))+'\n')
    check(path)

def check(path):
    g=json.loads(path.read_text())
    b=g['buffers'][0]
    raw=base64.b64decode(b['uri'].split(',')[1],validate=True)
    assert len(raw)==b['byteLength']
    arrays=[]
    for a in g['accessors']:
        v=g['bufferViews'][a['bufferView']]
        k,l=v['byteOffset'],v['byteLength']
        fmt={(5126,'VEC3'):'<3f',(5123,'SCALAR'):'<H'}[a['componentType'],a['type']]
        assert k%4==0 and k+l<=len(raw) and struct.calcsize(fmt)*a['count']==l
        values=list(struct.iter_unpack(fmt,raw[k:k+l]))
        for op in (min,max):
            assert all(abs(x-y)<1e-6 for x,y in zip(map(op,zip(*values)),a[op.__name__]))
        arrays.append(values)
    verts=[]
    tris=0
    for node in g['nodes']:
        p=g['meshes'][node['mesh']]['primitives'][0]
        v,n=[arrays[p['attributes'][key]] for key in ('POSITION','NORMAL')]
        idx=[a for a, in arrays[p['indices']]]
        assert len(idx)%3==0 and max(idx)<len(v)==len(n)
        for j in range(0,len(idx),3):
            ids=idx[j:j+3]
            norm=normal(*(v[i] for i in ids))
            assert all(math.dist(norm,n[i])<1e-5 for i in ids)
            tris+=1
        verts.extend([x+y for x,y in zip(pt,node['translation'])] for pt in v)
    dims=[round(max(t)-min(t),3) for t in zip(*verts)]
    assert abs(min(pt[1] for pt in verts))<1e-6 and 3<dims[0]<4 and 2<dims[1]<4 and 8<dims[2]<11
    print(path.name,len(g['nodes']),tris,dims)

if __name__=='__main__':
    for name in sys.argv[1:] or ['m60a3','m1-abrams']:
        build(name)

