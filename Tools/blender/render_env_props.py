# -*- coding: utf-8 -*-
"""РћСЂРёРіРёРЅР°Р»СЊРЅС‹Р№ РїР»РµР№СЃС…РѕР»РґРµСЂ-Р°СЂС‚ РґР»СЏ РѕРєСЂСѓР¶РµРЅРёСЏ Puppeteers of the Abyss.

Blender 5.3 (background, Cycles CPU): СЃРѕР±РёСЂР°РµС‚ РїСЂРѕСЃС‚С‹Рµ 3D-РјРѕРґРµР»Рё СЂРµРєРІРёР·РёС‚Р° С‚РµР°С‚СЂР°
РІ РїР°Р»РёС‚СЂРµ РїСЂРѕРµРєС‚Р° Рё СЂРµРЅРґРµСЂРёС‚ РёС… РѕСЂС‚РѕРіСЂР°С„РёС‡РµСЃРєРё РЅР° РїСЂРѕР·СЂР°С‡РЅРѕРј С„РѕРЅРµ.
РџРѕСЃС‚-РѕР±СЂР°Р±РѕС‚РєР° (РєРѕРЅС‚СѓСЂ, Р·РµСЂРЅРѕ) вЂ” Tools/blender/post_process.py.

Р—Р°РїСѓСЃРє:
    blender.exe -b -P Tools/blender/render_env_props.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "env")
RAW_DIR = os.path.join(ROOT, "Tools", "blender", "renders")

# РџР°Р»РёС‚СЂР° РїСЂРѕРµРєС‚Р° (sRGB hex -> linear РІ РјР°С‚РµСЂРёР°Р»Р°С…).
PAL = {
    "INK": (10, 12, 16),
    "SLATE": (28, 36, 49),
    "WINE": (110, 36, 48),
    "EMBER": (196, 85, 46),
    "AMBER": (224, 164, 92),
    "CANDLE": (255, 227, 176),
    "BONE": (217, 205, 184),
    "PORCELAIN": (239, 230, 214),
    "GOLD": (176, 138, 62),
}


def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(name):
    r, g, b = PAL[name]
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color, rough=0.85, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def add_cube(size, loc, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.scale = size
    obj.data.materials.append(mat)
    return obj


def add_cylinder(radius, depth, loc, mat, verts=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    return obj


def add_cone(radius1, radius2, depth, loc, mat, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius1, radius2=radius2, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    return obj


def add_torus(major, minor, loc, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot,
                                     major_segments=24, minor_segments=8)
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    return obj


def add_sphere(radius, loc, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=18, ring_count=12)
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    return obj


def setup_stage(width, height, world_height):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # РњСЏРіРєРёР№ С‚С‘РїР»С‹Р№ СЃРІРµС‚: РєР»СЋС‡РµРІРѕР№ СЃРІРµСЂС…Сѓ-СЃР»РµРІР° Рё Р·Р°РїРѕР»РЅСЏСЋС‰РёР№ СЃРїСЂР°РІР°.
    key_data = bpy.data.lights.new("Key", type="AREA")
    key_data.energy = 220.0
    key_data.size = 3.0
    key_data.color = (1.0, 0.86, 0.68)
    key = bpy.data.objects.new("Key", key_data)
    key.location = (-2.0, -3.0, world_height * 1.1)
    key.rotation_euler = (math.radians(60), 0.0, math.radians(-35))
    bpy.context.collection.objects.link(key)

    fill_data = bpy.data.lights.new("Fill", type="AREA")
    fill_data.energy = 80.0
    fill_data.size = 4.0
    fill_data.color = (0.7, 0.78, 0.9)
    fill = bpy.data.objects.new("Fill", fill_data)
    fill.location = (2.5, -2.0, world_height * 0.6)
    fill.rotation_euler = (math.radians(75), 0.0, math.radians(40))
    bpy.context.collection.objects.link(fill)

    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.03, 0.05, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    scene.world = world

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = world_height
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = (0.0, -8.0, world_height * 0.5)
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


def fit_to_frame(world_height, align="bottom", margin=0.02):
    """Р’РїРёСЃС‹РІР°РµС‚ РІСЃРµ РјРµС€Рё РІ РєР°РґСЂ РѕСЂС‚РѕРєР°РјРµСЂС‹ Рё РІС‹СЂР°РІРЅРёРІР°РµС‚ РїРѕ РЅРёР·Сѓ/С†РµРЅС‚СЂСѓ.

    РљР°РјРµСЂР° СЃС‚РѕРёС‚ РІ С†РµРЅС‚СЂРµ (world_height/2) СЃ ortho_scale = world_height, РїРѕСЌС‚РѕРјСѓ
    РєР°РґСЂ РїРѕ РІРµСЂС‚РёРєР°Р»Рё Р·Р°РЅРёРјР°РµС‚ z in [0, world_height]. РњР°СЃС€С‚Р°Р± РїРѕРґР±РёСЂР°РµС‚СЃСЏ С‚Р°Рє,
    С‡С‚РѕР±С‹ СЃРїСЂР°Р№С‚ Р·Р°РЅРёРјР°Р» 1 - 2*margin РєР°РґСЂР°, Р° РЅРµ РѕР±СЂРµР·Р°Р»СЃСЏ.
    """
    aspect = bpy.context.scene.render.resolution_x / float(bpy.context.scene.render.resolution_y)
    world_width = world_height * aspect

    # Обновляем матрицы: часть мешей получила scale после создания.
    bpy.context.view_layer.update()

    xs = []
    zs = []
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for obj in meshes:
        for corner in obj.bound_box:
            v = obj.matrix_world @ Vector(corner)
            xs.append(v.x)
            zs.append(v.z)

    xmin, xmax = min(xs), max(xs)
    zmin, zmax = min(zs), max(zs)
    height = max(0.0001, zmax - zmin)
    width = max(0.0001, xmax - xmin)
    scale = min(world_height * (1.0 - 2.0 * margin) / height,
                world_width * (1.0 - 2.0 * margin) / width)

    pivot = bpy.data.objects.new("FitPivot", None)
    bpy.context.collection.objects.link(pivot)
    for obj in meshes:
        obj.parent = pivot
        obj.matrix_parent_inverse = pivot.matrix_world.inverted()

    pivot.scale = (scale, scale, scale)
    center_x = (xmin + xmax) * 0.5 * scale
    if align == "center":
        center_z = (zmin + zmax) * 0.5 * scale
        pivot.location = (-center_x, 0.0, world_height * 0.5 - center_z)
    elif align == "top":
        pivot.location = (-center_x, 0.0, world_height * (1.0 - margin) - zmax * scale)
    else:
        pivot.location = (-center_x, 0.0, world_height * margin - zmin * scale)
    bpy.context.view_layer.update()


# --------------------------------------------------------------------------- Р°СЃСЃРµС‚С‹
def build_lantern():
    """РќР°РїРѕР»СЊРЅС‹Р№ С‚РµР°С‚СЂР°Р»СЊРЅС‹Р№ С„РѕРЅР°СЂСЊ: РјРµС‚Р°Р»Р»РёС‡РµСЃРєР°СЏ СЃС‚РѕР№РєР° Рё С‚С‘РїР»С‹Рµ СЃС‚РµРєР»СЏРЅРЅС‹Рµ РіСЂР°РЅРё."""
    reset_scene()
    setup_stage(128, 192, 0.78)

    iron = material("Iron", rgb("SLATE"), rough=0.6, metallic=0.6)
    gold = material("Gold", rgb("GOLD"), rough=0.4, metallic=0.9)
    glass = material("Glass", (1.0, 0.72, 0.35, 1.0), rough=0.25, emission=1.8)
    bone = material("Candle", rgb("CANDLE"), rough=0.9)

    # РѕСЃРЅРѕРІР°РЅРёРµ
    add_cylinder(0.075, 0.045, (0, 0, 0.0225), iron, verts=20)
    add_cylinder(0.05, 0.03, (0, 0, 0.06), gold, verts=20)
    # СЃС‚РѕР№РєР°
    add_cylinder(0.014, 0.44, (0, 0, 0.29), iron, verts=12)
    add_torus(0.03, 0.006, (0, 0, 0.11), gold)
    # РєРѕСЂРїСѓСЃ С„РѕРЅР°СЂСЏ
    add_cube((0.19, 0.19, 0.02), (0, 0, 0.52), iron)
    add_cube((0.19, 0.19, 0.02), (0, 0, 0.72), iron)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_cube((0.018, 0.018, 0.2), (sx * 0.085, sy * 0.085, 0.62), iron)
    add_cube((0.15, 0.15, 0.17), (0, 0, 0.62), glass)
    for angle in (0, 90, 180, 270):
        add_cylinder(0.05, 0.012, (0, 0, 0.735), gold, verts=8,
                     rot=(0, 0, math.radians(angle)))
    # РІРµСЂС…СѓС€РєР°
    add_cone(0.06, 0.01, 0.08, (0, 0, 0.78), iron, verts=12)
    add_sphere(0.012, (0, 0, 0.825), gold)
    # СЃРІРµС‡Р° РІРЅСѓС‚СЂРё
    add_cylinder(0.018, 0.07, (0, 0, 0.60), bone, verts=12)

    fit_to_frame(0.78, align="bottom", margin=0.015)
    render(os.path.join(RAW_DIR, "lantern.png"))


def build_pillar():
    """РљРѕР»РѕРЅРЅР° С‚РµР°С‚СЂР°Р»СЊРЅРѕРіРѕ С„РѕР№Рµ: РјСЂР°РјРѕСЂРЅС‹Р№ РїР»РёРЅС‚, РєР°РЅРЅРµР»СЋСЂС‹, Р·РѕР»РѕС‚С‹Рµ РєР°РїРёС‚РµР»Рё."""
    reset_scene()
    setup_stage(256, 1024, 4.0)

    marble = material("Marble", rgb("SLATE"), rough=0.55)
    wine = material("Wine", rgb("WINE"), rough=0.75)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    bone = material("Bone", rgb("BONE"), rough=0.85)

    # РїР»РёРЅС‚
    add_cube((0.94, 0.94, 0.18), (0, 0, 0.09), marble)
    add_cube((0.8, 0.8, 0.1), (0, 0, 0.23), wine)
    add_cube((0.7, 0.7, 0.12), (0, 0, 0.34), gold)

    # Р±Р°Р·Р° СЃС‚РІРѕР»Р°
    add_cylinder(0.3, 0.14, (0, 0, 0.47), gold, verts=32)
    add_cylinder(0.28, 0.1, (0, 0, 0.59), wine, verts=32)

    # СЃС‚РІРѕР» СЃ РєР°РЅРЅРµР»СЋСЂР°РјРё: С†РµРЅС‚СЂР°Р»СЊРЅС‹Р№ С†РёР»РёРЅРґСЂ Рё РІРµСЂС‚РёРєР°Р»СЊРЅС‹Рµ РІР°Р»РёРєРё
    add_cylinder(0.24, 3.05, (0, 0, 2.16), marble, verts=32)
    for i in range(12):
        a = i / 12.0 * math.tau
        add_cylinder(0.022, 3.0, (math.cos(a) * 0.245, math.sin(a) * 0.245, 2.16), wine, verts=8)

    # РєР°РїРёС‚РµР»СЊ
    add_cylinder(0.3, 0.12, (0, 0, 3.75), wine, verts=32)
    add_cylinder(0.34, 0.1, (0, 0, 3.86), gold, verts=32)
    add_cube((0.82, 0.82, 0.14), (0, 0, 3.98), marble)
    add_cube((0.9, 0.9, 0.08), (0, 0, 4.06), gold)
    for sx in (-1, 1):
        add_cylinder(0.05, 0.5, (sx * 0.32, -0.28, 3.7), bone, verts=10,
                     rot=(0, 0, 0))
    add_sphere(0.06, (0.0, 0.0, 4.13), gold)

    fit_to_frame(4.0, align="center", margin=0.01)
    render(os.path.join(RAW_DIR, "pillar.png"))


def build_door():
    """Р”РІРµСЂСЊ СЂР°СЃРїСЂРµРґРµР»РёС‚РµР»СЊРЅРѕР№ РєРѕРјРЅР°С‚С‹: С‚С‘РјРЅРѕРµ РґРµСЂРµРІРѕ, Р·РѕР»РѕС‚Р°СЏ СЂР°РјР°, РІРёС‚СЂР°Р¶РЅС‹Рµ РІСЃС‚Р°РІРєРё."""
    reset_scene()
    setup_stage(256, 384, 1.5)

    wood = material("Wood", (0.12, 0.05, 0.045, 1.0), rough=0.8)
    dark = material("Dark", rgb("INK"), rough=0.9)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    glass = material("Glass", (1.0, 0.72, 0.42, 1.0), rough=0.3, emission=1.3)
    wine = material("Wine", rgb("WINE"), rough=0.8)

    # РЅР°Р»РёС‡РЅРёРєРё Рё РїРµСЂРµРєР»Р°РґРёРЅР°
    add_cube((0.12, 0.14, 1.5), (-0.46, 0, 0.75), wood)
    add_cube((0.12, 0.14, 1.5), (0.46, 0, 0.75), wood)
    add_cube((1.04, 0.14, 0.12), (0, 0, 1.46), wood)
    add_cube((0.86, 0.1, 0.05), (0, 0, 1.38), gold)

    # СЃС‚РІРѕСЂРєРё
    add_cube((0.4, 0.1, 1.34), (-0.2, 0, 0.69), dark)
    add_cube((0.4, 0.1, 1.34), (0.2, 0, 0.69), dark)
    add_cube((0.05, 0.12, 1.3), (0, 0, 0.67), wine)

    # СЂР°РјРєРё СЃС‚РІРѕСЂРѕРє Рё Р·РѕР»РѕС‚С‹Рµ РІСЃС‚Р°РІРєРё
    for sx in (-1, 1):
        cx = sx * 0.2
        add_cube((0.3, 0.12, 0.03), (cx, -0.02, 0.32), gold)
        add_cube((0.3, 0.12, 0.03), (cx, -0.02, 1.14), gold)
        add_cube((0.3, 0.12, 0.03), (cx, -0.02, 0.73), gold)
        add_cube((0.03, 0.12, 0.42), (cx - 0.14, -0.02, 0.94), gold)
        add_cube((0.03, 0.12, 0.42), (cx + 0.14, -0.02, 0.94), gold)
        add_cube((0.22, 0.04, 0.3), (cx, -0.05, 0.94), glass)
        add_cube((0.22, 0.04, 0.3), (cx, -0.05, 0.52), wine)

    # СЂСѓС‡РєРё
    add_sphere(0.022, (-0.045, -0.08, 0.72), gold)
    add_sphere(0.022, (0.045, -0.08, 0.72), gold)

    fit_to_frame(1.5, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "door.png"))


def build_chandelier():
    """Люстра фойе: золотое кольцо, свечи и цепи, свисающие с потолка (пивот — верх)."""
    reset_scene()
    setup_stage(256, 384, 1.5)

    iron = material("Iron", rgb("SLATE"), rough=0.5, metallic=0.7)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    candle = material("Candle", rgb("BONE"), rough=0.9)
    flame = material("Flame", (1.0, 0.75, 0.35, 1.0), rough=0.2, emission=3.0)

    # верхний крюк и цепи
    add_cylinder(0.02, 0.22, (0, 0, 1.32), iron, verts=10)
    add_torus(0.035, 0.008, (0, 0, 1.44), gold)
    for sx in (-1, 1):
        add_cylinder(0.01, 0.5, (sx * 0.16, 0, 1.02), iron, verts=8)
    add_cylinder(0.05, 0.08, (0, 0, 0.78), gold, verts=16)

    # центральное тело
    add_cylinder(0.09, 0.22, (0, 0, 0.62), iron, verts=16)
    add_torus(0.3, 0.02, (0, 0, 0.5), gold)
    for i in range(8):
        a = i / 8.0 * math.tau
        x = math.cos(a) * 0.3
        y = math.sin(a) * 0.3
        add_cylinder(0.012, 0.14, (x, y, 0.6), iron, verts=8)
        add_cylinder(0.022, 0.09, (x, y, 0.71), candle, verts=10)
        add_sphere(0.026, (x, y, 0.78), flame)
        add_cube((0.14, 0.02, 0.02), (x * 1.15, y * 1.15, 0.44), gold)

    # нижний шпиль
    add_cone(0.09, 0.01, 0.24, (0, 0, 0.28), iron, verts=12)
    add_sphere(0.035, (0, 0, 0.14), gold)

    fit_to_frame(1.5, align="top", margin=0.02)
    render(os.path.join(RAW_DIR, "chandelier.png"))


def build_wardrobe():
    """Гардероб: высокий шкаф с распахнутыми створками и забытыми вещами."""
    reset_scene()
    setup_stage(192, 320, 1.25)

    wood = material("Wood", (0.30, 0.13, 0.08, 1.0), rough=0.75)
    dark = material("Dark", (0.10, 0.05, 0.06, 1.0), rough=0.9)
    wine = material("Wine", rgb("WINE"), rough=0.7)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    bone = material("Bone", rgb("BONE"), rough=0.85)

    # корпус
    add_cube((0.64, 0.3, 1.2), (0, 0, 0.6), wood)
    add_cube((0.56, 0.02, 1.08), (0, -0.16, 0.6), dark)
    add_cube((0.68, 0.34, 0.05), (0, 0, 1.22), gold)
    add_cube((0.68, 0.34, 0.06), (0, 0, 0.05), dark)

    # створки (распахнуты наружу) и вещи внутри
    add_cube((0.04, 0.3, 1.1), (-0.34, -0.02, 0.6), wood, rot=(0, 0, math.radians(18)))
    add_cube((0.04, 0.3, 1.1), (0.34, -0.02, 0.6), wood, rot=(0, 0, math.radians(-18)))
    add_cube((0.4, 0.05, 0.9), (0, 0.02, 0.55), wine)
    add_cube((0.3, 0.06, 0.55), (-0.05, 0.06, 0.72), bone)
    add_cube((0.24, 0.05, 0.4), (0.06, 0.05, 0.3), bone)
    add_sphere(0.025, (-0.33, -0.14, 0.62), gold)
    add_sphere(0.025, (0.33, -0.14, 0.62), gold)

    # тёплая подсветка изнутри, чтобы створки и вещи читались в тёмном зале
    inner = bpy.data.lights.new("Inner", type="POINT")
    inner.energy = 26.0
    inner.color = (1.0, 0.78, 0.5)
    inner_obj = bpy.data.objects.new("Inner", inner)
    inner_obj.location = (0.0, 0.1, 0.7)
    bpy.context.collection.objects.link(inner_obj)

    fit_to_frame(1.25, align="bottom", margin=0.015)
    render(os.path.join(RAW_DIR, "wardrobe.png"))


def build_desk():
    """Стойка регистрации фойе: прилавок с бордовой столешницей и золотой отделкой."""
    reset_scene()
    setup_stage(320, 160, 0.625)

    wood = material("Wood", (0.18, 0.08, 0.06, 1.0), rough=0.8)
    wine = material("Wine", rgb("WINE"), rough=0.6)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    ink = material("Ink", rgb("INK"), rough=0.9)
    candle = material("Candle", rgb("CANDLE"), rough=0.8, emission=1.2)

    # основание и столешница
    add_cube((1.36, 0.34, 0.5), (0, 0, 0.25), wood)
    add_cube((1.44, 0.4, 0.07), (0, 0, 0.53), wine)
    add_cube((1.4, 0.06, 0.03), (0, -0.2, 0.49), gold)

    # панели и мелкий декор
    for i in (-1, 0, 1):
        add_cube((0.28, 0.02, 0.3), (i * 0.4, -0.18, 0.26), ink)
        add_cube((0.2, 0.02, 0.2), (i * 0.4, -0.2, 0.26), wine)
    add_cube((0.34, 0.26, 0.05), (0.38, 0, 0.6), gold)
    add_cylinder(0.03, 0.1, (0.38, 0, 0.66), candle, verts=12)
    add_sphere(0.02, (-0.45, 0, 0.6), gold)
    add_cube((0.16, 0.1, 0.05), (-0.45, 0, 0.58), wine)

    fit_to_frame(0.625, align="bottom", margin=0.02)
    render(os.path.join(RAW_DIR, "desk.png"))


def build_player_head():
    """Маска Бездушного: фарфор, жёлтые глаза, золотая трещина у правого глаза."""
    reset_scene()
    setup_stage(160, 160, 0.625)

    porcelain = material("Porcelain", rgb("PORCELAIN"), rough=0.35)
    bone = material("Bone", rgb("BONE"), rough=0.5)
    gold = material("Gold", rgb("GOLD"), rough=0.3, metallic=0.9)
    crack = material("Crack", rgb("CANDLE"), rough=0.3, emission=2.4)
    eye = material("Eye", (1.0, 0.82, 0.25, 1.0), rough=0.2, emission=3.0)
    ink = material("Ink", rgb("INK"), rough=0.9)

    # маска-лицо (сплюснутая сфера) и подбородок
    add_sphere(0.19, (0, 0, 0.34), porcelain)
    bpy.context.active_object.scale = (1.0, 0.42, 1.15)
    add_sphere(0.12, (0, 0.0, 0.2), porcelain)
    bpy.context.active_object.scale = (1.0, 0.45, 0.9)

    # шея-крепление к торсу (пивот снизу)
    add_cylinder(0.05, 0.12, (0, 0, 0.06), ink, verts=14)

    # глазные впадины и светящиеся жёлтые глаза (сферы чуть впереди маски)
    for sx in (-1, 1):
        add_sphere(0.045, (sx * 0.07, -0.1, 0.35), ink)
        add_sphere(0.022, (sx * 0.07, -0.13, 0.35), eye)

    # трещина у правого (для героя) глаза — диагональная ломаная
    crack_points = [(0.05, -0.115, 0.4), (0.1, -0.11, 0.35), (0.07, -0.105, 0.3),
                    (0.12, -0.095, 0.25), (0.09, -0.085, 0.2), (0.13, -0.07, 0.14)]
    for i in range(len(crack_points) - 1):
        a = crack_points[i]
        b = crack_points[i + 1]
        for t in (0.2, 0.5, 0.8):
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            z = a[2] + (b[2] - a[2]) * t
            add_cube((0.022, 0.016, 0.03), (x, y, z), crack, rot=(0, math.radians(40), 0))

    fit_to_frame(0.625, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "head.png"))


def build_boss_head():
    """Голова Администратора Кристиана: швейцарский картуз, пустые глаза, бледное лицо."""
    reset_scene()
    setup_stage(160, 160, 0.625)

    porcelain = material("Porcelain", rgb("PORCELAIN"), rough=0.4)
    hair = material("Hair", rgb("BONE"), rough=0.6)
    cap = material("Cap", rgb("SLATE"), rough=0.05, metallic=0.2)
    gold = material("Gold", rgb("GOLD"), rough=0.3, metallic=0.9)
    ink = material("Ink", rgb("INK"), rough=0.9)
    empty = material("EmptyEyes", (0.02, 0.02, 0.02, 1.0), rough=0.95)

    # лицо и шея
    add_sphere(0.17, (0, 0, 0.3), porcelain)
    bpy.context.active_object.scale = (1.0, 0.42, 1.1)
    add_cylinder(0.05, 0.12, (0, 0, 0.06), ink, verts=14)

    # светлые волосы по бокам
    for sx in (-1, 1):
        add_sphere(0.06, (sx * 0.14, 0.0, 0.38), hair)

    # пустые глаза и тонкие усы-щели
    for sx in (-1, 1):
        add_sphere(0.035, (sx * 0.07, -0.07, 0.34), empty)
    add_cube((0.09, 0.01, 0.012), (0, -0.08, 0.26), ink)

    # картуз швейцара: тулья, околыш, козырёк, золотой кант
    add_cylinder(0.155, 0.1, (0, 0, 0.5), cap, verts=24)
    add_cylinder(0.17, 0.045, (0, 0, 0.44), gold, verts=24)
    add_cube((0.2, 0.14, 0.02), (0, -0.1, 0.43), cap)
    add_torus(0.155, 0.008, (0, 0, 0.55), gold)

    fit_to_frame(0.625, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "head_boss.png"))


def build_rapier():
    """Рапира героя: тонкий клинок, золотая гарда-корзина, тёмная рукоять."""
    reset_scene()
    setup_stage(64, 256, 1.0)

    steel = material("Steel", (0.86, 0.84, 0.8, 1.0), rough=0.25, metallic=0.85)
    gold = material("Gold", rgb("GOLD"), rough=0.3, metallic=0.9)
    grip = material("Grip", rgb("INK"), rough=0.8)
    wine = material("Wine", rgb("WINE"), rough=0.7)

    # рукоять и навершие
    add_sphere(0.022, (0, 0, 0.03), gold)
    add_cylinder(0.018, 0.12, (0, 0, 0.1), grip, verts=12)
    add_cylinder(0.02, 0.03, (0, 0, 0.17), wine, verts=12)
    add_cylinder(0.02, 0.03, (0, 0, 0.03), wine, verts=12)

    # гарда-корзина
    add_cone(0.085, 0.015, 0.07, (0, 0, 0.21), gold, verts=18)

    # клинок с долом и остриём
    add_cube((0.022, 0.012, 0.62), (0, 0, 0.55), steel)
    add_cube((0.006, 0.014, 0.5), (0, 0, 0.53), grip)
    add_cone(0.012, 0.0, 0.1, (0, 0, 0.91), steel, verts=10)

    fit_to_frame(1.0, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "blade.png"))


def build_enemy_head_staff():
    """Голова служащего Фойе: униформа, накладные усы, пустые глаза."""
    reset_scene()
    setup_stage(160, 160, 0.625)

    face = material("Face", (0.82, 0.8, 0.78, 1.0), rough=0.5)
    hair = material("Hair", (0.12, 0.1, 0.1, 1.0), rough=0.8)
    cap = material("Cap", rgb("SLATE"), rough=0.6)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    ink = material("Ink", rgb("INK"), rough=0.9)
    mustache = material("Mustache", (0.08, 0.06, 0.05, 1.0), rough=0.9)

    add_sphere(0.17, (0, 0, 0.28), face)
    bpy.context.active_object.scale = (1.0, 0.45, 1.1)
    add_cylinder(0.05, 0.12, (0, 0, 0.06), ink, verts=14)

    # волосы и фуражка служащего
    for sx in (-1, 1):
        add_sphere(0.05, (sx * 0.15, 0.0, 0.36), hair)
    add_cylinder(0.15, 0.07, (0, 0, 0.48), cap, verts=20)
    add_cylinder(0.16, 0.03, (0, 0, 0.44), gold, verts=20)
    add_cube((0.18, 0.12, 0.015), (0, -0.1, 0.43), cap)

    # глаза-щёлки и накладные усы
    for sx in (-1, 1):
        add_sphere(0.028, (sx * 0.065, -0.085, 0.3), ink)
    add_cube((0.07, 0.02, 0.022), (-0.045, -0.09, 0.23), mustache, rot=(0, 0, math.radians(-12)))
    add_cube((0.07, 0.02, 0.022), (0.045, -0.09, 0.23), mustache, rot=(0, 0, math.radians(12)))

    fit_to_frame(0.625, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "head_staff.png"))


def build_enemy_head_brute():
    """Голова силача: тяжёлая челюсть, стальной обруч, злые брови."""
    reset_scene()
    setup_stage(160, 160, 0.625)

    face = material("Face", (0.7, 0.66, 0.63, 1.0), rough=0.6)
    metal = material("Metal", rgb("SLATE"), rough=0.4, metallic=0.6)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    ink = material("Ink", rgb("INK"), rough=0.9)
    eye = material("Eye", (0.9, 0.35, 0.2, 1.0), rough=0.4, emission=1.6)

    add_sphere(0.19, (0, 0, 0.27), face)
    bpy.context.active_object.scale = (1.05, 0.5, 1.0)
    add_sphere(0.11, (0, -0.02, 0.16), face)
    bpy.context.active_object.scale = (1.15, 0.6, 0.7)
    add_cylinder(0.07, 0.14, (0, 0, 0.05), ink, verts=16)

    # стальной обруч и брови
    add_cylinder(0.175, 0.04, (0, 0, 0.4), metal, verts=20)
    add_torus(0.175, 0.01, (0, 0, 0.42), gold)
    for sx in (-1, 1):
        add_cube((0.07, 0.02, 0.02), (sx * 0.075, -0.1, 0.34), ink, rot=(0, 0, math.radians(sx * 18)))
        add_sphere(0.026, (sx * 0.07, -0.095, 0.29), eye)

    fit_to_frame(0.625, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "head_brute.png"))


def build_baton():
    """Дубинка/жезл прислуги: дерево, кожаная обмотка, золотое навершие."""
    reset_scene()
    setup_stage(64, 192, 0.75)

    wood = material("Wood", (0.28, 0.12, 0.07, 1.0), rough=0.8)
    leather = material("Leather", (0.1, 0.06, 0.05, 1.0), rough=0.9)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)

    add_cylinder(0.035, 0.58, (0, 0, 0.33), wood, verts=14)
    add_cylinder(0.038, 0.1, (0, 0, 0.13), leather, verts=14)
    add_cylinder(0.045, 0.03, (0, 0, 0.62), gold, verts=16)
    add_sphere(0.05, (0, 0, 0.66), gold)

    fit_to_frame(0.75, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "baton.png"))


def build_christian_sitting():
    """Кристиан за стойкой: сюртук швейцара, руки на столе, картуз. Для хаба после боя."""
    reset_scene()
    setup_stage(256, 320, 1.25)

    coat = material("Coat", rgb("SLATE"), rough=0.7)
    shirt = material("Shirt", rgb("PORCELAIN"), rough=0.6)
    wine = material("Wine", rgb("WINE"), rough=0.7)
    gold = material("Gold", rgb("GOLD"), rough=0.35, metallic=0.9)
    ink = material("Ink", rgb("INK"), rough=0.9)
    face = material("Face", rgb("PORCELAIN"), rough=0.4)
    hair = material("Hair", rgb("BONE"), rough=0.6)

    # плечи и сюртук (сидит, нижняя часть скрыта стойкой)
    add_cube((0.62, 0.3, 0.55), (0, 0, 0.36), coat)
    add_cube((0.5, 0.32, 0.12), (0, -0.02, 0.66), coat)
    add_cube((0.16, 0.02, 0.34), (0, -0.14, 0.5), shirt)
    for i in (-1, 0, 1):
        add_sphere(0.02, (i * 0.06, -0.15, 0.42 + i * 0.04), gold)
    add_cube((0.2, 0.02, 0.08), (0, -0.145, 0.63), wine)

    # руки на столе (к зрителю)
    for sx in (-1, 1):
        add_cylinder(0.05, 0.3, (sx * 0.3, -0.1, 0.42), coat, verts=10, rot=(math.radians(55), 0, 0))
        add_sphere(0.045, (sx * 0.3, -0.24, 0.36), face)

    # шея, голова, волосы, картуз
    add_cylinder(0.05, 0.1, (0, 0, 0.74), ink, verts=12)
    add_sphere(0.16, (0, 0, 0.91), face)
    bpy.context.active_object.scale = (1.0, 0.42, 1.1)
    for sx in (-1, 1):
        add_sphere(0.05, (sx * 0.13, 0.0, 0.97), hair)
    for sx in (-1, 1):
        add_sphere(0.03, (sx * 0.065, -0.07, 0.93), ink)
    add_cylinder(0.145, 0.08, (0, 0, 1.07), coat, verts=20)
    add_cylinder(0.155, 0.03, (0, 0, 1.02), gold, verts=20)
    add_cube((0.18, 0.12, 0.015), (0, -0.1, 1.0), coat)

    fit_to_frame(1.25, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "christian_sitting.png"))


def build_richter_head():
    """Голова Рихтера, Хранителя театра: длинные волосы, монокль, бородка, винный платок."""
    reset_scene()
    setup_stage(160, 160, 0.625)

    face = material("Face", rgb("PORCELAIN"), rough=0.42)
    hair = material("Hair", (0.09, 0.07, 0.07, 1.0), rough=0.85)
    gold = material("Gold", rgb("GOLD"), rough=0.3, metallic=0.9)
    ink = material("Ink", rgb("INK"), rough=0.9)
    wine = material("Wine", rgb("WINE"), rough=0.7)

    add_sphere(0.17, (0, 0, 0.28), face)
    bpy.context.active_object.scale = (0.95, 0.42, 1.12)
    add_cylinder(0.05, 0.12, (0, 0, 0.06), ink, verts=14)

    # длинные волосы по бокам и на затылке
    for sx in (-1, 1):
        add_cube((0.07, 0.16, 0.3), (sx * 0.15, 0.02, 0.25), hair)
    add_sphere(0.17, (0, 0.06, 0.36), hair)
    bpy.context.active_object.scale = (1.0, 0.7, 0.75)

    # монокль на золотой цепочке
    add_torus(0.055, 0.012, (0.075, -0.085, 0.31), gold, rot=(math.radians(90), 0, 0))
    add_sphere(0.03, (0.075, -0.085, 0.31), ink)
    for i in range(3):
        add_cube((0.012, 0.012, 0.012), (0.11 + i * 0.022, -0.08, 0.27 - i * 0.02), gold)

    # второй глаз, бровь, бородка
    add_sphere(0.026, (-0.07, -0.085, 0.315), ink)
    add_cube((0.07, 0.02, 0.018), (-0.06, -0.09, 0.37), hair, rot=(0, 0, math.radians(-8)))
    add_cube((0.05, 0.02, 0.03), (0, -0.095, 0.17), hair)

    # винный платок у шеи
    add_cube((0.16, 0.05, 0.06), (0, -0.02, 0.1), wine)
    add_sphere(0.025, (0, -0.07, 0.1), gold)

    fit_to_frame(0.625, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "head_richter.png"))


def build_bonnie_head():
    """Голова Омерзительного Бонни: шутовской колпак с бубенцами, красный нос, ухмылка."""
    reset_scene()
    setup_stage(160, 160, 0.625)

    face = material("Face", (0.9, 0.88, 0.84, 1.0), rough=0.4)
    paint = material("Paint", rgb("WINE"), rough=0.5)
    ink = material("Ink", rgb("INK"), rough=0.9)
    red = material("Red", (0.7, 0.1, 0.08, 1.0), rough=0.4)
    gold = material("Gold", rgb("GOLD"), rough=0.3, metallic=0.9)
    hat = material("Hat", (0.35, 0.08, 0.16, 1.0), rough=0.6)
    hat2 = material("Hat2", rgb("SLATE"), rough=0.6)

    add_sphere(0.17, (0, 0, 0.26), face)
    bpy.context.active_object.scale = (1.05, 0.42, 1.05)
    add_cylinder(0.05, 0.1, (0, 0, 0.05), ink, verts=12)

    # ромбы грима на щеках
    for sx in (-1, 1):
        add_cube((0.06, 0.02, 0.06), (sx * 0.13, -0.08, 0.25), paint, rot=(0, math.radians(45), 0))

    # глаза и ухмылка
    for sx in (-1, 1):
        add_sphere(0.035, (sx * 0.07, -0.09, 0.31), ink)
        add_cube((0.06, 0.02, 0.015), (sx * 0.065, -0.09, 0.35), ink, rot=(0, 0, math.radians(sx * -20)))
    add_sphere(0.035, (0, -0.11, 0.23), red)
    for i in range(4):
        add_cube((0.045, 0.015, 0.012), (-0.05 + i * 0.033, -0.095, 0.18 - (i % 2) * 0.015), ink)

    # шутовской колпак: три рога с бубенцами
    add_cylinder(0.16, 0.05, (0, 0, 0.44), hat2, verts=18)
    for sx in (-1, 0, 1):
        horn = add_cylinder(0.05, 0.22, (sx * 0.12, 0, 0.56), hat, verts=10,
                            rot=(0, math.radians(sx * 28), math.radians(sx * -20)))
        add_sphere(0.04, (sx * 0.2, 0, 0.68 + abs(sx) * 0.02), gold)

    fit_to_frame(0.625, align="bottom", margin=0.01)
    render(os.path.join(RAW_DIR, "head_bonnie.png"))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(RAW_DIR, exist_ok=True)
    build_lantern()
    build_pillar()
    build_door()
    build_chandelier()
    build_wardrobe()
    build_desk()
    build_player_head()
    build_boss_head()
    build_richter_head()
    build_bonnie_head()
    build_rapier()
    build_enemy_head_staff()
    build_enemy_head_brute()
    build_baton()
    build_christian_sitting()
    print("ALL DONE")


if __name__ == "__main__":
    main()

