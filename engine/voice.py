"""Narration builder: Kokoro (ONNX, local) TTS per line + faster-whisper word timings.

Usage:  python -m engine.voice stories/last_fare
Output: build/<story>/narration.wav (24 kHz mono) and build/<story>/timing.json
"""
import json
import os
import sys
import wave

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 24000


def trim(a, thresh=0.012, pad=0.04):
    idx = np.where(np.abs(a) > thresh)[0]
    if len(idx) == 0:
        return a
    s = max(0, idx[0] - int(pad * SR))
    e = min(len(a), idx[-1] + int(pad * SR))
    return a[s:e]


def pitch_shift(a, factor):
    """Lower/raise pitch by resampling (also changes tempo; compensate with TTS speed)."""
    if not factor or factor == 1:
        return a
    n = int(len(a) / factor)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def radio_filter(a):
    """Band-limit + light saturation + faint static: AM/dispatch radio sound."""
    from scipy import signal
    sos = signal.butter(4, [350, 3200], btype="band", fs=SR, output="sos")
    y = signal.sosfilt(sos, a)
    y = np.tanh(y * 3.0) / np.tanh(3.0)
    y += np.random.default_rng(1).standard_normal(len(y)) * 0.012
    return (y / (np.max(np.abs(y)) + 1e-9) * 0.8).astype(np.float32)


def map_words(display, wwords, t0, t1):
    """Map display words onto whisper word timings. Exact count -> 1:1, else by character position."""
    if not wwords:
        wwords = [(t0, t1, " ".join(display))]
    if len(wwords) == len(display):
        return [(d, w[0], w[1]) for d, w in zip(display, wwords)]
    # character timeline of the recognised speech
    marks = []  # (cumulative_chars, time)
    c = 0
    for s, e, w in wwords:
        n = max(1, len(w.strip()))
        marks.append((c, s))
        c += n
        marks.append((c, e))
    total = c
    xs = np.array([m[0] for m in marks], float)
    ts = np.array([m[1] for m in marks], float)
    dl = [max(1, len(d)) for d in display]
    dt = float(sum(dl))
    out, acc = [], 0
    for d, n in zip(display, dl):
        s = float(np.interp(acc / dt * total, xs, ts))
        e = float(np.interp((acc + n) / dt * total, xs, ts))
        out.append((d, s, e))
        acc += n
    return out


def build(story_dir, out_dir=None):
    from kokoro_onnx import Kokoro
    from faster_whisper import WhisperModel

    script = json.load(open(os.path.join(story_dir, "script.json")))
    name = os.path.basename(os.path.normpath(story_dir))
    out_dir = out_dir or os.path.join(ROOT, "build", name)
    os.makedirs(out_dir, exist_ok=True)
    k = Kokoro(os.path.join(ROOT, "models/kokoro-v1.0.onnx"), os.path.join(ROOT, "models/voices-v1.0.bin"))
    asr = WhisperModel("small.en", compute_type="int8")

    lead = 0.35  # silence before first line
    chunks = [np.zeros(int(lead * SR), np.float32)]
    t = lead
    timing = []
    for ln in script["lines"]:
        vc = script["voices"][ln.get("speaker", "narrator")]
        a, sr = k.create(ln["tts"], voice=vc["voice"], speed=vc["speed"], lang=vc["lang"])
        assert sr == SR
        a = trim(np.asarray(a, np.float32))
        a = pitch_shift(a, vc.get("pitch"))
        if vc.get("filter") == "radio":
            a = radio_filter(a)
        dur = len(a) / SR
        a16 = np.interp(np.linspace(0, len(a) - 1, int(dur * 16000)), np.arange(len(a)), a).astype(np.float32)
        segs, _ = asr.transcribe(a16, word_timestamps=True, language="en")
        ww = [(w.start, w.end, w.word) for s in segs for w in s.words]
        disp = ln["text"].split()
        mapped = map_words(disp, ww, 0, dur)
        keys = set(ln.get("keys", []))
        words = [{"w": d, "start": round(t + s, 3), "end": round(t + e, 3), "key": d in keys} for d, s, e in mapped]
        timing.append({"id": ln["id"], "speaker": ln.get("speaker", "narrator"), "start": round(t, 3),
                       "end": round(t + dur, 3), "text": ln["text"],
                       "heard": " ".join(w[2].strip() for w in ww), "words": words})
        print(f"{ln['id']:10s} {t:7.2f}-{t + dur:7.2f}  heard: {timing[-1]['heard']}")
        chunks.append(a)
        pause = ln.get("pause", 0.3)
        chunks.append(np.zeros(int(pause * SR), np.float32))
        t += dur + pause
    audio = np.concatenate(chunks)
    sf.write(os.path.join(out_dir, "narration.wav"), audio, SR)
    json.dump({"duration": round(len(audio) / SR, 3), "lines": timing}, open(os.path.join(out_dir, "timing.json"), "w"), indent=1)
    print("TOTAL", round(len(audio) / SR, 2), "s")


if __name__ == "__main__":
    build(sys.argv[1])
