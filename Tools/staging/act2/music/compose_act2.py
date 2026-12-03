"""Act II soundtrack: "Puppeteers of the Abyss" -- The Puppet Workshop.

Three cues, rendered with the same procedural engine as Act I
(``Tools/staging/music/synth.py``): band-limited wavetable oscillators, noise,
circular convolution reverb and sample-exact loop stitching.

    theme_workshop      72 BPM, 4/4, D minor       -- hammers, gears, music box, rumble
    boss_puppeteer     140 BPM, 4/4, D minor       -- string ostinati, organ, high pizzicato threads
    theme_act2_finale   60 BPM, 4/4, D minor/Eb    -- short anxious end/credits theme

All three are 44.1 kHz stereo 16-bit PCM WAV, peak-normalised to -3.0 dBFS and
rendered into a circular buffer of exactly the loop length, so they can be
played with ``AudioSource.loop = true`` without a crossfade.

This file lives in Tools/staging/act2/music and imports (never edits) the Act I
engine.  It writes only inside this directory.

Run:
    python compose_act2.py            # render all three + manifest + report
    python compose_act2.py --list     # list cues
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MUSIC_LIB = os.path.abspath(os.path.join(HERE, "..", "..", "music"))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))

# Import the shared engine without ever dropping a __pycache__ into its folder.
sys.dont_write_bytecode = True
if MUSIC_LIB not in sys.path:
    sys.path.insert(0, MUSIC_LIB)

import synth as S  # noqa: E402

db = S.db
SR = S.SR


# ---------------------------------------------------------------------------
# note / chord helpers (same conventions as Act I compose.py)
# ---------------------------------------------------------------------------
_NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

_QUALITY = {
    "": [0, 4, 7],
    "m": [0, 3, 7],
    "7": [0, 4, 7, 10],
    "m7": [0, 3, 7, 10],
    "maj7": [0, 4, 7, 11],
    "dim": [0, 3, 6],
    "dim7": [0, 3, 6, 9],
    "m7b5": [0, 3, 6, 10],
    "aug": [0, 4, 8],
    "sus4": [0, 5, 7],
    "sus2": [0, 2, 7],
    "m6": [0, 3, 7, 9],
    "6": [0, 4, 7, 9],
    "add9": [0, 4, 7, 14],
    "madd9": [0, 3, 7, 14],
    "9": [0, 4, 7, 10, 14],
    "m9": [0, 3, 7, 10, 14],
    "maj9": [0, 4, 7, 11, 14],
    "7sus4": [0, 5, 7, 10],
}


def midi_of(name):
    """'C#4', 'Bb2', 'A0' -> midi number (float names allowed for microtuning)."""
    letter = name[0].upper()
    value = _NOTE[letter]
    i = 1
    while i < len(name) and name[i] in "#b":
        value += 1 if name[i] == "#" else -1
        i += 1
    return value + 12 * (int(float(name[i:])) + 1)


def parse_chord(symbol):
    base = symbol.split("/")[0]
    letter = base[0].upper()
    i = 1
    if i < len(base) and base[i] in "#b":
        root = base[:2]
        i = 2
    else:
        root = letter
    quality = base[i:]
    if quality not in _QUALITY:
        raise KeyError("unknown chord quality in %r" % symbol)
    root_value = _NOTE[root[0]] + (
        1 if len(root) > 1 and root[1] == "#" else -1 if len(root) > 1 else 0)
    return root_value, quality


def chord_root(symbol, octave=2):
    return parse_chord(symbol)[0] + 12 * (octave + 1)


def chord_notes(symbol, octave=3, spread_extra=False):
    root, quality = parse_chord(symbol)
    base = root + 12 * (octave + 1)
    tones = [base + interval for interval in _QUALITY[quality]]
    if spread_extra and len(tones) >= 3:
        tones.append(tones[0] + 12)
    return tones


# ---------------------------------------------------------------------------
# piece container (same circular-buffer contract as Act I)
# ---------------------------------------------------------------------------
class Piece:
    def __init__(self, cid, bpm, beats_per_bar, bars, seed_value):
        self.cid = cid
        self.bpm = float(bpm)
        self.bpb = int(beats_per_bar)
        self.bars = int(bars)
        self.beat_s = 60.0 / self.bpm
        self.loop_s = self.bars * self.bpb * self.beat_s
        self.L = int(round(self.loop_s * S.SR))
        self.loop_s = self.L / float(S.SR)
        S.set_period(self.L)
        S.seed(seed_value)
        self.mix = S.Mixer(self.L, seed_value=seed_value)
        self.rng = random.Random(seed_value * 7919 + 13)

    def T(self, bar, beat=0.0):
        return (bar * self.bpb + float(beat)) * self.beat_s

    def play(self, t, dur, midi, instr, vel=0.8, stem="lead", pan=0.0, **kw):
        """Add one instrument note at an absolute time (no double render)."""
        fn = S.INSTRUMENTS[instr]
        self.mix.add(stem, t, fn(S.hz(midi), float(dur), float(vel), **kw), pan=pan)

    def note(self, bar, beat, dur_beats, midi, instr, vel=0.8, stem="lead",
             pan=0.0, **kw):
        self.play(self.T(bar, beat), dur_beats * self.beat_s, midi, instr, vel,
                  stem, pan, **kw)

    def pitched(self, bar, beat, instr, midi, vel=0.8, stem="perc", pan=0.0,
                dur=1.0, **kw):
        self.play(self.T(bar, beat), dur, midi, instr, vel, stem, pan, **kw)

    def unpitched(self, t, dur, instr, vel=0.8, stem="texture", pan=0.0, **kw):
        fn = S.INSTRUMENTS[instr]
        self.mix.add(stem, t, fn(0.0, float(dur), float(vel), **kw), pan=pan)

    def perc(self, bar, beat, instr, vel=0.8, stem="perc", pan=0.0, dur=0.3,
             **kw):
        self.unpitched(self.T(bar, beat), dur, instr, vel, stem, pan, **kw)

    def texture(self, bar, beat, dur_beats, instr, vel=0.6, stem="texture",
                pan=0.0, **kw):
        self.unpitched(self.T(bar, beat), dur_beats * self.beat_s, instr, vel,
                       stem, pan, **kw)

    def custom(self, stem, t, mono, *, pan=0.0, gain=1.0):
        self.mix.add(stem, t, mono, pan=pan, gain=gain)

    def phrase(self, start_bar, notes, instr, vel=0.8, stem="lead", pan=0.0,
               transpose=0.0, **kw):
        for offset, midi, dur in notes:
            if midi is None:
                continue
            total = start_bar * self.bpb + offset
            bar = int(total // self.bpb)
            beat = total - bar * self.bpb
            self.note(bar, beat, dur, midi + transpose, instr, vel, stem, pan,
                      **kw)


# ---------------------------------------------------------------------------
# shared accompaniment idioms
# ---------------------------------------------------------------------------
def pad_chord(p, bar, beats, symbol, octave=3, instr="ensemble", vel=0.35,
              stem="pad", pan_spread=0.5, dur_beats=None, **kw):
    tones = chord_notes(symbol, octave)
    dur = dur_beats if dur_beats is not None else max(0.5, beats - 0.2)
    for i, tone in enumerate(tones):
        pan = 0.0 if len(tones) < 2 else -pan_spread + 2.0 * pan_spread * (i / (len(tones) - 1))
        p.note(bar, 0.0, dur, tone, instr, vel, stem, pan, **kw)


def string_ostinato_8ths(p, bar, symbol, *, octave=2, pattern="root_fifth",
                         vel=0.7, stem="chords", dur_beats=0.26, pan=0.0):
    root = chord_root(symbol, octave)
    fifth = root + 7
    octave_up = root + 12
    if pattern == "root_fifth":
        seq = [root, fifth, root, octave_up, fifth, octave_up, root, fifth]
    else:
        seq = [root, octave_up, fifth, octave_up] * 2
    for j, midi in enumerate(seq):
        accent = 1.0 if j in (0, 4) else 0.82
        p.note(bar, j * 0.5, dur_beats, midi, "cello", vel * accent, stem, pan)


def violin_ostinato_16ths(p, bar, symbol, *, octave=5, vel=0.42,
                          stem="harmony", dur_beats=0.11, pan=0.35):
    tones = chord_notes(symbol, octave)
    if len(tones) < 3:
        tones = tones + [tones[0] + 12]
    cell = [tones[2], tones[0] + 12, tones[1] + 12, tones[2]]
    for j in range(16):
        accent = 1.0 if j % 4 == 0 else 0.8
        p.note(bar, j * 0.25, dur_beats, cell[j % 4], "violin", vel * accent,
               stem, pan)


def snare_roll(p, bar, beat, beats, *, vel=0.55, step=0.125, stem="perc"):
    n = int(round(beats / step))
    for i in range(n):
        k = i / max(1, n - 1)
        p.perc(bar, beat + i * step, "snare", vel * (0.45 + 0.55 * k),
               stem, pan=-0.1 + 0.2 * k, dur=0.18)


def timpani_roll(p, bar, beat, beats, *, midi=38, vel=0.7, step=0.125):
    n = int(round(beats / step))
    for i in range(n):
        k = i / max(1, n - 1)
        p.pitched(bar, beat + i * step, "timpani", midi,
                  vel * (0.35 + 0.65 * k), stem="perc", pan=0.0, dur=0.9)


def thread_plucks(p, bar, symbol, *, octave=6, vel=0.5, step=2.0, count=2,
                  rng, stem="threads", pan=0.45, chromatic=True,
                  dur_beats=0.4):
    """High pizzicato 'threads': sparse chord-tone plucks with a semitone neighbour."""
    tones = chord_notes(symbol, octave) + [t + 12 for t in chord_notes(symbol, octave)]
    for i in range(count):
        beat = i * step
        tone = tones[rng.randrange(len(tones))]
        side = -1.0 if (bar + i) % 2 else 1.0
        p.note(bar, beat, dur_beats, tone, "pizz", vel * rng.uniform(0.72, 1.0),
               stem, pan * side)
        if chromatic:
            p.note(bar, beat + 0.5, dur_beats * 0.7,
                   tone + rng.choice([-1, 1]), "pizz", vel * 0.45, stem, -pan * side)


# ---------------------------------------------------------------------------
# custom workshops textures (built from the shared synth primitives)
# ---------------------------------------------------------------------------
def bed_drone(p, notes, *, stem="drone", gain=0.5, pan=0.0,
              profile=((1, 1.0), (2, 0.30), (3, 0.13), (4, 0.06)),
              cutoff=520.0, lfo=(0.045, 0.22, 0.3)):
    """Loop-length low bed: snapped partials + periodic LFO -> seamless when looped."""
    L = p.L
    t = np.arange(L, dtype=np.float64) / S.SR
    y = np.zeros(L)
    for i, midi in enumerate(notes):
        f0 = S.sf(S.hz(midi))
        for k, amp in profile:
            y += amp * np.sin(2.0 * np.pi * S.sf(f0 * k) * t + (i * 2.1 + k * 0.7))
    rate = S.sl(lfo[0])
    y *= (1.0 - lfo[1] * 0.5) + lfo[1] * 0.5 * np.sin(
        2.0 * np.pi * rate * t + lfo[2])
    y = S.fft_filter(y, lambda f: S.lp_mask(f, cutoff, 2))
    p.mix.add(stem, 0.0, y * gain, pan=pan)


def bed_noise(p, bands, *, stem="texture", gain=0.25, pan=0.0,
              lfo=(0.07, 0.5, 0.7), hp=60.0, lp=7000.0):
    """Loop-length room tone; its own slow LFO is periodic on the loop grid."""
    L = p.L
    t = np.arange(L, dtype=np.float64) / S.SR
    y = S.noise_bp(L, bands)
    rate = S.sl(lfo[0])
    y *= (1.0 - lfo[1] * 0.5) + lfo[1] * 0.5 * np.sin(
        2.0 * np.pi * rate * t + lfo[2])
    y = S.fft_filter(y, lambda f: S.hp_mask(f, hp, 1) * S.lp_mask(f, lp, 2))
    p.mix.add(stem, 0.0, y * gain, pan=pan)


def _forge_buffer(heavy, f0, rng, dur):
    """Hammer on anvil / workshop bench: body thump + inharmonic metal ring + click."""
    n = int(dur * S.SR)
    t = np.arange(n, dtype=np.float64) / S.SR
    f_low = S.sf(f0 * (0.20 if heavy else 0.26))
    thump = np.sin(2.0 * np.pi * f_low * t) * np.exp(-t * (14.0 if heavy else 20.0))
    ring = np.zeros(n)
    ratios = ((1.0, 1.0, 6.5), (2.41, 0.55, 9.5), (3.93, 0.30, 13.0),
              (5.61, 0.14, 17.0))
    for ratio, amp, decel in ratios:
        phase = rng.uniform(0.0, 6.283)
        ring += amp * np.sin(2.0 * np.pi * S.sf(f0 * ratio) * t + phase) * np.exp(
            -t * decel * (1.0 if heavy else 1.35))
    click = S.noise_bp(n, [(4200.0, 1.1, 1.0), (8500.0, 1.0, 0.5),
                           (1600.0, 1.0, 0.5)]) * np.exp(
        -t * 150.0) * (1.0 if heavy else 0.7)
    y = thump * 0.9 + ring * (0.42 if heavy else 0.3) + click * 0.8
    y *= S.env_attack(n, 0.0008)
    y *= np.clip(1.0 - t / dur, 0.0, 1.0) ** 2
    return y


def forge_strike(p, bar, beat, *, heavy=True, vel=1.0, f0=520.0, pan=0.0):
    dur = 0.9 if heavy else 0.5
    p.custom("perc", p.T(bar, beat), _forge_buffer(heavy, f0, p.rng, dur) * vel * 0.6,
             pan=pan)


def gear_creak(p, bar, beat, *, dur=4.0, vel=1.0, pan=0.0, tooth=9.0,
               metal=1150.0, seed=0):
    """Winding-down gear: ratchet teeth + resonant creak + low grind."""
    n = int(dur * S.SR)
    t = np.arange(n, dtype=np.float64) / S.SR
    rng = np.random.default_rng(seed)
    rate = tooth * (1.0 - 0.32 * np.clip(t / max(dur, 1e-9), 0.0, 1.0))
    phase = np.cumsum(rate) / S.SR
    pulse = np.exp(-((phase % 1.0) * 22.0))
    nz = S.noise_bp(n, [(1400.0, 1.2, 1.0), (2300.0, 1.0, 0.7),
                        (3700.0, 1.1, 0.6), (6400.0, 1.0, 0.35)])
    y = nz * pulse
    y += 0.35 * np.sin(2.0 * np.pi * S.sf(metal) * t) * np.exp(-((phase % 1.0) * 8.0))
    y += 0.16 * np.sin(2.0 * np.pi * S.sf(metal * 2.7) * t) * np.exp(
        -((phase % 1.0) * 14.0))
    grind = S.noise_bp(n, [(140.0, 1.2, 1.0), (430.0, 1.0, 0.4)])
    y += 0.55 * grind * (0.65 + 0.35 * np.sin(2.0 * np.pi * S.sl(3.1) * t))
    env = S.env_swell(n, dur * 0.28, dur * 0.32)
    env *= 0.62 + 0.38 * np.sin(2.0 * np.pi * S.sl(0.73) * t + rng.uniform(0.0, 6.28))
    y = S.fft_filter(y, lambda f: S.hp_mask(f, 90.0, 1) * S.lp_mask(f, 9500.0, 2))
    p.custom("texture", p.T(bar, beat), y * env * vel * 0.5, pan=pan)


def workshop_air(p, vel=0.5):
    bed_noise(p, [(420.0, 1.4, 1.0), (1100.0, 1.2, 0.5), (2400.0, 1.0, 0.2)],
              stem="texture", gain=0.22 * vel, pan=-0.1,
              lfo=(0.03, 0.6, 0.4), hp=120.0, lp=3500.0)


# ===========================================================================
# 1. THE WORKSHOP (level theme)
# ===========================================================================
def build_workshop():
    p = Piece("theme_workshop", 72, 4, 20, seed_value=2101)
    chords = ["Dm", "Dm", "Bb", "A7", "Dm", "Gm", "Dm", "A7",
              "F", "C", "Dm", "A7", "Bb", "Gm", "Dm", "A7",
              "Dm", "Bb", "Gm", "A7"]

    # --- low rumble + workshop air (loop-length, seamless) -----------------
    bed_drone(p, [midi_of("D1"), midi_of("A1")], stem="drone", gain=0.55,
              pan=0.0, profile=((1, 1.0), (2, 0.30), (3, 0.14), (4, 0.06)),
              cutoff=420.0, lfo=(0.03, 0.18, 0.2))
    bed_drone(p, [midi_of("D2")], stem="low", gain=0.16, pan=0.0,
              profile=((1, 1.0), (2, 0.18)), cutoff=260.0, lfo=(0.06, 0.25, 1.4))
    workshop_air(p, vel=1.0)

    # --- gears (winding down, off-beat breathing) --------------------------
    gear_creak(p, 0, 0.0, dur=7.5, vel=0.9, pan=-0.4, tooth=8.0, metal=1050.0,
               seed=11)
    gear_creak(p, 6, 2.0, dur=3.5, vel=0.75, pan=0.5, tooth=11.0, metal=1320.0,
               seed=12)
    gear_creak(p, 12, 0.0, dur=5.0, vel=1.0, pan=-0.45, tooth=7.0, metal=980.0,
               seed=13)
    gear_creak(p, 15, 2.0, dur=3.0, vel=0.8, pan=0.4, tooth=13.0, metal=1450.0,
               seed=14)
    gear_creak(p, 18, 1.0, dur=4.5, vel=0.65, pan=-0.3, tooth=9.0, metal=1150.0,
               seed=15)

    # --- hammer work rhythm ------------------------------------------------
    # distant solitary strikes while the workshop wakes up
    forge_strike(p, 0, 2.0, heavy=True, vel=0.35, f0=470.0, pan=-0.2)
    forge_strike(p, 1, 2.5, heavy=False, vel=0.28, f0=610.0, pan=0.25)
    forge_strike(p, 2, 2.0, heavy=True, vel=0.4, f0=450.0, pan=-0.15)
    for bar in range(4, 12):
        pattern = ((0.0, True, 0.95, 500.0), (1.5, False, 0.62, 640.0),
                   (2.5, True, 0.82, 480.0), (3.25, False, 0.5, 690.0))
        for beat, heavy, vel, f0 in pattern:
            forge_strike(p, bar, beat, heavy=heavy, vel=vel, f0=f0,
                         pan=(-0.18 if bar % 2 else 0.2))
    # the workshop strains in the breakdown
    forge_strike(p, 12, 0.0, heavy=True, vel=1.0, f0=430.0, pan=-0.1)
    forge_strike(p, 13, 2.5, heavy=True, vel=0.7, f0=460.0, pan=0.2)
    forge_strike(p, 14, 0.0, heavy=True, vel=1.0, f0=420.0, pan=0.0)
    forge_strike(p, 14, 3.0, heavy=False, vel=0.5, f0=680.0, pan=0.3)
    forge_strike(p, 15, 2.5, heavy=True, vel=0.85, f0=445.0, pan=-0.2)
    for bar in range(16, 20):
        pattern = ((0.0, True, 0.75, 490.0), (1.5, False, 0.5, 630.0),
                   (2.5, True, 0.65, 470.0))
        for beat, heavy, vel, f0 in pattern:
            forge_strike(p, bar, beat, heavy=heavy, vel=vel, f0=f0,
                         pan=(-0.2 if bar % 2 else 0.18))
    forge_strike(p, 19, 3.4, heavy=False, vel=0.4, f0=700.0, pan=0.25)

    # --- clockwork ticks (pulse in the gaps) -------------------------------
    for bar in range(0, 4):
        for beat in (0.0, 2.0):
            p.pitched(bar, beat, "tick", midi_of("A6"), 0.22, stem="perc",
                      pan=-0.3, dur=0.03, high=False)
    for bar in range(12, 20):
        for beat in (0.5, 1.5, 2.5, 3.5):
            p.pitched(bar, beat, "tick", midi_of("E7"), 0.12 if bar < 16 else 0.10,
                      stem="perc", pan=0.35, dur=0.03, high=True)

    # --- music box melody ("шкатулка") ------------------------------------
    melody = [
        (3, [(0.0, 74, 2.0)]),
        (4, [(0.0, 74, 1.0), (1.0, 77, 0.5), (1.5, 81, 0.5), (2.0, 79, 1.0), (3.0, 77, 1.0)]),
        (5, [(0.0, 76, 1.5), (1.5, 77, 0.5), (2.0, 74, 1.0), (3.0, 72, 1.0)]),
        (6, [(0.0, 74, 1.0), (1.0, 77, 0.5), (1.5, 82, 0.5), (2.0, 81, 1.0), (3.0, 79, 1.0)]),
        (7, [(0.0, 77, 2.0), (2.0, 73, 1.0), (3.0, 74, 1.0)]),
        (8, [(0.0, 72, 1.0), (1.0, 77, 1.0), (2.0, 81, 1.0), (3.0, 84, 1.0)]),
        (9, [(0.0, 82, 1.5), (1.5, 81, 0.5), (2.0, 77, 1.0), (3.0, 74, 1.0)]),
        (10, [(0.0, 76, 1.0), (1.0, 79, 1.0), (2.0, 81, 1.0), (3.0, 79, 1.0)]),
        (11, [(0.0, 77, 2.0), (2.0, 76, 1.0), (3.0, 73, 1.0)]),
        (12, [(0.0, 86, 2.0)]),
        (13, [(2.0, 81, 1.5)]),
        (14, [(0.0, 84, 2.0)]),
        (15, [(2.0, 77, 2.0)]),
        (16, [(0.0, 74, 1.0), (1.0, 77, 0.5), (1.5, 81, 0.5), (2.0, 79, 1.0), (3.0, 77, 1.0)]),
        (17, [(0.0, 76, 1.5), (1.5, 77, 0.5), (2.0, 74, 1.0), (3.0, 72, 1.0)]),
        (18, [(0.0, 74, 1.0), (1.0, 77, 0.5), (1.5, 82, 0.5), (2.0, 81, 1.0), (3.0, 79, 1.0)]),
        (19, [(0.0, 77, 2.0), (2.0, 76, 1.0), (3.0, 74, 2.5)]),
    ]
    for start_bar, phrase in melody:
        sparse = 12 <= start_bar <= 15
        vel = 0.36 if sparse else 0.52
        p.phrase(start_bar, phrase, "box", vel=vel, stem="lead", pan=0.16)
        # second, slightly flat voice: an old, worn mechanism
        p.phrase(start_bar, phrase, "box", vel=vel * 0.42, stem="lead",
                 pan=-0.28, transpose=-0.08)

    # --- bass / counterpoint ----------------------------------------------
    for bar, symbol in enumerate(chords):
        p.note(bar, 0.0, 1.4, chord_root(symbol, 2), "pizz", 0.5,
               "bass", 0.0, tail=0.3)
        p.note(bar, 2.5, 1.0, chord_root(symbol, 2) + 7, "pizz", 0.3,
               "bass", 0.0, tail=0.25)
    counter = {6: 53, 7: 52, 8: 50, 9: 48, 10: 50, 11: 45,
               12: 50, 13: 46, 14: 45, 15: 50, 16: 53, 17: 50,
               18: 46, 19: 45}
    for bar, midi in counter.items():
        p.note(bar, 0.0, 3.0, midi, "cello", 0.26, "harmony", -0.32, tail=0.3,
               bright=0.8)

    # --- soft harmonic bed: dark strings under the work --------------------
    for bar in range(4, 20):
        pad_chord(p, bar, 4, chords[bar], octave=3, instr="ensemble",
                  vel=(0.13 if bar >= 12 else 0.09), stem="pad",
                  pan_spread=0.5, dur_beats=3.6)

    # --- dust in the light ------------------------------------------------
    for bar, pan in ((4, -0.5), (9, 0.55), (14, -0.45), (18, 0.5)):
        p.texture(bar, 0.0, 3.4, "dust", vel=0.3, stem="texture", pan=pan,
                  density=34.0)
    # --- steam hiss between the machines ----------------------------------
    bed_noise(p, [(4600.0, 1.3, 1.0), (7800.0, 1.1, 0.6), (11000.0, 1.0, 0.3)],
              stem="texture", gain=0.055, pan=0.35, lfo=(0.075, 0.7, 1.7),
              hp=2800.0, lp=13500.0)
    bed_noise(p, [(5200.0, 1.2, 1.0), (9200.0, 1.0, 0.4)],
              stem="texture", gain=0.04, pan=-0.4, lfo=(0.045, 0.6, 0.2),
              hp=3200.0, lp=14000.0)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -7.5, "bass": -5.0, "drone": -7.0,
                     "low": -12.0, "perc": -3.5, "texture": -5.0, "pad": -9.5},
        sends={"lead": 0.5, "harmony": 0.45, "bass": 0.05, "drone": 0.14,
               "low": 0.05, "perc": 0.17, "texture": 0.5, "pad": 0.5},
        wet_db=-9.5,
        target_peak=-3.0,
        ir=dict(seconds=2.4, t60=2.4, predelay=0.03, bright=0.44, seed_value=2101),
        master_hp=30.0, master_lp=16500.0, tilt=1.2,
        delay={"lead": dict(delay_s=0.833, feedback=0.26, mix=0.16, taps=5)},
    )
    meta = dict(
        bpm=72, meter="4/4", bars=20, key="D minor (Aeolian, clockwork)",
        mood="Мастерская просыпается: стук молотков по наковальне, скрип шестерён, "
             "низкий гул и старая шкатулка, играющая в темноте",
        instruments=["music box (worn)", "forge hammer", "anvil", "gear creaks",
                     "pizzicato bass", "cello", "string bed", "low drone", "dust"],
        playAt={"levelId": "workshop"},
        priority=10, category="level", loudnessTarget=-27.5, crossfadeSec=2.0,
        sections=[{"startSec": 0.0, "label": "вступление"},
                  {"startSec": 13.333, "label": "тема шкатулки и молотки"},
                  {"startSec": 40.0, "label": "срыв: шестерни"},
                  {"startSec": 53.333, "label": "возвращение"}],
    )
    return p, cfg, meta


# ===========================================================================
# 2. BOSS: THE PUPPETEER
# ===========================================================================
def build_boss_puppeteer():
    p = Piece("boss_puppeteer", 140, 4, 36, seed_value=2202)
    rng = p.rng
    chords = ["Dm", "Dm", "Dm", "Dm",
              "Dm", "Dm", "Bb", "A7", "Dm", "Gm", "A7", "Dm",
              "F", "C", "Gm", "A7", "Dm", "Bb", "Gm", "A7",
              "Dm", "Dm", "Eb", "Eb", "Dm", "Dm", "Bb", "A7",
              "Dm", "F", "Gm", "A7", "Dm", "Bb", "A7", "Dm"]

    # --- sustained foundations --------------------------------------------
    bed_drone(p, [midi_of("D1"), midi_of("A1")], stem="drone", gain=0.5,
              pan=0.0, profile=((1, 1.0), (2, 0.28), (3, 0.12), (4, 0.05)),
              cutoff=380.0, lfo=(0.0324, 0.16, 0.2))
    bed_drone(p, [midi_of("D2")], stem="low", gain=0.14, pan=0.0,
              profile=((1, 1.0), (2, 0.2)), cutoff=220.0, lfo=(0.0486, 0.22, 1.1))

    # --- intro: the director's light comes up -----------------------------
    p.perc(0, 0.0, "cymbal", 0.3, stem="perc", pan=0.3, dur=3.2, dark=True)
    p.pitched(0, 0.0, "timpani", chord_root("Dm", 2), 0.6, stem="perc",
              pan=0.0, dur=1.6)
    p.pitched(2, 0.0, "timpani", chord_root("Dm", 2), 0.5, stem="perc",
              pan=0.0, dur=1.4)
    for i, tone in enumerate(chord_notes("Dm", 3)):
        p.note(2, 0.0, 6.0, tone, "organ", 0.16, "organ",
               -0.35 + 0.35 * i, tail=0.4, attack=1.2)
    # first threads appear out of the dark
    for bar, beat, midi in ((0, 2.0, 93), (1, 1.0, 98), (3, 0.5, 91)):
        p.note(bar, beat, 1.5, midi, "pizz", 0.34, "threads",
               pan=0.5 if bar % 2 else -0.5)

    # --- section A (bars 4-11) --------------------------------------------
    for bar in range(4, 20):
        symbol = chords[bar]
        p.note(bar, 0.0, 3.6, chord_root(symbol, 2), "contrabass", 0.85,
               "bass", 0.0, tail=0.2)
        string_ostinato_8ths(p, bar, symbol, octave=2, vel=0.62)
        pad_chord(p, bar, 4, symbol, octave=3, instr="organ", vel=0.2,
                  stem="organ", pan_spread=0.35, dur_beats=3.5, attack=0.12)
    # sustained string weight
    for bar in list(range(4, 20)):
        pad_chord(p, bar, 4, chords[bar], octave=3, instr="ensemble",
                  vel=0.12, stem="pad", pan_spread=0.55, dur_beats=3.6)

    # --- string ostinato high layer + threads ------------------------------
    for bar in range(8, 12):
        violin_ostinato_16ths(p, bar, chords[bar], octave=5, vel=0.3,
                              stem="harmony")
    for bar in range(12, 20):
        violin_ostinato_16ths(p, bar, chords[bar], octave=5, vel=0.36,
                              stem="harmony")

    for bar in range(4, 12):
        thread_plucks(p, bar, chords[bar], octave=6, vel=0.46, step=2.0,
                      count=2, rng=rng)
    for bar in range(12, 20):
        thread_plucks(p, bar, chords[bar], octave=6, vel=0.5, step=1.5,
                      count=3, rng=rng)

    # --- percussion -------------------------------------------------------
    for bar in (4, 8, 12, 16):
        p.pitched(bar, 0.0, "timpani", chord_root(chords[bar], 2), 0.62,
                  stem="perc", pan=0.0, dur=1.4)
        p.perc(bar, 0.0, "cymbal", 0.3, stem="perc", pan=0.3, dur=2.6)
    for bar in range(8, 20):
        for beat in (0.0, 1.0, 2.0, 3.0):
            p.perc(bar, beat, "snare", 0.26, stem="perc", pan=-0.12, dur=0.2)
        for beat in (0.5, 1.5, 2.5, 3.5):
            p.perc(bar, beat, "snare", 0.16, stem="perc", pan=0.12, dur=0.15)
    for bar in (4, 12, 16):
        for i, tone in enumerate(chord_notes(chords[bar], 3)):
            p.note(bar, 0.0, 0.8, tone, "brass", 0.5, "brass",
                   -0.35 + 0.35 * i, tail=0.25)

    # --- violin fragments over section A ----------------------------------
    solo_a = [
        (8, [(0.0, 86, 1.0), (1.0, 84, 0.5), (1.5, 82, 0.5), (2.0, 81, 1.0), (3.0, 79, 1.0)]),
        (9, [(0.0, 77, 1.5), (1.5, 79, 0.5), (2.0, 81, 1.0), (3.0, 84, 1.0)]),
        (10, [(0.0, 86, 1.0), (1.0, 89, 1.0), (2.0, 87, 1.0), (3.0, 86, 1.0)]),
        (11, [(0.0, 85, 2.0), (2.0, 81, 1.0), (3.0, 79, 1.0)]),
    ]
    for start_bar, phrase in solo_a:
        p.phrase(start_bar, phrase, "violin", vel=0.5, stem="lead", pan=0.24)

    # --- section B: organ takes the melody --------------------------------
    organ_melody = [
        (12, [(0.0, 62, 2.0), (2.0, 65, 1.0), (3.0, 67, 1.0)]),
        (13, [(0.0, 69, 2.0), (2.0, 65, 2.0)]),
        (14, [(0.0, 67, 2.0), (2.0, 70, 1.0), (3.0, 69, 1.0)]),
        (15, [(0.0, 69, 2.0), (2.0, 61, 1.0), (3.0, 62, 1.0)]),
        (16, [(0.0, 62, 2.0), (2.0, 65, 1.0), (3.0, 69, 1.0)]),
        (17, [(0.0, 70, 2.0), (2.0, 69, 1.0), (3.0, 67, 1.0)]),
        (18, [(0.0, 65, 2.0), (2.0, 67, 2.0)]),
        (19, [(0.0, 69, 3.0)]),
    ]
    for start_bar, phrase in organ_melody:
        p.phrase(start_bar, phrase, "organ", vel=0.52, stem="organ", pan=0.0,
                 tail=0.3, attack=0.05)

    # --- section C: breakdown, the workshop motif returns -----------------
    for bar in range(20, 28):
        symbol = chords[bar]
        p.note(bar, 0.0, 3.6, chord_root(symbol, 2), "contrabass", 0.5,
               "bass", 0.0, tail=0.2)
        pad_chord(p, bar, 4, symbol, octave=3, instr="tremolo", vel=0.22,
                  stem="pad", pan_spread=0.55, dur_beats=3.6)
    p.perc(20, 0.0, "cymbal", 0.26, stem="perc", pan=-0.3, dur=3.0, dark=True)
    for bar in (20, 22, 24, 26):
        p.pitched(bar, 0.0, "timpani", chord_root("Dm", 2), 0.45, stem="perc",
                  pan=0.0, dur=1.4)
    for bar in (21, 23, 25, 27):
        p.pitched(bar, 2.0, "timpani", chord_root("Dm", 2), 0.34, stem="perc",
                  pan=0.0, dur=1.2)
    # worn music box quotation (the same tune as the workshop)
    box_quote = [
        (20, [(0.0, 86, 2.0)]),
        (21, [(0.0, 89, 1.0), (2.0, 93, 2.0)]),
        (22, [(0.0, 91, 2.0), (2.0, 89, 2.0)]),
        (23, [(0.0, 86, 3.0)]),
    ]
    for start_bar, phrase in box_quote:
        p.phrase(start_bar, phrase, "box", vel=0.3, stem="box", pan=-0.2)
    # threads stretch across the silence
    for bar in range(20, 24):
        thread_plucks(p, bar, chords[bar], octave=6, vel=0.4, step=2.0,
                      count=2, rng=rng, pan=0.55)
    # rebuild from bar 24
    for bar in range(24, 28):
        string_ostinato_8ths(p, bar, chords[bar], octave=2, vel=0.5)
        thread_plucks(p, bar, chords[bar], octave=6, vel=0.46, step=2.0,
                      count=2, rng=rng)
    rise = [
        (24, [(0.0, 74, 1.0), (1.0, 77, 1.0), (2.0, 81, 2.0)]),
        (25, [(0.0, 82, 1.0), (1.0, 81, 1.0), (2.0, 77, 2.0)]),
        (26, [(0.0, 79, 1.0), (1.0, 81, 1.0), (2.0, 84, 2.0)]),
        (27, [(0.0, 82, 1.5), (1.5, 85, 0.5), (2.0, 88, 2.0)]),
    ]
    for start_bar, phrase in rise:
        p.phrase(start_bar, phrase, "violin", vel=0.52, stem="lead", pan=0.2)
    snare_roll(p, 27, 0.0, 3.0, vel=0.5)
    timpani_roll(p, 27, 2.0, 2.0, midi=chord_root("A7", 2), vel=0.55)

    # --- climax (bars 28-35) ----------------------------------------------
    for bar in range(28, 36):
        symbol = chords[bar]
        p.note(bar, 0.0, 3.6, chord_root(symbol, 2), "contrabass", 0.9,
               "bass", 0.0, tail=0.2)
        string_ostinato_8ths(p, bar, symbol, octave=2, vel=0.72)
        string_ostinato_8ths(p, bar, symbol, octave=3, vel=0.28,
                             stem="harmony", dur_beats=0.2, pan=-0.4)
        violin_ostinato_16ths(p, bar, symbol, octave=5, vel=0.34,
                              stem="harmony")
        thread_plucks(p, bar, symbol, octave=6, vel=0.5, step=1.0, count=4,
                      rng=rng)
        pad_chord(p, bar, 4, symbol, octave=3, instr="organ", vel=0.24,
                  stem="organ", pan_spread=0.35, dur_beats=3.5, attack=0.1)
        for beat in (0.0, 2.0):
            p.perc(bar, beat, "snare", 0.3, stem="perc", pan=-0.12, dur=0.2)
        for beat in (0.5, 1.5, 2.5, 3.5):
            p.perc(bar, beat, "snare", 0.2, stem="perc", pan=0.12, dur=0.15)
    for bar in (28, 30, 32, 34):
        p.pitched(bar, 0.0, "timpani", chord_root(chords[bar], 2), 0.68,
                  stem="perc", pan=0.0, dur=1.5)
        p.perc(bar, 0.0, "cymbal", 0.4, stem="perc", pan=0.3, dur=2.8)
        for i, tone in enumerate(chord_notes(chords[bar], 3)):
            p.note(bar, 0.0, 0.9, tone, "brass", 0.55, "brass",
                   -0.35 + 0.35 * i, tail=0.25)
    solo_climax = [
        (28, [(0.0, 86, 1.0), (1.0, 89, 1.0), (2.0, 93, 2.0)]),
        (29, [(0.0, 91, 1.0), (1.0, 89, 1.0), (2.0, 86, 2.0)]),
        (30, [(0.0, 84, 1.0), (1.0, 86, 1.0), (2.0, 89, 2.0)]),
        (31, [(0.0, 88, 2.0), (2.0, 85, 2.0)]),
        (32, [(0.0, 86, 1.0), (1.0, 89, 1.0), (2.0, 93, 2.0)]),
        (33, [(0.0, 94, 1.0), (1.0, 93, 1.0), (2.0, 89, 2.0)]),
        (34, [(0.0, 88, 2.0), (2.0, 85, 2.0)]),
        (35, [(0.0, 86, 2.0), (2.0, 81, 2.0)]),
    ]
    for start_bar, phrase in solo_climax:
        p.phrase(start_bar, phrase, "violin", vel=0.55, stem="lead", pan=0.24)

    # final hit / the curtain comes down on the loop point
    p.perc(35, 0.0, "cymbal", 0.45, stem="perc", pan=0.3, dur=3.0)
    p.pitched(35, 0.0, "timpani", chord_root("Dm", 2), 0.8, stem="perc",
              pan=0.0, dur=2.0)
    for i, tone in enumerate(chord_notes("Dm", 3)):
        p.note(35, 0.0, 3.8, tone, "brass", 0.5, "brass",
               -0.35 + 0.35 * i, tail=0.3)
    for i, tone in enumerate(chord_notes("Dm", 3)):
        p.note(35, 0.0, 4.0, tone, "organ", 0.22, "organ",
               -0.4 + 0.4 * i, tail=0.4, attack=0.08)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -3.5, "chords": -3.0, "bass": -1.0,
                     "low": -6.0, "organ": -4.5, "perc": -5.0, "threads": -2.0,
                     "pad": -9.0, "brass": -5.5, "box": -7.0, "drone": -7.0},
        sends={"lead": 0.4, "harmony": 0.36, "chords": 0.28, "bass": 0.05,
               "low": 0.04, "organ": 0.4, "perc": 0.15, "threads": 0.55,
               "pad": 0.5, "brass": 0.35, "box": 0.6, "drone": 0.16},
        wet_db=-8.0,
        target_peak=-3.0,
        ir=dict(seconds=2.7, t60=2.7, predelay=0.04, bright=0.52, seed_value=2202),
        master_hp=32.0, master_lp=18000.0, tilt=1.2,
        delay={"threads": dict(delay_s=0.2143, feedback=0.34, mix=0.26, taps=6,
                               width=0.72)},
    )
    meta = dict(
        bpm=140, meter="4/4", bars=36, key="D minor (harmonic)",
        mood="Кукловод за пультом: моторные струнные остинато, тяжёлый орган и "
             "высокие пиццикато-нити, натянутые над сценой",
        instruments=["cello ostinato", "violin ostinato", "violin solo", "organ",
                     "contrabass", "string pad", "high pizzicato threads",
                     "timpani", "snare", "cymbal", "brass", "worn music box"],
        playAt={"bossId": "boss.puppeteer", "levelId": "workshop"},
        priority=100, category="boss", loudnessTarget=-23.0, crossfadeSec=1.0,
        sections=[{"startSec": 0.0, "label": "вступление"},
                  {"startSec": 6.857, "label": "A: остинато"},
                  {"startSec": 20.571, "label": "B: тема у органа"},
                  {"startSec": 34.286, "label": "C: срыв"},
                  {"startSec": 48.0, "label": "кульминация"}],
    )
    return p, cfg, meta


# ===========================================================================
# 3. ACT II FINALE / CREDITS
# ===========================================================================
def build_act2_finale():
    p = Piece("theme_act2_finale", 60, 4, 10, seed_value=2303)
    chords = ["Dm", "Dm", "Bb", "A7", "Dm", "Eb", "Dm", "Gm", "A7", "A7"]

    bed_drone(p, [midi_of("D1"), midi_of("A1")], stem="drone", gain=0.5,
              pan=0.0, profile=((1, 1.0), (2, 0.26), (3, 0.11), (4, 0.05)),
              cutoff=400.0, lfo=(0.03, 0.2, 0.5))
    bed_drone(p, [midi_of("D2")], stem="low", gain=0.12, pan=0.0,
              profile=((1, 1.0), (2, 0.18)), cutoff=240.0, lfo=(0.06, 0.25, 1.0))
    bed_noise(p, [(260.0, 1.3, 1.0), (900.0, 1.2, 0.4), (2200.0, 1.0, 0.15)],
              stem="texture", gain=0.16, pan=0.0, lfo=(0.05, 0.55, 0.3),
              hp=100.0, lp=2600.0)

    # --- cello sings the workshop motif, slowed and unresolved ------------
    cello_line = [
        (0, [(0.0, 50, 2.0), (2.0, 53, 2.0)]),
        (1, [(0.0, 57, 4.0)]),
        (2, [(0.0, 58, 2.0), (2.0, 57, 2.0)]),
        (3, [(0.0, 61, 2.0), (2.0, 57, 2.0)]),
        (4, [(0.0, 62, 4.0)]),
        (5, [(0.0, 63, 2.0), (2.0, 62, 2.0)]),
        (6, [(0.0, 65, 3.0), (3.0, 64, 1.0)]),
        (7, [(0.0, 62, 2.0), (2.0, 57, 2.0)]),
        (8, [(0.0, 61, 4.0)]),
        (9, [(0.0, 57, 4.0)]),
    ]
    for start_bar, phrase in cello_line:
        p.phrase(start_bar, phrase, "cello", vel=0.55, stem="lead", pan=0.12,
                 tail=0.5, bright=0.95)

    # --- organ pedal bed ---------------------------------------------------
    for bar, symbol in enumerate(chords):
        if bar >= 1:
            pad_chord(p, bar, 4, symbol, octave=3, instr="organ", vel=0.16,
                      stem="organ", pan_spread=0.35, dur_beats=3.6,
                      attack=0.2, tail=0.4)
    # --- distant worn music box -------------------------------------------
    box_echo = [
        (0, [(2.0, 86, 1.5)]),
        (1, [(2.0, 89, 1.5)]),
        (2, [(0.0, 94, 1.5)]),
        (3, [(2.0, 93, 1.0), (3.0, 89, 1.0)]),
        (4, [(2.0, 86, 1.5)]),
        (5, [(2.0, 87, 1.5)]),
        (6, [(0.0, 89, 1.5)]),
        (7, [(2.0, 86, 1.0), (3.0, 81, 1.0)]),
        (8, [(2.0, 85, 1.5)]),
        (9, [(2.0, 81, 2.0)]),
    ]
    for start_bar, phrase in box_echo:
        p.phrase(start_bar, phrase, "box", vel=0.24, stem="box", pan=-0.25)

    # --- choir swells for the last bars -----------------------------------
    for bar in range(6, 10):
        pad_chord(p, bar, 4, chords[bar], octave=4, instr="choir", vel=0.2,
                  stem="choir", pan_spread=0.6, attack=0.5, tail=0.6)

    # --- tremolo tension ---------------------------------------------------
    p.note(5, 0.0, 12.0, 76, "tremolo", 0.2, "pad", 0.35, tail=0.6)
    p.note(7, 0.0, 8.0, 77, "tremolo", 0.14, "pad", -0.4, tail=0.5)

    # --- percussion: quiet, funereal --------------------------------------
    for bar, beat, midi, vel in ((0, 0.0, 38, 0.5), (4, 0.0, 38, 0.34),
                                 (8, 0.0, 38, 0.4), (9, 0.0, 45, 0.28)):
        p.pitched(bar, beat, "timpani", midi, vel, stem="perc", pan=0.0,
                  dur=1.8)
    p.perc(9, 0.0, "cymbal", 0.22, stem="perc", pan=0.25, dur=3.4, dark=True)

    # --- high thread glints ------------------------------------------------
    for bar, beat, midi, pan in ((2, 2.0, 93, 0.5), (6, 1.0, 98, -0.5),
                                 (8, 3.0, 91, 0.45)):
        p.note(bar, beat, 1.4, midi, "pizz", 0.28, "threads", pan=pan)
    p.pitched(8, 2.0, "glock", 93, 0.18, stem="bell", pan=0.3, dur=1.4)

    # --- one last music-box note leads back into the loop -----------------
    p.note(9, 3.0, 1.0, 86, "box", 0.16, "box", pan=0.2)

    cfg = dict(
        stem_levels={"lead": 0.0, "organ": -7.0, "box": -7.0, "choir": -10.5,
                     "drone": -5.5, "low": -10.0, "perc": -9.5, "pad": -11.0,
                     "texture": -14.0, "threads": -10.0, "bell": -12.0},
        sends={"lead": 0.5, "organ": 0.45, "box": 0.6, "choir": 0.65,
               "drone": 0.2, "low": 0.05, "perc": 0.22, "pad": 0.55,
               "texture": 0.6, "threads": 0.65, "bell": 0.65},
        wet_db=-6.0,
        target_peak=-3.0,
        ir=dict(seconds=3.8, t60=3.8, predelay=0.05, bright=0.5, seed_value=2303),
        master_hp=28.0, master_lp=16500.0, tilt=0.2,
        delay={"threads": dict(delay_s=0.5, feedback=0.4, mix=0.3, taps=6,
                               width=0.7)},
    )
    meta = dict(
        bpm=60, meter="4/4", bars=10, key="D minor / Phrygian (Eb)",
        mood="Финал акта и титры: медленная шкатулка, виолончель, орган и хор — "
             "тревога, которая не разрешается",
        instruments=["cello", "organ", "worn music box", "choir",
                     "tremolo strings", "low drone", "timpani", "glockenspiel",
                     "high pizzicato threads"],
        playAt={"event": "act2.end", "credits": True},
        priority=150, category="credits", loudnessTarget=-26.0, crossfadeSec=2.5,
        sections=[{"startSec": 0.0, "label": "виолончель"},
                  {"startSec": 24.0, "label": "хор и тремоло"}],
    )
    return p, cfg, meta


BUILDERS = [build_workshop, build_boss_puppeteer, build_act2_finale]

TRACK_IDS = [b.__name__ for b in BUILDERS]


# ---------------------------------------------------------------------------
# verification of the written 16-bit file (same method as Act I pass)
# ---------------------------------------------------------------------------
def read_wav(path):
    with __import__("wave").open(path, "rb") as w:
        frames = w.getnframes()
        data = w.readframes(frames)
        rate = w.getframerate()
        channels = w.getnchannels()
        bits = w.getsampwidth() * 8
    raw = np.frombuffer(data, dtype="<i2").astype(np.float64) / 32768.0
    stereo = np.stack([raw[0::2], raw[1::2]])
    return stereo, rate, channels, bits


def verify_file(path, looped):
    x, rate, ch, bits = read_wav(path)
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    out = {
        "peakDbfs": round(db(peak), 2),
        "rmsDbfs": round(db(rms), 2),
        "aWeightedRmsDbfs": round(S.weighted_rms_db(x), 2),
        "clipped": bool(peak >= 0.999),
        "sampleRate": rate,
        "channels": ch,
        "bitDepth": bits,
        "sizeBytes": os.path.getsize(path),
    }
    if looped:
        jump = float(max(abs(x[0, 0] - x[0, -1]), abs(x[1, 0] - x[1, -1])))
        diffs = np.abs(np.diff(x, axis=1))
        typical = float(np.percentile(diffs, 99.5))
        out["loopSeamJump"] = round(jump, 6)
        out["loopSeamRatio"] = round(jump / max(1e-9, typical), 3)
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    os.makedirs(HERE, exist_ok=True)
    manifest_tracks = []
    report = {"generator": "Tools/staging/act2/music/compose_act2.py",
              "engine": "Tools/staging/music/synth.py (imported)", "tracks": {}}
    total_start = time.time()

    for builder in BUILDERS:
        t0 = time.time()
        p, cfg, meta = builder()
        looped = bool(meta.get("loop", True))
        out, pre_peak, render_info = S.render(p.mix, cfg)
        metrics = S.analyse(out, looped=looped)
        filename = p.cid + ".wav"
        path = os.path.join(HERE, filename)
        S.write_wav(path, out, bit_depth=16)
        verify = verify_file(path, looped)

        target = float(meta.get("loudnessTarget", -22.0))
        gain_db = target - verify["aWeightedRmsDbfs"]
        gain_db = max(-14.0, min(2.0, gain_db))
        max_gain = -1.0 - verify["peakDbfs"]
        gain_db = round(min(gain_db, max_gain), 1)

        manifest_tracks.append({
            "id": p.cid,
            "act": 2,
            "path": "Tools/staging/act2/music/" + filename,
            "durationSec": round(p.mix.L / S.SR, 3),
            "bpm": meta["bpm"],
            "meter": meta["meter"],
            "bars": meta["bars"],
            "beatSeconds": round(p.beat_s, 4),
            "loopSeconds": round(p.mix.L / S.SR, 3),
            "loopLengthSamples": p.mix.L,
            "key": meta["key"],
            "mood": meta["mood"],
            "instruments": meta["instruments"],
            "sections": meta.get("sections", []),
            "playAt": meta["playAt"],
            "priority": meta["priority"],
            "category": meta["category"],
            "loop": looped,
            "gainDb": gain_db,
            "targetLoudnessAWeightedDbfs": target,
            "peakDbfs": verify["peakDbfs"],
            "rmsDbfs": verify["rmsDbfs"],
            "aWeightedRmsDbfs": verify["aWeightedRmsDbfs"],
            "loopSeamRatio": verify.get("loopSeamRatio"),
            "seam": {
                "loopSeamJump": verify.get("loopSeamJump"),
                "loopSeamRatio": verify.get("loopSeamRatio"),
                "sampleExact": bool(looped and verify.get("loopSeamRatio", 99) <= 1.6),
                "method": "circular buffer + loop-grid frequency snapping + circular convolution reverb",
            },
            "crossfadeSec": meta["crossfadeSec"],
            "format": {"sampleRate": verify["sampleRate"],
                       "channels": verify["channels"],
                       "bitDepth": verify["bitDepth"]},
            "sizeBytes": verify["sizeBytes"],
            "sizeMB": round(verify["sizeBytes"] / (1024.0 * 1024.0), 2),
        })
        report["tracks"][p.cid] = {
            "render": render_info,
            "analysisFloat": metrics,
            "analysisWav": verify,
            "renderSeconds": round(time.time() - t0, 2),
            "events": p.mix.events,
        }
        print("%-20s %6.2fs  loop=%s  peak=%6.2f dBFS  RMS=%6.2f  A=%6.2f  seam=%s  gain=%+.1f dB  (%.1fs)"
              % (p.cid, p.mix.L / S.SR, looped, verify["peakDbfs"],
                 verify["rmsDbfs"], verify["aWeightedRmsDbfs"],
                 verify.get("loopSeamRatio"), gain_db,
                 time.time() - t0))
        del p, out

    manifest = {
        "project": "Puppeteers of the Abyss",
        "act": "Act II — The Puppet Workshop",
        "description": "Procedural theatrical soundtrack for Act II (workshop level, "
                       "Puppeteer boss, act finale and demo credits).",
        "generator": "Tools/staging/act2/music/compose_act2.py",
        "engine": "imports Tools/staging/music/synth.py (numpy additive/wavetable "
                  "synthesis, circular loop rendering, convolution reverb)",
        "format": {"container": "WAV (PCM)", "sampleRate": 44100, "channels": 2,
                   "bitDepth": 16,
                   "loopNormalization": "peak -3.0 dBFS for every cue"},
        "integrationNotes": {
            "musicSource": "two AudioSources (current + incoming) for equal-power crossfade",
            "importSettings": "Load Type = Decompress On Load (Streaming for clips > 30 s), Compression Format = PCM, Preload Audio Data = off; AudioSource.loop = true for every cue with loop=true",
            "loop": "all three Act II cues have loop=true and a sample-exact seam; the finale may be played once for credits or looped",
            "gainDb": "runtime trim in dB; apply through an AudioMixer exposed music volume (-40..+6 dB). AudioSource.volume only accepts 0..1, so it can carry negative trims only",
            "priority": "act2 credits 150 > boss 100 > level 10",
            "themeIds": "theme_workshop -> levelId 'workshop'; boss_puppeteer -> bossId 'boss.puppeteer'; theme_act2_finale -> event 'act2.end'/'credits'",
            "ducking": "duck music -6 dB during CutsceneDirector frames/subtitles (attack 0.2 s, release 0.8 s) and -3 dB in PauseMenu",
        },
        "tracks": manifest_tracks,
    }
    with open(os.path.join(HERE, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    report["totalSeconds"] = round(time.time() - total_start, 2)
    with open(os.path.join(HERE, "render_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("done in %.1fs -> %s" % (time.time() - total_start,
                                   ", ".join(t["id"] for t in manifest_tracks)))


if __name__ == "__main__":
    if "--list" in sys.argv:
        for builder in BUILDERS:
            print(builder.__name__)
    else:
        main()
