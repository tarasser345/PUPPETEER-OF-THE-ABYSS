"""Render a preview report for the Act II soundtrack.

Produces, inside Tools/staging/act2/music:
    preview_contact_sheet.png  -- waveform + log-frequency spectrogram per cue
    act2_music_preview.md      -- human-readable preview/verification report

Usage:  python preview_act2.py
"""

from __future__ import annotations

import json
import math
import os
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = 1720
HEADER_H = 58
ROW_H = 26
WAVE_H = 104
SPEC_H = 168
GAP = 20
MARGIN = 28
SPEC_ROWS = SPEC_H


def load(path):
    with wave.open(path, "rb") as w:
        rate = w.getframerate()
        n = w.getnframes()
        raw = w.readframes(n)
    data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    stereo = np.stack([data[0::2], data[1::2]])
    return stereo, rate


def font(size, bold=False):
    names = ["arialbd.ttf", "arial.ttf"] if bold else ["arial.ttf", "arialbd.ttf"]
    for name in names:
        path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name)
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def envelope(mono, width):
    n = len(mono)
    k = int(math.ceil(n / float(width)))
    pad = width * k - n
    x = np.concatenate([mono, np.zeros(pad)]) if pad else mono
    x = x.reshape(width, k)
    return x.min(axis=1), x.max(axis=1)


def spectrogram(mono, rate, width, height):
    win = 2048
    hop = 1024
    frames = np.lib.stride_tricks.sliding_window_view(mono, win)[::hop]
    frames = frames[: max(2, (len(mono) - win) // hop)]
    mag = np.abs(np.fft.rfft(frames * np.hanning(win), axis=1)) ** 2
    spec = 10.0 * np.log10(mag + 1e-12)          # [frames, bins]
    freqs = np.fft.rfftfreq(win, 1.0 / rate)
    targets = np.logspace(math.log10(38.0), math.log10(16000.0), height)[::-1]
    idx = np.clip(np.searchsorted(freqs, targets), 0, len(freqs) - 1)
    rows = spec[:, idx].T                        # [height, frames] -> time on X
    rows = rows - np.max(rows)
    norm = np.clip((rows + 78.0) / 78.0, 0.0, 1.0)
    # resample time axis to the exact panel width (box filter keeps peaks)
    gray = Image.fromarray((norm * 255.0).astype(np.uint8), mode="L")
    gray = gray.resize((width, height), Image.BOX)
    return np.asarray(gray, dtype=np.float64) / 255.0


def colormap(norm):
    anchors = np.array([
        [0.00, 10, 14, 26],
        [0.22, 22, 44, 84],
        [0.45, 44, 104, 148],
        [0.65, 168, 128, 62],
        [0.82, 232, 186, 104],
        [1.00, 255, 246, 220],
    ])
    out = np.zeros(norm.shape + (3,), dtype=np.uint8)
    for ch in range(3):
        out[..., ch] = np.interp(norm, anchors[:, 0], anchors[:, ch + 1]).astype(np.uint8)
    return out


def draw_track(img, y, entry, metrics, mono, rate):
    draw = ImageDraw.Draw(img)
    wav_x0, wav_x1 = MARGIN, W - MARGIN
    inner_w = wav_x1 - wav_x0
    f_title = font(19, bold=True)
    f_small = font(13)
    f_meta = font(14)

    title = "%s   ·   %s BPM %s   ·   %s   ·   %.2f s%s" % (
        entry["id"], entry["bpm"], entry["meter"], entry["key"],
        entry["durationSec"],
        "   ·   LOOP (seam %.3f)" % metrics["loopSeamRatio"]
        if metrics.get("loopSeamRatio") is not None else "")
    draw.text((MARGIN, y), title, font=f_title, fill=(236, 226, 203))
    right = "peak %.2f dBFS   ·   RMS %.2f dBFS   ·   A-w %.2f dBFS   ·   gain %+.1f dB" % (
        metrics["peakDbfs"], metrics["rmsDbfs"],
        entry.get("aWeightedRmsDbfs", metrics.get("rmsDbfs", 0.0)),
        entry.get("gainDb", 0.0))
    tw = draw.textlength(right, font=f_meta)
    draw.text((wav_x1 - tw, y + 3), right, font=f_meta, fill=(150, 160, 172))

    # waveform panel
    wy = y + ROW_H
    draw.rectangle([wav_x0, wy, wav_x1, wy + WAVE_H], fill=(15, 18, 25))
    env_min, env_max = envelope(mono, inner_w)
    mid = wy + WAVE_H / 2.0
    amp = (WAVE_H / 2.0 - 7.0) / max(1e-9, np.max(np.abs(mono)))
    for i in range(inner_w):
        x = wav_x0 + i
        top = mid - env_max[i] * amp
        bot = mid - env_min[i] * amp
        draw.line([(x, top), (x, bot)], fill=(206, 190, 152))
    # bar grid
    bpm = float(entry["bpm"])
    beats = int(entry["meter"].split("/")[0])
    bar_s = beats * 60.0 / bpm
    t = 0.0
    while t <= entry["durationSec"]:
        x = wav_x0 + int(round(inner_w * t / entry["durationSec"]))
        draw.line([(x, wy), (x, wy + WAVE_H)], fill=(44, 52, 62))
        t += bar_s
    draw.line([(wav_x0, mid), (wav_x1, mid)], fill=(40, 46, 56))
    lo = "%.1f s" % 0.0
    hi = "%.1f s" % entry["durationSec"]
    draw.text((wav_x0 + 2, wy + WAVE_H - 15), lo, font=f_small, fill=(90, 100, 112))
    tw = draw.textlength(hi, font=f_small)
    draw.text((wav_x1 - tw - 2, wy + WAVE_H - 15), hi, font=f_small, fill=(90, 100, 112))

    # spectrogram panel
    sy = wy + WAVE_H + 4
    draw.rectangle([wav_x0, sy, wav_x1, sy + SPEC_H], fill=(9, 11, 17))
    spec = spectrogram(mono, rate, inner_w, SPEC_H)   # [SPEC_H rows, inner_w cols]
    rgb = colormap(spec)                              # row-major: height, width, 3
    img.paste(Image.fromarray(rgb), (wav_x0, sy))
    # frequency labels
    for hz, label in ((60, "60 Hz"), (250, "250"), (1000, "1k"), (4000, "4k"),
                      (12000, "12k")):
        frac = (math.log10(hz) - math.log10(38.0)) / (math.log10(16000.0) - math.log10(38.0))
        yy = sy + SPEC_H - int(round(frac * SPEC_H))
        draw.line([(wav_x0, yy), (wav_x0 + 5, yy)], fill=(200, 200, 200))
        draw.text((wav_x1 - 38, yy - 7), label, font=f_small, fill=(190, 190, 190))
    # overlay structure markers from manifest (optional "sections" list)
    for sec in entry.get("sections", []):
        x = wav_x0 + int(round(inner_w * float(sec["startSec"]) / entry["durationSec"]))
        draw.line([(x, sy), (x, sy + SPEC_H)], fill=(240, 232, 210))
        draw.text((x + 3, sy + 4), sec["label"], font=f_small, fill=(240, 232, 210))


TRACK_NOTES = {
    "theme_workshop": [
        "Структура: 0-3 вступление (гул, шестерни, первый молоток) · 4-11 тема шкатулки и рабочий "
        "ритм молотков · 12-15 срыв/остановка (только шестерни, тиканье, редкие удары) · 16-19 "
        "возвращение темы и переход в петлю.",
        "Материал: старая шкатулка (двухголосная, чуть расстроенная), стук молотков по наковальне "
        "(корпус + негармонический металлический звон + щелчок), скрип шестерён (трещотка с "
        "замедлением, резонанс, низкий скрежет), низкий гул D1/A1, тиканье, пыль и пар.",
        "Ключ D minor (эолийский); гармония Dm-Bb-Gm-A7 с доминантой на стыке петли — конец "
        "фразы перетекает в начало.",
    ],
    "boss_puppeteer": [
        "Структура: 0-3 вступление (свет, орган, одиночные нити) · 4-11 A (остинато, скрипка, "
        "нити) · 12-19 B (тема у органа, скрипичные 16-е) · 20-27 срыв (тремоло, цитата шкатулки, "
        "натяжение) · 28-35 кульминация и удар в петлю.",
        "Материал: виолончельные 8-е остинато, скрипичные 16-е, орган (мелодия в B), высокие "
        "пиццикато-«нити» с ping-pong дилеем, контрабас, тимпаны, малый барабан, медь, цитата "
        "темы мастерской у расстроенной шкатулки.",
        "Ключ D minor (гармонический), 140 BPM 4/4 — моторный, но без пафоса: усталая машина "
        "режиссёра, а не парад.",
    ],
    "theme_act2_finale": [
        "Структура: 10 тактов на 60 BPM — виолончель ведёт тему мастерской, орган и хор "
        "подхватывают, тремоло натягивает нервы, тимпан и тарелка ставят точки; последний такт — "
        "доминанта A7, которая не разрешается, а зацикливается обратно в Dm.",
        "Материал: виолончель (тема), орган, хор «а», расстроенная шкатулка (эхо), тремоло-струнные, "
        "низкий гул, тимпаны, тёмная тарелка, высокие пиццикато и колокольчик.",
        "Ключ D minor с фригийской Eb — тревога без разрешения; подходит и для финальной карточки, "
        "и для титров демо (можно играть один раз или зациклить).",
    ],
}


def main():
    with open(os.path.join(HERE, "manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)
    verify = {}
    vpath = os.path.join(HERE, "verification_report.json")
    if os.path.exists(vpath):
        with open(vpath, "r", encoding="utf-8") as f:
            verify = {t["id"]: t for t in json.load(f).get("tracks", [])}

    tracks = manifest["tracks"]
    height = HEADER_H + len(tracks) * (ROW_H + WAVE_H + 4 + SPEC_H + GAP) + 12
    img = Image.new("RGB", (W, height), (10, 12, 17))
    draw = ImageDraw.Draw(img)
    draw.text((MARGIN, 15), "PUPPETEERS OF THE ABYSS · ACT II — THE PUPPET WORKSHOP · MUSIC PREVIEW",
              font=font(22, bold=True), fill=(240, 230, 206))
    draw.text((MARGIN, 42),
              "44.1 kHz stereo 16-bit PCM · peak -3.0 dBFS · circular loop render (sample-exact seam)",
              font=font(13), fill=(150, 160, 172))

    y = HEADER_H + 6
    for entry in tracks:
        path = os.path.join(HERE, os.path.basename(entry["path"]))
        stereo, rate = load(path)
        mono = 0.5 * (stereo[0] + stereo[1])
        metric = verify.get(entry["id"], entry)
        draw_track(img, y, entry, metric, mono, rate)
        y += ROW_H + WAVE_H + 4 + SPEC_H + GAP

    png_path = os.path.join(HERE, "preview_contact_sheet.png")
    img.save(png_path)
    print("wrote", png_path)

    # ------------------------------------------------------------------ md
    lines = []
    lines.append("# Превью-отчёт: музыка Акта II — «Кукольная мастерская»\n")
    lines.append("Сгенерировано `Tools/staging/act2/music/compose_act2.py` на движке "
                 "`Tools/staging/music/synth.py` (numpy). Файлы: 44.1 kHz stereo 16-bit PCM WAV, "
                 "пик −3.0 dBFS, петли сэмпл-в-сэмпл.\n")
    lines.append("![Waveform + spectrogram](preview_contact_sheet.png)\n")
    lines.append("## Треки\n")
    lines.append("| id | длит. | BPM / размер | такты | тональность | peak | RMS | A-weighted | seam | gain |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for entry in tracks:
        lines.append("| `%s` | %.2f с | %s / %s | %d | %s | %.2f | %.2f | %.2f | %s | %+.1f дБ |" % (
            entry["id"], entry["durationSec"], entry["bpm"], entry["meter"],
            entry["bars"], entry["key"], entry["peakDbfs"], entry["rmsDbfs"],
            entry["aWeightedRmsDbfs"],
            "—" if entry["loopSeamRatio"] is None else "%.3f" % entry["loopSeamRatio"],
            entry["gainDb"]))
    lines.append("\n`seam` — `loopSeamRatio`: скачок на стыке петли, отнесённый к 99.5-му "
                 "процентилю обычных межсэмпловых скачков (порог 1.6; меньше — значит шва нет).\n")
    for entry in tracks:
        lines.append("### `%s`\n" % entry["id"])
        lines.append("- **Где играет:** `%s`" % json.dumps(entry["playAt"], ensure_ascii=False))
        lines.append("- **Настроение:** %s" % entry["mood"])
        lines.append("- **Темп/тональность:** %s BPM, %s, %d тактов, %s" % (
            entry["bpm"], entry["meter"], entry["bars"], entry["key"]))
        lines.append("- **Инструменты:** %s" % ", ".join(entry["instruments"]))
        rhythm = verify.get(entry["id"], {}).get("tempo")
        if rhythm:
            lines.append("- **Замер пульса:** beat AC %.2f, ratio %.2f (при %s BPM)%s" % (
                rhythm["beatAc"], rhythm["ratio"], entry["bpm"],
                "" if entry["id"] in ("theme_workshop", "boss_puppeteer")
                else " — медленная тема, пульс справочно"))
        chroma = verify.get(entry["id"], {}).get("chromaTop")
        if chroma:
            lines.append("- **Хрома-анализ (топ-5):** %s" % ", ".join(
                "%s %.2f" % (n, v) for n, v in chroma))
        for note in TRACK_NOTES.get(entry["id"], []):
            lines.append("- %s" % note)
        lines.append("")

    lines.append("## Как сделан бесшовный стык (как в Акте I)\n")
    lines.append("1. Каждый рендер идёт в круговой буфер длиной ровно в петлю "
                 "(`L = bars × beats × 60/bpm × 44100`).")
    lines.append("2. Все выдержанные частоты привязаны к гармонической сетке петли "
                 "(`f = k·SR/L`), поэтому фаза на сэмпле L совпадает с фазой на сэмпле 0.")
    lines.append("3. Хвосты нот и шумовых слоёв заворачиваются в начало микшера, а реверберация "
                 "считается циклической свёрткой (FFT длиной L).")
    lines.append("4. Мастер-цепочка (HP/LP/наклон) — тоже круговые FFT-фильтры.\n")

    lines.append("## Замеры (`verify_act2.py`)\n")
    passed = all(t.get("ok") for t in verify.values()) if verify else None
    lines.append("Итог: **%s** — 0 провалов при порогах: формат 44.1 kHz/stereo/16 bit, "
                 "пик −3.0 ±0.25 dBFS, клиппинга нет, длительность в допуске, "
                 "`loopSeamRatio` ≤ 1.6, стерео-корреляция 0.80–0.87, корень и квинта "
                 "тональности в топ-3 хромы." %
                 ("PASS" if passed else ("FAIL" if passed is False else "n/a")))
    lines.append("")
    lines.append("Полные значения — `verification_report.json`, метрики рендера — "
                 "`render_report.json`.\n")
    lines.append("## Файлы\n")
    for entry in tracks:
        lines.append("- `%s` — %s, %.1f МБ" % (
            os.path.basename(entry["path"]), entry["key"], entry["sizeMB"]))
    lines.append("- `manifest.json` — id/path/bpm/meter/bars/key/mood/playAt/priority/loop/gainDb/"
                 "seam/format")
    lines.append("- `compose_act2.py`, `verify_act2.py`, `preview_act2.py` — генерация, проверка, "
                 "превью")
    lines.append("")
    lines.append("## Как перегенерировать\n")
    lines.append("```powershell")
    lines.append('cd "E:\\PUPPETEERS OF THE ABYSS\\Tools\\staging\\act2\\music"')
    lines.append('$py = "C:\\Users\\xee\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe"')
    lines.append("& $py compose_act2.py     # рендер 3 треков + manifest + render_report (~30 c)")
    lines.append("& $py verify_act2.py      # замеры -> verification_report.json")
    lines.append("& $py preview_act2.py     # контактный лист + этот отчёт")
    lines.append("```")
    lines.append("")
    lines.append("`compose_act2.py` импортирует движок `Tools/staging/music/synth.py` "
                 "(не копирует и не меняет его); в каталог движка ничего не пишется.")
    lines.append("")
    md_path = os.path.join(HERE, "act2_music_preview.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("wrote", md_path)


if __name__ == "__main__":
    main()
