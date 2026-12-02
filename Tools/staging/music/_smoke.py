"""Temporary smoke test for the synthesis engine (deleted after verification)."""
import os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth as S

t0 = time.time()
bpm, bpb, bars = 84.0, 3, 8
loop_s = bars * bpb * 60.0 / bpm
L = int(round(loop_s * S.SR))
S.set_period(L)
S.seed(42)
mix = S.Mixer(L, seed_value=42)

beat = 60.0 / bpm
def T(bar, b):
    return (bar * bpb + b) * beat

def note(bar, b, dur_beats, midi, instr, vel=0.8, stem="lead", pan=0.0, **kw):
    mix.add(stem, T(bar, b), S.INSTRUMENTS[instr](S.hz(midi), dur_beats * beat, vel, **kw),
            pan=pan, gain=1.0)

chords = ["Gm", "Cm", "Gm", "D7", "Eb", "Bb", "Cm", "D7"]
QUAL = {"": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10]}
root = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11,
        "Eb": 3, "Bb": 10, "Ab": 8, "Db": 1, "Gb": 6}

def parse_chord(sym):
    name = sym[0]
    if len(sym) > 1 and sym[1] in "#b":
        name = sym[:2]
    q = sym[len(name):]
    tones = [60 + root[name] + i for i in QUAL.get(q, QUAL.get("m" if q.startswith("m") else "maj", [0, 4, 7]))]
    return tones

for bar, ch in enumerate(chords):
    tones = parse_chord(ch)
    note(bar, 0, 2.6, tones[0] - 24, "pizz", 0.9, "bass", 0.0)
    for b in (1.0, 2.0):
        for j, m in enumerate(tones):
            note(bar, b, 0.85, m, "ensemble", 0.55, "chords", 0.15 * (j - 1), tail=0.25)
    note(bar, 0, 2.8, tones[-1] + 12, "organ", 0.5, "organ", -0.1)
    note(bar, 0, 0.9, 70, "piano", 0.7, "lead", 0.2)
    note(bar, 1.0, 0.9, 74, "piano", 0.7, "lead", 0.2)
    note(bar, 2.0, 1.4, 72, "piano", 0.6, "lead", 0.2)
    note(bar, 2.5, 1.0, 67, "box", 0.5, "texture", -0.3)
    if bar % 2 == 0:
        note(bar, 0, 0.3, 0, "kick", 0.8, "perc", 0.0)
        note(bar, 1.0, 0.2, 0, "snare", 0.5, "perc", -0.05)

print("render events", mix.events, "loop_s", loop_s, "L", L)
t1 = time.time()
out, peak, info = S.render(mix, {
    "stem_levels": {"lead": 0.0, "chords": -4.0, "bass": -1.5, "organ": -2.0, "perc": -6.0, "texture": -8.0},
    "wet_db": -8.0,
    "target_peak": -3.0,
    "ir": {"seconds": 2.0, "t60": 2.0, "bright": 0.55, "seed_value": 5},
})
t2 = time.time()
print("render %.2fs peak_before_norm %.2f" % (t2 - t1, peak))
met = S.analyse(out, looped=True)
print(met)
size = S.write_wav(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_smoke.wav"), out)
print("wav bytes", size, "info", S.load_wav_info(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_smoke.wav")))
print("total %.2fs" % (time.time() - t0))
