"""Production entry point for THE LAST FARE.

python -m stories.last_fare.make voice      # Kokoro narration + word timings
python -m stories.last_fare.make audio      # SFX + score + mix  -> build/last_fare/mix.wav
python -m stories.last_fare.make previews   # character sheets + 2x16-frame contact sheets
python -m stories.last_fare.make draft      # 540x960 low-res draft with audio
python -m stories.last_fare.make final      # 1080x1920 H.264 CRF 17 + AAC
python -m stories.last_fare.make clip T0 T1 NAME   # low-res excerpt
"""
import os, sys
from engine import core, audio, voice, sheets, contact

MOD = "stories.last_fare.story"
B = os.path.join(core.ROOT, "build", "last_fare")


def do_audio():
    import importlib
    st = importlib.import_module(MOD).build()
    out = os.path.join(B, "mix.wav")
    audio.mix(st.duration, os.path.join(B, "narration.wav"), st.cues(), st.audio_plan, out)
    print("audio ->", out)
    return out


def main(cmd, *args):
    os.makedirs(B, exist_ok=True)
    if cmd == "voice":
        voice.build(os.path.join(core.ROOT, "stories", "last_fare"))
    elif cmd == "audio":
        do_audio()
    elif cmd == "previews":
        pv = os.path.join(core.ROOT, "build", "previews")
        os.makedirs(pv, exist_ok=True)
        sheets.sheet(sheets.rig.DRIVER_RIG, f"{pv}/sheet_driver.png", "YOU (NIGHT DRIVER)")
        sheets.sheet(sheets.rig.PASSENGER_RIG, f"{pv}/sheet_passenger.png", "THE PASSENGER")
        import importlib
        st = importlib.import_module(MOD).build()
        d = st.duration
        a = [round(i * (d / 2) / 16 + 0.8, 2) for i in range(16)]
        b = [round(d / 2 + i * (d / 2) / 16 + 0.8, 2) for i in range(16)]
        contact.contact(MOD, a, f"{pv}/contact_sheet_1.png")
        contact.contact(MOD, b, f"{pv}/contact_sheet_2.png")
    elif cmd == "draft":
        mixf = os.path.join(B, "mix.wav")
        core.render(MOD, os.path.join(B, "draft_540x960.mp4"), scale=0.5, crf=22, audio=mixf)
    elif cmd == "final":
        mixf = os.path.join(B, "mix.wav")
        core.render(MOD, os.path.join(B, "the_last_fare_part1_1080x1920.mp4"), scale=1.0, crf=17, preset="slow", audio=mixf)
    elif cmd == "clip":
        t0, t1, name = float(args[0]), float(args[1]), args[2]
        core.render(MOD, os.path.join(B, f"{name}.mp4"), scale=0.5, crf=20, t0=t0, t1=t1, audio=os.path.join(B, "mix.wav"))


if __name__ == "__main__":
    main(*sys.argv[1:])
