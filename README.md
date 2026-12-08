# Faceless 2D Story Engine

Layered 2D animation pipeline for vertical (1080x1920) narrated story videos: original characters, rigs,
parallax sets, code-rendered infographics, Kokoro narration with word-synced captions, synthesized SFX/score.

## Layout
- `engine/` — reusable system
  - `rig.py` character rig (views, walk/run/sit cycles, IK, expressions, lighting) · `sheets.py` character sheets
  - `gfx.py` drawing primitives/palette/text · `fx.py` rain, glass drops, fog, light, grain · `props.py` cars, city, signs
  - `ui.py` HUD, captions, fact cards, stamps, counters, bars, alert bar, decision cards
  - `core.py` camera, shots, transitions, parallel skia→ffmpeg renderer · `voice.py` Kokoro + faster-whisper timings
  - `audio.py` procedural SFX, suspense score, ducking mixer, loudness normalization · `contact.py` contact sheets
- `stories/last_fare/` — one story: `script.json` (narration), `sets.py` (environments), `story.py` (shot list), `make.py`

## Make a video
```
python -m stories.last_fare.make voice      # narration + word timings
python -m stories.last_fare.make audio      # sfx + music + mix
python -m stories.last_fare.make previews   # character sheets + 2 contact sheets
python -m stories.last_fare.make draft      # 540x960 preview
python -m stories.last_fare.make final      # 1080x1920 H.264 CRF17 + AAC
```
New story: copy `stories/last_fare`, edit `script.json`, reuse/extend sets, re-bind shots to line ids in `story.py`.

Requires: ffmpeg, espeak-ng, `pip install kokoro-onnx skia-python faster-whisper scipy soundfile opencv-python-headless`,
Kokoro model files in `models/` (kokoro-v1.0.onnx, voices-v1.0.bin from the kokoro-onnx GitHub releases).
