"""Production entry point for THE FIVE-DOLLAR MORNING.

python -m stories.five_dollar.make sheets          # character sheets -> build/five_dollar/previews/
python -m stories.five_dollar.make still T         # full-size still at time T
python -m stories.five_dollar.make voicetest       # Kokoro pace test: first 3 lines + total length
python -m stories.five_dollar.make voice           # full narration + word timings
python -m stories.five_dollar.make audio           # SFX + sly score + mix -> build/five_dollar/mix.wav
python -m stories.five_dollar.make contact         # two 16-frame contact sheets
python -m stories.five_dollar.make clip T0 T1 NAME # low-res excerpt with audio
python -m stories.five_dollar.make draft           # 540x960 low-res draft with audio
python -m stories.five_dollar.make final           # 1080x1920 H.264 CRF 17 + AAC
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
    elif cmd == "audio":
        import importlib
        from engine import audio_bright
        st = importlib.import_module(MOD).build()
        out = os.path.join(B, "mix.wav")
        audio_bright.mix(st.duration, os.path.join(B, "narration.wav"), st.cues(), st.audio_plan, out)
        print("audio ->", out)
    elif cmd == "contact":
        import importlib
        from engine import contact
        d = importlib.import_module(MOD).build().duration
        a = [round(0.6 + i * (d / 2) / 16, 2) for i in range(16)]
        b = [round(d / 2 + 0.6 + i * (d / 2) / 16, 2) for i in range(16)]
        contact.contact(MOD, a, os.path.join(PV, "contact_sheet_1.png"))
        contact.contact(MOD, b, os.path.join(PV, "contact_sheet_2.png"))
        print("contact ->", PV)
    elif cmd == "clip":
        t0, t1, name = float(args[0]), float(args[1]), args[2]
        core.render(MOD, os.path.join(PV, f"{name}.mp4"), scale=0.5, crf=21, t0=t0, t1=t1, audio=os.path.join(B, "mix.wav"))
    elif cmd == "draft":
        core.render(MOD, os.path.join(B, "draft_540x960.mp4"), scale=0.5, crf=22, audio=os.path.join(B, "mix.wav"))
    elif cmd == "final":
        core.render(MOD, os.path.join(B, "five_dollar_morning_1080x1920.mp4"), scale=1.0, crf=17, preset="slow",
                    audio=os.path.join(B, "mix.wav"))


if __name__ == "__main__":
    main(*sys.argv[1:])
