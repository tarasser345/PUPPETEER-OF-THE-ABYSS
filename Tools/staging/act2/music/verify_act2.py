"""Verify the Act II soundtrack: format, level, loop seam, durations, pulse, key.

Usage (from Tools/staging/act2/music):
    python verify_act2.py

Exit code 0 = all checks passed.  Reads numpy + stdlib only; writes
``verification_report.json`` next to this file.
"""

from __future__ import annotations

import json
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100

# id -> (min duration, max duration)  (finale is the short cue by design)
DURATION_RANGES = {
    "theme_workshop": (45.0, 80.0),
    "boss_puppeteer": (45.0, 80.0),
    "theme_act2_finale": (30.0, 45.0),
}

# cues with a strict beat; the finale is a slow dirge (pulse is measured but not required)
RHYTHMIC = {"theme_workshop": 72, "boss_puppeteer": 140}
ADVISORY_BPM = {"theme_act2_finale": 60}

# declared key -> (root pitch class, fifth pitch class) in the given mapping
PITCH_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
EXPECTED_KEY = {
    "theme_workshop": ("D", "A"),       # D minor (Aeolian)
    "boss_puppeteer": ("D", "A"),       # D minor (harmonic)
    "theme_act2_finale": ("D", "A"),    # D minor / Phrygian
}

REQUIRED = {"id", "path", "durationSec", "bpm", "key", "mood", "playAt", "loop",
            "gainDb", "seam", "loopSeamRatio", "aWeightedRmsDbfs", "peakDbfs"}


def read_wav(path):
    with wave.open(path, "rb") as w:
        rate = w.getframerate()
        channels = w.getnchannels()
        bits = w.getsampwidth() * 8
        frames = w.getnframes()
        raw = w.readframes(frames)
    data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    stereo = np.stack([data[0::2], data[1::2]])
    return stereo, rate, channels, bits


def db(x):
    return 20.0 * np.log10(max(1e-12, x))


def onset_autocorr(x, rate):
    """Spectral-flux novelty curve and its normalised autocorrelation."""
    hop = 512
    win = 1024
    if len(x) < win * 4:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop]
    frames = frames[: (len(x) - win) // hop]
    mag = np.abs(np.fft.rfft(frames * np.hanning(win), axis=1))
    flux = np.maximum(mag[1:] - mag[:-1], 0.0).sum(axis=1)
    flux = flux - flux.mean()
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    ac /= ac[0] + 1e-12
    return ac, rate / float(hop)


def beat_presence(x, rate, bpm):
    """Autocorrelation peak at the declared beat period vs. all tempi 50..200."""
    result = onset_autocorr(x, rate)
    if result is None:
        return None
    ac, fps = result

    def value(lag):
        if 1 <= lag < len(ac) - 1:
            return float(max(ac[lag - 1], ac[lag], ac[lag + 1]))
        return 0.0

    lag = int(round(60.0 / bpm * fps))
    beat = value(lag)
    maximum = max(value(int(round(60.0 / b * fps))) for b in range(50, 201))
    return beat, maximum, beat / max(1e-9, maximum)


def chroma_profile(mono, rate):
    """Average pitch-class energy (65 Hz..2 kHz) -> 12 values, max == 1."""
    win = 8192
    hop = 4096
    frames = np.lib.stride_tricks.sliding_window_view(mono, win)[::hop]
    frames = frames[: max(1, (len(mono) - win) // hop)]
    mag = np.abs(np.fft.rfft(frames * np.hanning(win), axis=1))
    freqs = np.fft.rfftfreq(win, 1.0 / rate)
    keep = (freqs >= 65.0) & (freqs <= 2000.0)
    freqs = freqs[keep]
    mag = mag[:, keep]
    pcs = (np.round(12.0 * np.log2(freqs / 440.0)).astype(int) + 9) % 12
    chroma = np.zeros(12, dtype=np.float64)
    for k in range(12):
        chroma[k] = float(mag[:, pcs == k].sum())
    peak = float(np.max(chroma))
    return chroma / peak if peak > 0 else chroma


def check_track(entry):
    track_id = entry["id"]
    path = os.path.join(HERE, os.path.basename(entry["path"]))
    if not os.path.exists(path):
        return {"id": track_id, "ok": False, "errors": ["file missing: " + path]}

    x, rate, channels, bits = read_wav(path)
    n = x.shape[1]
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    errors = []

    # -- format ------------------------------------------------------------
    if rate != SR:
        errors.append("sample rate %d" % rate)
    if channels != 2:
        errors.append("channels %d" % channels)
    if bits != 16:
        errors.append("bit depth %d" % bits)

    # -- level -------------------------------------------------------------
    if peak >= 0.999:
        errors.append("CLIPPING")
    if not (-3.25 <= db(peak) <= -2.75):
        errors.append("peak %.2f not -3.0 dBFS" % db(peak))
    if not (-32.0 <= db(rms) <= -13.0):
        errors.append("RMS %.1f outside sane range" % db(rms))
    if not (-14.0 <= float(entry.get("gainDb", 0.0)) <= 2.0):
        errors.append("gainDb %.1f outside -14..+2" % float(entry.get("gainDb", 0.0)))

    # -- duration ----------------------------------------------------------
    duration = n / float(rate)
    if abs(duration - float(entry["durationSec"])) > 0.01:
        errors.append("duration mismatch manifest")
    lo, hi = DURATION_RANGES[track_id]
    if not (lo <= duration <= hi):
        errors.append("duration %.2fs outside %.0f..%.0f" % (duration, lo, hi))

    # -- loop seam ---------------------------------------------------------
    seam_ratio = None
    seam_jump = None
    if entry.get("loop", True):
        seam_jump = float(max(abs(x[0, 0] - x[0, -1]), abs(x[1, 0] - x[1, -1])))
        diffs = np.abs(np.diff(x, axis=1))
        typical = float(np.percentile(diffs, 99.5))
        seam_ratio = seam_jump / max(1e-9, typical)
        if seam_ratio > 1.6:
            errors.append("loop seam discontinuity ratio %.2f" % seam_ratio)
        if not entry.get("seam", {}).get("sampleExact", False):
            errors.append("manifest seam.sampleExact is not true")

    # -- stereo / spectrum -------------------------------------------------
    corr = float(np.corrcoef(x[0], x[1])[0, 1])
    if not (-0.2 <= corr <= 0.999):
        errors.append("stereo correlation %.2f" % corr)
    spec = np.abs(np.fft.rfft(x[0])) ** 2
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    low = float(np.sum(spec[(freqs >= 20) & (freqs < 120)]))
    mid = float(np.sum(spec[(freqs >= 250) & (freqs < 2500)]))
    high = float(np.sum(spec[(freqs >= 4000) & (freqs < 16000)]))
    tilt = db(high / max(1e-12, mid))
    if db(high) < -70.0:
        errors.append("no high-frequency content (mix too dull)")

    # -- pulse / tempo -----------------------------------------------------
    tempo = None
    beat_ratio = None
    beat_ac = None
    mono = x.mean(axis=0)
    presence = beat_presence(mono, rate, float(entry["bpm"]))
    if presence is not None:
        beat_ac, max_ac, beat_ratio = presence
        tempo = {"bpm": entry["bpm"], "beatAc": round(beat_ac, 3),
                 "maxAc": round(max_ac, 3), "ratio": round(beat_ratio, 3)}
        if track_id in RHYTHMIC:
            if beat_ac < 0.12 or beat_ratio < 0.6:
                errors.append("no clear pulse at %d BPM (beat ac %.2f, ratio %.2f)"
                              % (entry["bpm"], beat_ac, beat_ratio))

    # -- key ---------------------------------------------------------------
    chroma = chroma_profile(mono, rate)
    order = np.argsort(chroma)[::-1]
    top = [(PITCH_NAMES[int(i)], round(float(chroma[int(i)]), 3)) for i in order[:5]]
    root, fifth = EXPECTED_KEY[track_id]
    root_in_top = root in [t[0] for t in top[:3]]
    fifth_in_top = fifth in [t[0] for t in top[:3]]
    if not root_in_top:
        errors.append("key root %s not in top-3 chroma" % root)
    if not fifth_in_top:
        errors.append("key fifth %s not in top-3 chroma" % fifth)

    return {
        "id": track_id,
        "ok": not errors,
        "errors": errors,
        "durationSec": round(duration, 3),
        "peakDbfs": round(db(peak), 2),
        "rmsDbfs": round(db(rms), 2),
        "crestDb": round(db(peak) - db(rms), 2),
        "loopSeamJump": None if seam_jump is None else round(seam_jump, 6),
        "loopSeamRatio": None if seam_ratio is None else round(seam_ratio, 3),
        "stereoCorr": round(corr, 3),
        "highMidTiltDb": round(tilt, 2),
        "tempo": tempo,
        "chromaTop": top,
        "keyRootInTop3": bool(root_in_top),
        "keyFifthInTop3": bool(fifth_in_top),
        "sampleRate": rate,
        "channels": channels,
        "bitDepth": bits,
        "sizeMB": round(os.path.getsize(path) / (1024.0 * 1024.0), 2),
        "path": path,
    }


def main():
    manifest_path = os.path.join(HERE, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    failures = 0
    reports = []
    print("%-20s %7s %7s %7s %6s %6s %6s %8s  %s" %
          ("id", "dur(s)", "peak", "RMS", "seam", "corr", "pulse", "gainDb", "check"))
    for entry in manifest["tracks"]:
        missing = REQUIRED - set(entry)
        result = check_track(entry)
        if missing:
            result["ok"] = False
            result["errors"].append("manifest missing fields: " + ", ".join(sorted(missing)))
        reports.append(result)
        failures += 0 if result["ok"] else 1
        tempo = result.get("tempo") or {}
        print("%-20s %7.2f %7.2f %7.2f %6s %6.3f %6s %8.1f  %s" % (
            entry["id"], result.get("durationSec", 0), result.get("peakDbfs", 0),
            result.get("rmsDbfs", 0), result.get("loopSeamRatio"),
            result.get("stereoCorr", 0),
            "" if not tempo else ("%.2f" % tempo["ratio"]),
            entry.get("gainDb", 0),
            "ok" if result["ok"] else "FAIL"))
        for err in result["errors"]:
            print("    ! " + err)
        for name, value in (("chroma", result.get("chromaTop")),):
            if value:
                print("    %s top-5: %s" % (name, ", ".join("%s %.2f" % t for t in value)))

    total_mb = sum(r.get("sizeMB", 0) for r in reports)
    outro = "%.1f MB total" % total_mb
    print("\n%d tracks, %s, %d failure(s)" % (len(reports), outro, failures))
    with open(os.path.join(HERE, "verification_report.json"), "w", encoding="utf-8") as f:
        json.dump({"passed": failures == 0, "tracks": reports}, f,
                  ensure_ascii=False, indent=2)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
