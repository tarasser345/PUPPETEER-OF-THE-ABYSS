"""Verify the rendered soundtrack: levels, peak, loop seams, durations, manifest.

Usage (from Tools/staging/music):
    python verify_music.py

Exit code 0 = all checks passed.  Reads only numpy + stdlib.
"""

from __future__ import annotations

import json
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100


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
        return None, None
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop]
    frames = frames[: (len(x) - win) // hop]
    mag = np.abs(np.fft.rfft(frames * np.hanning(win), axis=1))
    flux = np.maximum(mag[1:] - mag[:-1], 0.0).sum(axis=1)
    flux = flux - flux.mean()
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    ac /= ac[0] + 1e-12
    return ac, rate / float(hop)


def beat_presence(x, rate, bpm):
    """Check a strong autocorrelation peak at the manifest beat period.

    Returns (beat_ac, max_ac_in_60_200_bpm, ratio) or None.
    """
    ac, fps = onset_autocorr(x, rate)
    if ac is None:
        return None

    def value(lag):
        if 1 <= lag < len(ac) - 1:
            return float(max(ac[lag - 1], ac[lag], ac[lag + 1]))
        return 0.0

    lag = int(round(60.0 / bpm * fps))
    beat = value(lag)
    maximum = max(value(int(round(60.0 / b * fps))) for b in range(60, 201))
    return beat, maximum, beat / max(1e-9, maximum)


RHYTHMIC = {"theme_foyer", "theme_circus", "theme_trial", "boss_usher",
            "boss_richter", "boss_bonnie"}


def check_track(entry):
    path = os.path.join(os.path.dirname(HERE), "..", "..", entry["path"].replace("/", os.sep))
    path = os.path.abspath(path)
    # fall back: manifest path is repo-relative
    if not os.path.exists(path):
        path = os.path.join(HERE, os.path.basename(entry["path"]))
    if not os.path.exists(path):
        return {"id": entry["id"], "ok": False, "errors": ["file missing: " + path]}

    x, rate, channels, bits = read_wav(path)
    n = x.shape[1]
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    errors = []

    if rate != SR:
        errors.append("sample rate %d" % rate)
    if channels != 2:
        errors.append("channels %d" % channels)
    if bits != 16:
        errors.append("bit depth %d" % bits)
    if peak >= 0.999:
        errors.append("CLIPPING")
    duration = n / float(rate)
    if entry.get("loop", True):
        if not (45.0 <= duration <= 90.0):
            errors.append("duration %.2fs outside 45..90" % duration)
    else:
        if not (5.0 <= duration <= 9.0):
            errors.append("stinger duration %.2fs outside 5..9" % duration)
    if abs(duration - float(entry["durationSec"])) > 0.01:
        errors.append("duration mismatch manifest")
    if entry["id"] == "theme_shadow":
        if not (-3.25 <= db(peak) <= -2.75):
            errors.append("shadow peak %.2f not -3.0" % db(peak))
        if float(entry.get("gainDb", 0.0)) > -8.0:
            errors.append("shadow gainDb should keep it near-silent")
        if db(rms) > -15.0:
            errors.append("shadow too loud (RMS %.1f)" % db(rms))
    else:
        if not (-3.25 <= db(peak) <= -2.75):
            errors.append("peak %.2f not -3.0 dBFS" % db(peak))
        if entry.get("loop", True) and not (-30.0 <= db(rms) <= -13.0):
            errors.append("RMS %.1f outside sane range" % db(rms))

    seam_ratio = None
    if entry.get("loop", True):
        jump = float(max(abs(x[0, 0] - x[0, -1]), abs(x[1, 0] - x[1, -1])))
        diffs = np.abs(np.diff(x, axis=1))
        typical = float(np.percentile(diffs, 99.5))
        seam_ratio = jump / max(1e-9, typical)
        if seam_ratio > 1.6:
            errors.append("loop seam discontinuity ratio %.2f" % seam_ratio)

    # basic stereo / spectral sanity
    corr = float(np.corrcoef(x[0], x[1])[0, 1])
    if not (-0.2 <= corr <= 0.999):
        errors.append("stereo correlation %.2f" % corr)
    spec = np.abs(np.fft.rfft(x[0])) ** 2
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    low = float(np.sum(spec[(freqs >= 20) & (freqs < 120)]))
    mid = float(np.sum(spec[(freqs >= 250) & (freqs < 2500)]))
    high = float(np.sum(spec[(freqs >= 4000) & (freqs < 16000)]))
    tilt = db(high / max(1e-12, mid))

    tempo = None
    beat_ratio = None
    if entry["id"] in RHYTHMIC:
        presence = beat_presence(x.mean(axis=0), rate, float(entry["bpm"]))
        if presence is not None:
            beat_ac, max_ac, beat_ratio = presence
            if beat_ac < 0.18 or beat_ratio < 0.70:
                errors.append("no clear pulse at %d BPM (beat ac %.2f, ratio %.2f)"
                              % (entry["bpm"], beat_ac, beat_ratio))

    return {
        "id": entry["id"],
        "ok": not errors,
        "errors": errors,
        "duration": round(duration, 2),
        "peakDb": round(db(peak), 2),
        "rmsDb": round(db(rms), 2),
        "loopSeamRatio": None if seam_ratio is None else round(seam_ratio, 3),
        "stereoCorr": round(corr, 3),
        "highMidTiltDb": round(tilt, 2),
        "beatAcRatio": None if beat_ratio is None else round(beat_ratio, 3),
        "sizeMB": round(os.path.getsize(path) / (1024.0 * 1024.0), 2),
        "path": path,
    }


def main():
    manifest_path = os.path.join(HERE, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    required = {"id", "path", "durationSec", "bpm", "key", "mood", "playAt", "loop", "gainDb"}
    failures = 0
    reports = []
    print("%-16s %7s %8s %8s %6s %6s %6s %8s  %s" %
          ("id", "dur(s)", "peak", "RMS", "seam", "corr", "pulse", "gainDb", "check"))
    for entry in manifest["tracks"]:
        missing = required - set(entry)
        result = check_track(entry)
        if missing:
            result["ok"] = False
            result["errors"].append("manifest missing fields: " + ", ".join(sorted(missing)))
        reports.append(result)
        failures += 0 if result["ok"] else 1
        print("%-16s %7.2f %8.2f %8.2f %6s %6.2f %6s %8.1f  %s" % (
            entry["id"], result.get("duration", 0), result.get("peakDb", 0),
            result.get("rmsDb", 0), result.get("loopSeamRatio"),
            result.get("stereoCorr", 0),
            "" if result.get("beatAcRatio") is None else ("%.2f" % result["beatAcRatio"]),
            entry.get("gainDb", 0),
            "ok" if result["ok"] else "FAIL"))
        for err in result["errors"]:
            print("    ! " + err)
    total_mb = sum(r.get("sizeMB", 0) for r in reports)
    print("\n%d tracks, %.1f MB total, %d failure(s)" % (len(reports), total_mb, failures))
    with open(os.path.join(HERE, "verification_report.json"), "w", encoding="utf-8") as f:
        json.dump({"passed": failures == 0, "tracks": reports}, f, indent=2)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
