import bpy, base64, json, struct, math, hashlib
from pathlib import Path

root = Path(__file__).resolve().parent
report = ['# Import checks · Blender '+bpy.app.version_string,
          '', 'Asset | Meshes | Triangles | SHA-256','---|---:|---:|---']
files = sorted(root.glob('*.gltf'))
assert len(files)==9
for f in files:
    doc = json.loads(f.read_bytes())
    assert doc['asset']['version']=='2.0' and 'images' not in doc
    b, = doc['buffers']
    prefix,data = b['uri'].split(',')
    assert prefix=='data:application/octet-stream;base64'
    raw = base64.b64decode(data,validate=True)
    assert len(raw)==b['byteLength']
    def rows(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        off = v['byteOffset']
        assert off%4==0 and off+v['byteLength']<=len(raw)
        fmt = {(5126,'VEC3'):'<3f',(5123,'SCALAR'):'<H'}[a['componentType'],a['type']]
        values = list(struct.iter_unpack(fmt,raw[off:off+v['byteLength']]))
        assert len(values)==a['count']
        if 'min' in a:
            assert a['min']==list(map(min,zip(*values))) and a['max']==list(map(max,zip(*values)))
        return values
    triangles = 0
    for m in doc['meshes']:
        for p in m['primitives']:
            pos = rows(p['attributes']['POSITION'])
            normals = rows(p['attributes']['NORMAL'])
            assert len(pos)==len(normals) and all(math.isfinite(x) for v in pos for x in v)
            assert all(abs(math.hypot(*n)-1)<1e-5 for n in normals)
            indices = rows(p['indices'])
            assert len(indices)%3==0 and max(indices)[0]<len(pos)
            triangles += len(indices)//3
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(f))=={'FINISHED'}
    meshes = [o.data for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(meshes)==len(doc['meshes'])==6
    assert sum(len(m.polygons) for m in meshes)==triangles
    assert all(p.area>1e-7 for m in meshes for p in m.polygons)
    assert all(not m.validate() for m in meshes)
    report.append(f'[{f.name}]({f.name}) | {len(meshes)} | {triangles} | '+hashlib.sha256(f.read_bytes()).hexdigest())
(root/'validation.md').write_text('\n'.join(report)+'\n')
