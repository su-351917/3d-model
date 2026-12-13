"""Generate stylized display props. Run with Python 3, then run in Blender to test."""
import base64
import json
import struct
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent
# Graphic contours in arbitrary illustration units. Each row is a closed octagon.
# Depth, upper and lower outlines, half width, swatch for following strip.
palette = dict(d='252835', s='455567', h='758795', w='87492f', a='b16d40',
               b='513333', g='c49858', o='51594c')
profiles = {
'mp40': [
 (0,1,-14,2,'d'),(3,2,-14,2,'s'),(5,1,-5,1,'h'),(28,4,-2,2,'d'),
 (30,5,-3,3,'b'),(31,5,-17,3,'b'),(38,5,-17,3,'d'),(42,5,-5,3,'b'),
 (53,5,-5,3,'d'),(54,5,-21,2,'s'),(61,5,-21,2,'d'),(62,5,-4,3,'h'),
 (65,5,-4,3,'d'),(66,3,-1,2,'s'),(82,3,-1,2,'d'),(83,4,-2,3,'d'),(86,4,-2,3,'d')],
'mg42': [
 (0,4,-11,4,'d'),(2,4,-11,4,'a'),(10,5,-9,4,'w'),(17,2,-4,3,'d'),
 (20,5,-5,4,'s'),(23,5,-5,4,'d'),(24,5,-16,3,'b'),(31,5,-16,3,'d'),
 (34,5,-6,4,'s'),(44,7,-6,5,'o'),(56,7,-6,5,'h'),(58,5,-4,4,'s'),
 *[(60+i*6+j,5,-3,4,c) for i in range(8) for j,c in [(0,'d'),(3,'s')]],
 (109,5,-3,4,'d'),(113,3,-1,2,'s'),(119,5,-3,4,'d'),(122,5,-3,4,'d')],
'mg34': [
 (0,2,-12,3,'b'),(2,2,-12,3,'w'),(7,4,-10,4,'w'),(15,4,-6,3,'a'),
 (22,2,-3,2,'h'),(24,4,-4,3,'s'),(28,4,-4,3,'d'),(29,4,-15,2,'b'),
 (35,4,-15,2,'d'),(37,4,-4,3,'s'),(42,5,-6,5,'o'),(46,5,-10,8,'o'),
 (52,5,-11,9,'o'),(57,5,-8,7,'h'),(59,4,-2,3,'s'),
 *[(62+i*5+j,4,-2,3,c) for i in range(9) for j,c in [(0,'d'),(1,'s')]],
 (108,4,-2,3,'h'),(111,4,-2,3,'d'),(113,3,-1,2,'d'),(118,3,-1,2,'s'),(120,4,-2,3,'s')],
'fg42': [
 (0,5,-9,4,'d'),(2,5,-9,4,'w'),(13,5,-7,4,'a'),(23,4,-4,3,'d'),
 (26,5,-5,4,'s'),(28,5,-15,3,'b'),(34,5,-15,3,'d'),(35,5,-5,4,'s'),
 (39,5,-5,4,'d'),(40,5,-5,4,'s',18),(48,5,-5,4,'d',18),(49,5,-5,4,'h'),
 (51,4,-5,4,'w'),(65,4,-5,4,'a'),(68,4,-4,4,'d'),(70,3,-1,2,'s'),
 (88,3,-1,2,'d'),(89,4,-2,3,'h'),(91,4,-2,3,'d'),(97,4,-2,3,'d')],
'dreyse-m1841': [
 (0,-1,-14,3,'g'),(2,-1,-14,3,'w'),(13,1,-12,4,'w'),(24,1,-6,3,'a'),
 (30,2,-4,2,'w'),(39,5,-5,4,'b'),(45,5,-6,4,'s'),(55,5,-4,3,'w'),
 (67,4,-3,3,'g'),(69,4,-3,3,'a'),(93,4,-2,3,'g'),(95,4,-2,3,'w'),
 (119,4,-1,2,'g'),(122,4,-1,2,'s'),(123,4,1,1.5,'s'),(139,4,1,1.5,'s')]
}

def build(name, rows):
    points, colors, faces = [], [], []
    for n, (z, top, low, w, swatch, *extra) in enumerate(rows):
        left = extra[0] if extra else w
        k = min(w*.45, (top-low)*.28)
        ring = [(w,top-k),(w-k,top),(-left+k,top),(-left,top-k),
                (-left,low+k),(-left+k,low),(w-k,low),(w,low+k)]
        rgb = bytes.fromhex(palette[swatch])
        for i,(x,y) in enumerate(ring):
            points.append((x/100,y/100,(z-rows[-1][0]/2)/100))
            colors.append(tuple(round(255*(v/255)**2.2) for v in rgb)+(255,))
            if n:
                a = 8*(n-1)+i
                b = 8*(n-1)+(i+1)%8
                faces.extend([(a,b,b+8),(a,b+8,a+8)])
    end = len(points)-8
    for i in range(1,7):
        faces.extend([(0,i+1,i),(end,end+i,end+i+1)])
    edges = Counter((f[i-1],f[i]) for f in faces for i in range(3))
    assert all(count == edges[b,a] == 1 for (a,b),count in edges.items())
    assert len(points)-len(edges)//2+len(faces)==2
    blob = bytearray()
    views, accessors = [], []
    def add(data, fmt, code, kind, target, **params):
        start = len(blob)
        for values in data:
            blob.extend(struct.pack('<'+fmt,*values))
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(blob)-start,target=target))
        accessors.append(dict(bufferView=len(views)-1,componentType=code,
                              count=len(data) if kind!='SCALAR' else len(data)*3,
                              type=kind,**params))
    add(points,'3f',5126,'VEC3',34962,min=list(map(min,zip(*points))),max=list(map(max,zip(*points))))
    add(colors,'4B',5121,'VEC4',34962,normalized=True)
    add(faces,'3H',5123,'SCALAR',34963)
    primitive = dict(attributes=dict(POSITION=0,COLOR_0=1),indices=2,material=0)
    material = dict(name='matte',pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.93))
    uri = 'data:application/octet-stream;base64,'+base64.b64encode(blob).decode()
    doc = dict(asset=dict(version='2.0',generator='historical-props'),scene=0,
               scenes=[dict(nodes=[0])],nodes=[dict(name=name,mesh=0)],
               meshes=[dict(name=name,primitives=[primitive])],materials=[material],
               buffers=[dict(byteLength=len(blob),uri=uri)],bufferViews=views,accessors=accessors)
    return json.dumps(doc,separators=(',',':'))+'\n',len(points),len(faces)

def check(path,nv,nt):
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {'FINISHED'}
    obj, = bpy.context.scene.objects
    mesh = obj.data
    assert obj.type=='MESH' and len(mesh.vertices)==nv and len(mesh.polygons)==nt
    assert len(mesh.color_attributes)==1 and len(mesh.materials)==1
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert min(f.calc_area() for f in bm.faces)>0 and bm.calc_volume(signed=True)>0
    bm.free()

if __name__ == '__main__':
    for slug, profile in profiles.items():
        path = ROOT/(slug+'.gltf')
        content, nv, nt = build(slug, profile)
        if 'bpy' in sys.modules:
            assert path.read_text()==content
            check(path,nv,nt)
        else:
            path.write_text(content)
        print(slug,nv,nt)
