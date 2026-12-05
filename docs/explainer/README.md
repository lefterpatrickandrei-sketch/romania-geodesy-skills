# Explainer: romania-geodesy-skills in four stages

| Stage | File | Open / rebuild |
|---|---|---|
| 1. Text (ASD-STE100 style), glossary, fact list | `explainer.md`, `facts.json` | read |
| 2. Diagram: wrong path (left) vs correct path (right) | `diagram.svg` | `python make_diagram.py` |
| 3. Interactive page: toggle, step-through, glossary on hover/tap | `explainer.html` | open in a browser (no internet needed) |
| 4. Video, 54 s, Manim, local voice (espeak-ng), subtitles | `video/explainer.mp4` | `python video/build_video.py --espeak` |
| Checks: STE form + facts + cross-artifact numbers | `checks.py` | `python checks.py --grid <rom_grid3d_25.09.spg>` |

Rebuild the video:
1. Narration WAVs from `video/narration.json` with a **licence-compatible** voice:
   Piper `en_US-ljspeech-medium` (dataset: public domain), or
   `python video/build_video.py --espeak` (espeak-ng).
   Do **not** publish audio from `en_US-lessac-*`: its dataset (Blizzard 2013) has a
   non-commercial research licence. The published `explainer.mp4` uses espeak-ng.
2. `pip install manim` (needs Cairo/Pango) and `ffmpeg` with libass.
3. `python video/build_video.py` writes `timings.json`, `subtitles.srt` and `explainer.mp4`
   (burned-in subtitles plus a soft subtitle track).

Every number in the four artifacts comes from `facts.json`. `checks.py` recomputes
the automatic facts with ROMGEO and PROJ and fails if an artifact has a
different value.
