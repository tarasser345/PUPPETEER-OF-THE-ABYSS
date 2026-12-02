"""Procedural music synthesis toolkit for "Puppeteers of the Abyss".

Only numpy is required.  The whole soundtrack is synthesised from oscillators,
noise and a convolution reverb; every cue is rendered into a circular buffer of
exactly the loop length.  Two tricks make the loops sample-perfect:

  * every sustained oscillator frequency is snapped to an integer multiple of the
    loop fundamental SR / L, so its phase is identical at sample 0 and sample L;
  * convolution reverb is done circularly (FFT of length L), so the tail that
    "leaks" past the loop point is already folded into the beginning.

The result is a normal WAV that can be looped by AudioSource.loop = true without
any crossfade or dip at the seam.

Run from Tools/staging/music:  python compose.py
"""

from __future__ import annotations

import json
import math
import os
import wave

import numpy as np

SR = 44100

# ---------------------------------------------------------------------------
# loop-grid / global state
# ---------------------------------------------------------------------------
_PERIOD = None          # loop length in samples, None outside a looped render
_RNG = np.random.default_rng(1234)


def set_period(length):
    """Set the current loop period (samples); None disables frequency snapping."""
    global _PERIOD
    _PERIOD = None if length is None else int(length)


def seed(value):
    global _RNG
    _RNG = np.random.default_rng(int(value))


def sf(freq):
    """Snap a frequency to the loop's harmonic grid (for click-free looping)."""
    f = float(freq)
    if _PERIOD is None or f == 0.0:
        return f
    k = int(round(abs(f) * _PERIOD / SR))
    if k < 1:
        k = 1
    return math.copysign(k * SR / _PERIOD, f)


def sl(rate):
    """Snap a modulation rate (LFO / vibrato) to the loop grid."""
    return abs(sf(rate))


def hz(midi):
    return 440.0 * (2.0 ** ((float(midi) - 69.0) / 12.0))


def db(x):
    return 20.0 * math.log10(max(1e-12, x))


# ---------------------------------------------------------------------------
# wavetable oscillators (band-limited, mip-mapped by harmonic count)
# ---------------------------------------------------------------------------
_TABLE_SIZE = 4096
_TABLES = {}


def _table(kind, harmonics):
    harmonics = max(2, min(int(harmonics), 1024))
    key = (kind, harmonics)
    tab = _TABLES.get(key)
    if tab is not None:
        return tab

    phase = np.arange(_TABLE_SIZE) / _TABLE_SIZE
    y = np.zeros(_TABLE_SIZE)
    if kind == "sine":
        y = np.sin(2.0 * np.pi * phase)
    elif kind == "saw":
        for h in range(1, harmonics + 1):
            y += np.sin(2.0 * np.pi * phase * h) / h
    elif kind == "square":
        for h in range(1, harmonics + 1, 2):
            y += np.sin(2.0 * np.pi * phase * h) / h
    elif kind == "tri":
        sign = 1.0
        for h in range(1, harmonics + 1, 2):
            y += sign * np.sin(2.0 * np.pi * phase * h) / (h * h)
            sign = -sign
    else:
        raise ValueError(kind)

    peak = np.max(np.abs(y))
    if peak > 1e-9:
        y = y / peak
    _TABLES[key] = y.astype(np.float64)
    return _TABLES[key]


def table_osc(kind, freq, n, *, phase0=0.0, vib=None, glide=None,
              brightness=1.0, max_hz=15000.0):
    """Band-limited wavetable oscillator.

    freq      fundamental in Hz
    n         number of samples
    vib       (rate_hz, depth_cents, delay_s) or None
    glide     (from_freq, time_s) exponential scoop into freq, or None
    """
    base = sf(freq)
    if n <= 0:
        return np.zeros(0)

    if glide is None:
        inst = np.full(n, base, dtype=np.float64)
    else:
        f_from, glide_time = glide
        f_from = sf(f_from)
        k = min(n, max(2, int(glide_time * SR)))
        ramp = np.linspace(0.0, 1.0, k)
        inst = np.empty(n, dtype=np.float64)
        inst[:k] = f_from * (base / max(f_from, 1e-6)) ** ramp
        if k < n:
            inst[k:] = base

    if vib is not None:
        rate, cents, delay = vib
        rate = sl(rate)
        t = np.arange(n) / SR
        ramp = np.clip((t - float(delay)) / 0.4, 0.0, 1.0) if delay > 0 else 1.0
        ratio = 1.0 + (float(cents) * math.log(2.0) / 1200.0) * ramp * np.sin(
            2.0 * np.pi * rate * t)
        inst = inst * ratio

    harmonics = int(max(2, min(1024, max_hz / max(abs(base), 1.0))))
    harmonics = int(max(2, round(harmonics * float(brightness))))
    tab = _table(kind, harmonics)

    phase = (float(phase0) + np.cumsum(inst / SR)) % 1.0
    idx = phase * _TABLE_SIZE
    i0 = idx.astype(np.int32)
    frac = idx - i0
    return tab[i0 % _TABLE_SIZE] * (1.0 - frac) + tab[(i0 + 1) % _TABLE_SIZE] * frac


# ---------------------------------------------------------------------------
# envelopes, filters, noise helpers
# ---------------------------------------------------------------------------
def env_attack(n, attack):
    e = np.ones(n)
    k = min(n, max(1, int(attack * SR)))
    if k > 1:
        e[:k] = np.sin(0.5 * np.pi * np.linspace(0.0, 1.0, k)) ** 2
    return e


def env_release(n, hold_s, release):
    """1 until hold_s, then a raised-cosine release, zero after (hard gate)."""
    e = np.ones(n)
    start = min(n, max(0, int(hold_s * SR)))
    k = max(1, int(release * SR))
    if start < n:
        seg = np.sin(0.5 * np.pi * np.linspace(0.0, 1.0, min(k, n - start)))[::-1] ** 2
        e[start:start + len(seg)] = seg
        rest = start + len(seg)
        if rest < n:
            e[rest:] = 0.0
    return e


def env_decay(n, decay, attack=0.003):
    t = np.arange(n) / SR
    e = np.exp(-t / max(1e-3, decay))
    return e * env_attack(n, attack)


def env_swell(n, attack, release):
    """Smooth swell: raised cosine up then down."""
    e = np.ones(n)
    k = min(n, max(1, int(attack * SR)))
    if k > 1:
        e[:k] = np.sin(0.5 * np.pi * np.linspace(0.0, 1.0, k)) ** 2
    if release > 0:
        start = n - min(n, max(1, int(release * SR)))
        seg = np.sin(0.5 * np.pi * np.linspace(0.0, 1.0, n - start))[::-1] ** 2
        e[start:] = seg
    return e


def _rfftfreq(n):
    return np.fft.rfftfreq(n, 1.0 / SR)


def fft_filter(x, response):
    """Zero-phase circular FFT filter; response(freqs) -> gain array."""
    n = len(x)
    if n < 8:
        return x
    spec = np.fft.rfft(x)
    spec *= response(_rfftfreq(n))
    return np.fft.irfft(spec, n)


def hp_mask(f, fc, order=2):
    return 1.0 / (1.0 + (fc / np.maximum(f, 1e-3)) ** (2.0 * order))


def lp_mask(f, fc, order=2):
    return 1.0 / (1.0 + (f / max(fc, 1e-3)) ** (2.0 * order))


def loggauss(f, center, width_oct=0.6):
    return np.exp(-0.5 * (np.log2(np.maximum(f, 1.0) / center) / width_oct) ** 2)


def noise(n):
    return _RNG.standard_normal(n)


def noise_bp(n, bands, tilt=0.0):
    """Band-passed noise; bands = [(center_hz, width_oct, gain), ...]."""
    def resp(f):
        r = np.zeros_like(f)
        for center, width, gain in bands:
            r += gain * loggauss(f, center, width)
        if tilt:
            r *= (np.maximum(f, 20.0) / 1000.0) ** (tilt * 0.5)
        return r
    return fft_filter(noise(n), resp)


def _vel(vel):
    return max(0.0, float(vel)) ** 1.35


# ---------------------------------------------------------------------------
# INSTRUMENTS  --  every function returns a mono float64 array
# ---------------------------------------------------------------------------
def inst_box(freq, dur, vel=0.8, *, tail=1.0, bright=1.0, **kw):
    """Music box / celesta comb: inharmonic tine partials with metallic decay."""
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    partials = [
        (1.000, 1.00, 2.1 * bright),
        (2.004, 0.42, 3.3 * bright),
        (3.018, 0.22, 4.9 * bright),
        (4.163, 0.12, 6.8 * bright),
        (5.472, 0.07, 8.6 * bright),
        (8.13, 0.035, 12.0 * bright),
    ]
    y = np.zeros(n)
    for ratio, amp, decel in partials:
        phs = _RNG.uniform(0.0, 2.0 * math.pi)
        y += amp * np.sin(2.0 * math.pi * sf(freq * ratio) * t + phs) * np.exp(-t * decel)
    y *= env_attack(n, 0.0025) * env_release(n, dur, min(0.35, tail))
    return y * _vel(vel) * 0.6


def inst_celesta(freq, dur, vel=0.8, *, tail=0.9, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    partials = [(1.0, 1.0, 1.7), (2.0, 0.38, 2.8), (3.0, 0.14, 4.4), (4.01, 0.06, 6.5)]
    y = np.zeros(n)
    for ratio, amp, decel in partials:
        y += amp * np.sin(2.0 * math.pi * sf(freq * ratio) * t + _RNG.uniform(0, 6.28)) * np.exp(-t * decel)
    y *= env_attack(n, 0.004) * env_release(n, dur, min(0.3, tail))
    return y * _vel(vel) * 0.55


def inst_glock(freq, dur, vel=0.8, *, tail=1.2, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    partials = [(1.0, 1.0, 1.4), (2.76, 0.45, 2.6), (5.4, 0.22, 4.4), (8.9, 0.1, 7.0)]
    y = np.zeros(n)
    for ratio, amp, decel in partials:
        y += amp * np.sin(2.0 * math.pi * sf(freq * ratio) * t + _RNG.uniform(0, 6.28)) * np.exp(-t * decel)
    y *= env_attack(n, 0.002) * env_release(n, dur, min(0.4, tail))
    return y * _vel(vel) * 0.45


def inst_piano(freq, dur, vel=0.8, *, tail=1.2, bright=1.0, **kw):
    """Felt piano: slightly inharmonic partials, hammer thump, soft top."""
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    B = 0.0004
    f0 = sf(freq)
    top = min(28, int(9000.0 / max(f0, 1.0)))
    for h in range(1, top + 1):
        fh = sf(f0 * h * math.sqrt(1.0 + B * h * h))
        amp = (1.0 / h ** 1.35) * math.exp(-0.04 * h) * (1.0 if h % 2 else 0.88)
        decel = 0.8 + 0.22 * h
        y += amp * np.sin(2.0 * math.pi * fh * t + _RNG.uniform(0, 6.28)) * np.exp(-t * decel)
    y *= env_attack(n, 0.004) * env_release(n, dur, min(0.4, tail))
    hammer = noise_bp(n, [(1100.0, 1.6, 1.0), (3000.0, 1.2, 0.5)]) * env_decay(n, 0.012, 0.001) * 0.08
    y += hammer
    return y * _vel(vel) * 0.5 * (0.75 + 0.25 * bright)


def inst_harp(freq, dur, vel=0.8, *, tail=1.8, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    f0 = sf(freq)
    for h in range(1, 18):
        fh = sf(f0 * h * 1.0002 ** (h * h))
        amp = (1.0 / h ** 1.1) * math.exp(-0.12 * h)
        y += amp * np.sin(2.0 * math.pi * fh * t + _RNG.uniform(0, 6.28)) * np.exp(-t * (0.8 + 0.25 * h))
    y *= env_attack(n, 0.003) * env_release(n, dur, min(0.5, tail))
    return y * _vel(vel) * 0.5


def inst_pizz(freq, dur, vel=0.8, *, tail=0.8, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    scoop = (freq / sf(freq)) if _PERIOD else 1.0
    y = table_osc("saw", freq, n, glide=(freq * 1.03, 0.02),
                  brightness=1.1, max_hz=6000.0)
    y = y * np.exp(-t * (3.2 / max(0.35, dur + 0.15)))
    y *= env_attack(n, 0.004)
    # woody finger thump
    y += noise_bp(n, [(260.0, 1.2, 0.8), (1400.0, 1.0, 0.25)]) * env_decay(n, 0.02, 0.001) * 0.5
    return y * _vel(vel) * 0.55


def inst_bowed(freq, dur, vel=0.8, *, bright=1.0, detune=(-6.0, 0.0, 6.0),
               vib=(4.8, 6.0, 0.18), attack=0.07, release=0.18, tail=0.3,
               bow=0.035, kind="saw", **kw):
    """Bowed string voice (violin / viola / cello / contrabass ensemble)."""
    n = int((dur + tail) * SR)
    y = np.zeros(n)
    for i, cents in enumerate(detune):
        f = freq * (2.0 ** (cents / 1200.0))
        v = (vib[0] + 0.37 * i, vib[1], vib[2]) if vib else None
        y += table_osc(kind, f, n, phase0=_RNG.uniform(0, 1.0), vib=v,
                       brightness=bright, max_hz=12000.0) / (1.1 + 0.12 * i)
    y /= len(detune)
    env = env_attack(n, attack) * env_release(n, dur, release)
    # slow bow-pressure swell
    t = np.arange(n) / SR
    sw = 0.86 + 0.14 * np.sin(2.0 * np.pi * sl(0.31) * t + _RNG.uniform(0, 6.28))
    env = env * sw
    y = y * env
    if bow > 0:
        bn = noise_bp(n, [(3000.0, 1.2, 1.0), (7000.0, 1.0, 0.4)]) * env * bow
        y += bn
    return y * _vel(vel) * 0.42


def inst_violin(freq, dur, vel=0.8, *, tail=0.35, bright=1.35, **kw):
    return inst_bowed(freq, dur, vel, bright=bright, detune=(-3.0, 0.0, 3.0),
                      vib=(5.5, 13.0, 0.22), attack=0.05, release=0.14,
                      bow=0.05, tail=tail, **kw)


def inst_cello(freq, dur, vel=0.8, *, tail=0.35, bright=0.95, **kw):
    return inst_bowed(freq, dur, vel, bright=bright, detune=(-4.0, 0.0, 4.0),
                      vib=(4.4, 7.0, 0.25), attack=0.09, release=0.2,
                      bow=0.03, tail=tail, **kw)


def inst_contrabass(freq, dur, vel=0.8, *, tail=0.3, bright=0.5, **kw):
    return inst_bowed(freq, dur, vel, bright=bright, detune=(-5.0, 0.0, 5.0),
                      vib=(3.9, 4.0, 0.3), attack=0.1, release=0.22,
                      bow=0.02, tail=tail, **kw)


def inst_ensemble(freq, dur, vel=0.8, *, bright=1.0, tail=0.4, release=0.22, **kw):
    return inst_bowed(freq, dur, vel, bright=bright,
                      detune=(-9.0, -3.0, 3.0, 9.0), vib=(4.7, 8.0, 0.2),
                      attack=0.09, release=release, bow=0.03, tail=tail, **kw)


def inst_tremolo(freq, dur, vel=0.8, *, rate=9.0, depth=0.85, tail=0.35, **kw):
    n = int((dur + tail) * SR)
    y = inst_bowed(freq, dur, vel, tail=tail, **kw)
    t = np.arange(len(y)) / SR
    lfo = 0.5 + 0.5 * np.cos(2.0 * math.pi * sl(rate) * t)
    return y * (1.0 - depth + depth * lfo)


def inst_organ(freq, dur, vel=0.8, *, attack=0.05, release=0.2, tail=0.3,
               drawbars=None, leslie=0.0, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    if drawbars is None:
        drawbars = [(1, 1.0), (2, 0.55), (3, 0.40), (4, 0.26), (5, 0.17),
                    (6, 0.13), (8, 0.10), (10, 0.06), (12, 0.04)]
    y = np.zeros(n)
    for i, (h, a) in enumerate(drawbars):
        f = sf(freq * h)
        det = 1.0 + (0.0009 * (i % 3 - 1))  # slight chorus between drawbars
        y += a * np.sin(2.0 * math.pi * f * det * t + _RNG.uniform(0, 6.28))
    if leslie > 0:
        y *= 1.0 - leslie * 0.5 + leslie * 0.5 * np.sin(2.0 * math.pi * sl(6.2) * t)
    y *= env_attack(n, attack) * env_release(n, dur, release)
    return y * _vel(vel) * 0.34


def inst_reed(freq, dur, vel=0.8, *, tail=0.2, bright=1.0, **kw):
    """Reed / harmonium: buzzy odd-harmonic tone (accordion-like circus chords)."""
    n = int((dur + tail) * SR)
    y = table_osc("square", freq, n, vib=(5.0, 4.0, 0.1),
                  brightness=1.2 * bright, max_hz=7000.0)
    y = np.tanh(1.4 * y) * 0.7 + 0.3 * table_osc("saw", freq, n, brightness=0.8)
    y *= env_attack(n, 0.035) * env_release(n, dur, min(0.2, tail))
    return y * _vel(vel) * 0.4


def inst_choir(freq, dur, vel=0.8, *, tail=0.8, attack=0.45, release=0.5, **kw):
    """Formant-filtered vowel choir ('ah')."""
    n = int((dur + tail) * SR)
    base = table_osc("saw", freq, n, vib=(4.7, 11.0, 0.25),
                     brightness=1.0, max_hz=9000.0)
    formants = [(700.0, 0.32, 1.0), (1150.0, 0.30, 0.62), (2650.0, 0.34, 0.30)]
    y = fft_filter(base, lambda f: sum(g * loggauss(f, c, w) for c, w, g in formants)
                   + 0.02 * lp_mask(f, 4000.0))
    y *= env_attack(n, attack) * env_release(n, dur, release)
    breath = noise_bp(n, [(1200.0, 1.5, 1.0), (3400.0, 1.2, 0.4)]) * y * 0.25
    y += breath
    return y * _vel(vel) * 0.9


def inst_brass(freq, dur, vel=0.8, *, tail=0.25, bright=1.3, attack=0.03,
               release=0.12, growl=0.0, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = table_osc("saw", freq, n, glide=(freq * 0.94, 0.06),
                  brightness=bright, max_hz=11000.0)
    y += 0.35 * table_osc("saw", freq * 2.0, n, brightness=0.7)
    if growl > 0:
        y *= 1.0 - growl * 0.5 + growl * 0.5 * np.sin(2.0 * math.pi * sl(27.0) * t)
    y = np.tanh(1.2 * y)
    y *= env_attack(n, attack) * env_release(n, dur, release)
    return y * _vel(vel) * 0.28


def inst_horn(freq, dur, vel=0.8, *, tail=0.4, bright=0.9, **kw):
    return inst_brass(freq, dur, vel, tail=tail, bright=bright, attack=0.06,
                      release=0.2, growl=0.0, **kw) * 0.9


def inst_tuba(freq, dur, vel=0.8, *, tail=0.2, attack=0.025, release=0.1, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = table_osc("square", freq, n, glide=(freq * 1.03, 0.05),
                  brightness=0.8, max_hz=1800.0)
    y += 0.5 * table_osc("saw", freq * 0.5, n, brightness=0.5)
    y = table_osc("saw", freq, n, brightness=1.0, max_hz=1600.0) * 0.7 + y * 0.5
    y = np.tanh(1.5 * y)
    chunk = noise_bp(n, [(500.0, 1.0, 1.0)]) * env_decay(n, 0.02, 0.001) * 0.25
    y = y * env_attack(n, attack) * env_release(n, dur, min(release, tail) if tail > 0 else release)
    y += chunk
    return y * _vel(vel) * 0.55


def inst_calliope(freq, dur, vel=0.8, *, tail=0.15, cents=0.0, wobble=1.0,
                  chiff=0.09, bright=1.0, attack=0.02, release=0.07, **kw):
    """Steam calliope / organ-grinder pipe, deliberately a little out of tune."""
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    base = sf(freq) * (2.0 ** (float(cents) / 1200.0))
    rate = sl(5.6)
    drift = sl(0.63)
    ratio = (1.0
             + (14.0 * math.log(2.0) / 1200.0) * wobble * np.sin(2.0 * math.pi * rate * t + 0.4)
             + (9.0 * math.log(2.0) / 1200.0) * wobble * np.sin(2.0 * math.pi * drift * t + 2.1))
    inst = base * ratio
    ph = np.cumsum(inst / SR)
    y = (np.sin(2.0 * math.pi * ph) * 1.0
         + 0.58 * np.sin(4.0 * math.pi * ph)
         + 0.42 * np.sin(6.0 * math.pi * ph)
         + 0.26 * np.sin(8.0 * math.pi * ph)
         + 0.15 * np.sin(10.0 * math.pi * ph)
         + 0.09 * np.sin(12.0 * math.pi * ph)
         + 0.05 * np.sin(14.0 * math.pi * ph))
    y *= bright
    y = np.tanh(1.7 * y)
    if chiff > 0:
        cn = noise_bp(n, [(2200.0, 1.1, 1.0), (5200.0, 1.0, 0.5)])
        y += cn * env_decay(n, 0.035, 0.001) * chiff
    y *= env_attack(n, attack) * env_release(n, dur, min(release, tail) if tail > 0 else release)
    return y * _vel(vel) * 0.3


def inst_slide(freq, dur, vel=0.8, *, to_ratio=2.0, tail=0.2, **kw):
    """Slide whistle: sine glissando with vibrato and breath."""
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    f0 = sf(freq)
    f1 = sf(freq * to_ratio)
    k = max(2, n - int(tail * SR))
    glide = f0 * (f1 / f0) ** np.clip(t / max(1e-3, dur), 0.0, 1.2)
    vib = 1.0 + (6.0 * math.log(2.0) / 1200.0) * np.sin(2.0 * math.pi * sl(6.5) * t) * np.clip((t - 0.04) / 0.1, 0, 1)
    glide = glide * vib
    ph = np.cumsum(glide / SR)
    y = np.sin(2.0 * math.pi * ph) + 0.18 * np.sin(4.0 * math.pi * ph)
    y *= env_attack(n, 0.02) * env_release(n, dur, min(0.15, tail))
    y += noise_bp(n, [(2400.0, 1.0, 1.0)]) * y * 0.2
    return y * _vel(vel) * 0.5 * min(1.0, 0.35 + 0.65 * (n / max(1.0, k)))


def inst_xylo(freq, dur, vel=0.8, *, tail=0.5, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for ratio, amp, decel in [(1.0, 1.0, 4.5), (3.0, 0.42, 7.5), (6.0, 0.16, 11.0), (9.8, 0.06, 15.0)]:
        y += amp * np.sin(2.0 * math.pi * sf(freq * ratio) * t + _RNG.uniform(0, 6.28)) * np.exp(-t * decel)
    click = noise_bp(n, [(3000.0, 1.2, 1.0), (6500.0, 1.0, 0.5)]) * env_decay(n, 0.006, 0.001) * 0.5
    y = (y + click) * env_attack(n, 0.0015) * env_release(n, dur, min(0.25, tail))
    return y * _vel(vel) * 0.6


def inst_woodblock(freq, dur, vel=0.8, *, tail=0.15, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = (np.sin(2.0 * math.pi * sf(freq) * t) * 0.8
         + np.sin(2.0 * math.pi * sf(freq * 1.61) * t) * 0.35)
    y *= np.exp(-t * 45.0) * env_attack(n, 0.001)
    y += noise_bp(n, [(1800.0, 1.0, 1.0), (4200.0, 1.0, 0.4)]) * env_decay(n, 0.008, 0.001) * 0.5
    return y * _vel(vel) * 0.55


def inst_tick(freq, dur, vel=0.8, *, tail=0.1, high=True, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    f = sf(freq)
    y = np.sin(2.0 * math.pi * f * t) * np.exp(-t * 60.0)
    y *= 0.55
    click_n = noise_bp(n, [(5200.0 if high else 3200.0, 0.8, 1.0), (9000.0, 1.0, 0.35)])
    y += click_n * env_decay(n, 0.0035, 0.0005) * 0.75
    y *= env_attack(n, 0.0008)
    return y * _vel(vel) * 0.6


def inst_snare(dur=0.25, vel=0.8, *, tail=0.15, buzz=1.0, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    body = (noise_bp(n, [(2200.0, 1.3, 1.0), (7000.0, 1.0, 0.5)]) * np.exp(-t * 26.0)
             + 0.35 * np.sin(2.0 * math.pi * sf(185.0) * t) * np.exp(-t * 38.0))
    if buzz > 0:
        body *= 1.0 - buzz * 0.35 + buzz * 0.35 * np.sin(2.0 * math.pi * sl(112.0) * t)
    body *= env_attack(n, 0.001)
    return body * _vel(vel) * 0.8


def inst_kick(dur=0.45, vel=0.8, *, tail=0.3, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    f = sf(120.0) * (48.0 / 120.0) ** np.clip(t / 0.11, 0.0, 1.0)
    y = np.sin(2.0 * math.pi * np.cumsum(f / SR)) * np.exp(-t * 9.0)
    y += noise_bp(n, [(2500.0, 1.2, 1.0)]) * env_decay(n, 0.004, 0.0005) * 0.35
    y *= env_attack(n, 0.001)
    return y * _vel(vel) * 1.0


def inst_timpani(freq, dur=1.8, vel=0.8, *, tail=0.6, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    f0 = sf(freq) * 0.985
    y = np.zeros(n)
    for ratio, amp, decel in [(1.0, 1.0, 1.6), (1.50, 0.42, 2.6), (1.99, 0.18, 3.6), (2.44, 0.09, 5.0)]:
        y += amp * np.sin(2.0 * math.pi * sf(f0 * ratio) * t + _RNG.uniform(0, 6.28)) * np.exp(-t * decel)
    hit = noise_bp(n, [(600.0, 1.0, 1.0), (2200.0, 1.2, 0.5)]) * env_decay(n, 0.02, 0.001) * 0.4
    y = (y + hit) * env_attack(n, 0.003) * env_release(n, dur, min(0.3, tail))
    return y * _vel(vel) * 0.5


_CYMBAL_PEAKS = None


def inst_cymbal(dur=2.0, vel=0.8, *, tail=0.6, dark=False, **kw):
    global _CYMBAL_PEAKS
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    if _CYMBAL_PEAKS is None:
        _CYMBAL_PEAKS = [float(x) for x in _RNG.uniform(2200.0, 13500.0, 18)]

    def resp(f):
        r = hp_mask(f, 2200.0 if not dark else 1400.0, order=1) * lp_mask(f, 15500.0, order=2)
        metal = np.zeros_like(f)
        for c in _CYMBAL_PEAKS:
            metal += 0.5 * loggauss(f, c, 0.06) + loggauss(f, c, 0.12) * 0.25
        return r * (0.7 + 1.6 * metal)

    base = fft_filter(noise(n), resp) * np.exp(-t * (2.0 if not dark else 1.4))
    base += noise_bp(n, [(6000.0, 1.4, 1.0)]) * env_decay(n, 0.05, 0.0005) * 0.5
    base *= env_attack(n, 0.002)
    return base * _vel(vel) * 0.32


def inst_tambourine(dur=0.3, vel=0.8, *, tail=0.3, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    jingle = np.zeros(n)
    for i in range(14):
        jingle += np.sin(2.0 * math.pi * sf(_RNG.uniform(4200.0, 11000.0)) * t + _RNG.uniform(0, 6.28)) \
                  * np.exp(-t * _RNG.uniform(18.0, 40.0)) / (i + 3.0)
    hit = noise_bp(n, [(7000.0, 1.2, 1.0), (11000.0, 1.0, 0.4)]) * env_decay(n, 0.03, 0.0008)
    y = (jingle * 0.8 + hit * 0.6) * env_attack(n, 0.001)
    return y * _vel(vel) * 0.7


def inst_drone(freq, dur, vel=0.8, *, tail=1.0, partials=None, attack=0.8, **kw):
    """Low sustained drone (fifth/octave layers) for tension and the void."""
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    if partials is None:
        partials = [(1.0, 1.0), (2.0, 0.32), (3.0, 0.16), (4.0, 0.08)]
    y = np.zeros(n)
    for ratio, amp in partials:
        y += amp * np.sin(2.0 * math.pi * sf(freq * ratio) * t + _RNG.uniform(0, 6.28))
    lfo = 0.8 + 0.2 * np.sin(2.0 * math.pi * sl(0.13) * t + _RNG.uniform(0, 6.28))
    y *= lfo * env_attack(n, attack) * env_release(n, dur, min(0.8, tail))
    return y * _vel(vel) * 0.5


def inst_sub(freq, dur, vel=0.8, *, tail=0.5, attack=0.05, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = np.sin(2.0 * math.pi * sf(freq) * t)
    y += 0.12 * np.sin(2.0 * math.pi * sf(freq * 2.0) * t)
    y *= env_attack(n, attack) * env_release(n, dur, min(0.4, tail))
    return y * _vel(vel) * 0.6


def inst_glass(freq, dur, vel=0.8, *, tail=1.0, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for ratio, amp, decel in [(1.0, 1.0, 0.5), (2.01, 0.5, 0.7), (3.02, 0.25, 1.0), (4.06, 0.13, 1.4)]:
        y += amp * np.sin(2.0 * math.pi * sf(freq * ratio) * t + _RNG.uniform(0, 6.28)) * np.exp(-t * decel)
    y *= env_attack(n, 0.08) * env_release(n, dur, min(0.6, tail))
    return y * _vel(vel) * 0.4


def inst_metal(freq, dur, vel=0.8, *, tail=0.5, **kw):
    """Struck metal / key ring ping."""
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for ratio, amp, decel in [(1.0, 1.0, 5.0), (2.76, 0.5, 8.0), (5.40, 0.25, 12.0), (9.1, 0.1, 18.0)]:
        y += amp * np.sin(2.0 * math.pi * sf(freq * ratio) * t + _RNG.uniform(0, 6.28)) * np.exp(-t * decel)
    y *= env_attack(n, 0.001)
    return y * _vel(vel) * 0.4


def inst_dust(dur, vel=1.0, *, density=45.0, tail=0.0, bright=1.0, **kw):
    """Sparse high dust / embers rustling in the air."""
    n = int((dur + tail) * SR)
    env = np.zeros(n)
    count = max(1, int(density * dur))
    starts = _RNG.integers(0, max(1, n - 2), count)
    lens = np.minimum(n - starts, _RNG.integers(int(0.004 * SR), int(0.03 * SR), count))
    for s, ln in zip(starts, lens):
        env[s:s + ln] += np.exp(-np.arange(ln) / (ln * 0.35)) * _RNG.uniform(0.2, 1.0)
    nz = noise_bp(n, [(3500.0 * bright, 1.2, 1.0), (8000.0, 1.2, 0.5), (1500.0, 1.0, 0.25)])
    return nz * env * vel * 0.35


def inst_fire(dur, vel=1.0, *, density=18.0, tail=0.0, **kw):
    """Fireplace: sparse crackles over a warm low rumble."""
    n = int((dur + tail) * SR)
    env = np.zeros(n)
    count = max(1, int(density * dur))
    starts = _RNG.integers(0, max(1, n - 2), count)
    for s in starts:
        ln = min(n - s, _RNG.integers(int(0.002 * SR), int(0.014 * SR)))
        env[s:s + ln] += np.exp(-np.arange(ln) / (ln * 0.3)) * _RNG.uniform(0.15, 1.0)
    crackle = noise_bp(n, [(2600.0, 1.2, 1.0), (6500.0, 1.0, 0.4), (900.0, 1.0, 0.3)]) * env
    rumble = noise_bp(n, [(90.0, 1.2, 1.0), (220.0, 1.0, 0.4)]) * 0.35
    t = np.arange(n) / SR
    rumble *= 0.7 + 0.3 * np.sin(2.0 * math.pi * sl(0.21) * t)
    return (crackle * 0.8 + rumble) * vel * 0.4


def inst_whisper(dur, vel=1.0, *, tail=0.6, formant_shift=1.0, **kw):
    """Breathy whisper: noise through moving vowel formants."""
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    base = noise(n)
    shift = 1.0 + 0.25 * np.sin(2.0 * math.pi * sl(0.37) * t)
    formants = [(520.0 * formant_shift, 0.22, 1.0), (1450.0 * formant_shift, 0.28, 0.65),
                (3100.0 * formant_shift, 0.35, 0.35)]
    y = fft_filter(base, lambda f: sum(g * loggauss(f, c, w) for c, w, g in formants)
                   + 0.015 * hp_mask(f, 500.0, 1))
    # pseudo-syllables
    syll = 0.55 + 0.45 * np.sin(2.0 * math.pi * sl(2.3) * t + 1.0) ** 2
    y *= syll * env_swell(n, min(0.25, dur * 0.35), min(0.35, tail))
    return y * vel * 0.5


def inst_wind(dur, vel=1.0, *, tail=0.0, low=False, **kw):
    n = int((dur + tail) * SR)
    t = np.arange(n) / SR
    y = noise_bp(n, [(500.0, 1.4, 1.0), (1400.0, 1.2, 0.5), (3000.0, 1.2, 0.2)])
    if low:
        y = noise_bp(n, [(120.0, 1.2, 1.0), (380.0, 1.0, 0.6)])
    lfo = 0.65 + 0.35 * np.sin(2.0 * math.pi * sl(0.19) * t + 0.3)
    lfo *= 0.75 + 0.25 * np.sin(2.0 * math.pi * sl(0.73) * t + 2.0)
    y *= lfo * env_swell(n, min(1.2, dur * 0.3), min(1.2, tail if tail else dur * 0.3))
    return y * vel * 0.5


def inst_heart(dur=0.5, vel=0.8, *, tail=0.4, **kw):
    """Two-thump heartbeat (lub-dub) for low-health tension."""
    n = int((dur + tail) * SR)
    y = np.zeros(n)
    for off, amp in [(0.0, 1.0), (0.17, 0.7)]:
        start = int(off * SR)
        m = n - start
        if m <= 0:
            continue
        t = np.arange(m) / SR
        f = sf(55.0) * 0.6 ** np.clip(t / 0.06, 0, 1)
        thump = np.sin(2.0 * math.pi * np.cumsum(f / SR)) * np.exp(-t * 14.0)
        y[start:start + m] += thump * amp
    y *= env_attack(n, 0.002)
    return y * vel * 0.7


def _unpitched(fn):
    """Adapt a (dur, vel) instrument to the common (freq, dur, vel) interface."""
    def wrapped(freq, dur, vel=0.8, **kw):
        return fn(dur, vel, **kw)
    wrapped.__name__ = fn.__name__
    return wrapped


INSTRUMENTS = {
    "box": inst_box,
    "celesta": inst_celesta,
    "glock": inst_glock,
    "piano": inst_piano,
    "harp": inst_harp,
    "pizz": inst_pizz,
    "bowed": inst_bowed,
    "violin": inst_violin,
    "cello": inst_cello,
    "contrabass": inst_contrabass,
    "ensemble": inst_ensemble,
    "tremolo": inst_tremolo,
    "organ": inst_organ,
    "reed": inst_reed,
    "choir": inst_choir,
    "brass": inst_brass,
    "horn": inst_horn,
    "tuba": inst_tuba,
    "calliope": inst_calliope,
    "slide": inst_slide,
    "xylo": inst_xylo,
    "woodblock": inst_woodblock,
    "tick": inst_tick,
    "snare": _unpitched(inst_snare),
    "kick": _unpitched(inst_kick),
    "timpani": inst_timpani,
    "cymbal": _unpitched(inst_cymbal),
    "tambourine": _unpitched(inst_tambourine),
    "drone": inst_drone,
    "sub": inst_sub,
    "glass": inst_glass,
    "metal": inst_metal,
    "dust": _unpitched(inst_dust),
    "fire": _unpitched(inst_fire),
    "whisper": _unpitched(inst_whisper),
    "wind": _unpitched(inst_wind),
    "heart": _unpitched(inst_heart),
}


# ---------------------------------------------------------------------------
# mixer: circular stereo stem buffers + convolution reverb
# ---------------------------------------------------------------------------
def pan_gains(pan):
    """Equal-power pan, pan in [-1, 1]."""
    pan = max(-1.0, min(1.0, float(pan)))
    theta = (pan + 1.0) * math.pi / 4.0
    return math.cos(theta), math.sin(theta)


class Mixer:
    def __init__(self, length, seed_value=1):
        self.L = int(length)
        self.stems = {}
        self.events = 0
        seed(seed_value)

    def stem(self, name):
        buf = self.stems.get(name)
        if buf is None:
            buf = np.zeros((2, self.L), dtype=np.float32)
            self.stems[name] = buf
        return buf

    def add(self, stem_name, onset_s, mono, *, pan=0.0, gain=1.0):
        if mono is None or len(mono) == 0:
            return
        L = self.L
        start = int(round(onset_s * SR)) % L
        n = len(mono)
        if n > L:
            mono = mono[:L]
            n = L
        gl, gr = pan_gains(pan)
        dst = self.stem(stem_name)
        mono = np.asarray(mono, dtype=np.float32) * float(gain)
        end = start + n
        if end <= L:
            dst[0, start:end] += mono * gl
            dst[1, start:end] += mono * gr
        else:
            k = L - start
            tail = n - k
            dst[0, start:L] += mono[:k] * gl
            dst[1, start:L] += mono[:k] * gr
            dst[0, 0:tail] += mono[k:] * gl
            dst[1, 0:tail] += mono[k:] * gr
        self.events += 1

    def add_stereo(self, stem_name, onset_s, left, right, *, gain=1.0):
        L = self.L
        start = int(round(onset_s * SR)) % L
        dst = self.stem(stem_name)
        n = min(len(left), len(right), L)
        left = np.asarray(left[:n], dtype=np.float32) * gain
        right = np.asarray(right[:n], dtype=np.float32) * gain
        end = start + n
        if end <= L:
            dst[0, start:end] += left
            dst[1, start:end] += right
        else:
            k = L - start
            tail = n - k
            dst[0, start:L] += left[:k]
            dst[1, start:L] += right[:k]
            dst[0, 0:tail] += left[k:]
            dst[1, 0:tail] += right[k:]
        self.events += 1

    def add_sparse(self, stem_name, onset_s, mono, *, pan=0.0, gain=1.0):
        """Like add(), but returns nothing; kept for API symmetry."""
        self.add(stem_name, onset_s, mono, pan=pan, gain=gain)

    # -- stem helpers ------------------------------------------------------
    def delay_stem(self, name, *, delay_s=0.33, feedback=0.4, mix=0.35, taps=8, width=0.6):
        buf = self.stems.get(name)
        if buf is None:
            return
        L = self.L
        d = int(round(delay_s * SR))
        out = np.zeros_like(buf)
        g = 1.0
        for k in range(1, taps + 1):
            g *= feedback
            if g < 2e-3:
                break
            sh = np.roll(buf, k * d, axis=1)
            w = width if k % 2 == 0 else -width
            gl, gr = pan_gains(w)
            # cross-feed the ping-pong delay into both channels
            out[0] += g * (sh[0] * gl + sh[1] * (1.0 - gl))
            out[1] += g * (sh[1] * gr + sh[0] * (1.0 - gr))
        buf += out * mix

    def lowpass_stem(self, name, cutoff, order=2):
        buf = self.stems.get(name)
        if buf is None:
            return
        for ch in range(2):
            buf[ch] = fft_filter(buf[ch], lambda f: lp_mask(f, cutoff, order)).astype(np.float32)

    def bandpass_stem(self, name, low, high):
        buf = self.stems.get(name)
        if buf is None:
            return
        for ch in range(2):
            buf[ch] = fft_filter(buf[ch], lambda f: hp_mask(f, low, 1) * lp_mask(f, high, 2)).astype(np.float32)


# ---------------------------------------------------------------------------
# impulse response / reverb
# ---------------------------------------------------------------------------
def make_ir(seconds=2.2, t60=2.2, predelay=0.03, bright=0.5, seed_value=7,
            early=True):
    """Stereo convolution reverb impulse response, unit energy."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed_value)
    l = rng.standard_normal(n)
    r = rng.standard_normal(n)

    bands = [
        (90.0, 1.3, 1.25, 1.0),
        (330.0, 1.2, 1.05, 0.9),
        (1200.0, 1.2, 0.92, 0.8),
        (4200.0, 1.2, 0.72, 0.65 * (0.5 + bright)),
        (9000.0, 1.1, 0.5, 0.35 * (0.5 + bright)),
    ]
    ir_l = np.zeros(n)
    ir_r = np.zeros(n)
    for center, width, decay_mult, gain in bands:
        tau = t60 * decay_mult
        env = np.exp(-6.9078 * t / max(0.1, tau))
        mask = loggauss(_rfftfreq(n), center, width)
        ir_l += fft_filter(l, lambda f, m=mask: m) * env * gain
        ir_r += fft_filter(r, lambda f, m=mask: m) * env * gain

    if early:
        taps = [(0.011, 0.55, -0.6), (0.019, 0.42, 0.55), (0.031, 0.34, -0.25),
                (0.044, 0.26, 0.7), (0.061, 0.2, -0.5), (0.083, 0.14, 0.3)]
        for delay_s, gain, pan in taps:
            i = int(delay_s * SR)
            if i < n:
                gl, gr = pan_gains(pan)
                ir_l[i] += gain * gl * 2.5
                ir_r[i] += gain * gr * 2.5

    pd = int(predelay * SR)
    if pd > 0:
        ir_l = np.concatenate([np.zeros(pd), ir_l])[:n]
        ir_r = np.concatenate([np.zeros(pd), ir_r])[:n]

    energy = math.sqrt(float(np.sum(ir_l ** 2) + np.sum(ir_r ** 2)))
    if energy > 1e-9:
        ir_l /= energy
        ir_r /= energy
    return ir_l.astype(np.float32), ir_r.astype(np.float32)


def circular_convolve(x, ir):
    """Circular convolution of loop x with ir (ir shorter than x)."""
    L = len(x)
    h = np.zeros(L, dtype=np.float64)
    m = min(L, len(ir))
    h[:m] = ir[:m]
    X = np.fft.rfft(x)
    H = np.fft.rfft(h)
    return np.fft.irfft(X * H, L)


# ---------------------------------------------------------------------------
# loudness / spectral analysis
# ---------------------------------------------------------------------------
def balance_weight(freqs):
    """Gentle music-mixing weight: flat 150 Hz..2 kHz, soft tilt at the edges."""
    f = np.maximum(freqs, 1.0)
    w = np.ones_like(f)
    low = f < 150.0
    w[low] = (f[low] / 150.0) ** 0.55
    high = f > 2000.0
    w[high] = (2000.0 / f[high]) ** 0.5
    return w


def weighted_rms_db(stereo):
    """Perceptually weighted RMS of a stereo (2, L) buffer, dBFS."""
    total = 0.0
    count = 0
    for ch in range(stereo.shape[0]):
        x = np.asarray(stereo[ch], dtype=np.float64)
        n = len(x)
        if n == 0:
            continue
        spec = np.abs(np.fft.rfft(x)) ** 2
        w = balance_weight(_rfftfreq(n)) ** 2
        power = np.sum(spec * w) / (n * n)  # Parseval, one channel
        total += power
        count += 1
    if count == 0:
        return -120.0
    return 10.0 * math.log10(max(1e-20, total / count))


def spectrum_bands(stereo):
    """Band RMS level (dBFS) per octave-ish band, channels averaged."""
    n = stereo.shape[1]
    spec = np.zeros(n // 2 + 1)
    for ch in range(stereo.shape[0]):
        spec += np.abs(np.fft.rfft(np.asarray(stereo[ch], dtype=np.float64))) ** 2
    spec /= stereo.shape[0]
    # one-sided spectrum: interior bins represent both +f and -f, so double them
    weights = np.full_like(spec, 2.0)
    weights[0] = 1.0
    if n % 2 == 0:
        weights[-1] = 1.0
    freqs = _rfftfreq(n)
    bands = [(20, 80), (80, 250), (250, 800), (800, 2500), (2500, 6000), (6000, 16000)]
    out = {}
    for lo, hi in bands:
        m = (freqs >= lo) & (freqs < hi)
        p = float(np.sum(spec[m] * weights[m])) / (n * n)
        out[f"{lo}-{hi}"] = round(10.0 * math.log10(max(1e-20, p)), 2)
    return out


# ---------------------------------------------------------------------------
# rendering pipeline
# ---------------------------------------------------------------------------
DEFAULT_STEM_LEVELS = {
    "lead": 0.0,
    "melody": 0.0,
    "harmony": -3.0,
    "chords": -4.0,
    "pad": -5.0,
    "bass": -1.5,
    "low": -2.0,
    "organ": -2.5,
    "bell": -2.5,
    "perc": -5.0,
    "texture": -8.0,
    "fx": -9.0,
    "drone": -6.0,
    "whisper": -10.0,
    "voice": -4.0,
}

DEFAULT_SENDS = {
    "lead": 0.40,
    "melody": 0.40,
    "harmony": 0.42,
    "chords": 0.38,
    "pad": 0.50,
    "bass": 0.06,
    "low": 0.08,
    "organ": 0.40,
    "bell": 0.45,
    "perc": 0.13,
    "texture": 0.55,
    "fx": 0.5,
    "drone": 0.18,
    "whisper": 0.75,
    "voice": 0.5,
}


def render(mix, cfg):
    """Balance, add reverb, master and normalise a Mixer.

    cfg keys (all optional):
      stem_levels  dict stem -> relative dB
      sends        dict stem -> reverb send (0..1)
      wet_db       reverb level relative to dry (default -9 dB)
      target_peak  dBFS peak target (default -3.0)
      ir           dict of make_ir kwargs
      delay        dict stem -> kwargs for Mixer.delay_stem
      master_hp    high-pass Hz (default 28)
      master_lp    low-pass Hz (None)
      tilt         high-shelf tilt dB at 8 kHz (default 0)
      fade_in/out  seconds (only for one-shots, not loops)
    """
    stem_levels = dict(DEFAULT_STEM_LEVELS)
    stem_levels.update(cfg.get("stem_levels") or {})
    sends = dict(DEFAULT_SENDS)
    sends.update(cfg.get("sends") or {})
    target_peak = float(cfg.get("target_peak", -3.0))
    wet_db = float(cfg.get("wet_db", -9.0))

    # 1. balance stems by weighted RMS
    stem_ref = float(cfg.get("stem_ref_db", -20.0))
    measured = {}
    for name, buf in mix.stems.items():
        measured[name] = weighted_rms_db(buf)
    active = [(n, b) for n, b in mix.stems.items() if np.max(np.abs(b)) > 1e-5]
    gains = {}
    for name, buf in active:
        target = stem_ref + stem_levels.get(name, -6.0)
        gains[name] = 10.0 ** ((target - measured[name]) / 20.0)
    for name, g in gains.items():
        mix.stems[name] *= g

    # 2. delay effects
    for name, kw in (cfg.get("delay") or {}).items():
        mix.delay_stem(name, **kw)

    # 3. dry mix + reverb send
    dry = np.zeros((2, mix.L), dtype=np.float64)
    wet_in = np.zeros((2, mix.L), dtype=np.float64)
    for name, buf in mix.stems.items():
        dry += np.asarray(buf, dtype=np.float64)
        send = float(sends.get(name, 0.3))
        if send > 0:
            wet_in += np.asarray(buf, dtype=np.float64) * send

    ir_kw = dict(seconds=2.2, t60=2.2, predelay=0.03, bright=0.5, seed_value=11)
    ir_kw.update(cfg.get("ir") or {})
    ir_l, ir_r = make_ir(**ir_kw)
    wet = np.zeros((2, mix.L), dtype=np.float64)
    wet[0] = circular_convolve(wet_in[0], ir_l)
    wet[1] = circular_convolve(wet_in[1], ir_r)

    dry_db = weighted_rms_db(dry)
    wet_db_meas = weighted_rms_db(wet) if np.max(np.abs(wet)) > 1e-9 else -120.0
    wet_gain = 10.0 ** ((dry_db + wet_db - wet_db_meas) / 20.0)
    out = dry + wet * wet_gain

    # 4. master EQ (circular FFT filters keep the loop point intact)
    hp = float(cfg.get("master_hp", 28.0))
    lp = cfg.get("master_lp")
    tilt = float(cfg.get("tilt", 0.0))

    def master_resp(f):
        r = hp_mask(f, hp, order=2)
        if lp:
            r = r * lp_mask(f, float(lp), order=2)
        if tilt:
            r = r * (10.0 ** ((tilt / 20.0) * np.clip(np.log2(np.maximum(f, 1.0) / 5000.0), 0.0, 1.6)))
        return r

    for ch in range(2):
        out[ch] = fft_filter(out[ch], master_resp)

    # 5. one-shot fades
    if cfg.get("fade_in"):
        k = min(mix.L, int(float(cfg["fade_in"]) * SR))
        out[:, :k] *= np.linspace(0.0, 1.0, k) ** 2
    if cfg.get("fade_out"):
        k = min(mix.L, int(float(cfg["fade_out"]) * SR))
        out[:, mix.L - k:] *= np.linspace(1.0, 0.0, k)[::-1] ** 2

    # 6. normalise peak
    peak = float(np.max(np.abs(out)))
    scale = (10.0 ** (target_peak / 20.0)) / max(peak, 1e-9)
    out *= scale
    # guard against any numerical overshoot
    peak2 = float(np.max(np.abs(out)))
    if peak2 > 1.0:
        out /= peak2

    info = {
        "expandedPeakBeforeNorm": round(db(peak), 3),
        "stemDbBeforeBalance": {k: round(v, 2) for k, v in measured.items()},
        "stemGainDb": {k: round(db(v), 2) for k, v in gains.items()},
        "dryAWeightedDb": round(dry_db, 2),
        "wetAWeightedDb": round(wet_db_meas, 2),
        "wetGainDb": round(db(wet_gain), 2),
    }
    return out.astype(np.float32), db(peak), info


# ---------------------------------------------------------------------------
# metrics / wav
# ---------------------------------------------------------------------------
def analyse(stereo, looped=True, target_peak_db=-3.0):
    x = np.asarray(stereo, dtype=np.float64)
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    aw = weighted_rms_db(x)
    crest = db(peak) - db(rms)
    bands = spectrum_bands(x)
    seam = None
    seam_ratio = None
    if looped:
        jump = float(max(abs(x[0, 0] - x[0, -1]), abs(x[1, 0] - x[1, -1])))
        diffs = np.abs(np.diff(x, axis=1))
        typical = float(np.percentile(diffs, 99.5)) if diffs.size else 0.0
        seam = jump
        seam_ratio = jump / max(1e-9, typical)
    return {
        "peakDbfs": round(db(peak), 2),
        "rmsDbfs": round(db(rms), 2),
        "aWeightedRmsDbfs": round(aw, 2),
        "crestDb": round(crest, 2),
        "bands": bands,
        "loopSeamJump": None if seam is None else round(seam, 6),
        "loopSeamRatio": None if seam_ratio is None else round(seam_ratio, 3),
        "clipped": bool(peak >= 1.0),
    }


def write_wav(path, stereo, bit_depth=16):
    x = np.asarray(stereo, dtype=np.float64)
    ch, n = x.shape
    if ch != 2:
        raise ValueError("stereo buffer expected")
    x = np.clip(x, -1.0, 1.0)
    if bit_depth == 16:
        dither = (_RNG.random((2, n)) - _RNG.random((2, n))) / 32768.0
        data = np.round((x + dither) * 32767.0)
        data = np.clip(data, -32768, 32767).astype("<i2")
    elif bit_depth == 24:
        data = np.round(x * 8388607.0).astype("<i4")
        raw = data.astype("<i4").tobytes()
        # pack 24-bit little-endian
        frames = np.frombuffer(raw, dtype="<i4").reshape(-1, 2)
        packed = bytearray()
        for frame in frames:
            for sample in frame:
                packed += int(sample).to_bytes(3, "little", signed=True)
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(3)
            w.setframerate(SR)
            w.writeframes(bytes(packed))
        return os.path.getsize(path)
    else:
        raise ValueError(bit_depth)

    interleaved = np.empty(n * 2, dtype="<i2")
    interleaved[0::2] = data[0]
    interleaved[1::2] = data[1]
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(interleaved.tobytes())
    return os.path.getsize(path)


def load_wav_info(path):
    with wave.open(path, "rb") as w:
        return {
            "channels": w.getnchannels(),
            "sampleRate": w.getframerate(),
            "frames": w.getnframes(),
            "seconds": round(w.getnframes() / float(w.getframerate()), 3),
            "bitDepth": w.getsampwidth() * 8,
        }
