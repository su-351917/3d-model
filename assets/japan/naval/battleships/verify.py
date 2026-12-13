"""blender -b -t 1 --factory-startup --python-exit-code 1 -P verify.py"""
import base64
import bpy
import hashlib
import json
import math
import struct
from pathlib import Path

root = Path(__file__).resolve().parent
records = []
for path in sorted(root.glob('*.gltf')):
    doc = json.loads(path.read_bytes())
    assert doc['asset']['version'] == '2.0' and 'images' not in doc
    assert len(doc['buffers']) == len(doc['meshes']) == len(doc['nodes']) == 1
    assert doc['nodes'][0]['name'] == path.stem
    buf, = doc['buffers']
    prefix, data = buf['uri'].split(',')
    assert prefix == 'data:application/octet-stream;base64'
    raw = base64.b64decode(data, validate=True)
    assert len(raw) == buf['byteLength']

    def unpack(i, fmt, kind, code):
        a = doc['accessors'][i]
        assert (a['type'], a['componentType']) == (kind, code)
        v = doc['bufferViews'][a['bufferView']]
        start, size = v['byteOffset'], v['byteLength']
        assert start%4 == 0 and size == a['count']*struct.calcsize(fmt)
        assert v['buffer'] == 0 and start+size <= len(raw)
        return list(struct.iter_unpack(fmt, raw[start:start+size]))

    pts = unpack(0, '<3f', 'VEC3', 5126)
    assert all(math.isfinite(x) for p in pts for x in p)
    a = doc['accessors'][0]
    assert a['min'] == list(map(min,zip(*pts)))
    assert a['max'] == list(map(max,zip(*pts)))
    assert a['min'][1] < 0 < a['max'][1] and a['min'][2] == -a['max'][2]
    count = 0
    for part in doc['meshes'][0]['primitives']:
        assert part['attributes'] == {'POSITION': 0}
        assert part['material'] < len(doc['materials'])
        ids = unpack(part['indices'], '<H', 'SCALAR', 5123)
        assert len(ids)%3 == 0 and max(ids)[0] < len(pts)
        count += len(ids)//3
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {'FINISHED'}
    obj, = bpy.context.scene.objects
    assert obj.type == 'MESH' and len(obj.data.polygons) == count
    assert all(p.area > 1e-7 for p in obj.data.polygons)
    records.append(dict(file=path.name, triangles=count,
                        game_xyz=[round(y-x,2) for x,y in zip(a['min'],a['max'])],
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
assert len(records) == 7
(root/'validation.json').write_text(json.dumps(dict(
    blender=bpy.app.version_string, passed=records), indent=2)+'\n')
print('PASS', len(records))

