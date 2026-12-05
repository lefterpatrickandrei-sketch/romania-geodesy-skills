#!/usr/bin/env python3
"""Build explainer.mp4: timings from narration WAVs (Piper, local) -> Manim render -> audio track -> SRT -> mux.

Steps (all local, no paid services):
  1. narration/*.wav  (Piper en_US-lessac-medium, made from narration.json; espeak-ng fallback with --espeak)
  2. timings.json + subtitles.srt
  3. manim render -> media/.../Explainer.mp4
  4. ffmpeg: narration track + burned-in subtitles + soft subtitle track -> explainer.mp4
"""
import json
import shutil
import subprocess
import sys
import textwrap
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEAD, GAP, TAIL = 0.8, 0.7, 1.2


def ensure_audio(lines, espeak):
    nd = HERE / "narration"
    nd.mkdir(exist_ok=True)
    for ln in lines:
        wav = nd / f"{ln['id']}.wav"
        if wav.exists() and not espeak:
            continue
        if not shutil.which("espeak-ng"):
            sys.exit(f"missing {wav}; generate with Piper (see README) or install espeak-ng")
        subprocess.run(["espeak-ng", "-v", "en-us", "-s", "172", "-w", str(wav), ln["text"]], check=True)


def dur(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def ts(t):
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def main():
    espeak = "--espeak" in sys.argv
    lines = json.loads((HERE / "narration.json").read_text(encoding="utf-8"))
    ensure_audio(lines, espeak)
    t, segs = LEAD, []
    for ln in lines:
        d = dur(HERE / "narration" / f"{ln['id']}.wav")
        segs.append({"id": ln["id"], "start": round(t, 3), "end": round(t + d, 3), "text": ln["text"]})
        t += d + GAP
    total = round(segs[-1]["end"] + TAIL, 3)
    (HERE / "timings.json").write_text(json.dumps({"segments": segs, "total": total}, indent=2))

    srt = []
    for i, s in enumerate(segs, 1):
        wrapped = "\n".join(textwrap.wrap(s["text"], 64))
        srt.append(f"{i}\n{ts(s['start'])} --> {ts(s['end'])}\n{wrapped}\n")
    (HERE / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")

    # audio track
    with wave.open(str(HERE / "narration" / "s1.wav")) as w0:
        rate, width, ch = w0.getframerate(), w0.getsampwidth(), w0.getnchannels()
    frames = bytearray(int(total * rate) * width * ch)
    for s in segs:
        with wave.open(str(HERE / "narration" / f"{s['id']}.wav")) as w:
            data = w.readframes(w.getnframes())
        o = int(s["start"] * rate) * width * ch
        frames[o:o + len(data)] = data
    with wave.open(str(HERE / "narration_full.wav"), "wb") as out:
        out.setnchannels(ch); out.setsampwidth(width); out.setframerate(rate); out.writeframes(bytes(frames))

    subprocess.run(["manim", "render", "-r", "1920,1080", "--fps", "30", "--disable_caching", "-q", "h",
                    "--media_dir", str(HERE / "media"), str(HERE / "scene.py"), "Explainer"], check=True, cwd=HERE)
    video = next((HERE / "media" / "videos").rglob("Explainer.mp4"))
    style = "FontName=DejaVu Sans,FontSize=13,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,BackColour=&H99000000,MarginV=14"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(HERE / "narration_full.wav"),
                    "-i", str(HERE / "subtitles.srt"),
                    "-vf", f"subtitles=subtitles.srt:force_style='{style}'",
                    "-map", "0:v", "-map", "1:a", "-map", "2:s",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
                    "-t", str(total), "explainer.mp4"], check=True, cwd=HERE)
    print(f"explainer.mp4  {total:.1f} s, {len(segs)} subtitle cues")


if __name__ == "__main__":
    main()
