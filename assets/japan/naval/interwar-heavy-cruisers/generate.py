"""Original static cruiser miniatures. Run with Python 3."""
from pathlib import Path
import json, struct, base64

root = Path(__file__).resolve().parent
# Game length, beam, bridge centre/width/height, funnels, relief pattern
profiles = {
    'furutaka': (185,17,32,8,12, [(12,9,15,6),(-8,7,12,2)], 'early'),
    'aoba': (185,18,29,11,15, [(11,8,15,4),(-5,8,14,4)], 'early'),
    'myoko': (200,20,28,11,16, [(9,12,16,7),(-12,9,14,3)], 'long'),
    'takao': (205,21,27,15,20, [(7,12,17,6),(-13,9,14,3)], 'long'),
    'mogami-heavy': (200,20,26,10,13, [(4,16,16,8)], 'compact'),
    'tone': (200,20,13,12,16, [(-5,14,16,7)], 'open'),
}
colors = dict(slate=[.16,.21,.25], oxide=[.31,.067,.046], coal=[.034,.046,.059],
              teak=[.36,.208,.125], mist=[.32,.39,.435], glass=[.038,.12,.154],
              linen=[.69,.64,.51], rim=[.22,.28,.33])


def build(key):
    length,beam,z,w,h,stacks,layout = profiles[key]
    data = bytearray()
    nodes = [dict(name=key+'-class', children=[])]
    meshes, views, accessors = [], [], []
    groups = {}

    def accessor(values, index=False):
        while len(data)%4:
            data.append(0)
        start = len(data)
        for v in values:
            data.extend(struct.pack('<H' if index else '<3f', *v))
        views.append(dict(buffer=0, byteOffset=start, byteLength=len(data)-start,
                          target=34963 if index else 34962))
        acc = dict(bufferView=len(views)-1, componentType=5123 if index else 5126,
                   count=len(values), type='SCALAR' if index else 'VEC3')
        if not index:
            xyz = list(struct.iter_unpack('<3f', data[start:]))
            acc.update(min=list(map(min,zip(*xyz))),max=list(map(max,zip(*xyz))))
        accessors.append(acc)
        return len(accessors)-1

    def face(mat,*points):
        vertices,indices = groups.setdefault(mat,({},[]))
        ids = [vertices.setdefault(p,len(vertices)) for p in points]
        for i in range(2,len(ids)):
            indices.extend([(ids[0],),(ids[i-1],),(ids[i],)])

    def band(a,b,m):
        for i in range(len(a)):
            face(m,a[i-1],b[i-1],b[i],a[i])

    def finish(name):
        parts = []
        for m,(verts,ids) in groups.items():
            parts.append(dict(attributes=dict(POSITION=accessor(verts)),
                              indices=accessor(ids,True),material=list(colors).index(m)))
        nodes[0]['children'].append(len(nodes))
        nodes.append(dict(name=name,mesh=len(meshes)))
        meshes.append(dict(name=name,primitives=parts))
        groups.clear()

    sections = [(-.5,.24,4),(-.46,.59,4),(-.33,.87,4),(-.18,1,4.7),
                (.14,1,5),(.31,.82,5),(.41,.5,5.9),(.48,.15,7),(.5,.016,7.5)]
    for y,k,s,m in [(-6,.48,.85,None),(-3,.86,.95,'oxide'),
                    (-.5,.96,.98,'oxide'),(.55,.97,.985,'coal'),(None,1,1,'slate')]:
        right = [(beam*b*k/2, y if y is not None else t, length*u*s) for u,b,t in sections]
        ring = right+[(-x,a,b) for x,a,b in reversed(right)]
        if m:
            band(prev,ring,m)
        else:
            face('oxide',*ring)
        prev = ring
    for i in range(1,len(right)):
        face('teak',ring[i-1],ring[-i],ring[-i-1],ring[i])
    finish('hull-and-deck')

    def block(mat,c,y,width,depth,height,x=0,taper=1,rake=0,shift=0):
        outline = [(1,-.62),(1,.62),(.64,1),(-.64,1),(-1,.62),(-1,-.62),(-.64,-1),(.64,-1)]
        a = [(x+i*width/2,y,c+j*depth/2) for i,j in outline]
        b = [(x+shift+i*width*taper/2,y+height,c+rake+j*depth*taper/2) for i,j in outline]
        face(mat,*a)
        band(a,b,mat)
        face(mat,*reversed(b))

    block('rim',0,3.7,beam*.72,2*z+16,3.3)
    for side in [-1,1]:
        for i in range(3):
            block('slate',8-i*10,4,3.5,7,3.5,side*beam*.37,.86)
            block('linen',7-i*10,7.45,2,6,1,side*beam*.37,.72)
    finish('central-deckhouse')
    block('slate',z,6.9,w,15,h*.6,taper=.72,rake=-1)
    for level in range(3):
        base = 7+h*(.47+.17*level)
        span = w*(1.12-level*.13)
        block('mist',z,base,span,12-level*2,h*.13,taper=.91)
        block('glass',z,base+h*.13,span*.89,11-level*2,h*.05)
    block('rim',z,7+h*.98,w*.85,8,.65)
    block('mist',z,7+h*.98+.63,4,4,2,taper=.8)
    finish('terraced-bridge')
    for c,d,t,r in stacks:
        block('rim',c,7,7,d,t-2,taper=.85,rake=-r)
        block('coal',c-r,7+t-2,6,d*.86,2)
    finish('raked-funnels')

    def mast(c,base,top):
        for side in [-1,1]:
            block('rim',c,base,1,1,top-base-4,side*3,.65,-2,-side*2.5)
        block('slate',c-2,top-5,1,1,7,taper=.55)
        for j in range(2):
            block('coal',c-2,top-4+j*3,11-j*4,.8,.48)
    mast(z-6,7,h+17)
    stern = -z-2 if layout!='open' else -28
    block('slate',stern,3.7,9,12,7,taper=.8)
    block('mist',stern,10.7,10,9,1)
    mast(stern,11.7,25 if key!='aoba' else 30)
    finish('mast-silhouettes')
    if layout=='open':
        block('rim',-57,3.8,14,48,1)
        for side in [-1,1]:
            block('linen',-57,4.8,.45,40,.12,side*4)
        finish('aft-platform')
    marks = {'early': [(61,5),(48,8),(-60,4)],
             'long': [(72,5),(59,8.5),(45,5),(-51,7.5),(-65,4)],
             'compact': [(71,5),(58,5),(45,8.5),(-47,7.5),(-61,4)],
             'open': [(70,5),(57,8.5),(44,5),(31,5)]}
    for c,b in marks[layout]:
        block('slate',c,3.8,7,7,b-3.5)
        block('mist',c,b+.3,8,9,3.4,taper=.78)
        block('rim',c+(7 if c>0 else -7),b+1.7,2,8,.95)
    for side in [-1,1]:
        for c in [-.40,.412]:
            block('rim',length*c,3.9 if c<0 else 5.55,1.6,3,1.1,side*2)
    finish('fixed-deck-relief')
    materials = [dict(name=m,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],
                 metallicFactor=0,roughnessFactor=.92)) for m,rgb in colors.items()]
    uri = 'data:application/octet-stream;base64,'+base64.b64encode(data).decode()
    return dict(asset=dict(version='2.0',generator='Interwar cruiser miniatures'),
                scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=meshes,
                materials=materials,buffers=[dict(byteLength=len(data),uri=uri)],
                bufferViews=views,accessors=accessors)


if __name__ == '__main__':
    for key in profiles:
        (root/(key+'-class.gltf')).write_text(json.dumps(build(key),separators=(',',':'))+'\n')
