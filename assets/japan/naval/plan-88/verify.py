"""blender -b -t 2 --factory-startup --python-exit-code 1 -P verify.py"""
import base64
import json
import math
import struct
from pathlib import Path
import bpy

root = Path(__file__).resolve().parent
lines = ['# 八八艦隊 読込検査', '', 'Blender '+bpy.app.version_string+' / headless',
         '', '全ファイルで埋込長、境界、有限座標、索引、材質参照、原点、読込後の面数と面積を検査。寸法はゲーム単位（概算）。',
         '', '|glTF|長×幅×総高|三角形|固定外観グループ|結果|','|---|---|---:|---|---|']
files = sorted(root.glob('*.gltf'))
assert len(files) == 18
for path in files:
    obj = json.loads(path.read_text())
    assert obj['asset']['version']=='2.0' and not {'images','textures','animations'} & obj.keys()
    buffer, = obj['buffers']
    prefix, encoded = buffer['uri'].split(',')
    assert prefix == 'data:application/octet-stream;base64'
    raw = base64.b64decode(encoded, validate=True)
    assert len(raw)==buffer['byteLength']
    points = []
    count = 0

    def read(i, fmt):
        a = obj['accessors'][i]
        view = obj['bufferViews'][a['bufferView']]
        s = view['byteOffset']
        e = s+view['byteLength']
        assert 0 <= s < e <= len(raw) and s%4==0
        rows = list(struct.iter_unpack(fmt, raw[s:e]))
        assert len(rows)==a['count']
        if fmt=='<3f':
            assert list(map(min,zip(*rows)))==a['min'] and list(map(max,zip(*rows)))==a['max']
            assert all(math.isfinite(k) for row in rows for k in row)
        return rows

    for mesh in obj['meshes']:
        for p in mesh['primitives']:
            v = read(p['attributes']['POSITION'],'<3f')
            f = read(p['indices'],'<H')
            assert len(f)%3==0 and max(f)[0]<len(v)
            assert 0<=p['material']<len(obj['materials'])
            count += len(f)//3
            points.extend(v)
    x,y,z = zip(*points)
    assert min(y)<0<max(y) and min(z)==-max(z) and min(x)==-max(x)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [o.data for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(meshes)==len(obj['meshes'])
    assert sum(len(m.polygons) for m in meshes)==count
    assert all(p.area>0 for m in meshes for p in m.polygons)
    names = ', '.join(m['name'] for m in obj['meshes'])
    lines.append(f'|[{path.name}]({path.name})|{max(z)*2:g}×{max(x)*2:g}×{max(y)-min(y):.1f}|{count}|{names}|OK|')
(root/'validation.md').write_text('\n'.join(lines)+'\n')
