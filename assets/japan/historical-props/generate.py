"""Build the stylized, sealed silhouettes in this directory. Python 3.9+."""
import base64
import collections
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parent
# Paint swatches in sRGB
PAINT = dict(k="303339", i="505a61", s="859394", w="834732", r="a6633b",
             b="633629", g="b69253", o="646944", a="c7d1cd", d="414633")

# Each outline is a series of painted cross sections in arbitrary art units.
# The offsets, gradients and proportions are fictional.
MODELS = {
    "type-89": ("八九式重擲弾筒", .64, True,
        "0,0,19,12,k 3,0,21,13,d 7,0,17,11,o 10,0,7,6,k 15,0,6,5,i 31,0,6,5,d 34,0,10,9,k 38,0,11,10,o 42,0,11,10,g 44,0,10,9,d 82,0,10,9,o 88,0,10,9,d 90,0,11,10,k 97,0,11,10,i 100,0,9,8,s"),
    "type-38": ("三八式歩兵銃", 1.3, False,
        "0,-6,3,6,k 2,-6,4,7,b 16,-4,3,5,w 24,-2,3,3,r 29,-1,3,4,w 35,-1,4,5,k 43,0,4,4,i 45,0,4,4,w 65,0,3,3,r 67,0,3,3,k 69,0,3,3,w 82,0,3,3,w 84,0,3,3,k 86,1,2,2,i 99,1,2,2,i 100,1,1,1,s"),
    "type-99-short": ("九九式短小銃", 1.05, False,
        "0,-5,3,5,i 3,-5,4,7,w 19,-4,4,7,b 27,-3,3,3,b 32,-2,4,4,w 37,-2,4,6,k 48,-1,4,5,i 50,-1,4,5,b 70,0,3,4,w 73,0,3,4,k 75,0,3,3,b 78,1,2,2,i 95,1,2,2,k 97,1,3,3,i 100,1,2,2,i"),
    "type-11-light": ("十一年式軽機関銃", 1.1, False,
        "0,-8,3,6,k 3,-8,4,7,w 14,-6,4,5,r 22,-3,3,3,b 26,-6,4,7,k 30,-7,4,9,w 34,-1,6,7,i 39,1,9,9,k 43,3,10,11,o 53,3,10,11,d 57,0,6,7,k 61,0,5,5,s 64,0,5,5,k 81,0,4,4,i 85,0,4,4,k 88,0,2,2,i 100,0,2,2,s"),
    "type-99-light": ("九九式軽機関銃", 1.15, False,
        "0,-7,4,6,i 2,-7,4,7,b 15,-4,3,5,w 21,-2,3,3,b 26,-7,4,9,k 31,-7,4,10,b 34,0,5,6,i 39,0,5,6,k 42,8,5,14,i 45,12,5,18,d 50,11,5,17,o 54,4,5,10,k 56,0,5,6,i 60,0,4,4,k 73,0,4,4,i 76,0,4,4,s 80,0,2,2,k 93,0,2,2,i 97,0,4,4,k 100,0,4,4,i"),
    "type-90": ("九〇式機関銃（航空用と仮定）", 1.2, False,
        "0,0,4,4,k 4,0,5,5,i 10,0,5,5,s 13,0,7,8,k 18,0,7,8,i 22,1,7,9,i 38,1,7,9,k 44,0,6,7,i 47,0,6,7,s 50,0,5,5,k 77,0,4,4,i 80,0,4,4,k 82,0,3,3,s 96,0,3,3,i 100,0,4,4,k"),
    "type-95": ("九五式軍刀", 1.0, False,
        "0,0,3,3,g 3,0,3,4,b 6,0,3,4,w 9,0,3,4,b 12,0,3,4,w 15,0,3,4,b 18,0,3,4,w 21,0,3,4,b 24,0,3,4,g 25,0,7,8,k 27,0,7,8,g 28,0,2,3,s 46,0,2,3,a 66,1,2,3,s 86,4,2,3,a 95,6,2,3,a 100,9,1,1,s"),
    "type-30": ("三十年式銃剣", .5, False,
        "0,0,4,5,i 4,0,5,6,k 7,0,4,5,w 22,0,4,5,r 26,0,4,5,b 27,-2,5,12,k 30,-2,5,12,i 32,0,2,5,s 41,0,2,5,i 44,0,2,4,a 84,0,2,4,s 94,1,1,3,a 100,3,1,1,s"),
    "murata-13": ("十三年式村田銃", 1.35, False,
        "0,-7,4,7,g 2,-7,4,7,w 13,-6,4,6,r 23,-2,3,3,w 28,-1,3,4,b 32,0,4,5,i 38,0,4,5,s 40,0,3,4,r 59,0,3,3,w 61,0,3,3,g 63,0,3,3,r 73,0,3,3,w 76,1,2,2,k 99,1,2,2,i 100,1,1,1,s"),
    "murata-18": ("十八年式村田銃", 1.3, False,
        "0,-5,3,5,k 3,-5,4,6,b 19,-4,4,6,w 26,-2,3,3,b 31,0,4,4,k 39,0,4,4,i 41,0,3,4,w 52,0,3,4,b 55,0,3,4,i 58,0,3,3,w 79,0,3,3,b 82,0,3,3,s 84,1,2,2,k 100,1,2,2,i"),
    "murata-22": ("二十二年式村田銃", 1.25, False,
        "0,-6,4,6,i 3,-6,4,7,b 10,-5,4,7,w 22,-2,3,3,b 27,-1,3,4,w 33,-1,4,5,k 42,-1,4,5,i 45,-1,4,5,b 65,-1,3,4,w 68,-1,3,4,i 70,-1,3,4,b 88,0,3,3,w 91,0,3,3,k 93,1,2,2,i 100,1,2,2,s"),
}


def build(name, length, vertical, outline):
    pos, colors, indices = [], [], []
    for n, item in enumerate(outline.split()):
        t, h, width, radius, key = item.split(",")
        rgb = bytes.fromhex(PAINT[key])
        for j in range(8):
            angle = (j + .5) * math.pi / 4
            x = int(width) * math.cos(angle)
            y = int(h) + int(radius) * math.sin(angle)
            xyz = (x, int(t), -y) if vertical else (x, y, int(t) - 50)
            pos.append(tuple(round(v * length / 100, 6) for v in xyz))
            shade = .88 + .12 * math.sin(angle)
            colors.extend([round(255 * shade * (c / 255) ** 2.2) for c in rgb] + [255])
            if n:
                a = 8 * (n - 1) + j
                b = 8 * (n - 1) + (j + 1) % 8
                indices.extend([a, b, b + 8, a, b + 8, a + 8])
    end = len(pos) - 8
    for j in range(1, 7):
        indices.extend([0, j + 1, j, end, end + j, end + j + 1])
    data = b"".join(struct.pack("<3f", *v) for v in pos) + bytes(colors)
    data += struct.pack(f"<{len(indices)}H", *indices)
    count = len(pos)
    low, high = ([f(axis) for axis in zip(*pos)] for f in (min, max))
    return dict(
        asset=dict(version="2.0", generator="Painted silhouettes"), scene=0,
        scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)],
        meshes=[dict(name=name, primitives=[dict(attributes=dict(POSITION=0, COLOR_0=1),
                                                 indices=2, material=0, mode=4)])],
        materials=[dict(name="matte", alphaMode="OPAQUE",
                        pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.91))],
        accessors=[dict(bufferView=0, componentType=5126, count=count, type="VEC3",
                        min=low, max=high),
                   dict(bufferView=1, componentType=5121, count=count, type="VEC4", normalized=True),
                   dict(bufferView=2, componentType=5123, count=len(indices), type="SCALAR")],
        bufferViews=[dict(buffer=0, byteOffset=o, byteLength=size, target=target)
                     for o, size, target in [(0, count*12, 34962), (count*12, count*4, 34962),
                                             (count*16, len(indices)*2, 34963)]],
        buffers=[dict(byteLength=len(data), uri="data:application/octet-stream;base64,"
                      + base64.b64encode(data).decode())])


def check(path):
    doc = json.loads(path.read_text())
    buf = doc["buffers"][0]
    raw = base64.b64decode(buf["uri"].split(",")[1], validate=True)
    assert len(raw) == buf["byteLength"]
    arrays = []
    for view, acc, fmt in zip(doc["bufferViews"], doc["accessors"], ["<3f", "4B", "<H"]):
        start = view["byteOffset"]
        assert start % 4 == 0 and start + view["byteLength"] <= len(raw)
        arr = list(struct.iter_unpack(fmt, raw[start:start + view["byteLength"]]))
        assert len(arr) == acc["count"]
        arrays.append(arr)
    pts, colors, idx = arrays
    assert len(set(pts)) == len(pts) == len(colors) and all(c[3] == 255 for c in colors)
    assert all(math.isfinite(v) for p in pts for v in p)
    for key, f in [("min", min), ("max", max)]:
        for axis, bound in zip(zip(*pts), doc["accessors"][0][key]):
            assert abs(f(axis) - bound) < 1e-6
    edges = collections.Counter()
    for i in range(0, len(idx), 3):
        a, b, c = [v[0] for v in idx[i:i + 3]]
        assert max(a, b, c) < len(pts)
        u, v = [[x - y for x, y in zip(pts[k], pts[a])] for k in (b, c)]
        assert any(abs(u[j]*v[j-1] - v[j]*u[j-1]) > 1e-12 for j in range(3))
        edges.update([(a,b), (b,c), (c,a)])
    assert all(n == edges[b,a] == 1 for (a,b), n in edges.items())
    assert len(pts) - len(edges)//2 + len(idx)//3 == 2
    return len(idx)//3


if __name__ == "__main__":
    blender = "bpy" in sys.modules
    for name, (label, length, vertical, outline) in MODELS.items():
        path = ROOT / (name + ".gltf")
        model = build(name, length, vertical, outline)
        if not blender and "--check" not in sys.argv:
            path.write_text(json.dumps(model, separators=(",", ":")) + "\n")
        assert json.loads(path.read_text()) == model
        tris = check(path)
        if blender:
            import bpy
            import bmesh
            bpy.ops.wm.read_factory_settings(use_empty=True)
            assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
            obj, = bpy.context.scene.objects
            assert obj.type == "MESH" and len(obj.data.polygons) == tris
            assert len(obj.data.color_attributes) and not obj.data.validate()
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
            assert bm.calc_volume(signed=True) > 0
            bm.free()
        print("PASS", name, tris, blender)

