"""Production entry point for THE FIVE-DOLLAR MORNING.

python -m stories.five_dollar.make sheets          # character sheets -> build/five_dollar/previews/
python -m stories.five_dollar.make still T         # full-size still at time T
python -m stories.five_dollar.make voicetest       # Kokoro pace test: first 3 lines + total length
python -m stories.five_dollar.make voice           # full narration + word timings
"""
import json
import os
import sys

import numpy as np

from engine import core, stick

MOD = "stories.five_dollar.story"
HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(core.ROOT, "build", "five_dollar")
PV = os.path.join(B, "previews")


def voicetest():
    import soundfile as sf
    from kokoro_onnx import Kokoro
    from engine.voice import trim, SR
    sc = json.load(open(os.path.join(HERE, "script.json")))
    vc = sc["voices"]["narrator"]
    k = Kokoro(os.path.join(core.ROOT, "models/kokoro-v1.0.onnx"), os.path.join(core.ROOT, "models/voices-v1.0.bin"))
    clips, total, words = [], 0.0, 0
    for i, ln in enumerate(sc["lines"]):
        a, sr = k.create(ln["tts"], voice=vc["voice"], speed=vc["speed"], lang=vc["lang"])
        a = trim(np.asarray(a, np.float32))
        total += len(a) / SR + ln.get("pause", 0.14)
        words += len(ln["text"].split())
        if i < 3:
            clips += [a, np.zeros(int(ln.get("pause", 0.14) * SR), np.float32)]
    out = os.path.join(PV, "voicetest_first3.wav")
    sf.write(out, np.concatenate(clips), SR)
    print(f"voice={vc['voice']} speed={vc['speed']}  full script: {total + 0.35:.1f}s  {words} words  {words / total * 60:.0f} wpm")
    print("clip ->", out)


def main(cmd, *args):
    os.makedirs(PV, exist_ok=True)
    if cmd == "sheets":
        for rig, name, label in ((stick.RITA_RIG, "rita", "RITA"), (stick.PELL_RIG, "pell", "MR. PELL (UPSTAIRS)"),
                                 (stick.OFFICER_RIG, "officer", "THE OFFICER")):
            p = os.path.join(PV, f"sheet_{name}.png")
            stick.sheet(rig, p, label)
            print("sheet ->", p)
    elif cmd == "still":
        t = float(args[0]) if args else 2.0
        p = os.path.join(PV, f"still_{t:05.2f}.png")
        core.still(MOD, t, p, scale=1.0)
        print("still ->", p)
    elif cmd == "voicetest":
        voicetest()
    elif cmd == "voice":
        from engine import voice
        voice.build(HERE)


if __name__ == "__main__":
    main(*sys.argv[1:])
