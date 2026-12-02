# -*- coding: utf-8 -*-
"""Пост-обработка рендеров Blender под рисованный стиль Puppeteers of the Abyss.

Добавляет тёмный контур по силуэту, лёгкое зерно плёнки и сохраняет спрайт
в Assets/Game/Resources/Art/env под тем же именем, что и плейсхолдер.
Запуск: python Tools/blender/post_process.py
"""
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_DIR = os.path.join(ROOT, "Tools", "blender", "renders")
ART_DIR = os.path.join(ROOT, "Assets", "Game", "Resources", "Art")

# (папка в Art, имя ассета)
ASSETS = (
    ("env", "lantern"),
    ("env", "pillar"),
    ("env", "door"),
    ("env", "chandelier"),
    ("env", "wardrobe"),
    ("env", "desk"),
    ("player", "head"),
    ("player", "head_boss"),
    ("player", "head_richter"),
    ("player", "head_bonnie"),
    ("player", "blade"),
    ("player", "head_staff"),
    ("player", "head_brute"),
    ("player", "baton"),
    ("npc", "christian_sitting"),
)
INK = (10, 12, 16)
SEED = 0x50505445


def add_outline(rgba: np.ndarray, thickness: int = 2) -> np.ndarray:
    alpha = rgba[:, :, 3].astype(np.int16)
    binary = np.where(alpha > 8, 255, 0).astype(np.uint8)
    mask = Image.fromarray(binary, "L")
    dilated = np.array(mask.filter(ImageFilter.MaxFilter(thickness * 2 + 1))).astype(np.int16)
    ring = np.clip(dilated - binary.astype(np.int16), 0, 255)

    h, w = alpha.shape
    out = np.zeros((h, w, 4), dtype=np.float32)
    ink = np.array(INK, dtype=np.float32)
    out[:, :, 0] = ink[0]
    out[:, :, 1] = ink[1]
    out[:, :, 2] = ink[2]
    out[:, :, 3] = ring.astype(np.float32)

    # Накладываем сам рендер поверх контура (alpha-over).
    src = rgba.astype(np.float32)
    sa = src[:, :, 3:4] / 255.0
    da = out[:, :, 3:4] / 255.0
    out_a = sa + da * (1.0 - sa)
    safe = np.where(out_a > 0.0001, out_a, 1.0)
    out_rgb = (src[:, :, :3] * sa + out[:, :, :3] * da * (1.0 - sa)) / safe
    out[:, :, :3] = out_rgb
    out[:, :, 3] = (out_a * 255.0)[:, :, 0]
    return np.clip(out, 0, 255).astype(np.uint8)


def add_grain(rgba: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(SEED)
    h, w = rgba.shape[:2]
    noise = rng.normal(0.0, 3.2, (h, w, 1))
    rgb = rgba[:, :, :3].astype(np.float32)
    visible = (rgba[:, :, 3:4] > 8).astype(np.float32)
    rgb = np.clip(rgb + noise * visible, 0, 255)
    rgba[:, :, :3] = rgb.astype(np.uint8)
    return rgba


def process(folder: str, name: str) -> None:
    raw_path = os.path.join(RAW_DIR, name + ".png")
    if not os.path.exists(raw_path):
        print("SKIP (no render):", raw_path)
        return

    image = Image.open(raw_path).convert("RGBA")

    # Мягко гасим пересвет эмиссии, чтобы материал читался в тёмном театре.
    arr = np.array(image)
    rgb = arr[:, :, :3].astype(np.float32)
    rgb = np.clip(rgb * 0.94, 0, 255)
    arr[:, :, :3] = rgb.astype(np.uint8)

    arr = add_outline(arr, thickness=2)
    arr = add_grain(arr)

    out_dir = os.path.join(ART_DIR, folder)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, name + ".png")
    Image.fromarray(arr, "RGBA").save(out_path)
    print("SAVED", out_path, arr.shape[1], "x", arr.shape[0])


def main() -> None:
    for folder, name in ASSETS:
        process(folder, name)


if __name__ == "__main__":
    main()
