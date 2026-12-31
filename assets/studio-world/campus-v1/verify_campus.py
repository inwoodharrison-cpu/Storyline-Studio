#!/usr/bin/env python3
"""Structural asset regression; does not claim visual verification."""
import json, pathlib, struct, math, sys
root=pathlib.Path(__file__).resolve().parent
p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else root/'studio-world.glb'
b=p.read_bytes()
magic,version,length=struct.unpack_from('<4sII',b)
assert magic==b'glTF' and version==2 and length==len(b)
size,kind=struct.unpack_from('<II',b,12)
assert kind==0x4e4f534a
gl=json.loads(b[20:20+size])
manifest=json.loads((root/'rooms.json').read_text())
node_by_id={n['name']:n for n in gl['nodes']}
expected={'research','writer','storyboard','reviewer','renderer','scheduler','publisher','analytics'}
assert {r['id'] for r in manifest['rooms']}==expected
for r in manifest['rooms']:
    n=node_by_id[r['node']]
    assert n['extras']['room_id']==r['id']
    assert all(math.isclose(a,b,abs_tol=1e-5) for a,b in zip(n['translation'],r['center']))
    assert n.get('children')
triangles=sum(gl['accessors'][prim['indices']]['count']//3 for mesh in gl['meshes'] for prim in mesh['primitives'])
assert triangles<65000 and len(b)<4_000_000
assert len(gl.get('textures',[]))>=3
print(json.dumps({'status':'passed','room_count':len(expected),'triangles':triangles,
'primitives':sum(len(mesh['primitives']) for mesh in gl['meshes']),'materials':len(gl['materials']),
'textures':len(gl['textures']),'bytes':len(b)},indent=2))
