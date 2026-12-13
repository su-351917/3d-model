"""Run with Python 3 to rebuild the seven standalone game assets."""
import base64
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Artistic game proportions, in scene units
styles = {
    'kongo-class-fast': (220, 30, 6, 7, 23, [-9, 6]),
    'fuso-class': (210, 32, 7, 10, 25, [10]),
    'ise-class': (215, 32, 7, 8, 24, [7]),
    'ise-class-aviation': (215, 32, 7, 8, 24, [7]),
    'nagato-class': (225, 34, 8, 8, 21, [-1]),
    'yamato-1945': (260, 40, 9, 6, 16, [-5]),
    'musashi-1944': (260, 40, 9, 6, 16, [-5]),
}
palette = dict(bottom='833e36', stripe='282e36', hull='535f69',
               steel='737f87', edge='99a3a7', deck='bc976e',
               glass='203845', chalk='e5dfc7', gold='d8a649')


def build(name):
    length, beam, deck, levels, bridge, stacks = styles[name]
    wide = beam == 40
    dark = name == 'musashi-1944'
    hybrid = name.endswith('aviation')
    colors = dict(palette)
    if dark:
        colors.update(deck='77675a', steel='687581')
    points, lookup = [], {}
    groups = {key: [] for key in colors}

    def face(color, polygon):
        ids = []
        for p in polygon:
            p = tuple(round(c, 4) for c in p)
            if p not in lookup:
                lookup[p] = len(points)
                points.append(p)
            ids.append(lookup[p])
        for i in range(2, len(ids)):
            groups[color].extend((ids[0], ids[i-1], ids[i]))

    # Rings run from stern along starboard toward bow, then back along port.
    def loft(rings, sides, top):
        face(sides[0], rings[0])
        for a, b, color in zip(rings, rings[1:], sides):
            for i in range(len(a)):
                face(color, [a[i-1], b[i-1], b[i], a[i]])
        face(top, rings[-1][::-1])

    def block(color, z, y, w, h, d, x=0, taper=1, rake=0, cap=None, cut=.28):
        profile = [(-1+cut,-1), (1-cut,-1), (1,-.76), (1,.76),
                   (1-cut,1), (-1+cut,1), (-1,.76), (-1,-.76)]
        loft([[(x+u*w*s/2, y+j*h, z+v*d*s/2+j*rake) for u,v in profile]
              for j,s in enumerate((1,taper))], [color], cap or color)

    outline = [(-1,.13),(-.97,.38),(-.85,.68),(-.61,.91),(-.34,1),
               (.32,1),(.58,.89),(.76,.68),(.9,.36),(1,.022)]
    rings = []
    for y, sx, sz in [(-deck-2,.53,.83),(-4,.91,.95),(-.5,1,.98),
                      (.65,1,.985),(deck-.52,.975,.998),(deck,.98,1)]:
        rings.append([(sign*sx*b*beam/2, y, sz*t*length/2)
                      for sign in (1,-1) for t,b in outline[::sign]])
    loft(rings, ['bottom','bottom','stripe','hull','steel'], 'deck')
    block('gold', length/2-.4, deck-1.8, 1.45, 1.6, .8, taper=.78)
    for side in (-1,1):
        for i in range(-5,6):
            block('glass', i*5, deck-2.3, .32, .65, 1.15, side*beam*.49)
        for t in (.76,.83,-.84):
            block('steel', length*t/2, deck, 1.8, 1, 3, side*beam*.14, cap='edge')

    block('steel', -3, deck, beam*.67, 3, 80, taper=.91)
    floor = deck+3
    # Stepped forward tower, alternating light ledges and dark windows
    step = 4.25 if wide else 3.65
    for i in range(levels):
        w = (17 if wide else 14)-i*.72
        if name.startswith('nagato'):
            w += 3*math.sin(i*.55)
        z = bridge + (i*.54 if levels==10 else 0)
        y = floor+i*step
        block('steel', z, y, w*.8, step, w*.94, taper=.9)
        over = (4 if dark else 1) if i == levels-2 else i%2*2
        block('glass' if i>=levels-3 else 'hull', z+.5, y+step-1.48,
              w+over, .96, w)
        block('edge', z+.5, y+step-.52, w+over+1, .52, w+1)
    y += step
    block('steel', z, y, 8, 3, 6, taper=.72, cap='edge')
    block('hull', z, y+3, .96, 7, .96)
    block('steel', z, y+6, 12 if not dark else 8, .62, .74)
    for z in stacks:
        w = 13 if wide else 8
        rake = -5 if wide else -2
        block('steel', z, floor, w, 16, 12, rake=rake, taper=.87)
        block('stripe', z+rake, floor+16, w*.91, 3, 11)
    aft = -34 if name.startswith('ise') else (-18 if levels==10 else -25)
    block('steel', aft, floor, 10, 10, 9, taper=.76)
    block('edge', aft, floor+10, 12, 1, 9)
    block('hull', aft, floor+11, 2, 14, 2, taper=.49)
    for dy in (17,22):
        block('steel', aft, floor+dy, 18 if dy==17 else 11, .62, .9)

    for side in (-1,1):
        for pos in (-19, 0, 18):
            x = side*beam*.38
            block('hull', pos, deck, 4, 3, 12, x, cap='edge')
            block('chalk', pos, floor, 2.7, 1, 8, x, taper=.65, cut=.65)
        if wide:
            for i in range(4 if dark else 7):
                block('steel', -30+i*(17 if dark else 9), floor, 5,
                      2 if dark else 3.5, 5, side*10, taper=.78, cap='edge')

    # Fixed chunky deck silhouettes baked into the hull mesh
    def detail(z, base, raised, sign):
        w = 16 if wide else 12
        h = 6 if raised else 1.5
        block('hull', z, base, w, h, w)
        block('steel', z, base+h, w, 5, w+1, taper=.85, cap='edge')
        for x in ((-4,0,4) if wide else (-2,2)):
            block('hull', z+sign*w*.81, base+h+2.8, 1.42, 1.42, w, x)
    detail(length*.32, deck, False, 1)
    detail(length*.224, deck, True, 1)
    if name.startswith('fuso'):
        detail(-4, floor, False, -1)
        detail(-32, floor, False, -1)
    if name.startswith('ise'):
        detail(-7, floor, False, -1)
        detail(-21, floor, True, -1)
    if hybrid:
        block('hull', -67, deck, 24, 8, 57, taper=1.1)
        block('edge', -68, deck+8, 31, 1, 62, cap='steel')
        for x in (-12,12):
            block('chalk', -68, deck+9, .6, .09, 46, x)
        for z in (-88,-78,-68,-58,-48):
            block('chalk', z, deck+9, .75, .09, 5)
    else:
        detail(-length*.33, deck, False, -1)
        if not wide:
            detail(-length*(.19 if name.startswith('kongo') else .239), deck, True, -1)

    buf, views, acc, mats, parts = bytearray(), [], [], [], []

    def append(raw, count, vector):
        idx = len(views)
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(raw),
                          target=34962 if vector else 34963))
        buf.extend(raw)
        buf.extend(bytes(-len(buf)%4))
        acc.append(dict(bufferView=idx, count=count, componentType=5126 if vector else 5123,
                        type='VEC3' if vector else 'SCALAR'))
        return idx

    append(b''.join(struct.pack('<3f', *p) for p in points), len(points), True)
    floats = list(struct.iter_unpack('<3f', buf))
    acc[0].update(min=list(map(min,zip(*floats))), max=list(map(max,zip(*floats))))
    for key, ids in groups.items():
        if not ids:
            continue
        rgb = [round((v/255)**2.2, 5) for v in bytes.fromhex(colors[key])]
        parts.append(dict(attributes={'POSITION':0}, material=len(mats),
                          indices=append(struct.pack(f'<{len(ids)}H', *ids), len(ids), False)))
        mats.append(dict(name=key, pbrMetallicRoughness=dict(
            baseColorFactor=rgb+[1], metallicFactor=0, roughnessFactor=.94)))
    uri = 'data:application/octet-stream;base64,' + base64.b64encode(buf).decode()
    data = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])],
                nodes=[dict(mesh=0,name=name)], meshes=[dict(name=name, primitives=parts)],
                materials=mats, buffers=[dict(uri=uri,byteLength=len(buf))],
                bufferViews=views, accessors=acc)
    (ROOT/(name+'.gltf')).write_text(json.dumps(data, separators=(',',':'))+'\n')


if __name__ == '__main__':
    for slug in styles:
        build(slug)

