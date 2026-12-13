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
    modern=slug=='type90'
    short=slug=='m4-sherman'
    buf=bytearray()
    views,acc,nodes,meshes=[],[],[],[]
    cache={}
    mats=[dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[*rgb,1],metallicFactor=0,roughnessFactor=.94))
          for n,rgb in [('Olive',(.074,.143,.064) if modern else ((.15,.155,.072) if short else (.119,.145,.074))),
                        ('Earth' if modern else 'Sage',(.204,.112,.053) if modern else (.193,.209,.118)),('Charcoal',(.029,.035,.037)),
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
    L=7.35 if modern else (6.05 if short else 6.85)
    deck=1.89 if short else 1.54
    shell('Hull',0,(0,0,0),(.38,2.15,L-1.7,-.15,.3),(1.13,2.75,L,.04,.34),
          (deck,2.38 if short else 2.67,L-1.22,-.38,.35))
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
        count=6
        for j in range(count):
            z=(j-(count-1)/2)*(.89 if modern else .85)
            if short: z=(j//2-1)*1.39+(j%2-.5)*.625
            for label,m,r,offset,d in [('wheel',2,.41,0,.52),('rim',0,.334,.276,.056),('hub',1,.146,.32,.055)]:
                disc(f'{side} {label} {j+1}',m,(x+s*offset,.46 if short else .56,z),r*(.75 if short else 1),d,0)
        if short:
            for j in range(3):
                z=(j-1)*1.39
                shell(f'{side} bogie {j}',0,(s*1.69,0,z),(.48,.21,.39,0,.06),(.89,.25,1.05,0,.08),(1.12,.25,.53,0,.07))
                disc(f'{side} roller {j}',3,(s*1.76,.93,z),.136,.16,0)
            box(side+' flank',0,(s*1.28,1.5,-.34),.19,.39,2.58,.07)
            # Raised ivory star on the flat flank
            for j in range(5):
                a=j*math.tau/5
                def ray(t,r):
                    return (math.cos(t)*r,math.sin(t)*r)
                tri=[ray(a-.628,.069),ray(a,.164),ray(a+.628,.069)]
                piece(f'{side} star {j}',6,(s*1.378,1.5,-.36),[[(k,u,v) for u,v in reversed(tri)] for k in (-.009,.009)])
            disc(side+' badge',6,(s*1.378,1.5,-.36),.07,.016,0)
        for j in range(0 if short else 6):
            z=(j-2.5)*(L-.48)/6
            if modern:
                box(f'{side} skirt {j}',1 if j in (0,1,4) else 0,(s*1.77,1.06,z),.12,.83,(L-.62)/6,.025)
                box(f'{side} tab {j}',1,(s*1.84,1.34,z),.04,.064,.22)
            else:
                box(f'{side} bin {j}',0 if j%2 else 1,(x,1.455,z),.66,.26,1.035,.06)
                box(f'{side} latch {j}',3,(s*1.755,1.48,z),.04,.115,.1)
        box(side+' lamp frame',3,(x,1.414,L/2-.16),.32,.19,.23)
        box(side+' lamp',6,(x,1.42,L/2-.04),.21,.104,.04)
        box(side+' tail',7,(x,1.36,-L/2),.22,.09,.05)
    for j in range(8):
        box(f'Deck rib {j}',3,(0,deck+.01,-L/2+.42+.13*j),1.93,.055,.068)
    disc('Collar',4,(0,deck+.06,0),.95 if short else 1.13,.24,1,16)
    if modern:
        shell('Low crown',0,(0,0,0),(1.65,2.77,3.89,-.37,.29),(1.84,3.05,4.1,-.37,.32),
              (2.33,2.97,3.86,-.39,.29))
        for side in (-1,1):
            box(f'Cheek {side}',1 if side==1 else 0,(side*.895,2.064,1.589),1.04,.51,.34,.087)
            for j in range(4):
                box(f'Panel {side}.{j}',1 if j in (1,2) else 4,(side*1.515,2.077,j*.74-1.52),.15,.46,.707,.048)
        box('Rear basket',4,(0,2.025,-2.55),2.72,.46,.59,.18)
        for j in range(4):
            box(f'Pack {j}',1 if j%2 else 0,((j-1.5)*.62,2.22,-2.57),.59,.32,.49,.08)
        box('Roof block',4,(-.65,2.46,.62),.55,.28,.43,.045)
        box('Blue strip',5,(-.65,2.49,.84),.42,.11,.025)
        top=2.33
    else:
        levels=([(1.97,.94,1.16,0),(2.26,1.08,1.36,0),(2.7,.95,1.19,-.12),(2.84,.77,.92,-.18)]
                if short else [(1.61,1.11,1.31,0),(1.88,1.48,1.75,0),(2.21,1.39,1.56,-.09),
                               (2.48,1.08,1.23,-.12),(2.58,.78,.88,-.16)])
        piece('Rounded crown',0,(0,0,0),[[(w*math.cos(j*math.pi/8),y,z+l*math.sin(j*math.pi/8))
              for j in range(16)] for y,w,l,z in levels])
        top=levels[-1][0]
        if short:
            box('Canvas bundle',1,(0,2.42,-1.3),1.54,.43,.51,.15)
            for s in (-1,1):
                box(f'Tie {s}',4,(s*.47,2.42,-1.31),.083,.47,.53)
                disc(f'Front bulge {s}',0,(s*.63,1.91,1.53),.27,.18)
        else:
            for j in range(4):
                box(f'Stowage {j}',4 if j%2 else 1,((j-1.5)*.48,2,-1.56),.46,.45,.61,.084)
            disc('Raised cap',0,(.39,top+.205,-.28),.383,.34)
            disc('Band',5,(.39,top+.38,-.28),.354,.067)
            disc('Roof',1,(.39,top+.44,-.28),.37,.084)
            box('Front case',4,(0,2.41,1.46),.59,.39,.43,.075)
            box('Cover',1,(0,2.41,1.68),.48,.33,.04)
    for s in (-1,1):
        disc(f'Lid {s}',4,(s*.39,top+.032,-.28),.34,.09)
        if s==-1 or modern or short:
            disc(f'Cover {s}',1,(s*.39,top+.085,-.28),.295,.055)
    y,start,end=(2.04,1.6,5.83) if modern else ((2.38,1.24,3.58) if short else (2,1.54,5.14))
    box('Front shroud',4,(0,y,start),.75,.54,.62,.13)
    disc('Solid prop',0,(0,y,(start+end)/2),.077 if short else .099,end-start,2)
    disc('Cuff',3,(0,y,start+.37),.159,.27,2)
    if not short:
        disc('Solid tip',3,(0,y,end-.105),.123 if modern else .163,.26,2)
        disc('Band trim',1,(0,y,end-(1.76 if modern else .69)),.136,.5,2)
    doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(name=slug,nodes=list(range(len(nodes))))],
             meshes=meshes,nodes=nodes,materials=mats,bufferViews=views,accessors=acc,
             buffers=[dict(byteLength=len(buf),uri='data:application/octet-stream;base64,'+base64.b64encode(buf).decode())])
    path=Path(__file__).resolve().parents[2] / ('japan/ground' if modern else 'usa/tanks') / (slug+'.gltf')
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
    assert abs(min(pt[1] for pt in verts))<1e-6 and 3<dims[0]<4 and 2<dims[1]<4 and 6<dims[2]<11
    print(path.name,len(g['nodes']),tris,dims)

if __name__=='__main__':
    names=['m48-patton','m4-sherman','type90']
    for name in sys.argv[1:] or names:
        if name not in names: raise ValueError(name)
        build(name)
