"""Headless Blender import and embedded-data checks."""
import bpy
import base64
import hashlib
import json
import math
import struct
from pathlib import Path

root = Path(__file__).resolve().parent
records = []
seen = set()
for path in sorted(root.glob('*/*.gltf')):
    raw = path.read_bytes()
    g = json.loads(raw)
    assert g['asset']['version'] == '2.0' and 'images' not in g
    buf, = g['buffers']
    header, data = buf['uri'].split(',')
    assert header == 'data:application/octet-stream;base64'
    data = base64.b64decode(data,validate=True)
    assert len(data) == buf['byteLength'] and data not in seen
    seen.add(data)

    def read(i, fmt, kind, code):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        start, size = v['byteOffset'], v['byteLength']
        assert a['componentType']==code and a['type']==kind
        assert v['buffer']==0 and start%4==0 and start+size<=len(data)
        assert size==a['count']*struct.calcsize(fmt)
        return list(struct.iter_unpack(fmt,data[start:start+size]))

    pts = read(0,'<3f','VEC3',5126)
    for axis,lo,hi in zip(zip(*pts),g['accessors'][0]['min'],g['accessors'][0]['max']):
        assert all(map(math.isfinite,axis)) and lo<0<hi
        assert abs(min(axis)-lo)<.0001 and abs(max(axis)-hi)<.0001
    tris = 0
    mesh, = g['meshes']
    for p in mesh['primitives']:
        assert p['attributes']=={'POSITION':0} and 0<=p['material']<len(g['materials'])
        ix = read(p['indices'],'<H','SCALAR',5123)
        assert len(ix)%3==0 and max(ix)[0]<len(pts)
        tris += len(ix)//3
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(path))=={'FINISHED'}
    obj, = bpy.context.scene.objects
    assert obj.type=='MESH' and obj.name==path.stem
    assert len(obj.data.polygons)==tris and all(p.area>0 for p in obj.data.polygons)
    assert not obj.data.validate()
    assert len(obj.data.materials)==len(g['materials'])
    records.append(f'| {path.stem} | {tris} | {len(obj.data.materials)} | {hashlib.sha256(raw).hexdigest()} |')

assert len(records)==16
(root/'validation.md').write_text(f"""# 読み込み検査

Blender {bpy.app.version_string}、{len(records)} 点合格。ファイルごとに空のシーンへ読み込み。
埋込長、ビュー境界、型、有限座標と範囲、索引、データ重複、単一メッシュ、名前、面数と面積、マテリアル数、Mesh.validate を検査。
目視・実機考証・ゲーム動作の保証は含まない。

| ファイル名（拡張子省略） | 三角形 | 色数 | SHA-256 |
|---|---:|---:|---|
""" + '\n'.join(records)+'\n', encoding='utf8')
print('Verified',len(records))

