"""blender -b -t 1 --factory-startup --python-exit-code 1 -P verify.py"""
import bpy, json, base64, struct, math, hashlib
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parent
report = ['# 重巡洋艦の検証', '', 'Blender '+bpy.app.version_string+' / headless', '',
          '埋込バッファ長・範囲・整列、頂点の有限性と境界、索引、三角形面積、材質参照、読み込み後の面数と方向を検査。','',
          '| ファイル | 三角形 | メッシュ | SHA-256 |','|---|---:|---:|---|']
files = sorted(root.glob('*.gltf'))
assert len(files)==6
for file in files:
    g = json.loads(file.read_bytes())
    assert g['asset']['version']=='2.0' and len(g['buffers'])==1 and 'images' not in g
    buffer = g['buffers'][0]
    prefix,b64 = buffer['uri'].split(',')
    data = base64.b64decode(b64,validate=True)
    assert prefix=='data:application/octet-stream;base64' and len(data)==buffer['byteLength']

    def read(i,idx):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        start,n = v['byteOffset'],v['byteLength']
        assert start%4==0 and start+n<=len(data) and v['buffer']==0
        assert (a['componentType'],a['type'])==((5123,'SCALAR') if idx else (5126,'VEC3'))
        values = list(struct.iter_unpack('<H' if idx else '<3f',data[start:start+n]))
        assert len(values)==a['count']
        if idx:
            return [u for u, in values]
        assert all(math.isfinite(x) for row in values for x in row)
        assert list(map(min,zip(*values)))==a['min'] and list(map(max,zip(*values)))==a['max']
        return list(map(Vector,values))

    count = 0
    for m in g['meshes']:
        for p in m['primitives']:
            assert 0<=p['material']<len(g['materials'])
            points = read(p['attributes']['POSITION'],False)
            indices = read(p['indices'],True)
            assert len(indices)%3==0 and max(indices)<len(points)
            for i in range(0,len(indices),3):
                a,b,c = (points[j] for j in indices[i:i+3])
                assert (b-a).cross(c-a).length>1e-6
                count += 1
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(file))=={'FINISHED'}
    objects = [o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(objects)==len(g['meshes'])
    print(count, [(o.name,len(o.data.polygons)) for o in objects])
    assert sum(len(o.data.polygons) for o in objects)==count
    hull = next(o for o in objects if o.name=='hull-and-deck')
    pts = [hull.matrix_world@v.co for v in hull.data.vertices]
    assert min(p.z for p in pts)<0<max(p.z for p in pts)
    assert max(pts,key=lambda p:p.z).y < -80
    report.append(f'| {file.name} | {count} | {len(objects)} | {hashlib.sha256(file.read_bytes()).hexdigest()} |')
(root/'validation.md').write_text('\n'.join(report)+'\n', encoding='utf8')
