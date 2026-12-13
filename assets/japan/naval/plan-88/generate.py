"""Original static fleet miniatures. Run with Python 3."""
import base64
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Game length, breadth, freeboard, bridge tiers, funnel profile
ships = {
    'nagato': (210, 30, 8, 5, [(6, 19), (-10, 16)]),
    'kaga': (230, 32, 9, 4, [(1, 21)]),
    'amagi': (250, 30, 8, 3, [(5, 17), (-7, 17)]),
    'kii': (250, 34, 10, 5, [(0, 20)]),
    'number-13': (270, 36, 10, 6, [(4, 21), (-7, 18)]),
    'sendai': (160, 15, 5, 3, [(9, 14), (1, 13), (-7, 13), (-15, 12)]),
    'kamikaze': (100, 10, 3, 2, [(8, 10), (-7, 9)]),
    'ataka': (68, 11, 2, 2, [(0, 7)]),
    'seta': (55, 8, 1.5, 1, [(-7, 5)]),
    'jingei': (125, 17, 6, 3, [(-9, 12)]),
    'kamoi': (150, 21, 5, 2, [(-25, 10)]),
    'minesweeper-1': (75, 9, 3, 1, [(5, 8), (-7, 8)]),
    'shokaku-plan': (175, 21, 7, 1, []),
    'submarine-plan': (77, 8, 2, 0, []),
    'minelayer-plan': (100, 14, 4, 2, [(0, 10)]),
    'repair-ship-plan': (160, 23, 7, 3, [(-4, 13)]),
    'large-cruiser-plan': (185, 18, 6, 3, [(6, 15), (-6, 14)]),
    'medium-destroyer-plan': (85, 9, 3, 1, [(6, 9), (-10, 7)]),
}
palette = dict(oxide=(.25,.054,.036), stripe=(.041,.051,.065), slate=(.15,.19,.23),
               mist=(.29,.34,.39), teak=(.46,.31,.17), glass=(.033,.09,.12),
               canvas=(.72,.68,.54), ochre=(.68,.37,.09))


def build(name):
    length, beam, deck, tiers, stacks = ships[name]
    scale = beam / 30
    parts = {}
    sub = name == 'submarine-plan'
    heavy = name in ('nagato', 'kaga', 'amagi', 'kii', 'number-13')
    river = name in ('ataka', 'seta')
    depth = beam * (.68 if sub else .14 if river else .3)

    def loft(section, color, outline, levels):
        vertices, indices = parts.setdefault(section, {}).setdefault(color, ([], []))
        n = len(outline)
        first = len(vertices)
        for i, (y, w, l, z, x) in enumerate(levels):
            start = len(vertices)
            vertices.extend((x + a*w, y, z + b*l) for a, b in outline)
            if i:
                for j in range(n):
                    a, b = start+j, start+(j+1)%n
                    indices.extend((a-n, a, b, a-n, b, b-n))
        for i in range(1, n-1):
            indices.extend((first, first+i, first+i+1, start, start+i+1, start+i))

    def block(section, color, z, y, w, l, h, taper=1, rake=0, x=0):
        shape = [(1,.7),(.65,1),(-.65,1),(-1,.7),(-1,-.7),(-.65,-1),(.65,-1),(1,-.7)]
        loft(section, color, shape, [(y,w/2,l/2,z,x),(y+h,w*taper/2,l*taper/2,z+rake,x)])

    side = [(.36,-.98),(.74,-.83),(.96,-.56),(1,-.28),(1,.29),(.92,.54),(.66,.76),(.33,.91)]
    if sub:
        side = [(.29,-.93),(.78,-.65),(1,-.34),(1,.42),(.7,.8),(.3,.96)]
    shape = side + [(0,1)] + [(-x,z) for x,z in reversed(side)] + [(0,-1)]

    def shell(color, *rings):
        loft('hull', color, shape, [(y,w*beam/2,l*length/2,0,0) for y,w,l in rings])

    shell('oxide', (-depth,.42,.78), (-depth*.56,.86,.94), (-.2*scale,.96,.975))
    shell('stripe', (-.2*scale,.96,.975), (.65*scale,.97,.98))
    shell('slate', (.65*scale,.97,.98), (deck-.25*scale,1,1))
    shell('mist' if sub else 'teak', (deck-.25*scale,1,1), (deck,.99,.998))
    if sub:
        block('sail','slate',1,deck,3,10,4,.7)
        block('sail','stripe',1,deck+4,2.3,7,.5)
        block('sail','mist',2,deck+4.5,.32,.32,2)
    elif name == 'shokaku-plan':
        for z in [-66,-44,0,44,66]:
            block('gallery','mist',z,deck,13,14,5)
        block('flight-deck','slate',0,deck+5,24,170,1)
        block('flight-deck','teak',0,deck+6,23,168,.25)
        for x in [-8,8]:
            block('flight-deck','canvas',0,deck+6.25,.35,151,.06,x=x)
        block('gallery','mist',18,deck+6.25,3,12,4,.8,x=10)
    else:
        center = length * (.14 if river else .18)
        step = 3.15*scale
        for i in range(tiers):
            w = (.58 - i*.055)*beam
            base = deck+i*step
            block('bridge','mist',center,base,w,w*.92,.78*step,.83)
            block('bridge','glass',center,base+.78*step,w*.85,w*.76,.15*step)
            block('bridge','slate',center,base+.93*step,w*1.16,w,.07*step)
        for z,h in stacks:
            wide = beam * (.33 if heavy and len(stacks)==1 else .22)
            rake = -h * (.32 if name in ('amagi','kii','kamikaze') else .08)
            block('funnels','slate',length*z/100,deck,wide,wide*1.23,h,.9,rake)
            block('funnels','stripe',length*z/100+rake,deck+h,wide,wide*1.23,step*.65)
        extra = name in ('kaga','amagi','kii')
        spars = [(center,12*scale,deck+tiers*step)]
        if not river:
            spars.append((-length*(.13 if extra else .205),17*scale,deck))
        for z,h,y in spars:
            block('spars','slate',z,y,scale,scale,h,.55)
            block('spars','mist',z,y+h*.75,beam*.47,scale,scale*.7)
        if heavy or 'cruiser' in name or name in ('sendai','kamikaze'):
            positions = [.34,.26,-.26,-.35] if heavy else [.32,-.31]
            if extra:
                positions.append(-.175)
            for p in positions:
                z, w = p*length, beam*.37
                h = w * (.68 if abs(p)==.26 else .39)
                block('deck-relief','slate',z,deck,w,w,h,.84)
                block('deck-relief','mist',z+(.67 if p>0 else -.67)*w,deck+h*.74,w*.34,w*1.3,w*.13)
        if river or name in ('jingei','kamoi','repair-ship-plan','minelayer-plan'):
            for z in ([-.29,.29] if river else [-.33,-.17,.32]):
                block('houses','mist',length*z,deck,beam*.61,length*.117,step*1.4)
                block('houses','canvas',length*z,deck+step*1.4,beam*.68,length*.13,.24)
            if name == 'kamoi':
                block('walkway','slate',0,deck+step*1.55,2,length*.73,.55)
            if name in ('repair-ship-plan','jingei'):
                for z in [-.24,.26]:
                    block('derricks','ochre',z*length,deck,1,1,16,.65)
                    block('derricks','ochre',z*length,deck+12,1,1,3,.65,10)
        for sign in [-1,1]:
            x = sign*beam*.35
            for z in [-.07,.065]:
                block('boats','mist',z*length,deck,beam*.14,beam*.38,scale*1.3,1.2,x=x)
                block('boats','canvas',z*length,deck+scale*1.3,beam*.15,beam*.4,scale*.65,.8,x=x)
    export(name, parts)


def export(name, parts):
    data = bytearray()
    views, accessors, nodes, meshes = [], [], [{'name':name,'children':[]}], []

    def put(rows, position):
        while len(data)%4:
            data.append(0)
        offset = len(data)
        if position:
            for row in rows:
                data.extend(struct.pack('<3f', *row))
        else:
            data.extend(struct.pack('<%dH' % len(rows), *rows))
        views.append(dict(buffer=0, byteOffset=offset, byteLength=len(data)-offset,
                          target=34962 if position else 34963))
        entry = dict(bufferView=len(views)-1, componentType=5126 if position else 5123,
                     count=len(rows), type='VEC3' if position else 'SCALAR')
        if position:
            values = list(struct.iter_unpack('<3f', data[offset:]))
            entry.update(min=list(map(min, zip(*values))), max=list(map(max, zip(*values))))
        accessors.append(entry)
        return len(accessors)-1

    for section, groups in parts.items():
        primitives = []
        for color, (v, f) in groups.items():
            primitives.append(dict(attributes={'POSITION':put(v, True)}, indices=put(f, False),
                                   material=list(palette).index(color)))
        nodes[0]['children'].append(len(nodes))
        nodes.append(dict(name=section, mesh=len(meshes)))
        meshes.append(dict(name=section, primitives=primitives))
    materials = [dict(name=k, pbrMetallicRoughness=dict(baseColorFactor=[*v,1],
                 roughnessFactor=.94, metallicFactor=0)) for k,v in palette.items()]
    uri = 'data:application/octet-stream;base64,' + base64.b64encode(data).decode()
    result = dict(asset=dict(version='2.0',generator='plan-88'), scene=0, scenes=[dict(nodes=[0])],
                  nodes=nodes, meshes=meshes, materials=materials, accessors=accessors,
                  bufferViews=views, buffers=[dict(byteLength=len(data),uri=uri)])
    (ROOT/(name+'.gltf')).write_text(json.dumps(result,separators=(',',':'))+'\n')


if __name__ == '__main__':
    for key in ships:
        build(key)
