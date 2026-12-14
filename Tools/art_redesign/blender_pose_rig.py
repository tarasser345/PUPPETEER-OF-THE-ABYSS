#!/usr/bin/env python3
# Phase-2 2D cutout/puppet rig rendered in Blender 5.3 (headless).
# Usage: blender -b -P blender_pose_rig.py -- usher boss_usher
import bpy, os, sys, math, time
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CH = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'characters')
TMP = os.path.join(ROOT, 'Tools', 'art_redesign', 'blender', 'tmp')
os.makedirs(TMP, exist_ok=True)

# pose name -> (root dx, root rot deg, spine, chest, head, leg_l, leg_r, root dy)
POSES = {
    'run1':          (  0.0, -6.0, -6.5, -4.5,  3.0,  22.0, -19.0, 0.0),
    'run2':          (  0.0, -9.0, -8.0, -5.5,  4.5, -18.0,  22.0, 0.0),
    'jump':          (  0.0, -5.0, -4.0, -1.5,  1.5, -24.0,  17.0, 0.0),
    'attack_windup': (-12.0,  9.0,  9.0,  4.5, -5.0,  -5.0,   5.0, 0.0),
    'attack_strike': ( 42.0,-18.0,-11.0, -7.0,  8.0,   8.0, -10.0, 0.0),
    'hit':           (-22.0, 18.0, 11.0,  5.0,-10.0,   5.0,  -5.0, 0.0),
    'death':         (-10.0, -76.0, -4.0, -2.0,  2.0,   3.0,  -3.0, 0.0),
}
ORDER = ['run1','run2','jump','attack_windup','attack_strike','hit','death']

def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def setup_scene(S, cam_y):
    sc = bpy.context.scene
    try:
        sc.render.engine = 'BLENDER_EEVEE_NEXT'
    except Exception:
        sc.render.engine = 'BLENDER_EEVEE'
    sc.render.film_transparent = True
    sc.render.resolution_x = S
    sc.render.resolution_y = S
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 60
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.fps = 12
    world = bpy.data.worlds.new('W'); sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg: bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0.0
    cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd)
    sc.collection.objects.link(cam)
    cd.type = 'ORTHO'; cd.ortho_scale = S
    cam.location = (0.0, cam_y, 50.0); cam.rotation_euler = (0, 0, 0)
    sc.camera = cam
    return sc

def build_character(cid):
    path = os.path.join(CH, cid, 'body.png')
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    w = float(w); h = float(h)
    # Big asymmetric safe frame: death rotations sweep far right & below the feet;
    # bottom margin 800 / half-width 1100 is enough for 900px-tall fighters.
    margin = 800.0
    S = int(max(2200.0, w + 900.0))
    cam_y = S * 0.5 - margin
    sc = setup_scene(S, cam_y)

    # material: emission * texture alpha (film transparent)
    mat = bpy.data.materials.new('CharMat'); mat.use_nodes = True
    mat.blend_method = 'BLEND'
    try: mat.surface_render_method = 'BLENDED'
    except Exception: pass
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    tex.extension = 'CLIP'; tex.interpolation = 'Linear'
    em = nt.nodes.new('ShaderNodeEmission')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    nt.links.new(tex.outputs['Alpha'], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])

    # subdivided plane (XY), x centered at 0, feet at y=0
    nx, ny = 20, 40
    verts = []; uvs = []
    for j in range(ny + 1):
        v = j / ny; y = h * v
        for i in range(nx + 1):
            u = i / nx; x = -w * 0.5 + w * u
            verts.append((x, y, 0.0)); uvs.append((u, v))
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new('CharMesh'); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name='UVMap')
    for lp in me.loops:
        uv.data[lp.index].uv = uvs[lp.vertex_index]
    me.materials.append(mat)
    ob = bpy.data.objects.new('Char', me); sc.collection.objects.link(ob)

    # armature: root(hip) -> spine -> chest -> head ; legs from hip to feet left/right
    hip = h * 0.43
    ad = bpy.data.armatures.new('RigData'); arm = bpy.data.objects.new('Rig', ad)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = ad.edit_bones.new('root'); eb.head = (0, 0, 0); eb.tail = (0, hip, 0)
    eb = ad.edit_bones.new('spine'); eb.head = (0, hip, 0); eb.tail = (0, h * 0.66, 0); eb.parent = ad.edit_bones['root']
    eb = ad.edit_bones.new('chest'); eb.head = (0, h * 0.66, 0); eb.tail = (0, h * 0.80, 0); eb.parent = ad.edit_bones['spine']
    eb = ad.edit_bones.new('head'); eb.head = (0, h * 0.80, 0); eb.tail = (0, h * 0.99, 0); eb.parent = ad.edit_bones['chest']
    eb = ad.edit_bones.new('leg_l'); eb.head = (0, hip, 0); eb.tail = (-w * 0.16, 0, 0); eb.parent = ad.edit_bones['root']
    eb = ad.edit_bones.new('leg_r'); eb.head = (0, hip, 0); eb.tail = ( w * 0.16, 0, 0); eb.parent = ad.edit_bones['root']
    bpy.ops.object.mode_set(mode='OBJECT')

    # weights
    groups = {n: ob.vertex_groups.new(name=n) for n in ('spine','chest','head','leg_l','leg_r')}
    for vi, vtx in enumerate(verts):
        x, y = vtx[0], vtx[1]; t = y / h
        u = smooth(0.34, 0.52, t)            # 0 below hip, 1 above
        lw = 1.0 - u
        side = smooth(-0.09 * w, 0.09 * w, x)  # 0 left, 1 right
        wl = lw * (1.0 - side); wr = lw * side
        w_spine = u * (1.0 - smooth(0.56, 0.70, t))
        w_chest = u * smooth(0.56, 0.70, t) * (1.0 - smooth(0.76, 0.87, t))
        w_head = u * smooth(0.76, 0.87, t)
        ws = {'spine': w_spine, 'chest': w_chest, 'head': w_head, 'leg_l': wl, 'leg_r': wr}
        tot = sum(ws.values()) or 1.0
        for n, ww in ws.items():
            if ww > 1e-5: groups[n].add([vi], ww / tot, 'REPLACE')

    mod = ob.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
    arm.show_in_front = True
    for pb in arm.pose.bones: pb.rotation_mode = 'XYZ'
    return dict(sc=sc, arm=arm, img=img, w=w, h=h, S=S)

def render_poses(cid, outdir, poses=None):
    rig = build_character(cid)
    arm = rig['arm']; sc = rig['sc']; S = rig['S']; h = rig['h']; w = rig['w']
    os.makedirs(outdir, exist_ok=True)
    for name in (poses or ORDER):
        dx, rot, sp, ch, hd, ll, lr, dy = POSES[name]
        # Whole-body motion is driven by the root pose bone: its head sits at the feet (0,0),
        # so rotation pivots around the ground contact. Armature object transform is not read by
        # the Armature modifier when the mesh is not parented, so we never move the object.
        arm.location = (0.0, 0.0, 0.0)
        arm.rotation_euler = (0.0, 0.0, 0.0)
        root = arm.pose.bones['root']
        root.location = (dx, dy, 0.0)
        root.rotation_euler = (0.0, 0.0, math.radians(rot))
        arm.pose.bones['spine'].rotation_euler = (0.0, 0.0, math.radians(sp))
        arm.pose.bones['chest'].rotation_euler = (0.0, 0.0, math.radians(ch))
        arm.pose.bones['head'].rotation_euler = (0.0, 0.0, math.radians(hd))
        arm.pose.bones['leg_l'].rotation_euler = (0.0, 0.0, math.radians(ll))
        arm.pose.bones['leg_r'].rotation_euler = (0.0, 0.0, math.radians(lr))
        bpy.context.view_layer.update()
        out = os.path.join(TMP, cid + '_' + name + '.png')
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print('RENDERED', cid, name, out, flush=True)
    # cleanup per-character scene
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    for im in list(bpy.data.images): bpy.data.images.remove(im)
    for me in list(bpy.data.meshes): bpy.data.meshes.remove(me)
    for mat in list(bpy.data.materials): bpy.data.materials.remove(mat)
    for ar in list(bpy.data.armatures): bpy.data.armatures.remove(ar)

def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not args:
        args = ['usher', 'boss_usher']
    for cid in args:
        outdir = os.path.join(TMP, cid)
        os.makedirs(outdir, exist_ok=True)
        render_poses(cid, outdir)

if __name__ == '__main__':
    main()
