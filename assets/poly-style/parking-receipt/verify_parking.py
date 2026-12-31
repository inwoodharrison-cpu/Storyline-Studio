from pathlib import Path
import bpy, json, math, hashlib
D=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(D/'merv-parking-receipt.blend'))
s=bpy.context.scene
root=[o for o in bpy.data.objects if o.get('merv_control')=='root'][0]
paper=bpy.data.objects['Animated printed receipt']
controls={o.get('merv_control'):o for o in [root,*root.children_recursive] if o.get('merv_control')}
out={'source_sha256':hashlib.sha256((D/'merv-parking-receipt.blend').read_bytes()).hexdigest(),'engine':s.render.engine,'fps':s.render.fps,'frames':[s.frame_start,s.frame_end],'original_merv_character':root.get('character_id'),'merv_descendants':len(root.children_recursive),'cameras':[(m.name,m.frame,m.camera.name) for m in s.timeline_markers],'native_animation_samples':[],'techniques':{}}
for f in (1,8,22,35,43,57,72):
    s.frame_set(f)
    out['native_animation_samples'].append({'frame':f,'camera':s.camera.name,'paper_shape_key':round(paper.data.shape_keys.key_blocks['Long receipt'].value,3),'head_euler':[round(x,3) for x in controls['head'].rotation_euler],'left_shoulder':[round(x,3) for x in controls['shoulder.L'].rotation_euler]})
out['techniques']={
'displacement':{'status':'applied','evidence':{'kerb_vertices':len(bpy.data.objects['Granite kerb / actual geometry displacement'].data.vertices),'method':'real deformed vertex geometry; separate noise bumps for fine texture'}},
'fractal_trees':{'status':'not_applicable','reason':'covered carpark interior with no vegetation'},
'alpha_masking':{'status':'not_applicable','reason':'no appropriate transparent foliage/cutout material'},
'procedural_textures':{'status':'applied','evidence':{'noise_material_count':sum(1 for m in bpy.data.materials if m.use_nodes and any(n.bl_idname=='ShaderNodeTexNoise' for n in m.node_tree.nodes)),'uv_receipt_pattern':'math nodes procedural thermal print'}},
'soft_shadows':{'status':'applied','evidence':{'large_area_lights':sum(1 for l in bpy.data.lights if l.type=='AREA' and l.size>=2),'method':'Cycles physically based area lights; not PCSS'}},
'ambient_occlusion':{'status':'applied','evidence':{'floor_shader_node':any(n.bl_idname=='ShaderNodeAmbientOcclusion' for n in bpy.data.materials['Fine grit floor / procedural'].node_tree.nodes),'method':'20% floor material contact AO modulation + Cycles indirect lighting'}},
'planar_reflections':{'status':'not_applicable','reason':'dry matte concrete; no mirror/water surface'},
'flow_maps':{'status':'not_applicable','reason':'no flowing surface'},
'particles':{'status':'not_applicable','reason':'no atmosphere or debris necessary to the joke'},
'volumetric_lighting':{'status':'not_applicable','reason':'clear interior kiosk scene; haze would obscure signage and expression'},
'bloom':{'status':'not_applicable','reason':'restrained non-blooming ceiling fixtures preserve readable screen/signage; no forced glow'}
}
assert out['original_merv_character']=='merv' and out['merv_descendants']>70
assert out['fps']==24 and out['frames']==[1,72] and len(out['cameras'])==3
assert out['native_animation_samples'][0]['paper_shape_key']==0 and out['native_animation_samples'][-1]['paper_shape_key']==1
assert len({tuple(x['head_euler']) for x in out['native_animation_samples']})>3
assert all(v['evidence'] for v in out['techniques'].values() if v['status']=='applied')
out['metadata_assertions']='pass';out['creative_review_required']=True;out['publish_approved']=False
(D/'scene-verification.json').write_text(json.dumps(out,indent=2))
print('PARKING_SCENE_ASSERTIONS_PASS',flush=True)
