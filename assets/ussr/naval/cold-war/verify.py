import bpy, json, struct, base64, hashlib, math
from pathlib import Path

root=Path(__file__).resolve().parent
report={}
for path in sorted(root.glob('*.gltf')):
    doc=json.loads(path.read_bytes())
    assert doc['asset']['version']=='2.0' and len(doc['buffers'])==1
    buf=doc['buffers'][0]
    prefix,raw=buf['uri'].split(',')
    data=base64.b64decode(raw,validate=True)
    assert prefix=='data:application/octet-stream;base64' and len(data)==buf['byteLength']
    assert doc['nodes'][0]['name']==path.stem and 'images' not in doc
    def read(i,fmt):
        a=doc['accessors'][i]
        v=doc['bufferViews'][a['bufferView']]
        o,n=v['byteOffset'],v['byteLength']
        assert o%4==0 and o+n<=len(data) and a['count']*struct.calcsize(fmt)==n
        rows=list(struct.iter_unpack(fmt,data[o:o+n]))
        for f,k in [(min,'min'),(max,'max')]:
            assert all(math.isclose(f(col),r,rel_tol=1e-6) for col,r in zip(zip(*rows),a[k]))
        return rows
    count=0
    for p in doc['meshes'][0]['primitives']:
        vertices=read(p['attributes']['POSITION'],'<3f')
        ids=read(p['indices'],'<H')
        assert max(ids)[0]<len(vertices) and len(ids)%3==0
        count+=len(ids)//3
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(path))=={'FINISHED'}
    obj,=bpy.context.scene.objects
    assert len(obj.data.polygons)==count and min(p.area for p in obj.data.polygons)>0
    assert min(v.co.z for v in obj.data.vertices)<0<max(v.co.z for v in obj.data.vertices)
    report[path.name]=dict(triangles=count,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
assert len(report)==(root/'catalog.md').read_text().count('.gltf)')
(root/'validation.json').write_text(json.dumps(dict(blender=bpy.app.version_string,passed=len(report),files=report),indent=2)+'\n')
print('Validated',len(report))

