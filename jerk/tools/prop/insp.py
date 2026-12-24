import bpy,sys
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=sys.argv[1],use_scripts=False,load_ui=False)
D=bpy.data; sc=bpy.context.scene
print('== ',sys.argv[1],'saved by',D.version,'frames',sc.frame_start,sc.frame_end,'fps',sc.render.fps,'unit',sc.unit_settings.system,sc.unit_settings.scale_length)
print('texts',[(t.name,len(t.as_string())) for t in D.texts],'libs',[l.filepath for l in D.libraries],'arm',len(D.armatures),'actions',[(a.name,tuple(a.frame_range)) for a in D.actions])
print('images',[(i.name,tuple(i.size),bool(i.packed_file),i.filepath) for i in D.images])
print('colls',[(c.name,len(c.objects)) for c in D.collections])
for o in sorted(D.objects,key=lambda o:o.name):
    tr=sum(len(p.vertices)-2 for p in o.data.polygons) if o.type=='MESH' else ''
    print(o.name,'|',o.type,tr,'par',o.parent.name if o.parent else '-','loc',[round(x,3) for x in o.matrix_world.translation],'dim',[round(x,3) for x in o.dimensions],'mod',[m.type for m in o.modifiers],'mat',[s.material.name if s.material else None for s in o.material_slots],'uv',len(o.data.uv_layers) if o.type=='MESH' else '','anim',o.animation_data.action.name if o.animation_data and o.animation_data.action else '','hide' if o.hide_render else '')
    if o.keys(): print('    props',{k:str(o[k])[:80] for k in o.keys()})
print('mats',[(m.name,[n.type for n in m.node_tree.nodes][:12] if m.node_tree else []) for m in D.materials])
