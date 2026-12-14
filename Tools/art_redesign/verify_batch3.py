#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 3 acceptance checks for PUPPETEERS OF THE ABYSS (task-9).

Verifies prepared/installed assets (never modifies anything):

  poses : source sheet -> 8 main connected components, green edges, no clipped components;
          target dir = .../characters/<id>/poses with exactly the 8 names + body.png;
          sizes, transparent borders, foot-centering, idle == body.
  fg    : source green screen; target = .../env/fg_<id>.png 2048x1152 RGBA;
          alpha coverage / transparent centre / no green spill; overscan safety vs
          the constants of ParallaxBackdrop.cs (read-only).
  anim  : target = .../characters/<player>/anim; exact clip names + two-digit numbering
          from 00 without gaps; expected counts (4/6/4/3/5/2/5); per-frame size/alpha/
          foot-centering; optional --source-dir checks the raw 2x2 / 3x2 / 3+2 sheets.

Exit code 0 = PASS, 1 = FAIL.  Examples:
  python Tools/art_redesign/verify_batch3.py poses --source Tools/art_redesign/source/hero_poses_8_neon.jpg --id player --target <staging>/characters/player/poses
  python Tools/art_redesign/verify_batch3.py fg --id ice --source Tools/art_redesign/source/batch3/fg_ice_neon.jpg --target <staging>/env/fg_ice.png
  python Tools/art_redesign/verify_batch3.py anim --id player --target <staging>/characters/player/anim --source-dir Tools/art_redesign/source/batch3
"""
import argparse
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare_batch3 as prep  # noqa: E402

LEVELS = {  # id: (width_cells, height_cells, camera ortho size) - from Resources/Levels/*.txt
    "tutorial": (108, 20, 6.8), "arena": (84, 22, 7.4), "foyer": (140, 20, 7.4),
    "opera": (160, 22, 7.8), "circus": (150, 20, 7.6), "trial": (64, 18, 7.2),
    "workshop": (150, 22, 7.4), "ice": (160, 24, 7.6), "corridor": (120, 20, 7.2),
    "cabinet": (60, 20, 7.4),
}


class Report:
    def __init__(self, title):
        self.title = title
        self.oks = 0
        self.fails = []
        self.warns = []

    def ok(self, msg):
        self.oks += 1
        print("  [OK]   " + msg)

    def fail(self, msg):
        self.fails.append(msg)
        print("  [FAIL] " + msg)

    def warn(self, msg):
        self.warns.append(msg)
        print("  [WARN] " + msg)

    def check(self, cond, ok_msg, fail_msg=None):
        if cond:
            self.ok(ok_msg)
            return True
        self.fail(fail_msg if fail_msg is not None else ok_msg)
        return False

    def finish(self):
        print("-" * 78)
        if self.fails:
            print("RESULT: FAIL  (%d ok, %d fail, %d warn) - %s" % (
                self.oks, len(self.fails), len(self.warns), self.title))
            for f in self.fails:
                print("  FAIL: " + f)
            return 1
        print("RESULT: PASS  (%d ok, %d warn) - %s" % (self.oks, len(self.warns), self.title))
        for w in self.warns:
            print("  WARN: " + w)
        return 0


def _open_rgba(path):
    im = Image.open(path)
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    return im


def _check_backdrop_constants(rep):
    """Read ParallaxBackdrop.cs (read-only) and verify fg overscan / drift / dim numbers."""
    src_path = prep.ROOT / "Assets" / "Game" / "Scripts" / "Level" / "ParallaxBackdrop.cs"
    if not src_path.exists():
        rep.warn("ParallaxBackdrop.cs not found; overscan check skipped")
        return
    src = src_path.read_text(encoding="utf-8", errors="replace")

    def cf(name, default):
        m = re.search(r"const\s+float\s+" + re.escape(name) + r"\s*=\s*([0-9.]+)f?", src)
        return float(m.group(1)) if m else default

    overscan = cf("Overscan", 1.10)
    fg_over = cf("ForegroundOverscan", 1.10)
    fg_mul = cf("ForegroundDriftMul", 1.20)
    max_dx = cf("MaxDriftX", 0.85)
    max_dy = cf("MaxDriftY", 0.30)
    brightness = cf("ArtBrightness", 0.80)
    haze = cf("HazeAlpha", 0.07)
    print("  constants: Overscan=%.2f ForegroundOverscan=%.2f ForegroundDriftMul=%.2f "
          "MaxDriftX=%.2f MaxDriftY=%.2f ArtBrightness=%.2f HazeAlpha=%.2f" % (
              overscan, fg_over, fg_mul, max_dx, max_dy, brightness, haze))
    worst = 1e9
    worst_id = ""
    for lid, (W, H, S) in LEVELS.items():
        vh = 2.0 * S
        vw = vh * 16.0 / 9.0
        for tag, ov in (("bg", overscan), ("fg", fg_over)):
            bw = vw * ov
            bh = vh * ov
            mx = max(0.0, (bw - vw) * 0.5)
            my = max(0.0, (bh - vh) * 0.5)
            dx = min(max_dx, max(0.0, (W - vw) * 0.5) * 0.025)
            dy = min(max_dy, max(0.0, (H - vh) * 0.5) * 0.020)
            mul = fg_mul if tag == "fg" else 1.0
            used_x = min(dx * mul, mx * 0.85) if tag == "fg" else dx
            used_y = min(dy * mul, my * 0.85) if tag == "fg" else dy
            left = mx - used_x
            if left < worst:
                worst = left
                worst_id = "%s/%s" % (lid, tag)
    rep.check(worst > 0.15, "overscan safe for 16:9 levels (min margin left=%.2f units on %s)" % (worst, worst_id),
              "overscan margin too small (%.2f units on %s)" % (worst, worst_id))
    dim = 1.0 - brightness * (1.0 - haze)
    rep.check(0.18 <= dim <= 0.30, "backdrop dim=%.1f%% (ArtBrightnessxhaze; target 20-25%%)" % (dim * 100.0),
              "backdrop dim %.1f%% outside 18-30%%" % (dim * 100.0))


def _check_green_source(rep, im, kind):
    gs = prep.green_stats(im)
    print("  source %s | green_frac %.3f border %.3f corners %.3f" % (
        prep.fmt_size(im.size), gs["green_frac"], gs["border_green_frac"], gs["corner_green_frac"]))
    if kind == "poses":
        rep.check(gs["corner_green_frac"] >= 0.75 and gs["border_green_frac"] >= 0.80,
                  "green edges OK (corners %.2f, border %.2f)" % (gs["corner_green_frac"], gs["border_green_frac"]),
                  "green edges WEAK (corners %.2f, border %.2f) - sheet may be cropped/clipped" % (
                      gs["corner_green_frac"], gs["border_green_frac"]))
        rep.check(gs["green_frac"] >= 0.30, "green background %.1f%% of sheet" % (gs["green_frac"] * 100.0),
                  "only %.1f%% green - is this a #00FF00 sheet?" % (gs["green_frac"] * 100.0))
    elif kind == "fg":
        rep.check(gs["green_frac"] >= 0.10, "green background %.1f%% of source" % (gs["green_frac"] * 100.0),
                  "only %.1f%% green in source; expected #00FF00 centre aperture" % (gs["green_frac"] * 100.0))
        arr = np.asarray(im.convert("RGB")).astype(np.float32)
        dom = arr[..., 1] - np.maximum(arr[..., 0], arr[..., 2])
        h, w = dom.shape
        c = dom[h // 5: h - h // 5, w // 5: w - w // 5]
        cf = float((c > 96).mean())
        print("  green centre (60%% box): %.3f (prompt expects 70-75%% empty)" % cf)
        if cf < 0.30:
            rep.warn("centre green only %.2f - foreground may not be an aperture frame" % cf)
    return gs


def _pose_checks(rep, im, name, tol_min=12.0, tol_frac=0.025, max_side=4096):
    """RGBA/foot/border/size checks for a single pose/frame. Returns dict or None."""
    w, h = im.size
    a = np.asarray(im)[..., 3]
    nonzero = int((a > 30).sum())
    err = prep.foot_centroid_x(im) - w * 0.5
    tol = max(tol_min, tol_frac * w)
    bmax = prep.border_alpha_max(im)
    ys = np.where((a > 30).any(axis=1))[0]
    bottom_gap = int(h - 1 - ys.max()) if len(ys) else h
    ok_alpha = nonzero > 100
    ok_border = bmax <= 8
    ok_gap = 0 <= bottom_gap <= 4
    ok_foot = abs(err) <= tol
    ok_size = 16 <= w <= max_side and 16 <= h <= max_side
    rep.check(ok_alpha, "%-14s alpha pixels=%d" % (name, nonzero),
              "%-14s almost empty (alpha pixels=%d)" % (name, nonzero))
    rep.check(ok_border, "%-14s border transparent (alpha max=%d)" % (name, bmax),
              "%-14s touches canvas border (alpha max=%d) - clipped?" % (name, bmax))
    rep.check(ok_gap, "%-14s bottom gap=%d px (<=4; P.BodyFoot anchor)" % (name, bottom_gap),
              "%-14s bottom gap=%d px (>4; feet not on lower edge)" % (name, bottom_gap))
    rep.check(ok_foot, "%-14s foot-centre err %+.1f px <= tol %.1f px" % (name, err, tol),
              "%-14s foot-centre err %+.1f px > tol %.1f px" % (name, err, tol))
    rep.check(ok_size, "%-14s size %s within limits" % (name, prep.fmt_size((w, h))),
              "%-14s size %s outside 16..%d" % (name, prep.fmt_size((w, h)), max_side))
    return {"name": name, "size": (w, h), "err": err, "tol": tol, "border": bmax, "gap": bottom_gap,
            "ok": ok_alpha and ok_border and ok_gap and ok_foot and ok_size}


def verify_poses(args):
    rep = Report("poses %s" % args.id)
    target = Path(args.target) if args.target else (prep.CHARACTERS / args.id / "poses")
    names = [n.strip() for n in args.names.split(",") if n.strip()]
    if len(names) != args.rows * args.cols:
        raise SystemExit("--names count != rows*cols")

    print("== verify poses: %s ==" % args.id)
    print("target: %s" % target)

    # --- target path ("попадание в target"): .../characters/<id>/poses + body.png sibling
    lparts = [p.lower() for p in target.parts]
    rep.check(target.name.lower() == "poses" and len(target.parts) >= 3
              and lparts[-2] == args.id.lower() and lparts[-3] == "characters",
              "target path is .../characters/%s/poses" % args.id,
              "target path does not end with characters/%s/poses: %s" % (args.id, target))
    rep.check(target.is_dir(), "target directory exists", "target directory missing: %s" % target)
    if not target.is_dir():
        return rep.finish()

    # --- source sheet: 8 components + green edges
    if args.source:
        sp = Path(args.source)
        if not sp.exists():
            rep.fail("source sheet missing: %s" % sp)
        else:
            im = Image.open(sp)
            _check_green_source(rep, im, "poses")
            keyed = prep.key_green(im)
            alpha = np.asarray(keyed)[..., 3]
            lab, comps = prep.label_components(alpha, thr=30)
            main = [c for c in comps if c["area"] >= args.min_area]
            small = [c for c in comps if c["area"] < args.min_area]
            expected = args.rows * args.cols
            rep.check(len(main) == expected,
                      "components: %d main (expected %d), %d small ignored (min_area=%d)" % (
                          len(main), expected, len(small), args.min_area),
                      "components: %d main != expected %d (small=%d) - cannot enumerate 8 poses" % (
                          len(main), expected, len(small)))
            if len(main) == expected:
                w, h = im.size
                touch = [c for c in main if c["x0"] <= 2 or c["y0"] <= 2 or c["x1"] >= w - 3 or c["y1"] >= h - 3]
                rep.check(not touch, "all %d main components inside sheet margins (no clipped pose)" % len(main),
                          "%d main component(s) touch sheet border (clipped pose?)" % len(touch))
                groups = prep.group_rows(main, args.rows)
                ordered = [c for row in groups for c in row]
                print("  component enumeration (row-major):")
                for i, c in enumerate(ordered[:expected]):
                    print("    %2d %-14s bbox=(%d,%d)-(%d,%d) area=%d" % (
                        i + 1, names[i], c["x0"], c["y0"], c["x1"], c["y1"], c["area"]))
                if args.absorb_radius > 0:
                    print("  note: prepare used --absorb-radius %d (check still counts main comps only)" % args.absorb_radius)
    else:
        rep.warn("--source sheet not given: component enumeration skipped")

    # --- files
    pose_paths = {n: target / (n + ".png") for n in names}
    missing = [n for n, p in pose_paths.items() if not p.exists()]
    rep.check(not missing, "all %d pose files present" % len(names),
              "missing pose files: %s" % ", ".join(missing))
    body = target.parent / "body.png"
    rep.check(body.exists(), "body.png present next to poses/", "body.png missing next to poses/: %s" % body)
    extras = sorted(p.name for p in target.glob("*.png") if p.stem not in names)
    if extras:
        rep.warn("extra files in poses/: %s (runtime ignores them; remove stale backups)" % ", ".join(extras))

    # --- per pose checks
    print("  %-14s %-11s %-12s %-10s %s" % ("pose", "size", "foot err px", "tol px", "border a"))
    results = []
    for n in names:
        p = pose_paths[n]
        if not p.exists():
            continue
        im = _open_rgba(p)
        r = _pose_checks(rep, im, n)
        if r:
            results.append(r)
            print("  %-14s %-11s %+10.2f %-10.1f %d" % (n, prep.fmt_size(im.size), r["err"], r["tol"], r["border"]))

    # idle == body and target idle height
    if pose_paths["idle"].exists() and body.exists():
        idle = _open_rgba(pose_paths["idle"])
        body_im = _open_rgba(body)
        same_size = idle.size == body_im.size
        rep.check(same_size, "idle.png == body.png size %s (bodyNorm anchor)" % (prep.fmt_size(idle.size),),
                  "idle.png %s != body.png %s" % (prep.fmt_size(idle.size), prep.fmt_size(body_im.size)))
        if same_size:
            same_px = bool(np.array_equal(np.asarray(idle), np.asarray(body_im)))
            if same_px:
                rep.ok("idle.png and body.png are pixel-identical")
            else:
                rep.warn("idle.png and body.png have same size but differ in pixels (update body.png = idle)")
        if args.expect_idle_h is not None:
            rep.check(abs(idle.size[1] - args.expect_idle_h) <= 2,
                      "idle height %d == expected %d (+/-2)" % (idle.size[1], args.expect_idle_h),
                      "idle height %d != expected %d (+/-2)" % (idle.size[1], args.expect_idle_h))

    # target directory name / id sanity: body sibling
    return rep.finish()


def verify_fg(args):
    rep = Report("fg %s" % args.id)
    target = Path(args.target) if args.target else (prep.ENV / ("fg_%s.png" % args.id))
    print("== verify fg: %s ==" % args.id)
    print("target: %s" % target)

    lparts = [p.lower() for p in target.parts]
    rep.check(target.name.lower() == ("fg_%s.png" % args.id).lower()
              and len(target.parts) >= 2 and lparts[-2] == "env",
              "target path is .../env/fg_%s.png" % args.id,
              "target path does not end with env/fg_%s.png: %s" % (args.id, target))

    # --- source
    if args.source:
        sp = Path(args.source)
        if not sp.exists():
            rep.fail("source missing: %s" % sp)
        else:
            sim = Image.open(sp)
            gs = prep.green_stats(sim)
            has_green = gs["green_frac"] >= 0.10
            has_alpha = prep.has_useful_alpha(sim)
            if has_green:
                _check_green_source(rep, sim, "fg")
            elif has_alpha:
                print("  source %s: alpha channel present, green_frac %.3f -> already-keyed source accepted" % (
                    prep.fmt_size(sim.size), gs["green_frac"]))
                rep.ok("source is pre-keyed RGBA (alpha accepted)")
            else:
                if args.allow_opaque:
                    rep.warn("source has no green and no alpha (allowed via --allow-opaque; not a real fg source)")
                else:
                    rep.fail("source has no green screen and no alpha (use --allow-opaque for a mock test)")
    else:
        rep.warn("--source not given: green-screen source check skipped")

    if not target.exists():
        rep.fail("target missing: %s" % target)
        return rep.finish()

    # --- target image
    im = Image.open(target)
    rep.check(im.size == (2048, 1152), "size %s == 2048x1152 (16:9)" % (prep.fmt_size(im.size),),
              "size %s != 2048x1152" % (prep.fmt_size(im.size),))
    rep.check(im.mode == "RGBA", "mode RGBA (has alpha)", "mode %s (need RGBA)" % im.mode)
    rgba = im.convert("RGBA")
    a = np.asarray(rgba)[..., 3].astype(np.float32) / 255.0
    rgb = np.asarray(rgba)[..., :3].astype(np.float32)
    dom = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    coverage = float((a > 0.1).mean())
    centre = float(a[a.shape[0] // 4: a.shape[0] - a.shape[0] // 4,
                     a.shape[1] // 4: a.shape[1] - a.shape[1] // 4].mean())
    edge = float(np.concatenate([
        a[:max(1, a.shape[0] // 6)].ravel(), a[:, :max(1, a.shape[1] // 12)].ravel(),
        a[:, -max(1, a.shape[1] // 12):].ravel(), a[-max(1, a.shape[0] // 12):].ravel()]).mean())
    spill = float(((dom > 60) & (a > 0.1)).mean())
    print("  alpha: min=%.2f max=%.2f mean=%.3f coverage=%.1f%% | centre mean=%.3f edge mean=%.3f | green spill=%.4f" % (
        float(a.min()), float(a.max()), float(a.mean()), coverage * 100.0, centre, edge, spill))
    rep.check(a.min() < 0.5 and a.max() > 0.5, "alpha has both transparent and opaque pixels",
              "alpha is degenerate (min %.2f, max %.2f)" % (a.min(), a.max()))
    rep.check(0.05 <= coverage <= 0.97, "alpha coverage %.1f%% within 5-97%%" % (coverage * 100.0),
              "alpha coverage %.1f%% outside 5-97%%" % (coverage * 100.0))
    rep.check(spill <= 0.02, "green spill %.2f%% <= 2%%" % (spill * 100.0),
              "green spill %.2f%% > 2%% - key/despill issue" % (spill * 100.0))
    if centre <= edge:
        rep.ok("aperture centre is more transparent than edges (centre %.3f <= edge %.3f)" % (centre, edge))
    else:
        rep.warn("centre alpha %.3f > edge alpha %.3f - not an aperture frame (allowed for silhouette fg)" % (centre, edge))

    # --- overscan/dim vs ParallaxBackdrop.cs constants
    _check_backdrop_constants(rep)
    return rep.finish()


def verify_anim(args):
    rep = Report("anim %s" % args.id)
    target = Path(args.target) if args.target else (prep.CHARACTERS / args.id / "anim")
    print("== verify anim: %s ==" % args.id)
    print("target: %s" % target)

    lparts = [p.lower() for p in target.parts]
    rep.check(target.name.lower() == "anim" and len(target.parts) >= 3
              and lparts[-2] == args.id.lower() and lparts[-3] == "characters",
              "target path is .../characters/%s/anim" % args.id,
              "target path does not end with characters/%s/anim: %s" % (args.id, target))
    if not target.is_dir():
        rep.fail("target anim directory missing: %s" % target)
        return rep.finish()

    files = sorted([p for p in target.iterdir() if p.is_file() and p.suffix.lower() == ".png"])
    rx = re.compile(r"^([a-z0-9]+)_(\d{2})\.png$")
    by_clip = {}
    stray = []
    for p in files:
        m = rx.match(p.name)
        if not m:
            stray.append(p.name)
            continue
        by_clip.setdefault(m.group(1), []).append((int(m.group(2)), p))
    if stray:
        rep.warn("non-contract PNG names ignored: %s" % ", ".join(stray))

    unknown = sorted(set(by_clip) - set(prep.HERO_CLIPS))
    rep.check(not unknown, "clip names are exactly the 7 task-10 clips",
              "unknown clip name(s): %s (allowed: %s)" % (", ".join(unknown), ", ".join(prep.HERO_CLIPS)))

    all_ok = True
    n_frames_total = 0
    for clip in prep.HERO_CLIPS:
        expected = prep.HERO_COUNTS[clip]
        got = sorted(by_clip.get(clip, []), key=lambda t: t[0])
        nums = [n for n, _ in got]
        present = len(got) > 0
        if not present:
            if args.allow_missing_clips:
                rep.warn("clip %-6s missing (allowed; runtime falls back to poses/body)" % clip)
                continue
            rep.fail("clip %-6s missing %d frames expected" % (clip, expected))
            all_ok = False
            continue
        contiguous = nums == list(range(len(nums))) and (len(nums) == expected)
        if len(nums) != expected:
            msg = "clip %-6s has %d frames, expected %d (nums=%s)" % (clip, len(nums), expected, nums)
            if args.allow_missing_clips and len(nums) < expected:
                rep.warn(msg)
            else:
                rep.fail(msg)
                all_ok = False
        if nums != list(range(len(nums))):
            rep.fail("clip %-6s numbering has gaps / not from 00: %s" % (clip, nums))
            all_ok = False
        if contiguous:
            rep.ok("clip %-6s %d frames %02d..%02d (expected %d); %s" % (
                clip, len(nums), nums[0], nums[-1], expected, prep.HERO_TIMINGS[clip]))
        sizes = []
        for n, p in got:
            im = _open_rgba(p)
            r = _pose_checks(rep, im, p.stem, tol_min=12.0, tol_frac=0.025)
            if r:
                sizes.append(r["size"])
            if r is None or not r["ok"]:
                all_ok = False
            n_frames_total += 1
        if sizes:
            print("         sizes: " + ", ".join(prep.fmt_size(s) for s in sizes))
        if clip == "idle" and got:
            ih = _open_rgba(got[0][1]).size[1]
            rep.check(880 <= ih <= 920, "idle_00 height=%d px (~900 px scale anchor)" % ih,
                      "idle_00 height=%d px is not ~900 px (scale drift vs bodyNorm/poses)" % ih)

    body = target.parent / "body.png"
    if not body.exists():
        rep.warn("sibling body.png missing (%s); bodyNorm anchor will fall back" % body)
    else:
        rep.ok("body.png anchor present: %s" % prep.fmt_size(Image.open(body).size))

    # optional raw-sheet checks (green edges + component count per clip)
    if args.source_dir:
        sd = Path(args.source_dir)
        for clip in prep.HERO_CLIPS:
            raw = sd / prep.HERO_RAW[clip]
            if not raw.exists():
                if args.allow_missing_clips:
                    rep.warn("raw sheet for %s missing: %s" % (clip, raw))
                else:
                    rep.fail("raw sheet for %s missing: %s" % (clip, raw))
                continue
            im = Image.open(raw)
            gs = prep.green_stats(im)
            keyed = prep.key_green(im)
            lab, comps = prep.label_components(np.asarray(keyed)[..., 3], thr=30)
            main = [c for c in comps if c["area"] >= args.min_area]
            expected = prep.HERO_COUNTS[clip]
            ok_green = gs["corner_green_frac"] >= 0.75 and gs["border_green_frac"] >= 0.80
            ok_n = len(main) == expected
            rep.check(ok_green and ok_n,
                      "raw %-22s %s | green %.2f/corner %.2f | components %d/%d" % (
                          prep.HERO_RAW[clip], prep.fmt_size(im.size), gs["green_frac"],
                          gs["corner_green_frac"], len(main), expected),
                      "raw %-22s green/comp mismatch: green %.2f corner %.2f comps %d expected %d" % (
                          prep.HERO_RAW[clip], gs["green_frac"], gs["corner_green_frac"], len(main), expected))
            if ok_n:
                W, H = im.size
                touch = [c for c in main if c["x0"] <= 2 or c["y0"] <= 2 or c["x1"] >= W - 3 or c["y1"] >= H - 3]
                if touch:
                    rep.fail("raw %s: %d frame(s) touch sheet border" % (clip, len(touch)))

    print("  total frames: %d" % n_frames_total)
    return rep.finish()



def verify_plate(args):
    """Check a prepared world/prop plate (bg_director_arena, door_portal, playbill_*, v2_*)."""
    rep = Report("plate " + args.target)
    rel = args.target.replace("\\", "/")
    target = (Path(args.art_root) if args.art_root else prep.ART) / rel
    print("== verify plate: %s ==" % rel)
    print("target: %s" % target)
    allowed = (rel == "env/bg_director_arena.png" or rel == "env/door_portal.png"
               or rel in ("posters/playbill_ice.png", "posters/playbill_corridor.png", "posters/playbill_cabinet.png")
               or re.match(r"^posters/v2_[a-z0-9_]+\.png$", rel))
    rep.check(bool(allowed), "target is in the Batch 3 world/props naming list",
              "target %r is not one of the planned Batch 3 world/props names" % rel)
    rep.check(target.exists(), "target exists", "target missing: %s" % target)
    if not target.exists():
        return rep.finish()

    W, H, fit = prep._plate_geometry(rel, None, None, None)
    im = Image.open(target)
    rep.check(im.size == (W, H), "size %s == expected %dx%d" % (prep.fmt_size(im.size), W, H),
              "size %s != expected %dx%d" % (prep.fmt_size(im.size), W, H))
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba)
    a = arr[..., 3].astype(np.float32) / 255.0
    rgb = arr[..., :3].astype(np.float32)
    dom = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    coverage = float((a > 0.1).mean())
    spill = float(((dom > 60) & (a > 0.1)).mean())
    print("  alpha: min=%.2f max=%.2f coverage=%.1f%% | mode=%s | green spill=%.4f" % (
        float(a.min()), float(a.max()), coverage * 100.0, im.mode, spill))
    if rel == "env/door_portal.png":
        ys, xs = np.where(a > 0.2)
        if len(xs):
            bottom_gap = int(H - 1 - ys.max())
            xc = (xs.min() + xs.max()) * 0.5
            rep.check(0 <= bottom_gap <= 3, "door bottom gap=%d px (P.Base anchor)" % bottom_gap,
                      "door bottom gap=%d px (P.Base anchor expects <=3)" % bottom_gap)
            rep.check(abs(xc - W * 0.5) <= max(4.0, W * 0.04),
                      "door alpha bbox horizontally centred (%.1f vs %.1f)" % (xc, W * 0.5),
                      "door alpha bbox off-centre (%.1f vs %.1f)" % (xc, W * 0.5))
            rep.check(0.05 <= coverage <= 0.95, "door alpha coverage %.1f%%" % (coverage * 100.0),
                      "door alpha coverage %.1f%% looks wrong (opaque rectangle?)" % (coverage * 100.0))
    else:
        rep.check(im.size == (W, H), "plate has the planned full-frame size", "plate size mismatch")
        if rel.startswith("env/"):
            # opaque painted arena backdrop: allow RGB or RGBA, but must not be mostly transparent
            rep.check(coverage >= 0.90, "background coverage %.1f%% (opaque)" % (coverage * 100.0),
                      "background coverage %.1f%% — not an opaque 16:9 plate" % (coverage * 100.0))
        else:
            rep.check(0.80 <= coverage <= 1.0, "poster coverage %.1f%%" % (coverage * 100.0),
                      "poster coverage %.1f%% (should be a full 3:4 sheet)" % (coverage * 100.0))
    if spill > 0.02:
        rep.warn("green spill %.2f%% > 2%% (poster/door key issue?)" % (spill * 100.0))
    else:
        rep.ok("no green spill (%.2f%%)" % (spill * 100.0))

    if args.source:
        sp = Path(args.source)
        if not sp.exists():
            rep.fail("source missing: %s" % sp)
        else:
            sim = Image.open(sp)
            gs = prep.green_stats(sim)
            print("  source %s | green_frac %.3f corners %.3f border %.3f" % (
                prep.fmt_size(sim.size), gs["green_frac"], gs["corner_green_frac"], gs["border_green_frac"]))
            if gs["green_frac"] >= 0.05 or gs["corner_green_frac"] >= 0.5:
                rep.ok("source has green background (will be keyed by prepare_batch3.py)")
            elif prep.has_useful_alpha(sim):
                rep.ok("source is already RGBA (alpha accepted)")
            else:
                rep.ok("source is an opaque full-bleed plate (no key needed)")
    else:
        rep.warn("--source not given: source check skipped")
    return rep.finish()


# ============================================================================
# CLI
# ============================================================================

def build_parser():
    p = argparse.ArgumentParser(description="Batch 3 acceptance checks (read-only).")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("poses", help="verify characters/<id>/poses/*.png (+ optional source sheet)")
    sp.add_argument("--id", required=True)
    sp.add_argument("--target", default=None, help="poses dir (default: Assets/.../characters/<id>/poses)")
    sp.add_argument("--source", default=None, help="optional raw 2x4 green sheet for component/green checks")
    sp.add_argument("--names", default=",".join(prep.POSE_NAMES))
    sp.add_argument("--rows", type=int, default=2)
    sp.add_argument("--cols", type=int, default=4)
    sp.add_argument("--min-area", type=int, default=1200)
    sp.add_argument("--absorb-radius", type=int, default=0)
    sp.add_argument("--expect-idle-h", type=int, default=None)
    sp.set_defaults(func=verify_poses)

    sf = sub.add_parser("fg", help="verify env/fg_<id>.png + optional green source")
    sf.add_argument("--id", required=True)
    sf.add_argument("--target", default=None, help="fg target (default: Assets/.../env/fg_<id>.png)")
    sf.add_argument("--source", default=None)
    sf.add_argument("--allow-opaque", action="store_true", help="allow non-green opaque source (mock tests only)")
    sf.set_defaults(func=verify_fg)

    sa = sub.add_parser("anim", help="verify characters/<id>/anim/<clip>_<NN>.png")
    sa.add_argument("--id", default="player")
    sa.add_argument("--target", default=None, help="anim dir (default: Assets/.../characters/<id>/anim)")
    sa.add_argument("--source-dir", default=None, help="optional dir with hero_anim_*_neon.jpg raws")
    sa.add_argument("--min-area", type=int, default=1200)
    sa.add_argument("--allow-missing-clips", action="store_true",
                    help="partial delivery OK: missing clips are warnings; numbering/gaps still checked")
    sa.set_defaults(func=verify_anim)

    sl = sub.add_parser("plate", help="verify a Batch 3 world/prop plate (bg/door/playbill/poster)")
    sl.add_argument("--target", required=True, help="relative to Resources/Art, e.g. env/bg_director_arena.png")
    sl.add_argument("--source", default=None)
    sl.add_argument("--art-root", default=None, help="override Resources/Art root (e.g. staging root for a dry test)")
    sl.set_defaults(func=verify_plate)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
