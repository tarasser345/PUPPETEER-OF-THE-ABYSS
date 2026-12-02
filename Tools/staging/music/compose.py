"""Compose and render the "Puppeteers of the Abyss" soundtrack.

10 procedural cues, 44.1 kHz stereo WAV, written to Tools/staging/music:

  theme_tutorial   - music box / celesta, dust, curiosity
  theme_foyer      - warm 3/4 waltz with contrabass, fireplace, anxious undertow
  theme_opera      - strings, organ, violin aria, tragic opera
  theme_circus     - detuned calliope, tuba, xylophone, sinister circus
  theme_trial      - minimalism, ticking clock, low drone, tension
  boss_usher       - medium waltz-threat, keys/bells, strings
  boss_richter     - fast string ostinato, violin, organ, aggression
  boss_bonnie      - chaotic circus boss, snare drums, calliope, tuba
  theme_shadow     - secret: almost silent, overtones / whispers
  stinger_victory  - 6.8 s victory chord (not looped)

Every looped cue is rendered on a circular buffer with frequencies snapped to
the loop grid (see synth.py), so end and start join sample-exactly.

Run:  python compose.py
"""

from __future__ import annotations

import json
import math
import os
import random
import time

import numpy as np

import synth as S

db = S.db

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(OUT_DIR, "..", "..", ".."))

# ---------------------------------------------------------------------------
# note / chord helpers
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
    octave = int(float(name[i:]))
    return value + 12 * (octave + 1)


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
    return _NOTE[root[0]] + (1 if len(root) > 1 and root[1] == "#" else -1 if len(root) > 1 else 0), quality


def chord_root(symbol, octave=2):
    """Root of the chord at the requested octave (slash bass ignored)."""
    base = parse_chord(symbol)[0]
    return base + 12 * (octave + 1)


def chord_notes(symbol, octave=3, spread_extra=False):
    """Chord tones at the requested octave; extensions included."""
    root, quality = parse_chord(symbol)
    base = root + 12 * (octave + 1)
    tones = [base + interval for interval in _QUALITY[quality]]
    if spread_extra and len(tones) >= 3:
        tones.append(tones[0] + 12)
    return tones


# ---------------------------------------------------------------------------
# piece container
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

    # -- scheduling -------------------------------------------------------
    def T(self, bar, beat=0.0):
        return (bar * self.bpb + float(beat)) * self.beat_s

    def add_abs(self, t, dur, midi, instr, vel=0.8, stem="lead", pan=0.0, **kw):
        fn = S.INSTRUMENTS[instr]
        self.mix.add(stem, t, fn(S.hz(midi), float(dur), float(vel), **kw), pan=pan)

    def note(self, bar, beat, dur_beats, midi, instr, vel=0.8, stem="lead", pan=0.0, **kw):
        self.add_abs(self.T(bar, beat), dur_beats * self.beat_s, midi, instr, vel, stem, pan, **kw)

    def pitched(self, bar, beat, instr, midi, vel=0.8, stem="perc", pan=0.0,
                dur=1.0, **kw):
        """Pitched percussion / struck tone: dur is in seconds, not beats."""
        self.add_abs(self.T(bar, beat), dur, midi, instr, vel, stem, pan, **kw)

    def phrase(self, start_bar, notes, instr, vel=0.8, stem="lead", pan=0.0,
               transpose=0.0, **kw):
        """notes = [(beat_offset_from_bar, midi_or_None, duration_beats), ...]"""
        for offset, midi, dur in notes:
            if midi is None:
                continue
            total = start_bar * self.bpb + offset
            bar = int(total // self.bpb)
            beat = total - bar * self.bpb
            self.note(bar, beat, dur, midi + transpose, instr, vel, stem, pan, **kw)

    def unpitched(self, t, dur, instr, vel=0.8, stem="texture", pan=0.0, **kw):
        fn = S.INSTRUMENTS[instr]
        self.mix.add(stem, t, fn(0.0, float(dur), float(vel), **kw), pan=pan)

    def perc(self, bar, beat, instr, vel=0.8, stem="perc", pan=0.0, dur=0.3, **kw):
        self.unpitched(self.T(bar, beat), dur, instr, vel, stem, pan, **kw)

    def texture(self, bar, beat, dur_beats, instr, vel=0.6, stem="texture", pan=0.0, **kw):
        self.unpitched(self.T(bar, beat), dur_beats * self.beat_s, instr, vel, stem, pan, **kw)


# ---------------------------------------------------------------------------
# shared accompaniment idioms
# ---------------------------------------------------------------------------
def pad_chord(p, bar, beats, symbol, octave=3, instr="ensemble", vel=0.35,
              stem="pad", pan_spread=0.5, dur_beats=None, **kw):
    tones = chord_notes(symbol, octave)
    dur = dur_beats if dur_beats is not None else max(0.5, beats - 0.2)
    step = pan_spread / max(1, len(tones) - 1)
    for i, tone in enumerate(tones):
        pan = -pan_spread + 2.0 * pan_spread * (i / max(1, len(tones) - 1))
        p.note(bar, 0, dur, tone, instr, vel, stem, pan, **kw)


def waltz_bar(p, bar, symbol, *, bass_oct=2, chord_oct=3, bass_instr="pizz",
              chord_instr="ensemble", bass_vel=0.85, chord_vel=0.4,
              bass_dur=1.3, chord_dur=0.5, pah=(1.0, 2.0), pan_spread=0.45,
              bass_stem="bass", chord_stem="chords", bass_pan=0.0):
    root = chord_root(symbol, bass_oct)
    p.note(bar, 0.0, bass_dur, root, bass_instr, bass_vel, bass_stem, bass_pan)
    tones = chord_notes(symbol, chord_oct)
    for b in pah:
        for tone in tones:
            pan = pan_spread * ((tone - tones[0]) / max(12.0, (tones[-1] - tones[0]) or 12.0) * 2 - 1)
            p.note(bar, b, chord_dur, tone, chord_instr, chord_vel, chord_stem, pan)


def oompah_bar(p, bar, symbol, *, bass_oct=2, chord_oct=3, tuba_vel=0.9,
               chord_vel=0.42, chord_instr="reed", bass_dur=0.42, chord_dur=0.3,
               pan_spread=0.5, detune=0.0):
    tone_root = chord_root(symbol, bass_oct)
    p.note(bar, 0.0, bass_dur, tone_root, "tuba", tuba_vel, "bass", 0.0)
    fifth = tone_root + 7
    p.note(bar, 2.0, bass_dur * 0.9, fifth, "tuba", tuba_vel * 0.85, "bass", 0.0)
    tones = chord_notes(symbol, chord_oct)
    for j, b in enumerate((1.0, 3.0)):
        for i, tone in enumerate(tones):
            pan = -pan_spread + 2.0 * pan_spread * i / max(1, len(tones) - 1)
            cents = detune * (1.0 if (i + j) % 2 == 0 else -1.0)
            p.note(bar, b, chord_dur, tone + cents / 100.0, chord_instr, chord_vel, "chords", pan)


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


def violin_ostinato_16ths(p, bar, symbol, *, octave=5, vel=0.42, stem="harmony",
                          dur_beats=0.11, pan=0.35):
    tones = chord_notes(symbol, octave)
    if len(tones) < 3:
        tones = tones + [tones[0] + 12]
    cell = [tones[2], tones[0] + 12, tones[1] + 12, tones[2]]
    for j in range(16):
        accent = 1.0 if j % 4 == 0 else 0.8
        p.note(bar, j * 0.25, dur_beats, cell[j % 4], "violin", vel * accent, stem, pan)


def key_jingle(p, bar, beat, vel=0.7, *, rng, spread=0.55, count=None):
    notes = [84, 88, 91, 96, 99]
    n = count if count else rng.randint(2, 4)
    for i in range(n):
        p.note(bar, beat + i * rng.uniform(0.04, 0.11), 0.28,
               rng.choice(notes) + rng.uniform(-0.35, 0.35), "metal",
               vel * rng.uniform(0.55, 1.0), "keys", rng.uniform(-spread, spread))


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


# ===========================================================================
# 1. TUTORIAL
# ===========================================================================
def build_tutorial():
    p = Piece("theme_tutorial", 72, 4, 20, seed_value=101)
    chords = ["Am", "Fmaj7", "Cmaj7", "G6", "Dm7", "Am", "E7", "E7",
              "Fmaj7", "C", "G", "Am", "Dm7", "Em7", "Fmaj7", "E7",
              "Am", "Fmaj7", "E7", "E7"]

    # music box arpeggio: two octaves of chord tones, 8th notes
    for bar, symbol in enumerate(chords):
        tones = chord_notes(symbol, 4)
        tones += [t + 12 for t in tones]
        pattern = [0, 1, 2, 3, 2, 1, 0, 1] if bar % 2 == 0 else [0, 2, 1, 3, 2, 1, 2, 3]
        for j, idx in enumerate(pattern):
            vel = 0.42 if j % 4 else 0.56
            pan = 0.22 + 0.18 * math.sin((bar + j * 0.5) * 0.9)
            p.note(bar, j * 0.5, 0.42, tones[idx], "box", vel, "harmony", pan)

        # warm low pad + sub drone per bar
        root = chord_root(symbol, 2)
        p.note(bar, 0.0, 3.7, root, "drone", 0.34, "bass", 0.0,
               tail=0.4, attack=0.12)
        if bar % 2 == 0:
            p.note(bar, 0.0, 3.8, root - 12, "sub", 0.3, "low", 0.0, tail=0.3)
        if bar >= 4:
            pad_chord(p, bar, 4, symbol, octave=3, instr="ensemble",
                      vel=0.16, stem="pad", pan_spread=0.45)

    # celesta melody (bars 4..19)
    melody = [
        (4, [(0, 76, 2.0), (2, 79, 1.0), (3, 81, 1.0)]),
        (5, [(0, 84, 1.5), (2, 83, 1.0), (3, 81, 1.0)]),
        (6, [(0, 79, 2.0), (2, 76, 2.0)]),
        (7, [(0, 74, 1.0), (1, 76, 3.0)]),
        (8, [(0, 81, 1.5), (1.5, 84, 1.0), (2.5, 83, 1.5)]),
        (9, [(0, 79, 1.0), (1, 81, 1.0), (2, 76, 2.0)]),
        (10, [(0, 77, 1.5), (1.5, 76, 1.0), (2.5, 74, 1.5)]),
        (11, [(0, 71, 2.0), (2, 76, 2.0)]),
        (12, [(0, 84, 2.0), (2, 86, 2.0)]),
        (13, [(0, 88, 1.5), (1.5, 84, 1.0), (2.5, 83, 1.5)]),
        (14, [(0, 81, 1.0), (1, 79, 1.0), (2, 77, 2.0)]),
        (15, [(0, 76, 1.0), (1, 74, 1.0), (2, 71, 2.0)]),
        (16, [(0, 84, 2.0), (2, 83, 2.0)]),
        (17, [(0, 81, 2.0), (2, 79, 2.0)]),
        (18, [(0, 77, 1.0), (1, 76, 1.0), (2, 74, 2.0)]),
        (19, [(0, 71, 4.0)]),
    ]
    for start_bar, phrase in melody:
        p.phrase(start_bar, phrase, "celesta", vel=0.62, stem="lead", pan=0.18)

    # soft cello counter-line bars 8..15
    counter = {8: 45, 9: 43, 10: 41, 11: 40, 12: 41, 13: 48, 14: 50, 15: 47}
    for bar, midi in counter.items():
        p.note(bar, 0.0, 3.6, midi, "cello", 0.26, "harmony", -0.25, tail=0.25)

    # dust in the air
    for bar in (0, 5, 9, 13, 17):
        p.texture(bar, 0.0, 4.0, "dust", vel=0.34, stem="texture",
                  pan=(-0.5 if bar % 2 == 0 else 0.5), density=42.0)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -4.5, "bass": -7.5, "low": -10.0,
                     "pad": -9.5, "texture": -13.5},
        sends={"lead": 0.55, "harmony": 0.45, "pad": 0.6, "bass": 0.05,
               "low": 0.04, "texture": 0.7},
        wet_db=-7.0,
        target_peak=-3.0,
        ir=dict(seconds=2.6, t60=2.6, predelay=0.035, bright=0.45, seed_value=101),
        master_hp=30.0, master_lp=15000.0, tilt=0.0,
        delay={"lead": dict(delay_s=0.625, feedback=0.3, mix=0.2, taps=6)},
    )
    meta = dict(
        bpm=72, meter="4/4", bars=20, key="A minor (Aeolian)",
        mood="Тихая шкатулка и целеста в пустом зале: пыль, любопытство, полузабытая колыбельная",
        instruments=["music box", "celesta", "cello", "string pad", "sub", "dust"],
        playAt={"levelId": "tutorial"},
        priority=10, category="level", loudnessTarget=-27.0, crossfadeSec=2.0,
    )
    return p, cfg, meta


# ===========================================================================
# 2. FOYER (hub waltz)
# ===========================================================================
def build_foyer():
    p = Piece("theme_foyer", 84, 3, 24, seed_value=202)
    chords = ["Gm", "Gm", "Cm", "D7",
              "Gm", "Cm", "Gm", "D7", "Eb", "Cm", "Gm", "D7",
              "Eb", "Bb", "Cm", "Gm", "Eb", "Cm", "D7", "D7",
              "Gm", "Eb", "D7", "D7"]

    for bar, symbol in enumerate(chords):
        if bar < 4:
            # intro: only pizzicato pulse and a soft held chord
            p.note(bar, 0.0, 2.4, chord_root(symbol, 2), "pizz", 0.62, "bass", 0.0)
            if bar >= 2:
                for tone in chord_notes(symbol, 3):
                    p.note(bar, 0.0, 2.6, tone, "ensemble", 0.14, "pad",
                           0.4 if tone > chord_notes(symbol, 3)[0] else -0.4)
            continue
        waltz_bar(p, bar, symbol, bass_instr="pizz", chord_instr="pizz",
                  bass_vel=0.85, chord_vel=0.4, bass_dur=1.3,
                  chord_dur=0.5, pah=(1.0, 2.0))
        pad_chord(p, bar, 3, symbol, octave=3, instr="ensemble", vel=0.2,
                  stem="pad", pan_spread=0.5)

    # felt-piano waltz theme
    melody = [
        (0, [(0.0, 67, 1.0), (2.0, 70, 1.0)]),
        (1, [(0.0, 74, 2.0)]),
        (2, [(0.0, 72, 1.5), (1.5, 75, 1.5)]),
        (3, [(0.0, 74, 2.0), (2.0, 66, 1.0)]),
        (4, [(0.0, 67, 2.0), (2.0, 70, 1.0)]),
        (5, [(0.0, 72, 2.0), (2.0, 74, 1.0)]),
        (6, [(0.0, 70, 2.0), (2.0, 67, 1.0)]),
        (7, [(0.0, 69, 2.0), (2.0, 66, 1.0)]),
        (8, [(0.0, 67, 1.0), (1.0, 70, 1.0), (2.0, 75, 1.0)]),
        (9, [(0.0, 74, 1.5), (1.5, 72, 1.5)]),
        (10, [(0.0, 70, 2.0), (2.0, 69, 1.0)]),
        (11, [(0.0, 66, 2.0), (2.0, 69, 1.0)]),
        (12, [(0.0, 79, 2.0), (2.0, 77, 1.0)]),
        (13, [(0.0, 77, 2.0), (2.0, 74, 1.0)]),
        (14, [(0.0, 75, 1.0), (1.0, 74, 1.0), (2.0, 72, 1.0)]),
        (15, [(0.0, 74, 2.0), (2.0, 70, 1.0)]),
        (16, [(0.0, 79, 1.0), (1.0, 77, 1.0), (2.0, 75, 1.0)]),
        (17, [(0.0, 75, 2.0), (2.0, 72, 1.0)]),
        (18, [(0.0, 74, 1.5), (1.5, 72, 0.5), (2.0, 69, 1.0)]),
        (19, [(0.0, 66, 2.0), (2.0, 69, 1.0)]),
        (20, [(0.0, 67, 2.0), (2.0, 70, 1.0)]),
        (21, [(0.0, 75, 2.0), (2.0, 74, 1.0)]),
        (22, [(0.0, 73, 1.0), (1.0, 74, 1.0), (2.0, 69, 1.0)]),
        (23, [(0.0, 66, 3.0)]),
    ]
    for start_bar, phrase in melody:
        p.phrase(start_bar, phrase, "piano", vel=0.6, stem="lead", pan=0.12)

    # a soft solo violin doubles the second half of the theme
    for start_bar, phrase in melody:
        if 12 <= start_bar <= 19:
            p.phrase(start_bar, phrase, "violin", vel=0.22, stem="harmony",
                     pan=0.35)

    # cello counter-line
    counter = {4: 58, 5: 60, 6: 62, 7: 62,
               8: 67, 9: 63, 10: 62, 11: 60,
               12: 63, 13: 62, 14: 60, 15: 58,
               16: 67, 17: 63, 18: 62, 19: 50,
               20: 55, 21: 63, 22: 62, 23: 50}
    for bar, midi in counter.items():
        p.note(bar, 0.0, 2.7, midi, "cello", 0.3, "harmony", -0.3, tail=0.25)

    # fireplace + dust
    for bar in (0, 3, 12, 20):
        p.texture(bar, 0.0, 4.0, "fire", vel=0.4, stem="texture",
                  pan=0.35 if bar % 2 else -0.35, density=16.0)
    for bar in (6, 10, 18, 22):
        p.texture(bar, 0.0, 3.0, "dust", vel=0.26, stem="texture",
                  pan=-0.5 if bar % 2 else 0.55, density=30.0)

    # anxious undertow: dominant pedal + high sustained dissonance in the last section
    p.note(0, 0.0, (p.bars * p.bpb) - 2.0, midi_of("D2"), "drone", 0.2,
           "drone", 0.0, tail=0.4, attack=1.5,
           partials=[(1.0, 1.0), (2.0, 0.18), (3.0, 0.05)])
    p.note(16, 0.0, 8.0, 74, "horn", 0.2, "fx", -0.2, tail=0.5)
    p.note(20, 0.0, 4.0, 80, "tremolo", 0.2, "fx", 0.35, tail=0.4)
    p.note(22, 0.0, 2.0, 73, "tremolo", 0.13, "fx", -0.4, tail=0.3)
    for bar in (18, 20, 22):
        p.perc(bar, 0.0, "heart", 0.3, stem="perc", pan=0.0, dur=0.5)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -4.5, "chords": -4.0, "bass": -0.5,
                     "pad": -9.0, "texture": -13.5, "drone": -13.5,
                     "fx": -9.0, "perc": -13.0},
        sends={"lead": 0.42, "harmony": 0.4, "chords": 0.3, "bass": 0.05,
               "pad": 0.55, "texture": 0.65, "drone": 0.2, "fx": 0.6,
               "perc": 0.12},
        wet_db=-8.0,
        target_peak=-3.0,
        ir=dict(seconds=2.2, t60=2.2, predelay=0.03, bright=0.52, seed_value=202),
        master_hp=30.0, master_lp=16000.0, tilt=1.2,
    )
    meta = dict(
        bpm=84, meter="3/4", bars=24, key="G minor",
        mood="Тёплый вальс Фойе с контрабасом и камином; под ним — тревожный доминантовый педальный гул",
        instruments=["felt piano", "pizzicato contrabass", "cello", "string pad",
                     "fireplace", "tremolo strings", "heartbeat"],
        playAt={"levelId": "foyer"},
        priority=10, category="level", loudnessTarget=-25.0, crossfadeSec=2.0,
    )
    return p, cfg, meta


# ===========================================================================
# 3. OPERA
# ===========================================================================
def build_opera():
    p = Piece("theme_opera", 54, 4, 16, seed_value=303)
    chords = ["Dm", "Bb", "F", "C", "Gm", "Dm", "Edim7", "A7",
              "Dm", "Bb", "F", "C", "Gm", "A7", "Dm", "A7"]
    bass = [38, 36, 34, 33, 31, 29, 28, 33, 38, 36, 34, 33, 31, 33, 38, 33]

    for bar, symbol in enumerate(chords):
        tones = chord_notes(symbol, 3)
        pad_chord(p, bar, 4, symbol, octave=3, instr="ensemble", vel=0.32,
                  stem="pad", pan_spread=0.55)
        p.note(bar, 0.0, 3.7, bass[bar], "contrabass", 0.7, "bass", 0.0,
               tail=0.25, bright=0.55)
        if bar < 4 or bar >= 8:
            p.note(bar, 0.0, 3.8, bass[bar] - 12, "sub", 0.28, "low", 0.0,
                   tail=0.2, attack=0.12)
        # organ: not in the fragile middle; full in the climax and the reprise
        if bar >= 4 and bar <= 8 or bar >= 12:
            organ_tones = chord_notes(symbol, 3)
            for i, tone in enumerate(organ_tones):
                pan = -0.35 + 0.7 * i / max(1, len(organ_tones) - 1)
                p.note(bar, 0.0, 3.6, tone, "organ", 0.36, "organ", pan,
                       tail=0.3, attack=0.08)

    # harp figuration in the introduction / first aria
    for bar in range(0, 8):
        tones = chord_notes(chords[bar], 3) + [t + 12 for t in chord_notes(chords[bar], 3)]
        fig = [0, 1, 2, 3, 2, 1, 2, 3]
        for j, idx in enumerate(fig):
            p.note(bar, j * 0.5, 0.45, tones[idx], "harp", 0.3, "harp",
                   0.2 if j % 2 else -0.2)

    # violin aria
    aria = [
        (0, [(0.0, 74, 3.0), (3.0, 76, 1.0)]),
        (1, [(0.0, 77, 2.0), (2.0, 76, 2.0)]),
        (2, [(0.0, 74, 2.0), (2.0, 72, 2.0)]),
        (3, [(0.0, 72, 1.5), (1.5, 70, 1.5), (3.0, 69, 1.0)]),
        (4, [(0.0, 67, 2.0), (2.0, 69, 2.0)]),
        (5, [(0.0, 70, 1.0), (1.0, 69, 1.0), (2.0, 68, 2.0)]),
        (6, [(0.0, 69, 1.0), (1.0, 71, 1.0), (2.0, 73, 2.0)]),
        (7, [(0.0, 74, 3.0), (3.0, 73, 1.0)]),
        (8, [(0.0, 74, 2.0), (2.0, 77, 2.0)]),
        (9, [(0.0, 79, 2.0), (2.0, 77, 2.0)]),
        (10, [(0.0, 76, 2.0), (2.0, 74, 2.0)]),
        (11, [(0.0, 72, 1.0), (1.0, 74, 1.0), (2.0, 76, 2.0)]),
        (12, [(0.0, 75, 2.0), (2.0, 74, 2.0)]),
        (13, [(0.0, 73, 1.5), (1.5, 72, 0.5), (2.0, 76, 2.0)]),
        (14, [(0.0, 74, 4.0)]),
        (15, [(0.0, 76, 2.0), (2.0, 73, 2.0)]),
    ]
    for start_bar, phrase in aria:
        p.phrase(start_bar, phrase, "violin", vel=0.72, stem="lead", pan=0.24)
    # cello doubles the aria an octave down in the climax
    aria_by_bar = {bar: phrase for bar, phrase in aria}
    for start_bar in range(8, 12):
        for offset, midi, dur in aria_by_bar[start_bar]:
            p.phrase(start_bar, [(offset, midi - 12, dur)], "cello",
                     vel=0.4, stem="harmony", pan=-0.25)

    # choir enters for the climax
    for bar in range(8, 13):
        pad_chord(p, bar, 4, chords[bar], octave=4, instr="choir",
                  vel=0.3, stem="choir", pan_spread=0.6)
    pad_chord(p, 15, 3, "Dm", octave=4, instr="choir", vel=0.2,
              stem="choir", pan_spread=0.5)

    # timpani punctuation
    hits = [(0, 38), (3, 33), (6, 38), (7, 33), (10, 38), (11, 33), (14, 38), (15, 33)]
    for bar, midi in hits:
        p.pitched(bar, 0.0, "timpani", midi, 0.6, stem="perc", pan=0.0, dur=1.6)
    timpani_roll(p, 10, 2.0, 2.0, midi=38, vel=0.5)
    timpani_roll(p, 14, 2.0, 2.0, midi=33, vel=0.45)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -5.5, "organ": -4.5, "pad": -6.5,
                     "bass": -2.0, "low": -8.5, "choir": -8.0, "perc": -8.5,
                     "harp": -10.0},
        sends={"lead": 0.45, "harmony": 0.4, "organ": 0.42, "pad": 0.5,
               "bass": 0.08, "low": 0.06, "choir": 0.55, "perc": 0.15,
               "harp": 0.45},
        wet_db=-6.0,
        target_peak=-3.0,
        ir=dict(seconds=3.8, t60=3.8, predelay=0.045, bright=0.58, seed_value=303),
        master_hp=28.0, master_lp=17000.0, tilt=0.5,
    )
    meta = dict(
        bpm=54, meter="4/4", bars=16, key="D minor (harmonic)",
        mood="Трагическая оперная ария: струнные, орган, хор и скрипка над нисходящим плачем баса",
        instruments=["violin solo", "cello", "string ensemble", "organ", "choir",
                     "contrabass", "timpani", "harp"],
        playAt={"levelId": "opera"},
        priority=10, category="level", loudnessTarget=-25.0, crossfadeSec=2.5,
    )
    return p, cfg, meta


# ===========================================================================
# 4. CIRCUS
# ===========================================================================
def build_circus():
    p = Piece("theme_circus", 124, 4, 28, seed_value=404)
    chords = ["Fm", "C7", "Fm", "C7",
              "Fm", "Fm", "C7", "C7", "Fm", "Db", "C7", "Fm",
              "Bbm", "Bbm", "Eb7", "Eb7", "Ab", "Db", "C7", "C7",
              "Fm", "Db", "Bbm", "C7", "Fm", "Db", "C7", "Fm"]
    rng = p.rng

    for bar, symbol in enumerate(chords):
        if bar < 4:
            # winding up the organ grinder
            if bar % 2 == 0:
                p.note(bar, 0.0, 0.5, chord_root(symbol, 2), "tuba", 0.7, "bass", 0.0)
                for tone in chord_notes(symbol, 3):
                    p.note(bar, 0.0, 0.4, tone + rng.uniform(-0.1, 0.1), "reed",
                           0.25, "chords", rng.uniform(-0.4, 0.4))
            continue
        oompah_bar(p, bar, symbol, bass_oct=2, chord_oct=3, tuba_vel=0.88,
                   chord_vel=0.42, chord_instr="reed", detune=11.0)

    # calliope melody, section A
    mel_a = [
        (4, [(0.0, 77, 1.5), (1.5, 80, 0.5), (2.0, 79, 1.0), (3.0, 77, 1.0)]),
        (5, [(0.0, 72, 1.0), (1.0, 77, 1.0), (2.0, 80, 1.5), (3.5, 79, 0.5)]),
        (6, [(0.0, 76, 1.0), (1.0, 79, 1.0), (2.0, 82, 1.0), (3.0, 79, 1.0)]),
        (7, [(0.0, 76, 2.0), (2.0, 73, 1.0), (3.0, 72, 1.0)]),
        (8, [(0.0, 77, 1.5), (1.5, 80, 0.5), (2.0, 84, 1.0), (3.0, 82, 1.0)]),
        (9, [(0.0, 80, 1.0), (1.0, 77, 1.0), (2.0, 73, 1.0), (3.0, 77, 1.0)]),
        (10, [(0.0, 79, 1.0), (1.0, 76, 1.0), (2.0, 72, 1.0), (3.0, 76, 1.0)]),
        (11, [(0.0, 77, 2.0), (2.0, 72, 1.0), (3.0, 76, 1.0)]),
    ]
    mel_b = [
        (12, [(0.0, 82, 2.0), (2.0, 80, 1.0), (3.0, 77, 1.0)]),
        (13, [(0.0, 85, 2.0), (2.0, 84, 1.0), (3.0, 82, 1.0)]),
        (14, [(0.0, 87, 1.5), (1.5, 86, 0.5), (2.0, 82, 2.0)]),
        (15, [(0.0, 79, 1.0), (1.0, 82, 1.0), (2.0, 85, 1.0), (3.0, 84, 1.0)]),
        (16, [(0.0, 80, 1.5), (1.5, 84, 1.5), (3.0, 87, 1.0)]),
        (17, [(0.0, 85, 2.0), (2.0, 80, 2.0)]),
        (18, [(0.0, 79, 1.0), (1.0, 82, 1.0), (2.0, 76, 1.0), (3.0, 79, 1.0)]),
        (19, [(0.0, 84, 2.0), (2.0, 82, 1.0), (3.0, 79, 1.0)]),
    ]
    mel_a2 = [
        (20, [(0.0, 84, 1.0), (1.0, 80, 0.5), (1.5, 84, 0.5), (2.0, 89, 1.0), (3.0, 87, 1.0)]),
        (21, [(0.0, 85, 1.5), (1.5, 84, 0.5), (2.0, 80, 2.0)]),
        (22, [(0.0, 82, 1.0), (1.0, 85, 1.0), (2.0, 89, 2.0)]),
        (23, [(0.0, 87, 1.0), (1.0, 85, 1.0), (2.0, 84, 1.0), (3.0, 82, 1.0)]),
        (24, [(0.0, 89, 2.0), (2.0, 87, 1.0), (3.0, 84, 1.0)]),
        (25, [(0.0, 85, 2.0), (2.0, 80, 2.0)]),
        (26, [(0.0, 82, 1.0), (1.0, 84, 1.0), (2.0, 85, 1.0), (3.0, 87, 1.0)]),
        (27, [(0.0, 84, 2.0), (2.0, 77, 2.0)]),
    ]
    for start_bar, phrase in mel_a + mel_b + mel_a2:
        for offset, midi, dur in phrase:
            p.note(start_bar, offset, dur, midi, "calliope", 0.66, "lead",
                   pan=0.22, cents=rng.uniform(-16.0, 16.0), wobble=1.0)

    # xylophone answers and runs
    xylo_runs = {
        12: [70, 73, 77, 82, 85, 82, 77, 73, 70, 73, 77, 82, 85, 82, 77, 73],
        13: [73, 77, 82, 85, 89, 85, 82, 77, 73, 77, 82, 85, 89, 85, 82, 77],
        14: [75, 79, 82, 87, 91, 87, 82, 79, 75, 79, 82, 87, 91, 87, 82, 79],
        15: [75, 79, 82, 87, 91, 87, 82, 79, 75, 79, 82, 87, 91, 87, 82, 79],
        16: [68, 72, 75, 80, 84, 80, 75, 72, 68, 72, 75, 80, 84, 80, 75, 72],
        17: [73, 77, 80, 85, 89, 85, 80, 77, 73, 77, 80, 85, 89, 85, 80, 77],
        18: [72, 76, 79, 84, 88, 84, 79, 76, 72, 76, 79, 84, 88, 84, 79, 76],
        19: [72, 76, 79, 84, 88, 84, 79, 76, 72, 76, 79, 84, 88, 84, 79, 76],
    }
    for bar, seq in xylo_runs.items():
        for j, midi in enumerate(seq):
            p.note(bar, j * 0.25, 0.22, midi, "xylo", 0.5, "harmony",
                   pan=0.4 if j % 2 else -0.15)
    # short xylo flourishes in the reprise
    for bar, seq in {
        21: [85, 84, 82, 80],
        23: [87, 85, 84, 82, 80, 79],
        25: [85, 80, 77, 80, 85, 89],
        27: [84, 82, 80, 79, 77, 76, 74, 72],
    }.items():
        for j, midi in enumerate(seq):
            p.note(bar, j * 0.25, 0.25, midi, "xylo", 0.5, "harmony", pan=0.35)

    # percussion
    for bar in range(4, 28):
        p.perc(bar, 0.0, "kick", 0.8, pan=0.0, dur=0.4)
        p.perc(bar, 2.0, "kick", 0.6, pan=0.0, dur=0.4)
        p.pitched(bar, 1.0, "woodblock", 84, 0.45, stem="perc", pan=-0.3, dur=0.1)
        p.pitched(bar, 3.0, "woodblock", 84, 0.4, stem="perc", pan=0.3, dur=0.1)
        if bar % 2 == 0:
            p.perc(bar, 3.5, "snare", 0.4, pan=-0.1, dur=0.2)
        if bar >= 20:
            for j in range(8):
                p.perc(bar, j * 0.5, "tambourine", 0.3, pan=0.35, dur=0.2)
    for bar in (4, 12, 20, 27):
        p.perc(bar, 0.0, "cymbal", 0.5, pan=0.3, dur=2.2)
    for bar in (11, 19, 27):
        snare_roll(p, bar, 2.0, 2.0, vel=0.5)
        p.perc(bar, 3.0, "cymbal", 0.3, pan=-0.25, dur=1.4)

    # slide-whistle taunts
    for bar, beat, ratio in [(3, 2.0, 0.45), (11, 3.0, 1.9), (19, 3.0, 0.5),
                             (23, 3.5, 1.8), (27, 3.0, 0.4)]:
        p.note(bar, beat, 0.6, 89 if ratio > 1 else 92, "slide", 0.4, "fx",
               pan=0.45, to_ratio=ratio)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -3.0, "chords": -5.5, "bass": -1.0,
                     "perc": -4.5, "fx": -7.5, "texture": -16.0},
        sends={"lead": 0.42, "harmony": 0.38, "chords": 0.3, "bass": 0.06,
               "perc": 0.16, "fx": 0.45},
        wet_db=-9.0,
        target_peak=-3.0,
        ir=dict(seconds=1.8, t60=1.8, predelay=0.025, bright=0.5, seed_value=404),
        master_hp=32.0, master_lp=18000.0, tilt=1.8,
        delay={"lead": dict(delay_s=0.242, feedback=0.28, mix=0.16, taps=5)},
    )
    meta = dict(
        bpm=124, meter="4/4", bars=28, key="F minor",
        mood="Расстроенная шарманка и каллиоп, туба и ксилофон: зловещий цирк с фальшивыми нотами",
        instruments=["calliope", "tuba", "reed", "xylophone", "slide whistle",
                     "snare", "bass drum", "cymbal", "tambourine"],
        playAt={"levelId": "circus"},
        priority=10, category="level", loudnessTarget=-24.5, crossfadeSec=2.0,
    )
    return p, cfg, meta


# ===========================================================================
# 5. TRIAL
# ===========================================================================
def build_trial():
    p = Piece("theme_trial", 96, 4, 20, seed_value=505)

    # low drone (whole loop) + pulse
    total = p.bars * p.bpb - 2.0
    p.note(0, 0.0, total, midi_of("C1"), "drone", 0.42, "drone", 0.0,
           tail=1.0, attack=2.0,
           partials=[(1.0, 1.0), (2.0, 0.25), (3.0, 0.1), (4.0, 0.05)])
    p.note(0, 0.0, total, midi_of("G2"), "drone", 0.14, "drone", -0.4,
           tail=1.0, attack=2.5, partials=[(1.0, 1.0), (2.0, 0.2)])
    for bar in range(p.bars):
        for beat in range(p.bpb):
            accent = 1.0 if beat == 0 else 0.55
            p.note(bar, beat, 0.5, midi_of("C2"), "pizz", 0.42 * accent,
                   "bass", 0.0, tail=0.2)
            # clock: low tick on the beat, high tick off the beat
            p.pitched(bar, beat, "tick", midi_of("C6"), 0.62 * accent,
                      stem="perc", pan=-0.25, dur=0.03, high=False)
            p.pitched(bar, beat + 0.5, "tick", midi_of("C7"), 0.34,
                      stem="perc", pan=0.3, dur=0.03, high=True)

    # sparse felt-piano line
    piano_line = {
        0: [(0, 72, 2.0)], 1: [(0, 70, 2.0)], 2: [(0, 68, 2.0)], 3: [(0, 67, 3.5)],
        4: [(0, 65, 2.0)], 5: [(0, 63, 2.0)], 6: [(0, 62, 2.0)], 7: [(0, 60, 3.5)],
        8: [(0, 73, 3.0)], 9: [(2, 73, 2.0)], 10: [(0, 68, 3.0)],
        11: [(2, 67, 2.0)], 12: [(0, 70, 2.0)], 13: [(0, 68, 2.0)],
        14: [(0, 67, 2.0)], 15: [(0, 65, 3.0)],
        16: [(0, 63, 2.0)], 17: [(2, 62, 2.0)], 18: [(0, 60, 3.0)],
        19: [(0, 67, 2.0)],
    }
    for bar, phrase in piano_line.items():
        p.phrase(bar, phrase, "piano", vel=0.5, stem="lead", pan=-0.12)

    # high glass process: one note per bar, then an ostinato that grows and dies
    glass_tones = [84, 87, 91, 94]  # C6 Eb6 G6 Bb6
    for bar in range(0, 8):
        p.note(bar, 0.0, 3.0, glass_tones[bar % 4], "glass", 0.16, "glass",
               0.5 if bar % 2 else -0.5, tail=0.6)
    for bar in range(8, 13):
        for j in range(4):
            p.note(bar, j * 1.0, 0.9, glass_tones[(bar + j) % 4], "glass",
                   0.13, "glass", 0.55 if j % 2 else -0.55, tail=0.4)

    # tension layer
    p.note(8, 0.0, 7.0, 45, "tremolo", 0.3, "pad", -0.3, tail=0.5)
    p.note(8, 0.0, 11.0, midi_of("Db5"), "tremolo", 0.16, "fx", 0.4, tail=0.6)
    p.note(8, 0.0, 6.0, 48, "horn", 0.22, "fx", 0.1, tail=0.5)
    for bar, midi in [(8, 36), (12, 36), (16, 38), (19, 36)]:
        p.pitched(bar, 0.0, "timpani", midi, 0.55, stem="perc", pan=0.0, dur=1.6)
    for bar in range(12, 18):
        p.perc(bar, 0.0, "heart", 0.3, stem="perc", pan=0.0, dur=0.5)
    p.texture(16, 0.0, 10.0, "wind", vel=0.55, stem="texture", pan=-0.2, low=True)
    p.perc(18, 0.0, "cymbal", 0.18, stem="perc", pan=0.2, dur=2.0, dark=True)

    cfg = dict(
        stem_levels={"lead": -0.5, "glass": -8.0, "drone": -5.5, "bass": -3.0,
                     "perc": -2.5, "pad": -7.5, "fx": -9.0, "texture": -10.5},
        sends={"lead": 0.5, "glass": 0.6, "drone": 0.2, "bass": 0.05,
               "perc": 0.15, "pad": 0.45, "fx": 0.55, "texture": 0.6},
        wet_db=-7.0,
        target_peak=-3.0,
        ir=dict(seconds=3.0, t60=3.0, predelay=0.05, bright=0.42, seed_value=505),
        master_hp=26.0, master_lp=12000.0, tilt=-1.0,
    )
    meta = dict(
        bpm=96, meter="4/4", bars=20, key="C minor / Phrygian",
        mood="Минимализм комнаты испытаний: тиканье часов, низкий гул, редкие ноты и растущее напряжение",
        instruments=["felt piano", "clock ticks", "low drone", "glass harmonics",
                     "muted horn", "tremolo strings", "timpani", "heartbeat"],
        playAt={"levelId": "trial"},
        priority=10, category="level", loudnessTarget=-27.0, crossfadeSec=2.5,
    )
    return p, cfg, meta


# ===========================================================================
# 6. BOSS: ADMINISTRATOR CHRISTIAN (usher)
# ===========================================================================
def build_boss_usher():
    p = Piece("boss_usher", 138, 3, 40, seed_value=606)
    chords = ["C#m", "C#m", "G#7", "G#7",
              "C#m", "A", "F#m", "G#7", "C#m", "A", "F#m", "G#7",
              "F#m", "A", "C#m", "B", "F#m", "A", "G#7", "G#7",
              "C#m", "A", "F#m", "G#7", "C#m", "A", "F#m", "G#7",
              "F#m", "G#7", "C#m", "C#m",
              "C#m", "A", "F#m", "G#7", "C#m", "A", "G#7", "C#m"]
    rng = p.rng

    for bar, symbol in enumerate(chords):
        intro = bar < 4
        if intro:
            p.note(bar, 0.0, 2.7, chord_root(symbol, 2), "contrabass", 0.55,
                   "bass", 0.0, tail=0.2)
            if bar >= 2:
                for tone in chord_notes(symbol, 3):
                    p.note(bar, 0.0, 2.6, tone, "ensemble", 0.16, "chords",
                           rng.uniform(-0.4, 0.4))
            continue

        # waltz: oom (bass) - pah - pah (strings)
        p.note(bar, 0.0, 1.5, chord_root(symbol, 2), "contrabass", 0.85,
               "bass", 0.0, tail=0.2)
        tones = chord_notes(symbol, 3)
        for b, accent in ((1.0, 1.0), (2.0, 0.85)):
            for i, tone in enumerate(tones):
                pan = -0.4 + 0.8 * i / max(1, len(tones) - 1)
                p.note(bar, b, 0.5, tone, "ensemble", 0.4 * accent, "chords", pan,
                       tail=0.15)

        # high string pedal ostinato, 5 eighths per bar
        pedal = [80, 80, 80, 80, 80] if "C#" in symbol else [80, 80, 80, 80, 80]
        if "B" in symbol and symbol.startswith("B"):
            pedal = [75, 75, 75, 75, 75]
        for j, midi in enumerate(pedal):
            p.note(bar, 0.5 + j * 0.5, 0.28, midi, "violin", 0.2,
                   "harmony", 0.45, tail=0.12)

        # key jingle
        if bar % 2 == 0:
            key_jingle(p, bar, 1.0, vel=0.6, rng=rng)
        if bar in (11, 19, 27, 39):
            key_jingle(p, bar, 2.5, vel=0.75, rng=rng, count=5)

        # orchestra bells / low strings flag phrases
        if bar in (4, 8, 12, 16, 20, 24, 28, 32, 36):
            for i, tone in enumerate(chord_notes(symbol, 3)):
                p.note(bar, 0.0, 0.8, tone - 12, "brass", 0.5, "brass",
                       -0.3 + 0.3 * i, tail=0.2)
            p.pitched(bar, 0.0, "timpani", chord_root(symbol, 2), 0.6,
                      stem="perc", pan=0.0, dur=1.2)
        if bar >= 20:
            # organ thickens the reprise
            for i, tone in enumerate(chord_notes(symbol, 3)):
                p.note(bar, 0.0, 2.7, tone, "organ", 0.2, "organ",
                       -0.4 + 0.4 * i, tail=0.2, attack=0.1)

    # bell theme (glock) over the waltz
    bell_melody = [
        (4, [(0.0, 73, 1.5), (1.5, 76, 0.5), (2.0, 73, 1.0)]),
        (5, [(0.0, 78, 1.0), (1.0, 76, 1.0), (2.0, 73, 1.0)]),
        (6, [(0.0, 73, 1.0), (1.0, 69, 1.0), (2.0, 68, 1.0)]),
        (7, [(0.0, 68, 2.0), (2.0, 71, 1.0)]),
        (8, [(0.0, 73, 1.5), (1.5, 76, 0.5), (2.0, 80, 1.0)]),
        (9, [(0.0, 76, 1.0), (1.0, 73, 1.0), (2.0, 69, 1.0)]),
        (10, [(0.0, 73, 1.0), (1.0, 68, 1.0), (2.0, 71, 1.0)]),
        (11, [(0.0, 68, 2.0), (2.0, 73, 1.0)]),
        (12, [(0.0, 78, 1.5), (1.5, 80, 0.5), (2.0, 78, 1.0)]),
        (13, [(0.0, 81, 1.0), (1.0, 80, 1.0), (2.0, 78, 1.0)]),
        (14, [(0.0, 76, 1.5), (1.5, 73, 0.5), (2.0, 76, 1.0)]),
        (15, [(0.0, 75, 2.0)]),
        (16, [(0.0, 78, 1.5), (1.5, 81, 0.5), (2.0, 85, 1.0)]),
        (17, [(0.0, 84, 1.0), (1.0, 81, 1.0), (2.0, 78, 1.0)]),
        (18, [(0.0, 80, 1.0), (1.0, 75, 1.0), (2.0, 71, 1.0)]),
        (19, [(0.0, 68, 2.0), (2.0, 71, 1.0)]),
        (20, [(0.0, 73, 1.5), (1.5, 76, 0.5), (2.0, 73, 1.0)]),
        (21, [(0.0, 78, 1.0), (1.0, 76, 1.0), (2.0, 73, 1.0)]),
        (22, [(0.0, 73, 1.0), (1.0, 69, 1.0), (2.0, 68, 1.0)]),
        (23, [(0.0, 68, 2.0), (2.0, 71, 1.0)]),
        (24, [(0.0, 77, 1.5), (1.5, 80, 0.5), (2.0, 84, 1.0)]),
        (25, [(0.0, 81, 1.0), (1.0, 77, 1.0), (2.0, 73, 1.0)]),
        (26, [(0.0, 78, 1.0), (1.0, 81, 1.0), (2.0, 84, 1.0)]),
    ]
    for start_bar, phrase in bell_melody:
        p.phrase(start_bar, phrase, "glock", vel=0.52, stem="lead", pan=0.3)

    # low string threat theme (unison ensemble, dark register)
    low_theme = [
        (4, [(0.0, 49, 2.0), (2.0, 52, 1.0)]),
        (5, [(0.0, 54, 1.0), (1.0, 52, 1.0), (2.0, 49, 1.0)]),
        (6, [(0.0, 49, 1.0), (1.0, 57, 1.0), (2.0, 56, 1.0)]),
        (7, [(0.0, 56, 2.0), (2.0, 59, 1.0)]),
        (8, [(0.0, 49, 2.0), (2.0, 52, 1.0)]),
        (9, [(0.0, 57, 1.0), (1.0, 56, 1.0), (2.0, 52, 1.0)]),
        (10, [(0.0, 49, 1.0), (1.0, 54, 1.0), (2.0, 56, 1.0)]),
        (11, [(0.0, 56, 2.0), (2.0, 59, 1.0)]),
    ]
    for start_bar, phrase in low_theme:
        p.phrase(start_bar, phrase, "ensemble", vel=0.42, stem="harmony",
                 pan=-0.35, transpose=-12)

    # section C breakdown
    for bar in (28, 29, 30, 31):
        symbol = chords[bar]
        pad_chord(p, bar, 3, symbol, octave=3, instr="tremolo", vel=0.25,
                  stem="pad", pan_spread=0.55)
        p.pitched(bar, 0.0, "timpani", chord_root(symbol, 2), 0.5,
                  stem="perc", pan=0.0, dur=1.4)
    p.pitched(31, 0.0, "timpani", midi_of("G#2"), 0.7, stem="perc", pan=0.0, dur=1.8)
    snare_roll(p, 31, 1.0, 2.0, vel=0.55)

    # quiet held organ bed under the waltz (weight without new attacks)
    for bar in range(4, 20):
        pad_chord(p, bar, 3, chords[bar], octave=3, instr="organ", vel=0.13,
                  stem="organ", pan_spread=0.35)

    # driving snare in the reprise
    for bar in range(32, 40):
        p.perc(bar, 2.0, "snare", 0.35, pan=-0.1, dur=0.2)
        if bar % 4 == 0:
            snare_roll(p, bar, 0.0, 1.0, vel=0.45)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -2.5, "brass": -5.0, "chords": -4.5,
                     "bass": -0.5, "organ": -5.0, "perc": -5.0, "pad": -6.5,
                     "keys": -6.0},
        sends={"lead": 0.45, "harmony": 0.4, "brass": 0.35, "chords": 0.3,
               "bass": 0.06, "organ": 0.42, "perc": 0.16, "pad": 0.5,
               "keys": 0.5},
        wet_db=-8.0,
        target_peak=-3.0,
        ir=dict(seconds=2.5, t60=2.5, predelay=0.035, bright=0.52, seed_value=606),
        master_hp=32.0, master_lp=17500.0, tilt=1.0,
    )
    meta = dict(
        bpm=138, meter="3/4", bars=40, key="C# minor",
        mood="Вальс-угроза Администратора: связка ключей и колокольчик над тяжёлыми струнными",
        instruments=["orchestra bells", "key ring", "string ensemble", "contrabass",
                     "organ", "brass", "timpani", "snare"],
        playAt={"bossId": "boss.usher", "levelId": "foyer"},
        priority=100, category="boss", loudnessTarget=-22.0, crossfadeSec=1.0,
    )
    return p, cfg, meta


# ===========================================================================
# 7. BOSS: RICHTER, KEEPER OF THE THEATRE
# ===========================================================================
def build_boss_richter():
    p = Piece("boss_richter", 152, 4, 32, seed_value=707)
    chords = ["Em", "Em", "B7", "B7",
              "Em", "C", "D", "B7", "Em", "Am", "B7", "B7",
              "C", "D", "Em", "Em", "Am", "B7", "C", "B7",
              "Em", "F", "Em", "B7",
              "Em", "C", "D", "B7", "Em", "Am", "B7", "Em"]

    for bar, symbol in enumerate(chords):
        p.note(bar, 0.0, 3.5, chord_root(symbol, 2), "contrabass", 0.9,
               "bass", 0.0, tail=0.2)
        p.note(bar, 0.0, 3.6, chord_root(symbol, 1), "sub", 0.3, "low", 0.0,
               tail=0.2, attack=0.05)
        if bar < 4:
            string_ostinato_8ths(p, bar, symbol, octave=2, vel=0.55)
            if bar >= 2:
                for i, tone in enumerate(chord_notes(symbol, 3)):
                    p.note(bar, 0.0, 3.6, tone, "organ", 0.3, "organ",
                           -0.3 + 0.3 * i, tail=0.25, attack=0.1)
            continue

        if bar not in (20, 21, 22, 23):
            string_ostinato_8ths(p, bar, symbol, octave=2, vel=0.72)
            violin_ostinato_16ths(p, bar, symbol, octave=5, vel=0.34)
        if bar < 12 or bar >= 24:
            string_ostinato_8ths(p, bar, symbol, octave=3, vel=0.3,
                                 stem="harmony", dur_beats=0.2, pan=-0.4)

        # organ / brass accents
        if bar in (4, 8, 12, 16, 20, 24, 28):
            p.pitched(bar, 0.0, "timpani", chord_root(symbol, 2), 0.7,
                      stem="perc", pan=0.0, dur=1.2)
            p.perc(bar, 0.0, "cymbal", 0.5, stem="perc", pan=0.3, dur=2.4)
            for i, tone in enumerate(chord_notes(symbol, 3)):
                p.note(bar, 0.0, 0.9, tone, "brass", 0.55, "brass",
                       -0.35 + 0.35 * i, tail=0.25)
            for i, tone in enumerate(chord_notes(symbol, 3)):
                p.note(bar, 0.0, 2.2, tone, "organ", 0.34, "organ",
                       -0.4 + 0.4 * i, tail=0.25, attack=0.06)
        if 12 <= bar <= 19 or 24 <= bar <= 31:
            pad_chord(p, bar, 4, symbol, octave=3, instr="organ", vel=0.22,
                      stem="organ", pan_spread=0.4)
        if bar in (8, 16, 24):
            for i in range(4):
                p.pitched(bar, 3.0 + i * 0.25, "timpani", chord_root(symbol, 2),
                          0.45 + i * 0.07, stem="perc", pan=0.0, dur=1.0)

    # sustained string bed under the ostinato (adds weight, raises loudness)
    for bar in list(range(4, 20)) + list(range(24, 32)):
        pad_chord(p, bar, 4, chords[bar], octave=3, instr="ensemble", vel=0.16,
                  stem="pad", pan_spread=0.5)

    # violin solo: aggressive lines
    solo = [
        (4, [(0.0, 76, 0.5), (0.5, 78, 0.5), (1.0, 79, 0.5), (1.5, 81, 0.5),
             (2.0, 83, 1.0), (3.0, 81, 1.0)]),
        (5, [(0.0, 79, 0.5), (0.5, 78, 0.5), (1.0, 76, 1.0), (2.0, 74, 2.0)]),
        (6, [(0.0, 78, 1.0), (1.0, 81, 1.0), (2.0, 86, 2.0)]),
        (7, [(0.0, 85, 1.0), (1.0, 83, 1.0), (2.0, 81, 2.0)]),
        (8, [(0.0, 76, 0.5), (0.5, 79, 0.5), (1.0, 83, 0.5), (1.5, 88, 0.5),
             (2.0, 86, 1.0), (3.0, 83, 1.0)]),
        (9, [(0.0, 84, 1.0), (1.0, 81, 1.0), (2.0, 76, 2.0)]),
        (10, [(0.0, 78, 0.5), (0.5, 81, 0.5), (1.0, 83, 0.5), (1.5, 87, 0.5),
              (2.0, 90, 2.0)]),
        (11, [(0.0, 83, 1.0), (1.0, 78, 1.0), (2.0, 83, 2.0)]),
        (12, [(0.0, 88, 0.5), (0.5, 86, 0.5), (1.0, 84, 0.5), (1.5, 83, 0.5),
              (2.0, 79, 2.0)]),
        (13, [(0.0, 81, 0.5), (0.5, 83, 0.5), (1.0, 86, 0.5), (1.5, 88, 0.5),
              (2.0, 90, 1.0), (3.0, 88, 1.0)]),
        (14, [(0.0, 83, 0.5), (0.5, 79, 0.5), (1.0, 76, 0.5), (1.5, 79, 0.5),
              (2.0, 83, 1.0), (3.0, 86, 1.0)]),
        (15, [(0.0, 88, 2.0), (2.0, 83, 2.0)]),
        (16, [(0.0, 84, 0.5), (0.5, 88, 0.5), (1.0, 93, 1.0), (2.0, 91, 1.0),
              (3.0, 88, 1.0)]),
        (17, [(0.0, 90, 1.0), (1.0, 87, 1.0), (2.0, 83, 2.0)]),
        (18, [(0.0, 84, 1.0), (1.0, 88, 1.0), (2.0, 91, 2.0)]),
        (19, [(0.0, 90, 1.0), (1.0, 87, 1.0), (2.0, 83, 2.0)]),
        (20, [(0.0, 76, 3.0)]),
        (21, [(0.0, 77, 1.0), (1.0, 81, 1.0), (2.0, 84, 1.5)]),
        (22, [(0.0, 76, 3.0)]),
        (23, [(0.0, 78, 1.0), (1.0, 75, 1.0), (2.0, 71, 1.0)]),
        (24, [(0.0, 76, 0.5), (0.5, 78, 0.5), (1.0, 79, 0.5), (1.5, 81, 0.5),
              (2.0, 83, 1.0), (3.0, 86, 1.0)]),
        (25, [(0.0, 79, 0.5), (0.5, 78, 0.5), (1.0, 76, 1.0), (2.0, 74, 2.0)]),
        (26, [(0.0, 78, 1.0), (1.0, 81, 1.0), (2.0, 86, 2.0)]),
        (27, [(0.0, 85, 1.0), (1.0, 83, 1.0), (2.0, 81, 1.0), (3.0, 78, 1.0)]),
        (28, [(0.0, 76, 0.5), (0.5, 79, 0.5), (1.0, 83, 0.5), (1.5, 88, 0.5),
              (2.0, 86, 1.0), (3.0, 83, 1.0)]),
        (29, [(0.0, 84, 1.0), (1.0, 81, 1.0), (2.0, 88, 2.0)]),
        (30, [(0.0, 83, 1.0), (1.0, 87, 1.0), (2.0, 90, 2.0)]),
        (31, [(0.0, 88, 2.0), (2.0, 83, 2.0)]),
    ]
    for start_bar, phrase in solo:
        p.phrase(start_bar, phrase, "violin", vel=0.68, stem="lead", pan=0.28)

    # driving snare in the middle and reprise
    for bar in list(range(12, 20)) + list(range(24, 32)):
        for beat in (0, 1, 2, 3):
            p.perc(bar, beat, "snare", 0.3, stem="perc", pan=-0.15, dur=0.2)
            p.perc(bar, beat + 0.5, "snare", 0.2, stem="perc", pan=0.15, dur=0.15)
    snare_roll(p, 23, 2.0, 2.0, vel=0.6)
    snare_roll(p, 19, 2.0, 2.0, vel=0.55)
    # big hits at the finale
    for bar in (31,):
        p.perc(bar, 0.0, "cymbal", 0.6, stem="perc", pan=0.3, dur=2.6)
        p.pitched(bar, 0.0, "timpani", midi_of("E2"), 0.8, stem="perc",
                  pan=0.0, dur=1.8)
        for i, tone in enumerate(chord_notes("Em", 3)):
            p.note(bar, 0.0, 2.0, tone, "brass", 0.6, "brass", -0.3 + 0.3 * i)

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -4.5, "chords": -3.5, "bass": -0.5,
                     "low": -5.0, "organ": -3.5, "brass": -5.5, "perc": -5.5,
                     "pad": -10.0},
        sends={"lead": 0.4, "harmony": 0.35, "chords": 0.28, "bass": 0.06,
               "low": 0.04, "organ": 0.4, "brass": 0.35, "perc": 0.16,
               "pad": 0.5},
        wet_db=-8.0,
        target_peak=-3.0,
        ir=dict(seconds=2.7, t60=2.7, predelay=0.03, bright=0.55, seed_value=707),
        master_hp=34.0, master_lp=18000.0, tilt=2.2,
    )
    meta = dict(
        bpm=152, meter="4/4", bars=32, key="E minor",
        mood="Ярость Хранителя: моторные струнные остинато, скрипка-соло, орган и медь",
        instruments=["violin solo", "cello ostinato", "violin ostinato", "organ",
                     "brass", "contrabass", "sub", "timpani", "snare", "cymbal"],
        playAt={"bossId": "boss.richter", "levelId": "opera"},
        priority=100, category="boss", loudnessTarget=-23.0, crossfadeSec=1.0,
    )
    return p, cfg, meta


# ===========================================================================
# 8. BOSS: THE VILE BONNIE
# ===========================================================================
def build_boss_bonnie():
    p = Piece("boss_bonnie", 168, 4, 40, seed_value=808)
    chords = ["Bbm", "Bbm", "F7", "F7",
              "Bbm", "Bbm", "Gb", "Gb", "Db", "Db", "F7", "F7",
              "Gb", "Ab", "Bbm", "Bbm", "Gb", "Ab", "F7", "F7",
              "Bbm", "Bbm", "Gb", "Gb", "Db", "Db", "F7", "F7",
              "Bbm", "Ab", "Gb", "F7", "Bbm", "Bdim", "F7", "F7",
              "Bbm", "F7", "Bbm", "F7"]
    rng = p.rng

    for bar, symbol in enumerate(chords):
        if bar < 4:
            p.note(bar, 0.0, 0.4, chord_root(symbol, 2), "tuba", 0.8, "bass", 0.0)
            if bar >= 2:
                for tone in chord_notes(symbol, 3):
                    p.note(bar, 1.0, 0.3, tone + rng.uniform(-0.12, 0.12),
                           "reed", 0.3, "chords", rng.uniform(-0.5, 0.5))
            continue
        oompah_bar(p, bar, symbol, bass_oct=2, chord_oct=3, tuba_vel=0.92,
                   chord_vel=0.45, chord_instr="reed", detune=12.0)

    # held low-brass bed: body under the chaos
    for bar in range(4, 40):
        p.note(bar, 0.0, 3.6, chord_root(chords[bar], 2), "brass", 0.15,
               "brass", 0.0, tail=0.2, bright=0.75)

    # calliope A
    mel_a = [
        (4, [(0.0, 82, 1.0), (1.0, 85, 0.5), (1.5, 84, 0.5), (2.0, 82, 1.0), (3.0, 80, 1.0)]),
        (5, [(0.0, 77, 1.0), (1.0, 82, 1.0), (2.0, 85, 1.5), (3.5, 84, 0.5)]),
        (6, [(0.0, 78, 1.0), (1.0, 82, 1.0), (2.0, 85, 1.0), (3.0, 82, 1.0)]),
        (7, [(0.0, 80, 2.0), (2.0, 78, 1.0), (3.0, 77, 1.0)]),
        (8, [(0.0, 85, 1.5), (1.5, 84, 0.5), (2.0, 82, 1.0), (3.0, 80, 1.0)]),
        (9, [(0.0, 77, 1.0), (1.0, 80, 1.0), (2.0, 85, 1.0), (3.0, 89, 1.0)]),
        (10, [(0.0, 87, 1.0), (1.0, 84, 1.0), (2.0, 80, 1.0), (3.0, 84, 1.0)]),
        (11, [(0.0, 89, 1.0), (1.0, 87, 1.0), (2.0, 84, 2.0)]),
    ]
    mel_b = [
        (12, [(0.0, 82, 2.0), (2.0, 80, 1.0), (3.0, 77, 1.0)]),
        (13, [(0.0, 85, 2.0), (2.0, 84, 1.0), (3.0, 80, 1.0)]),
        (14, [(0.0, 89, 1.5), (1.5, 87, 0.5), (2.0, 85, 2.0)]),
        (15, [(0.0, 84, 1.0), (1.0, 85, 1.0), (2.0, 89, 2.0)]),
        (16, [(0.0, 82, 1.5), (1.5, 85, 1.5), (3.0, 89, 1.0)]),
        (17, [(0.0, 87, 2.0), (2.0, 84, 2.0)]),
        (18, [(0.0, 80, 1.0), (1.0, 84, 1.0), (2.0, 87, 1.0), (3.0, 89, 1.0)]),
        (19, [(0.0, 84, 2.0), (2.0, 87, 2.0)]),
    ]
    mel_a2 = [
        (20, [(0.0, 84, 1.0), (1.0, 80, 0.5), (1.5, 84, 0.5), (2.0, 89, 1.0), (3.0, 87, 1.0)]),
        (21, [(0.0, 85, 1.5), (1.5, 84, 0.5), (2.0, 80, 2.0)]),
        (22, [(0.0, 82, 1.0), (1.0, 85, 1.0), (2.0, 89, 2.0)]),
        (23, [(0.0, 87, 1.0), (1.0, 85, 1.0), (2.0, 84, 1.0), (3.0, 82, 1.0)]),
        (24, [(0.0, 89, 2.0), (2.0, 87, 1.0), (3.0, 84, 1.0)]),
        (25, [(0.0, 85, 2.0), (2.0, 80, 2.0)]),
        (26, [(0.0, 82, 1.0), (1.0, 84, 1.0), (2.0, 85, 1.0), (3.0, 87, 1.0)]),
        (27, [(0.0, 84, 2.0), (2.0, 77, 2.0)]),
    ]
    for start_bar, phrase in mel_a + mel_b + mel_a2:
        for offset, midi, dur in phrase:
            p.note(start_bar, offset, dur, midi, "calliope", 0.62, "lead",
                   pan=0.2, cents=rng.uniform(-22.0, 22.0), wobble=1.25)

    # C section: chromatic madness
    chaos = [
        (28, [(0.0, 82, 0.5), (0.5, 83, 0.5), (1.0, 82, 0.5), (1.5, 83, 0.5),
              (2.0, 82, 0.5), (2.5, 83, 0.5), (3.0, 82, 1.0)]),
        (29, [(0.0, 87, 0.25), (0.25, 86, 0.25), (0.5, 85, 0.25), (0.75, 84, 0.25),
              (1.0, 83, 0.25), (1.25, 82, 0.25), (1.5, 81, 0.25), (1.75, 80, 0.25),
              (2.0, 77, 2.0)]),
        (30, [(0.0, 78, 0.5), (0.5, 80, 0.5), (1.0, 82, 0.5), (1.5, 85, 0.5),
              (2.0, 89, 1.0), (3.0, 90, 1.0)]),
        (31, [(0.0, 89, 0.5), (0.5, 87, 0.5), (1.0, 85, 0.5), (1.5, 84, 0.5),
              (2.0, 85, 1.0), (3.0, 89, 1.0)]),
        (32, [(0.0, 82, 0.5), (0.5, 84, 0.5), (1.0, 85, 0.5), (1.5, 87, 0.5),
              (2.0, 89, 1.0), (3.0, 90, 1.0)]),
        (33, [(0.0, 91, 0.5), (0.5, 90, 0.5), (1.0, 89, 0.5), (1.5, 87, 0.5),
              (2.0, 85, 1.0), (3.0, 84, 1.0)]),
        (34, [(0.0, 89, 1.0), (1.0, 90, 1.0), (2.0, 89, 1.0), (3.0, 87, 1.0)]),
        (35, [(0.0, 85, 0.5), (0.5, 87, 0.5), (1.0, 89, 0.5), (1.5, 90, 0.5),
              (2.0, 91, 2.0)]),
    ]
    for start_bar, phrase in chaos:
        for offset, midi, dur in phrase:
            p.note(start_bar, offset, dur, midi, "calliope", 0.6, "lead",
                   pan=0.18, cents=rng.uniform(-25.0, 25.0), wobble=1.3)

    # xylophone runs
    xylo = {
        12: [70, 73, 77, 82, 77, 73, 70, 73, 77, 82, 85, 82, 77, 73, 70, 73],
        13: [72, 75, 80, 84, 80, 75, 72, 75, 80, 84, 87, 84, 80, 75, 72, 75],
        14: [70, 73, 77, 82, 77, 73, 70, 73, 77, 82, 85, 82, 77, 73, 70, 73],
        15: [70, 73, 77, 82, 77, 73, 70, 73, 77, 82, 85, 82, 77, 73, 70, 73],
        16: [72, 75, 80, 84, 80, 75, 72, 75, 80, 84, 87, 84, 80, 75, 72, 75],
        17: [72, 75, 80, 84, 80, 75, 72, 75, 80, 84, 87, 84, 80, 75, 72, 75],
        18: [70, 73, 77, 82, 77, 73, 70, 73, 77, 82, 85, 82, 77, 73, 70, 73],
        19: [70, 73, 77, 82, 77, 73, 70, 73, 77, 82, 85, 82, 77, 73, 70, 73],
        28: [82, 85, 89, 94, 89, 85, 82, 85, 89, 94, 97, 94, 89, 85, 82, 85],
        29: [82, 81, 80, 79, 78, 77, 76, 75, 74, 73, 72, 71, 70, 69, 68, 67],
        30: [78, 82, 85, 89, 85, 82, 78, 82, 85, 89, 90, 89, 85, 82, 78, 82],
        31: [77, 80, 84, 89, 84, 80, 77, 80, 84, 89, 92, 89, 84, 80, 77, 80],
        32: [82, 85, 89, 94, 89, 85, 82, 85, 89, 94, 97, 94, 89, 85, 82, 85],
        33: [80, 82, 84, 85, 87, 89, 91, 92, 91, 89, 87, 85, 84, 82, 80, 78],
        34: [82, 85, 89, 94, 89, 85, 82, 85, 89, 94, 97, 94, 89, 85, 82, 85],
        35: [82, 85, 89, 94, 97, 94, 89, 85, 82, 85, 89, 94, 97, 94, 89, 85],
    }
    for bar, seq in xylo.items():
        for j, midi in enumerate(seq):
            p.note(bar, j * 0.25, 0.22, midi, "xylo", 0.5, "harmony",
                   pan=0.45 if j % 2 else -0.1)

    # percussion: driving circus-boss groove
    for bar in range(2, 40):
        p.perc(bar, 0.0, "kick", 0.85, pan=0.0, dur=0.35)
        p.perc(bar, 2.0, "kick", 0.6, pan=0.0, dur=0.35)
        p.perc(bar, 1.0, "snare", 0.55, pan=-0.15, dur=0.2)
        p.perc(bar, 3.0, "snare", 0.55, pan=0.15, dur=0.2)
        p.pitched(bar, 1.5, "woodblock", 84, 0.4, stem="perc", pan=-0.35, dur=0.1)
        p.pitched(bar, 3.5, "woodblock", 84, 0.4, stem="perc", pan=0.35, dur=0.1)
        if bar >= 20:
            for j in range(8):
                p.perc(bar, j * 0.5, "tambourine", 0.26, pan=0.4, dur=0.18)
    for bar in range(4, 40, 2):
        p.perc(bar, 1.5, "snare", 0.35, pan=0.0, dur=0.15)
        p.perc(bar, 3.5, "snare", 0.35, pan=0.0, dur=0.15)
    for bar in (4, 12, 20, 28, 36):
        p.perc(bar, 0.0, "cymbal", 0.6, pan=0.3, dur=2.4)
        p.perc(bar, 0.0, "kick", 0.9, pan=0.0, dur=0.5)
    for bar in (3, 11, 19, 27, 35):
        snare_roll(p, bar, 2.0, 2.0, vel=0.55)
        p.perc(bar, 3.0, "cymbal", 0.4, pan=-0.3, dur=1.5)
    for bar, beat, ratio in [(3, 3.0, 0.45), (11, 3.0, 1.9), (19, 3.0, 0.45),
                             (27, 2.5, 1.8), (35, 3.0, 0.4), (39, 3.0, 1.6)]:
        p.note(bar, beat, 0.6, 89 if ratio > 1 else 92, "slide", 0.42, "fx",
               pan=-0.45, to_ratio=ratio)

    # final accents / chord stabs
    for bar in (4, 12, 20, 28, 36):
        for i, tone in enumerate(chord_notes(chords[bar], 3)):
            p.note(bar, 0.0, 0.9, tone, "brass", 0.5, "brass",
                   -0.35 + 0.35 * i, tail=0.2)
    for bar in (33, 35):
        for tone in chord_notes(chords[bar], 3):
            p.note(bar, 0.0, 0.5, tone + 0.5, "reed", 0.3, "chords",
                   rng.uniform(-0.4, 0.4))

    cfg = dict(
        stem_levels={"lead": 0.0, "harmony": -3.0, "chords": -5.0, "bass": -0.5,
                     "perc": -4.0, "fx": -7.0, "brass": -6.0},
        sends={"lead": 0.4, "harmony": 0.36, "chords": 0.3, "bass": 0.06,
               "perc": 0.16, "fx": 0.4, "brass": 0.34},
        wet_db=-9.0,
        target_peak=-3.0,
        ir=dict(seconds=1.9, t60=1.9, predelay=0.025, bright=0.52, seed_value=808),
        master_hp=34.0, master_lp=18500.0, tilt=2.2,
    )
    meta = dict(
        bpm=168, meter="4/4", bars=40, key="Bb minor",
        mood="Хаотичный цирковой босс: малые барабаны, каллиоп, туба и ксилофон на грани срыва",
        instruments=["calliope", "tuba", "reed", "xylophone", "brass",
                     "snare", "bass drum", "cymbal", "tambourine", "slide whistle"],
        playAt={"bossId": "boss.bonnie", "levelId": "circus"},
        priority=100, category="boss", loudnessTarget=-23.0, crossfadeSec=1.0,
    )
    return p, cfg, meta


# ===========================================================================
# 9. SHADOW (secret)
# ===========================================================================
def build_shadow():
    p = Piece("theme_shadow", 48, 4, 16, seed_value=909)
    total = p.bars * p.bpb - 3.0

    # sub drone, very quiet
    p.note(0, 0.0, total, midi_of("A1"), "drone", 0.42, "drone", 0.0,
           tail=2.0, attack=4.0, partials=[(1.0, 1.0), (2.0, 0.12), (3.0, 0.05)])
    p.note(0, 0.0, total, midi_of("A0"), "sub", 0.22, "drone", 0.0,
           tail=2.0, attack=5.0)
    p.note(0, 0.0, total, midi_of("E2"), "drone", 0.12, "drone", 0.2,
           tail=2.0, attack=4.0, partials=[(1.0, 1.0), (2.0, 0.1), (3.0, 0.2)])

    # high glass overtones with slow beating
    for bar, midi, pan in [(1, 93, -0.55), (5, 93, 0.5), (9, 93, -0.35), (13, 93, 0.45)]:
        p.note(bar, 0.0, 10.0, midi, "glass", 0.16, "glass", pan, tail=2.0)
        p.note(bar, 1.0, 9.0, midi + 0.05, "glass", 0.1, "glass", -pan * 0.6, tail=2.0)
    for bar in (3, 11):
        p.note(bar, 0.0, 8.0, 100, "glass", 0.07, "glass", 0.6, tail=2.0)

    # whispers (sparse: the hall is empty, only fragments remain)
    for bar, dur, pan, vel in [(2, 6.0, -0.5, 0.55), (7, 4.0, 0.55, 0.45),
                               (11, 4.0, -0.35, 0.4), (14, 3.0, 0.5, 0.35)]:
        p.texture(bar, 0.0, dur, "whisper", vel=vel, stem="whisper", pan=pan,
                  formant_shift=1.0 + 0.2 * (bar % 3))

    # sparse low piano and one distant music-box note
    p.note(5, 0.0, 2.0, 45, "piano", 0.2, "piano", -0.3, tail=1.2)
    p.note(12, 0.0, 2.0, 45, "piano", 0.18, "piano", 0.2, tail=1.2)
    p.note(9, 2.0, 1.0, 81, "box", 0.12, "box", 0.4, tail=1.5)
    p.note(9, 2.5, 1.0, 88, "box", 0.09, "box", -0.2, tail=1.5)
    p.note(14, 1.0, 0.8, 81, "box", 0.1, "box", -0.5, tail=1.5)

    # air
    p.texture(0, 0.0, total, "wind", vel=0.4, stem="texture", pan=0.0, low=True)
    p.texture(6, 0.0, 8.0, "wind", vel=0.3, stem="texture", pan=-0.6, low=False)

    cfg = dict(
        stem_levels={"drone": -14.0, "glass": -12.0, "whisper": -4.0,
                     "piano": -20.0, "box": -20.0, "texture": -18.0},
        sends={"drone": 0.25, "glass": 0.8, "whisper": 0.85, "piano": 0.7,
               "box": 0.7, "texture": 0.8},
        wet_db=-3.0,
        target_peak=-3.0,
        ir=dict(seconds=4.6, t60=4.6, predelay=0.07, bright=0.4, seed_value=909),
        master_hp=20.0, master_lp=8500.0, tilt=-2.0,
    )
    meta = dict(
        bpm=48, meter="4/4", bars=16, key="A minor (free / tritone overtones)",
        mood="Секрет: почти без звука — нижний гул, обертоны и шёпот за софитами",
        instruments=["sub drone", "glass harmonics", "whispers", "felt piano",
                     "distant music box", "air"],
        playAt={"bossId": "boss.shadow", "levelId": "foyer"},
        priority=120, category="secret", loudnessTarget=-40.0, crossfadeSec=3.0,
    )
    return p, cfg, meta


# ===========================================================================
# 10. STINGER: VICTORY (one-shot)
# ===========================================================================
def build_victory():
    S.set_period(None)
    S.seed(1001)
    dur = 6.8
    L = int(round(dur * S.SR))
    p = Piece.__new__(Piece)  # one-shot piece: no loop grid
    p.cid = "stinger_victory"
    p.bpm = 76.0
    p.bpb = 4
    p.bars = 4
    p.beat_s = 60.0 / p.bpm
    p.loop_s = dur
    p.L = L
    p.mix = S.Mixer(L, seed_value=1001)
    p.rng = random.Random(1001)

    def at(t, dur_s, midi, instr, vel=0.8, stem="lead", pan=0.0, **kw):
        p.mix.add(stem, t, S.INSTRUMENTS[instr](S.hz(midi), dur_s, vel, **kw), pan=pan)

    # timpani roll into the hit
    for i in range(10):
        at(0.0 + i * 0.055, 0.9, 38, "timpani", 0.35 + i * 0.05, "perc", 0.0)
    at(0.0, 2.4, 38, "timpani", 0.9, "perc", 0.0)
    at(0.0, 3.2, 0, "cymbal", 0.8, "perc", 0.3)
    at(0.0, 3.0, 0, "cymbal", 0.5, "perc", -0.35)
    at(0.01, 3.6, 26, "sub", 0.7, "low", 0.0, attack=0.01)

    # organ bed: D major
    for i, tone in enumerate([38, 45, 50, 54, 57, 62]):
        at(0.02, 5.2, tone, "organ", 0.42, "organ", -0.4 + 0.16 * i,
           tail=1.4, attack=0.05)
    # low brass
    for tone in (38, 45, 50):
        at(0.0, 1.4, tone, "brass", 0.6, "brass", -0.2, tail=0.5, bright=1.1)
    # fanfare
    for i, (t, midi, d) in enumerate([(0.06, 62, 0.18), (0.24, 66, 0.18),
                                      (0.42, 69, 0.18), (0.60, 74, 0.35),
                                      (1.10, 78, 0.5)]):
        at(t, d, midi, "brass", 0.7, "brass", 0.25, tail=0.25)
        at(t, d, midi - 12, "horn", 0.5, "harmony", -0.3, tail=0.3)
    # bells
    bell_seq = [(0.10, 74), (0.22, 78), (0.34, 81), (0.46, 86), (0.58, 90),
                (1.05, 86), (1.35, 90), (1.9, 86), (2.2, 90)]
    for i, (t, midi) in enumerate(bell_seq):
        at(t, 1.6, midi, "glock", 0.5, "bell", 0.35 if i % 2 else -0.35, tail=1.2)
    # string swell + choir
    for i, tone in enumerate([50, 54, 57, 62]):
        at(0.0, 3.2, tone, "ensemble", 0.4, "pad", -0.4 + 0.25 * i, tail=0.8)
    for i, tone in enumerate([50, 57, 62, 66]):
        at(1.9, 3.2, tone, "choir", 0.3, "choir", -0.4 + 0.25 * i, tail=1.0)
    # second cadence: full tutti
    for i in range(8):
        at(1.55 + i * 0.05, 0.8, 38, "timpani", 0.4 + i * 0.04, "perc", 0.0)
    for i, tone in enumerate([50, 57, 62, 66, 69, 74]):
        at(1.9, 3.6, tone, "organ", 0.4, "organ", -0.4 + 0.16 * i,
           tail=1.4, attack=0.04)
    for i, (t, midi) in enumerate([(1.9, 90), (2.0, 93), (2.1, 98)]):
        at(t, 1.8, midi, "glock", 0.55, "bell", 0.3 if i % 2 else -0.3, tail=1.2)

    cfg = dict(
        stem_levels={"bell": 0.0, "brass": -3.0, "organ": -4.0, "pad": -6.0,
                     "harmony": -5.0, "choir": -6.0, "perc": -5.0, "low": -3.0},
        sends={"bell": 0.55, "brass": 0.4, "organ": 0.5, "pad": 0.6,
               "harmony": 0.4, "choir": 0.7, "perc": 0.2, "low": 0.05},
        wet_db=-5.0,
        target_peak=-3.0,
        ir=dict(seconds=3.6, t60=3.6, predelay=0.04, bright=0.62, seed_value=1001),
        master_hp=26.0, master_lp=18500.0, tilt=0.8,
        fade_out=1.4,
    )
    meta = dict(
        bpm=76, meter="4/4", bars=2, key="D major",
        mood="Короткий победный удар: фанфары, колокола, орган и тимпаны — «НИТИ ОБРЕЗАНЫ»",
        instruments=["timpani", "cymbal", "organ", "brass", "glockenspiel",
                     "string ensemble", "choir", "sub"],
        playAt={"event": "boss.victory"},
        priority=200, category="stinger", loudnessTarget=-22.0, crossfadeSec=0.3,
        loop=False,
    )
    return p, cfg, meta


BUILDERS = [
    build_tutorial,
    build_foyer,
    build_opera,
    build_circus,
    build_trial,
    build_boss_usher,
    build_boss_richter,
    build_boss_bonnie,
    build_shadow,
    build_victory,
]


# ---------------------------------------------------------------------------
# verification of the written 16-bit file
# ---------------------------------------------------------------------------
def read_wav(path):
    with __import__("wave").open(path, "rb") as w:
        frames = w.getnframes()
        data = w.readframes(frames)
        raw = np.frombuffer(data, dtype="<i2").astype(np.float64) / 32768.0
        stereo = np.stack([raw[0::2], raw[1::2]])
        return stereo, w.getframerate(), w.getnchannels(), w.getsampwidth() * 8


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
        jump = max(abs(x[0, 0] - x[0, -1]), abs(x[1, 0] - x[1, -1]))
        diffs = np.abs(np.diff(x, axis=1))
        typical = float(np.percentile(diffs, 99.5))
        out["loopSeamJump"] = round(float(jump), 6)
        out["loopSeamRatio"] = round(float(jump / max(1e-9, typical)), 3)
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest_tracks = []
    report = {"generator": "Tools/staging/music/compose.py", "tracks": {}}
    total_start = time.time()

    for builder in BUILDERS:
        t0 = time.time()
        p, cfg, meta = builder()
        looped = bool(meta.get("loop", True))
        out, pre_peak, render_info = S.render(p.mix, cfg)
        metrics = S.analyse(out, looped=looped)
        filename = p.cid + ".wav"
        path = os.path.join(OUT_DIR, filename)
        S.write_wav(path, out, bit_depth=16)
        verify = verify_file(path, looped)
        duration = verify["sizeBytes"] and (p.mix.L / S.SR)

        # runtime gain: bring weighted loudness to the intended target,
        # never let the summed peak exceed -1 dBFS after the trim.
        target = float(meta.get("loudnessTarget", -22.0))
        gain_db = target - verify["aWeightedRmsDbfs"]
        gain_db = max(-14.0, min(2.0, gain_db))
        max_gain = -1.0 - verify["peakDbfs"]
        gain_db = min(gain_db, max_gain)
        gain_db = round(gain_db, 1)

        manifest_tracks.append({
            "id": p.cid,
            "path": "Tools/staging/music/" + filename,
            "durationSec": round(p.mix.L / S.SR, 3),
            "bpm": meta["bpm"],
            "meter": meta["meter"],
            "bars": meta["bars"],
            "key": meta["key"],
            "mood": meta["mood"],
            "instruments": meta["instruments"],
            "playAt": meta["playAt"],
            "priority": meta["priority"],
            "loop": looped,
            "gainDb": gain_db,
            "targetLoudnessAWeightedDbfs": target,
            "peakDbfs": verify["peakDbfs"],
            "rmsDbfs": verify["rmsDbfs"],
            "aWeightedRmsDbfs": verify["aWeightedRmsDbfs"],
            "loopSeamRatio": verify.get("loopSeamRatio"),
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
        print("%-16s %6.2fs  loop=%s  peak=%6.2f dBFS  RMS=%6.2f  A=%6.2f  seam=%s  gain=%+.1f dB  (%.1fs)"
              % (p.cid, p.mix.L / S.SR, looped, verify["peakDbfs"], verify["rmsDbfs"],
                 verify["aWeightedRmsDbfs"], verify.get("loopSeamRatio"),
                 gain_db, time.time() - t0))
        del p, out

    manifest = {
        "project": "Puppeteers of the Abyss",
        "description": "Procedural theatrical soundtrack for the abandoned puppet theatre (Act I).",
        "generator": "Tools/staging/music/compose.py",
        "engine": "numpy additive/wavetable synthesis, circular loop rendering, convolution reverb",
        "format": {"container": "WAV (PCM)", "sampleRate": 44100, "channels": 2,
                   "bitDepth": 16,
                   "loopNormalization": "peak -3.0 dBFS for every cue"},
        "integrationNotes": {
            "musicSource": "two AudioSources (current + incoming) for equal-power crossfade",
            "importSettings": "Load Type = Decompress On Load (Streaming for clips > 30 s), Compression Format = PCM, Preload Audio Data = off; AudioSource.loop = true for every cue with loop=true",
            "loop": "all cues except stinger_victory have loop=true and a sample-exact seam",
            "gainDb": "runtime trim in dB; apply through an AudioMixer exposed music volume (-40..+6 dB). AudioSource.volume only accepts 0..1, so it can carry negative trims only",
            "priority": "stinger 200 > secret 120 > boss 100 > level 10; boss overrides level theme",
            "ducking": "duck music -6 dB during CutsceneDirector frames/subtitles (attack 0.2 s, release 0.8 s) and -3 dB in PauseMenu",
        },
        "tracks": manifest_tracks,
    }
    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    report["totalSeconds"] = round(time.time() - total_start, 2)
    with open(os.path.join(OUT_DIR, "render_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("done in %.1fs -> %s" % (time.time() - total_start,
                                   ", ".join(t["id"] for t in manifest_tracks)))


if __name__ == "__main__":
    main()
