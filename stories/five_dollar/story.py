"""THE FIVE-DOLLAR MORNING: shot list bound to narration word timings (build/five_dollar/timing.json).

Setups -> payoffs:
  coat hook next to the brass mail slot (shot 1)    -> 3 a.m. grabber through the mail slot (l10)
  "crisp... like it was printed that night" (l02)    -> Pell's basement printer (l13)
  "Somebody up there likes you" (l05)                -> "From the apartment upstairs." (l18)
  smudge on Lincoln's nose (l08)                     -> printer low on ink (l17)

Step 1 builds only the opening shot (l01-l02) so the look can be approved before the rest.
"""
import json
import math
import os

import skia

from engine import anim, bright, stick
from engine.anim import Track, prog, clamp, out_cubic, out_back, in_out_cubic, in_out_sine, spring, lerp
from engine.core import Cam, Shot, Story, Timing, ROOT
from engine.gfx import W, H
from . import sets

HERE = os.path.dirname(os.path.abspath(__file__))
TIMING = os.path.join(ROOT, "build", "five_dollar", "timing.json")


def estimated_timing(wps=3.4, lead=0.35):
    """Word timings from word count, used until the real Kokoro timing exists."""
    sc = json.load(open(os.path.join(HERE, "script.json")))
    t, lines = lead, []
    for ln in sc["lines"]:
        words = []
        for wd in ln["text"].split():
            d = 0.12 + len(wd) * 0.045
            words.append({"w": wd, "start": round(t, 3), "end": round(t + d, 3), "key": wd in ln.get("keys", [])})
            t += d + 0.05
        lines.append({"id": ln["id"], "start": words[0]["start"], "end": words[-1]["end"], "text": ln["text"], "words": words})
        t += ln.get("pause", 0.14)
    return {"duration": round(t, 3), "lines": lines}


def load_timing():
    if os.path.exists(TIMING):
        return Timing(TIMING)
    tmp = os.path.join(ROOT, "build", "five_dollar", "timing_est.json")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    json.dump(estimated_timing(), open(tmp, "w"))
    return Timing(tmp)


# ------------------------------------------------------------------ shot 1 ----
def rita_pull_bill(t0, t_pull, t_up):
    """Rita in the entryway pulls a crisp five out of her coat pocket."""
    m = -1  # facing left
    sho = (stick.SHO_X * 0.88 * 0.5 * m, stick.SHO_Y)
    pocket = (-44, -228)
    lifted = (-170, -470)

    def reach(t):
        return out_back(prog(t, t_pull, t_pull + 0.45), 1.3)

    def hold(t):
        def fn(c, x, y, a):
            k = reach(t)
            if k < 0.12:
                return
            sc = clamp((k - 0.12) / 0.4)
            wob = 6 * math.sin((t - t_pull) * 9) * math.exp(-3 * max(0, t - t_pull - 0.45))
            bright.five_bill(c, x - 40, y - 20, w=170 * sc, rot=-12 + wob, smudge=0.0,
                             glint=clamp((t - t_up) / 0.8) if t > t_up else 0.0)
        return fn

    def draw(c, t):
        k = reach(t)
        tx, ty = lerp(pocket[0], lifted[0], k), lerp(pocket[1], lifted[1], k)
        la = stick.ik((tx - sho[0]) * m, ty - sho[1], bend=-1)
        if t < t_pull:
            expr, look, tilt = "neutral", (0.2, 0.7), 4
        elif t < t_up:
            expr, look, tilt = "puzzled", (0.6, -0.2), -6
        else:
            expr, look, tilt = "happy", (0.4, -0.3), -10
        pz = stick.pose(x=760, y=1640, s=1.08, view="3q", flip=-1, expr=expr, look=look, la=la,
                        ra=(-14 + 3 * anim.noise(t, 2), 10), **{k2: v for k2, v in stick.idle(t, 4).items() if k2 != "head_tilt"})
        pz["head_tilt"] = tilt + stick.idle(t, 4)["head_tilt"]
        pz["hold_l"] = hold(t)
        if t_up - 0.1 < t < t_up + 0.35:
            pz["squash"] = 0.05 * math.sin((t - t_up + 0.1) / 0.45 * math.pi)
        stick.RITA_RIG.draw(c, pz)
        if t > t_up:
            for i, (dx, dy) in enumerate(((-220, -560), (-90, -600), (-250, -420))):
                bright.sparkle(c, 760 + dx, 1640 + dy, 22, t + i * 0.7, a=clamp((t - t_up) / 0.3))
    return draw


def build():
    T = load_timing()
    s, e, w = T.s, T.e, T.w
    shots = []

    # 1 ---- coat pocket -> crisp five (l01 + l02)
    a1, b1 = 0.0, e("l02") + 0.25
    t_pull = w("l01", "found") - 0.1
    t_up = w("l02", "Crisp") - 0.05
    cam1 = Cam(x=Track([(0, -30), (b1, 70, in_out_sine)]), y=Track([(0, 40), (b1, -10, in_out_sine)]),
               z=Track([(0, 1.0), (b1, 1.14, in_out_sine)]))
    mid = rita_pull_bill(a1, t_pull, t_up)
    shots.append(Shot("pocket", a1, b1, lambda c, lt, t: sets.entryway(c, t, cam1, dict(mid=mid, day=1)),
                      cues=[(t_pull + 0.1, "paper", 0.7), (t_up, "pop", 0.5)]))

    chunks = bright.caption_chunks(T.lines)

    def overlay(c, t):
        bright.captions(c, t, chunks)
        bright.fiction_tag(c)

    return Story(shots, overlay=overlay, duration=b1)
