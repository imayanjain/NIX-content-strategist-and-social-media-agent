#!/usr/bin/env python3
"""Turn a video, audio file or image into things Claude can read. Runs offline.

Usage: python3 scripts/watch_listen.py FILE --out DIR [--lang hi|en|auto]
         [--start SEC] [--end SEC] [--every SEC] [--no-speech]
Writes to DIR: sheet_NN.jpg (12 frames each, times in the report),
transcript_raw / transcript_cleaned (.srt, .txt), waveform.png, and prints a report.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

import tools_path

sys.stdout.reconfigure(encoding="utf-8")
FF, WH, MODEL = tools_path.ffmpeg(), tools_path.whisper(), tools_path.model()
COLS, ROWS = 4, 3


def ff(*a):
    return subprocess.run([str(FF), "-hide_banner", "-nostdin", "-y", *map(str, a)], capture_output=True, text=True, errors="replace")


def ok(r, what):
    if r.returncode:
        sys.exit(f"{what} failed:\n{r.stderr[-1500:]}")
    return r.stderr


def ts(s):
    return f"{int(s // 60)}:{s % 60:04.1f}"


p = argparse.ArgumentParser()
p.add_argument("file", type=Path)
p.add_argument("--out", type=Path, required=True)
p.add_argument("--lang", default="auto")
p.add_argument("--start", type=float, default=0)
p.add_argument("--end", type=float)
p.add_argument("--every", type=float, help="seconds between frames (default: about 24 frames in total)")
p.add_argument("--no-speech", action="store_true")
a = p.parse_args()
if not a.file.is_file():
    sys.exit(f"No such file: {a.file}")
if not FF:
    sys.exit("Missing ffmpeg. See .claude/skills/watch-listen/SKILL.md, Install.")
if not a.no_speech and not (WH and MODEL):
    print("NOTE: speech is NOT checked: whisper or its model is missing. See SKILL.md, Install.")
    a.no_speech = True
a.out.mkdir(parents=True, exist_ok=True)
for old in [*a.out.glob("sheet_*.jpg"), *a.out.glob("transcript_*"), a.out / "waveform.png"]:
    old.unlink(missing_ok=True)

info = ff("-i", a.file).stderr
m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
total = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0
video = [l for l in info.splitlines() if "Video:" in l and "attached pic" not in l]
audio = "Audio:" in info
if not total:
    sys.exit("No duration found. If this is an image, open it with Read instead.")
end = min(a.end or total, total)
span = end - a.start
if span <= 0:
    sys.exit(f"--start/--end is outside the file (length {ts(total)})")
cut = ["-ss", a.start, "-t", span, "-i", a.file]
size = re.search(r", (\d{2,5}x\d{2,5})", video[0])[1] if video else "none"
print(f"file: {a.file.name}  length: {ts(total)}  video: {size}  audio: {'yes' if audio else 'NO AUDIO TRACK'}")
print(f"looked at: {ts(a.start)} to {ts(end)}")

if video:
    step = a.every or max(span / 24, 0.25)
    # setpts/round=down: frame n is the picture showing at start + n * step
    vf = f"setpts=PTS-STARTPTS,fps=1/{step:.4f}:round=up:start_time=0,scale=360:-2,tile={COLS}x{ROWS}:padding=6"
    ok(ff(*cut, "-an", "-vf", vf, "-q:v", 3, a.out / "sheet_%02d.jpg"), "Frames")
    n, per = max(1, int(span / step + 0.001)), COLS * ROWS
    print(f"\nframes every {step:.2f}s, read left to right, top to bottom:")
    for i, s in enumerate(sorted(a.out.glob("sheet_*.jpg"))):
        t = [ts(a.start + k * step) for k in range(i * per, min(n, (i + 1) * per))]
        print(f"  {s}: {' '.join(t)}")
    cuts = ok(ff(*cut, "-an", "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"), "Cuts")
    c = [ts(a.start + float(x)) for x in re.findall(r"pts_time:([\d.]+)", cuts)]
    print(f"hard cuts found ({len(c)}): {' '.join(c) or 'none'}")

if audio:
    r = ok(ff(*cut, "-vn", "-af", "silencedetect=n=-40dB:d=0.5,ebur128=peak=true", "-f", "null", "-"), "Loudness")
    tail = r[r.rfind("Summary:"):]
    lufs, peak = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", tail), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
    print(f"\nloudness: {lufs[1] if lufs else '?'} LUFS, true peak {peak[1] if peak else '?'} dBFS")
    st = re.findall(r"silence_start: (-?[\d.]+)", r)
    en = re.findall(r"silence_end: ([\d.]+)", r) + [str(span)]
    print("silences over 0.5s:", ", ".join(f"{ts(a.start + max(0, float(x)))}-{ts(a.start + float(y))}" for x, y in zip(st, en)) or "none")
    ok(ff(*cut, "-vn", "-filter_complex", "aformat=channel_layouts=mono,showwavespic=s=1400x200", "-frames:v", 1, a.out / "waveform.png"), "Waveform")
    print(f"waveform: {a.out / 'waveform.png'}")
    if not a.no_speech:
        CLEAN = "highpass=f=120,lowpass=f=6000,afftdn=nf=-25,dynaudnorm"
        f = lambda s: f"{int(s // 3600):02}:{int(s % 3600 // 60):02}:{int(s % 60):02},{int(s * 1000 % 1000):03}"
        # Two listens: noise and music make the engine invent or loop words, and the two passes rarely fail alike.
        for name, extra in (("raw", []), ("cleaned", ["-af", CLEAN])):
            wav, js = a.out / "speech.wav", a.out / "speech.json"
            ok(ff(*cut, "-vn", *extra, "-ac", 1, "-ar", 16000, "-c:a", "pcm_s16le", wav), "Audio")
            w = subprocess.run([str(WH), "-m", str(MODEL), "-f", str(wav), "-l", a.lang, "-t", "4", "-mc", "0", "-ml", "40", "-sow", "-ojf", "-of", str(js.with_suffix("")), "-np"], capture_output=True, text=True, errors="replace")
            wav.unlink()
            if w.returncode or not js.exists():
                sys.exit(f"Speech failed:\n{w.stderr[-1500:]}")
            d = json.loads(js.read_bytes().decode("utf-8", "replace"))
            js.unlink()
            srt, txt = [], []
            for i, s in enumerate(d["transcription"], 1):
                b, e = (a.start + s["offsets"][k] / 1000 for k in ("from", "to"))
                pr = [x["p"] for x in s.get("tokens", []) if not x["text"].startswith("[_")]
                conf = sum(pr) / len(pr) if pr else 0
                srt.append(f"{i}\n{f(b)} --> {f(e)}\n{s['text'].strip()}\n")
                txt.append(f"{ts(b)}-{ts(e)}  [{conf:.0%}]{' CHECK' if conf < 0.7 else ''}  {s['text'].strip()}")
            words = " ".join(s["text"] for s in d["transcription"]).split()
            loop = any(len(set(words[k:k + 4])) == 1 for k in range(len(words) - 3))
            (a.out / f"transcript_{name}.srt").write_text("\n".join(srt), encoding="utf-8")
            (a.out / f"transcript_{name}.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
            print(f"\nspeech, {name} audio (language: {d['result']['language']}; % = the engine's own confidence, not proof):")
            if loop:
                print("  WARNING: same word 4+ times in a row. The engine is probably stuck; do not trust this pass.")
            print("\n".join("  " + x for x in txt) or "  none found")
