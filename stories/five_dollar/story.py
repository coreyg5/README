"""THE FIVE-DOLLAR MORNING: shot list bound to narration word timings (build/five_dollar/timing.json).

Setups -> payoffs:
  coat hook right next to the brass mail slot (shot 1)  -> 3 a.m. grabber through the mail slot (l10)
  "crisp... like it was printed that night" (l02)        -> Pell's basement printer (l13)
  "Somebody up there likes you" (l05)                    -> "From the apartment upstairs." (l18)
  smudge on Lincoln's nose (l08)                         -> printer low on ink (l17)
"""
import functools
import json
import math
import os

import skia

from engine import anim, bright, stick
from engine.anim import Track, prog, clamp, out_cubic, out_back, in_out_cubic, in_out_sine, spring, lerp, out_expo
from engine.bright import PB, INK, five_bill
from engine.core import Cam, Shot, Story, Timing, ROOT
from engine.gfx import W, H, fill, stroke, text, rrect, circle, oval, poly, smooth_path, lin, record
from . import sets

HERE = os.path.dirname(os.path.abspath(__file__))
TIMING = os.path.join(ROOT, "build", "five_dollar", "timing.json")
END_HOLD = 1.7
# FD_GM=1: base plate for the givemotion layer (it draws captions, map pins and routes instead).
GM = os.environ.get("FD_GM") == "1"

COAT_HOOK = (650, 975)
POCKET = (COAT_HOOK[0] + 52, COAT_HOOK[1] + 270)
SLOT = (260, 1110)


# ------------------------------------------------------------------ timing ----
def estimated_timing(wps=3.4, lead=0.35):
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


# ------------------------------------------------------------------ helpers ---
def live(t, seed, **kw):
    """Pose with breathing/sway/arm drift so nobody freezes; kw overrides."""
    p = dict(stick.idle(t, seed))
    p.update(stick.arms_idle(t, seed))
    tilt = kw.pop("tilt", 0.0)
    p.update(kw)
    p["head_tilt"] = p.get("head_tilt", 0) + tilt
    return stick.pose(**p)


def reach(x, y, s, m, tx, ty, side="near", view="3q", bend=-1):
    """Arm angles for a rig at (x, y, scale s, facing m) to put its hand on world point (tx, ty)."""
    wsc = 0.88 if view == "3q" else (0.66 if view == "side" else 1.0)
    if view in ("3q", "side"):
        shx = stick.SHO_X * wsc * (0.5 if side == "near" else -0.35) * m
    else:
        shx = -stick.SHO_X if side == "l" else stick.SHO_X
    lx, ly = (tx - x) / s, (ty - y) / s
    dx = (lx - shx) * (m if view in ("3q", "side") else 1)
    return stick.ik(dx, ly - stick.SHO_Y, bend=bend)


def hold_bill(w=150, rot=-12, dx=-30, dy=-16, smudge=0.0, glint=0.0):
    def fn(c, x, y, a):
        five_bill(c, x + dx, y + dy, w=w, rot=rot, smudge=smudge, glint=glint)
    return fn


def hold_cup(c, x, y, a):
    cup = poly([(x - 26, y - 62), (x + 26, y - 62), (x + 20, y + 8), (x - 20, y + 8)])
    c.drawPath(cup, fill("#fbf8ef")); c.drawPath(cup, stroke(INK, 4))
    c.drawPath(rrect(x - 28, y - 30, 56, 22, 4), fill(PB["orange"]))
    c.drawPath(rrect(x - 30, y - 74, 60, 14, 5), fill("#5a3b28")); c.drawPath(rrect(x - 30, y - 74, 60, 14, 5), stroke(INK, 3))


def hold_bag(c, x, y, a):
    bag = rrect(x - 90, y - 230, 180, 210, 10)
    for i in range(3):
        five_bill(c, x - 8 + i * 8, y - 160 + i * 40, w=140, rot=-8 + i * 9)
    c.drawPath(bag, fill("#dff1ff", 0.35)); c.drawPath(bag, stroke(INK, 4))
    c.drawPath(rrect(x - 90, y - 230, 180, 34, 8), fill(PB["red"], 0.9))
    text(c, "EVIDENCE", x, y - 204, 22, "white", "black", align="center")


def hold_stack(c, x, y, a):
    sets.money_stack(c, x + 70, y + 10, n=8, w=170, rot=-6)


@functools.lru_cache(maxsize=1)
def _voice_env():
    """Per-frame (1/60 s) loudness of the narration, 0..1, for mouth movement."""
    import numpy as np
    import soundfile as sf
    path = os.path.join(ROOT, "build", "five_dollar", "narration.wav")
    if not os.path.exists(path):
        return None
    a, sr = sf.read(path, dtype="float32")
    hop = sr // 60
    n = len(a) // hop
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1))
    rms = np.convolve(rms, np.ones(3) / 3, mode="same")
    return rms / (np.percentile(rms, 98) + 1e-9)


def mouth(t):
    env = _voice_env()
    if env is None:
        return 0.5
    i = int(t * 60)
    v = float(env[i]) if 0 <= i < len(env) else 0.0
    return clamp((v - 0.12) * 1.4)


def rec_overlay(c, t, stamp):
    blink = 1.0 if (t % 1.0) < 0.6 else 0.25
    c.drawPath(circle(80, 250, 16), fill("#ff3b3b", blink))
    text(c, "REC", 108, 263, 40, "white", "black")
    text(c, stamp, W - 60, 263, 36, "white", "mono", align="right")
    for (cx, cy, dx, dy) in ((50, 190, 1, 1), (W - 50, 190, -1, 1), (50, 1830, 1, -1), (W - 50, 1830, -1, -1)):
        c.drawPath(poly([(cx, cy + dy * 70), (cx, cy), (cx + dx * 70, cy)], False), stroke("white", 7, a=0.85))
    from engine import fx
    fx.scanlines(c, 0.08, 5)
    fx.grain(c, t, 0.1)


def check_mark(c, x, y, k, col="#3c8a43"):
    if k <= 0:
        return
    c.save(); c.translate(x, y); c.scale(k, k)
    c.drawPath(circle(0, 0, 34), fill(col)); c.drawPath(circle(0, 0, 34), stroke(INK, 4))
    c.drawPath(poly([(-16, 0), (-4, 13), (17, -12)], False), stroke("white", 8))
    c.restore()


# ------------------------------------------------------------------ build -----
def build():
    T = load_timing()
    s, e, w = T.s, T.e, T.w

    def wi(lid, i):
        return T.by_id[lid]["words"][i]["start"]

    def cut(lid, lead=0.1):
        return s(lid) - lead

    END = T.duration + END_HOLD
    shots = []

    def add(name, a, b, fn, tin=("cut", 0), cues=None):
        shots.append(Shot(name, a, b, fn, tin, cues))

    # ===== 1  coat pocket -> five (l01) ==========================================
    b1 = cut("l02")
    t_pull = w("l01", "five") - 0.35
    t_hap = w("l01", "pocket") - 0.1
    cam1 = Cam(x=Track([(0, 10), (b1, 110, in_out_sine)]), y=Track([(0, 40), (b1, 10, in_out_sine)]),
               z=Track([(0, 1.0), (b1, 1.16, in_out_sine)]))
    RX, RY, RS = 870, 1640, 1.08

    def rita1(c, t):
        k = out_back(prog(t, t_pull, t_pull + 0.45), 1.3)
        tx, ty = lerp(RX - 44 * RS, RX - 190, k), lerp(RY - 228 * RS, RY - 500, k)
        la = reach(RX, RY, RS, -1, tx, ty)
        expr = "neutral" if t < t_pull else ("puzzled" if t < t_hap else "happy")
        look = (0.2, 0.7) if t < t_pull else (0.6, -0.2)
        pz = live(t, 4, x=RX, y=RY, s=RS, view="3q", flip=-1, expr=expr, look=look, la=la,
                  tilt=(4 if t < t_pull else (-6 if t < t_hap else -10)))
        if k > 0.15:
            pz["hold_l"] = hold_bill(w=170 * clamp((k - 0.15) / 0.4), glint=clamp((t - t_hap) / 0.8) if t > t_hap else 0)
        if t_hap - 0.1 < t < t_hap + 0.35:
            pz["squash"] = 0.05 * math.sin((t - t_hap + 0.1) / 0.45 * math.pi)
        stick.RITA_RIG.draw(c, pz)
        if t > t_hap:
            for i, (dx, dy) in enumerate(((-250, -560), (-120, -600), (-280, -420))):
                bright.sparkle(c, RX + dx, RY + dy, 26, t + i * 0.7, a=clamp((t - t_hap) / 0.3), col="#fff38a")

    add("pocket", 0, b1, lambda c, lt, t: sets.entryway(c, t, cam1, dict(mid=rita1, day=1)),
        cues=[(t_pull + 0.05, "paper", 0.8), (t_hap, "pop", 0.5)])

    # ===== 2  macro: crisp, flat, printed that night (l02) =====================
    a2, b2 = b1, cut("l03")
    t_crisp, t_flat, t_print = w("l02", "Crisp"), w("l02", "Flat"), w("l02", "printed")

    def macro_bill(c, t):
        c.drawPaint(skia.Paint(Shader=lin((0, 0), (0, H), ["#ffe39a", "#f7b955"])))
        for i in range(14):
            bright.sparkle(c, 80 + anim.rnd(i, 1) * 920, 200 + anim.rnd(i, 2) * 1500, 14 + 10 * anim.rnd(i, 3), t + i, a=0.6)
        z = 1.0 + 0.08 * prog(t, a2, b2)
        sn = 1 + 0.06 * math.exp(-8 * max(0, t - t_crisp)) * math.sin(max(0, t - t_crisp) * 30) if t > t_crisp else 1
        c.save(); c.translate(540, 900); c.scale(z * sn, z * sn); c.rotate(-8 + 4 * prog(t, a2, b2))
        five_bill(c, 0, 0, w=880, glint=clamp((t - t_crisp) / 0.7), crisp=1)
        c.restore()
        if t > t_print:
            k = clamp((t - t_print) / 0.25)
            c.save(); c.translate(540, 1180); c.scale(out_back(k), out_back(k))
            c.drawPath(rrect(-210, -48, 420, 84, 42), fill(INK))
            text(c, "FRESH INK?", 0, 14, 44, "#ffd84a", "black", align="center")
            c.restore()

    add("macro", a2, b2, lambda c, lt, t: macro_bill(c, t), tin=("zoom", 0.25),
        cues=[(a2, "whoosh", 0.5), (t_crisp + 0.32, "paper", 0.5), (t_flat, "paper_slide", 0.5), (t_print, "ding", 0.6)])

    # ===== 3  calendar: day one ... day ten (l03) ===============================
    a3, b3 = b2, cut("l04")
    t_by, t_ten, t_stop = w("l03", "By"), w("l03", "ten"), w("l03", "stops")
    cam3 = Cam(x=Track([(a3, 200), (b3, 250, in_out_sine)]), y=Track([(a3, -80), (b3, -60)]), z=Track([(a3, 1.28), (b3, 1.36, in_out_sine)]))

    def day_at(t):
        if t < t_by:
            return 1, 0.0
        k = prog(t, t_by, t_ten + 0.1) * 9
        d = min(10, 1 + int(k) + 1) if k < 9 else 10
        return (d, (k % 1) if k < 9 else 0.0)

    def rita3(c, t):
        thinking = t < t_by
        shrug = t > t_stop - 0.2
        if thinking:
            la = stick.ik(122, -150, bend=-1)
            pz = live(t, 6, x=660, y=1640, s=1.08, view="3q", flip=1, expr="thinking", look=(0.5, -0.6), la=la, tilt=-6)
        elif shrug:
            k = out_back(prog(t, t_stop - 0.2, t_stop + 0.2))
            pz = live(t, 6, x=660, y=1640, s=1.08, view="front", expr="happy", la=(-40 - 50 * k, -50 * k), ra=(40 + 50 * k, 50 * k),
                      head_dy=-10 * k, tilt=-8)
            pz["hold_r"] = hold_bill(w=120, rot=20, dx=26)
        else:
            pz = live(t, 6, x=660, y=1640, s=1.08, view="3q", flip=1, expr="puzzled", look=(0.8, -0.8), tilt=-4)
        stick.RITA_RIG.draw(c, pz)

    add("calendar", a3, b3, lambda c, lt, t: sets.entryway(c, t, cam3, dict(mid=rita3, day=lambda t: day_at(t)[0], flip=lambda t: day_at(t)[1])),
        tin=("whip", 0.25), cues=[(a3, "whoosh", 0.5), (t_by, "tick_count", 0.6), (t_stop, "boing", 0.5)])

    # ===== 4  spending montage: coffee / bagels / bus (l04) =====================
    a4, b4 = b3, cut("l05")
    t_cof, t_bag, t_bus = w("l04", "coffee"), w("l04", "Bagels"), w("l04", "bus")
    bounds = [(a4, t_bag - 0.15, "coffee", t_cof), (t_bag - 0.15, t_bus - 0.15, "bagel", t_bag), (t_bus - 0.15, b4, "bus", t_bus)]
    for i, (sa, sb, kind, tw) in enumerate(bounds):
        def mk(sa=sa, sb=sb, kind=kind, tw=tw, i=i):
            camk = Cam(x=Track([(sa, -20), (sb, 20)]), z=Track([(sa, 1.02), (sb, 1.08)]))
            t_give = tw + 0.05

            def clerk(t):
                k = out_back(prog(t, t_give + 0.15, t_give + 0.4))
                ra = (lerp(12, 125, k), lerp(-6, -40, k))
                pz = live(t, 10 + i, x=600, y=1420, s=1.05, view="front", expr="happy" if t > t_give + 0.4 else "neutral", ra=ra)
                if t > t_give + 0.4:
                    pz["hold_r"] = hold_bill(w=120, rot=8, dx=20)
                return pz

            def rita(c, t):
                k = out_back(prog(t, sa, t_give), 1.2)
                la = reach(150, 2000, 1.2, 1, lerp(250, 470, k), lerp(1500, 1180, k), bend=1)
                pz = live(t, 4, x=150, y=2000, s=1.2, view="3q", flip=1, expr="smug", look=(0.6, -0.2), la=la)
                if t < t_give + 0.4:
                    pz["hold_l"] = hold_bill(w=130, rot=-20, dx=24, dy=-10)
                stick.RITA_RIG.draw(c, pz)

            return lambda c, lt, t: sets.counter_scene(c, t, camk, kind, clerk(t), lambda c2: rita(c2, t))
        add(f"shop_{kind}", sa, sb, mk(), tin=("whip", 0.2), cues=[(sa, "whoosh", 0.45), (tw + 0.5, "cash", 0.6)])

    # ===== 5  stairs: Mr. Pell, "somebody up there likes you" (l05) ============
    a5, b5 = b4, cut("l06")
    t_up, t_quote = w("l05", "upstairs"), w("l05", "Somebody")
    cam5 = Cam(x=Track([(a5, -120), (t_up, -80), (t_up + 0.9, 160, in_out_cubic), (b5, 180)]),
               y=Track([(a5, 380), (t_up, 360), (t_up + 0.9, -140, in_out_cubic), (b5, -160)]),
               z=Track([(a5, 1.15), (t_up + 0.9, 1.12), (b5, 1.2)]))

    def stair_mid(c, t):
        pz = live(t, 4, x=460, y=1640, s=1.0, view="3q", flip=1, expr="happy" if t > t_quote else "neutral",
                  look=(0.7, -1.0), la=reach(460, 1640, 1.0, 1, 560, 1360), tilt=-8)
        pz["hold_l"] = hold_cup
        stick.RITA_RIG.draw(c, pz)
        talk = 0.0
        if t_quote <= t <= e("l05"):
            talk = mouth(t)
        wave = math.sin(t * 9) * 18 if t_up < t < t_quote else 0
        pp = live(t, 21, x=990, y=856, s=1.0, view="3q", flip=-1, expr="smug" if talk == 0 else "happy", talk=talk,
                  look=(-0.6, 0.6), ra=(150 + wave, 20), tilt=6)
        stick.PELL_RIG.draw(c, pp)

    add("stairs", a5, b5, lambda c, lt, t: sets.hallway(c, t, cam5, stair_mid), tin=("whip", 0.25),
        cues=[(a5, "whoosh", 0.5), (t_up, "steps", 0.4)])

    # ===== 6  bedtime: pockets empty (l06) ======================================
    a6, b6 = b5, cut("l07")
    t_empty = w("l06", "Empty")
    cam6 = Cam(x=Track([(a6, 200), (b6, 180)]), y=Track([(a6, 230), (b6, 230)]), z=Track([(a6, 1.3), (b6, 1.42, in_out_sine)]))

    def coat6(c, t):
        sets.hanging_coat(c, *COAT_HOOK, t, inside_out=out_back(prog(t, t_empty - 0.35, t_empty)))

    def rita6(c, t):
        k = prog(t, a6 + 0.3, t_empty - 0.3)
        la = reach(800, 1660, 1.0, -1, POCKET[0] + 16, POCKET[1] + 10 + 20 * k)
        pz = live(t, 4, x=800, y=1660, s=1.0, view="3q", flip=-1, expr="sleepy" if t < t_empty else "puzzled",
                  look=(-0.5, 0.2), la=la)
        stick.Stick(sets.RITA_PJ).draw(c, pz)

    add("bedtime", a6, b6, lambda c, lt, t: sets.entryway(c, t, cam6, dict(coat=coat6, mid=rita6, night=1.0, day=10)),
        tin=("dip", 0.3), cues=[(t_empty - 0.3, "leather", 0.6)])

    # ===== 7  tape the pocket shut -> another five (l07) ========================
    a7, b7 = b6, cut("l08")
    t_tape, t_another = w("l07", "tapes") + 0.25, w("l07", "Another") - 0.15
    camc = Cam(x=Track([(a7, POCKET[0] - 540), (b7, POCKET[0] - 540)]), y=Track([(a7, POCKET[1] - 980), (b7, POCKET[1] - 960)]),
               z=Track([(a7, 2.1), (t_another, 2.25), (t_another + 0.01, 2.0), (b7, 2.25)]))

    def coat7(c, t):
        if t < t_another:
            sets.hanging_coat(c, *COAT_HOOK, t, tape=1 if t > t_tape else 0, sway=0.4)
        else:
            sets.hanging_coat(c, *COAT_HOOK, t, tape=2, bill_peek=out_back(prog(t, t_another + 0.2, t_another + 0.6)), sway=0.4)

    def tape_shot(c, t):
        sets.entryway(c, t, camc, dict(coat=coat7, night=1.0 if t < t_another else 0.0, day=10))
        if t > t_another + 0.6:
            bright.sparkle(c, 560, 820, 40, t, col="#fff38a")
    add("tape", a7, b7, lambda c, lt, t: tape_shot(c, t), tin=("zoom", 0.25),
        cues=[(t_tape - 0.1, "tape", 0.9), (t_tape + 0.25, "tape", 0.7), (t_another, "whoosh", 0.4), (t_another + 0.3, "ding", 0.6)])

    # ===== 8  smudge on Lincoln's nose (l08) ===================================
    a8, b8 = b7, cut("l09")
    t_every, t_smudge = w("l08", "every"), w("l08", "smudge")

    def smudge_shot(c, t):
        zz = 1.0 + 0.12 * in_out_sine(prog(t, a8, b8))
        c.save(); c.translate(540, 1000); c.scale(zz, zz); c.translate(-540, -1000)
        smudge_inner(c, t)
        c.restore()

    def smudge_inner(c, t):
        c.drawRect(skia.Rect.MakeLTRB(-200, -200, W + 200, H + 200), fill(PB["wood"]))
        for i in range(-2, 30):
            c.drawPath(poly([(-100, i * 70), (W + 100, i * 70 + 40)], False), stroke(PB["wood2"], 6, a=0.5))
        bills = [(330, 700, -16), (760, 820, 12), (520, 1120, -4)]
        for j, (bx, by, br) in enumerate(bills):
            k = out_back(prog(t, a8 + j * 0.12, a8 + j * 0.12 + 0.35))
            if k > 0:
                five_bill(c, bx, by - 200 * (1 - k), w=520, rot=br, smudge=1.0)
        # magnifier glides bill to bill, then settles on the centre bill's nose
        pts = [(330, 700), (760, 820), (520, 1120)]
        u = prog(t, t_every - 0.2, t_smudge - 0.2) * 2
        i0 = min(1, int(u))
        p0, p1 = pts[i0], pts[i0 + 1]
        f = in_out_cubic(u - i0) if u < 2 else 1.0
        mx, my = lerp(p0[0], p1[0], f) + 4, lerp(p0[1], p1[1], f) - 6
        if t < t_every - 0.2:
            mx, my = lerp(1300, pts[0][0], out_cubic(prog(t, a8, t_every - 0.2))), pts[0][1]
        mx += 8 * math.sin(t * 2.1); my += 6 * math.sin(t * 1.7)
        zk = 2.2
        lens = circle(mx, my, 150)
        c.drawPath(circle(mx + 12, my + 16, 160), fill("#000000", 0.3, blur=14))
        c.save(); c.clipPath(lens, doAntiAlias=True)
        c.drawRect(skia.Rect.MakeLTRB(0, 0, W, H), fill(PB["wood"]))
        c.translate(mx, my); c.scale(zk, zk); c.translate(-mx, -my)
        for (bx, by, br) in bills:
            five_bill(c, bx, by, w=520, rot=br, smudge=1.0)
        c.restore()
        c.drawPath(lens, fill("#bfe3f2", 0.12))
        c.drawPath(lens, stroke(INK, 22)); c.drawPath(lens, stroke("#8f98a3", 12))
        ang = math.radians(40)
        c.drawPath(poly([(mx + 155 * math.cos(ang), my + 155 * math.sin(ang)), (mx + 330 * math.cos(ang), my + 330 * math.sin(ang))], False), stroke(INK, 46))
        c.drawPath(poly([(mx + 160 * math.cos(ang), my + 160 * math.sin(ang)), (mx + 325 * math.cos(ang), my + 325 * math.sin(ang))], False), stroke(PB["wood_dk"], 32))
        if t > t_smudge:
            k = prog(t, t_smudge, t_smudge + 0.4)
            p = skia.Path(); p.addOval(skia.Rect.MakeLTRB(mx - 70, my - 60, mx + 70, my + 60))
            pt = stroke("#e0413d", 9); bright_trim(pt, k)
            c.drawPath(p, pt)

    add("smudge", a8, b8, lambda c, lt, t: smudge_shot(c, t), tin=("whip", 0.22),
        cues=[(a8, "paper_slide", 0.6), (t_every, "whoosh", 0.3), (t_smudge, "draw", 0.6), (t_smudge + 0.1, "ding", 0.4)])

    # ===== 9  she films the coat hook (l09) ====================================
    a9, b9 = b8, cut("l10")
    t_film = w("l09", "films")
    cam9 = Cam(x=Track([(a9, 0)]), y=Track([(a9, 40)]), z=Track([(a9, 1.04), (b9, 1.1)]))

    def coat_plain(c, t):
        sets.hanging_coat(c, *COAT_HOOK, t)

    @functools.lru_cache(maxsize=1)
    def mini_entry():
        r = skia.PictureRecorder()
        cv = r.beginRecording(skia.Rect.MakeLTRB(-400, -400, W + 400, H + 400))
        sets.entryway(cv, 0.0, Cam(), dict(coat=coat_plain, night=1.0, day=10))
        return r.finishRecordingAsPicture()

    def film_shot(c, t):
        c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(4, 4)))
        sets.entryway(c, t, cam9, dict(coat=coat_plain, night=1.0, day=10))
        c.restore()
        k = out_back(prog(t, a9, a9 + 0.45))
        py = lerp(1900, 700, k)

        def content(cv):
            cv.save(); cv.scale(460 / W, 460 / W); cv.translate(-60, -540)
            cv.saveLayer(None, skia.Paint(ColorFilter=sets.NIGHTVISION))
            cv.drawPicture(mini_entry())
            cv.restore(); cv.restore()
        sets.phone(c, 310, py, 460, 860, content=content, rec=t > t_film, t=t)
        tap = prog(t, t_film - 0.35, t_film)
        hx, hy = lerp(1100, 540, out_cubic(tap)) if tap < 1 else lerp(540, 1100, prog(t, t_film + 0.1, t_film + 0.6)), py + 760
        c.drawPath(poly([(1200, py + 1100), (hx, hy)], False), stroke(INK, 11))
        c.drawPath(circle(hx, hy, 16), fill(INK))

    add("film", a9, b9, lambda c, lt, t: film_shot(c, t), tin=("dip", 0.25), cues=[(t_film, "rec", 0.8)])

    # ===== 10  3 a.m. phone footage: the grabber (l10) ==========================
    a10, b10 = b9, cut("l11")
    t_creak, t_long, t_slips = w("l10", "creaks") - 0.2, w("l10", "long"), w("l10", "slips")
    t_into = w("l10", "pocket")
    cam10 = Cam(x=Track([(a10, -40), (b10, 0)]), y=Track([(a10, 80), (b10, 90)]), z=Track([(a10, 1.0), (b10, 1.12, in_out_sine)]))

    def grab_mid(c, t):
        if t < t_long - 0.3:
            return
        if t < t_slips:
            u = out_cubic(prog(t, t_long - 0.3, t_slips))
            tip = (lerp(SLOT[0] + 20, POCKET[0] - 70, u), lerp(SLOT[1], POCKET[1] - 120, u) - 60 * math.sin(u * math.pi))
            holding = True
        elif t < t_into + 0.3:
            u = in_out_cubic(prog(t, t_slips, t_into + 0.2))
            tip = (POCKET[0] - 70 + 20 * u, POCKET[1] - 120 + 80 * u)
            holding = u < 0.85
        else:
            u = in_out_cubic(prog(t, t_into + 0.3, b10 - 0.2))
            tip = (lerp(POCKET[0] - 50, SLOT[0], u), lerp(POCKET[1] - 40, SLOT[1], u))
            holding = False
        if t < b10 - 0.25:
            sets.grabber(c, SLOT, tip, open_=0.0 if holding else 1.0, holding=holding)

    def coat10(c, t):
        sets.hanging_coat(c, *COAT_HOOK, t, bill_peek=0.4 * prog(t, t_into, t_into + 0.3))

    def footage(c, t):
        c.saveLayer(None, skia.Paint(ColorFilter=sets.NIGHTVISION))
        sets.entryway(c, t, cam10, dict(coat=coat10, mid=grab_mid, night=0.85, day=10,
                                        slot=lambda t: out_cubic(prog(t, t_creak, t_creak + 0.6)) * (1 - prog(t, b10 - 0.4, b10 - 0.1))))
        c.restore()
        secs = int((t - a10) * 1.0) + 14
        rec_overlay(c, t, f"03:00:{secs:02d}")

    add("footage", a10, b10, lambda c, lt, t: footage(c, t), tin=("flash", 0.18),
        cues=[(a10, "static_cut", 0.4), (t_creak, "creak", 0.9), (t_long - 0.2, "riser", 0.35), (t_into, "paper", 0.6)])

    # ===== 11  knock ... it's the police (l11) =================================
    a11 = b10
    t_knock, t_its = w("l11", "knock") - 0.05, w("l11", "It's") - 0.08
    b11 = cut("l12")
    cam11 = Cam(x=Track([(a11, -260)]), y=Track([(a11, 60)]), z=Track([(a11, 1.35), (t_its, 1.45)]))
    knock = lambda t: max(0.0, math.sin((t - t_knock) * math.pi / 0.22) ** 2 * math.exp(-1.5 * (t - t_knock))) if t > t_knock else 0.0
    add("knock", a11, t_its, lambda c, lt, t: sets.entryway(c, t, cam11, dict(day=11, knock=knock)), tin=("dip", 0.3),
        cues=[(t_knock, "knock", 1.0)])
    cam11b = Cam(x=Track([(t_its, -260)]), y=Track([(t_its, 120)]), z=Track([(t_its, 1.25), (b11, 1.32, in_out_sine)]))

    def police_mid(c, t):
        k = out_back(prog(t, t_its + 0.1, t_its + 0.45))
        ra = (lerp(12, 150, k), lerp(-6, -30, k))
        pz = live(t, 31, x=230, y=1640, s=1.12, view="front", expr="suspicious", ra=ra)
        pz["hold_r"] = hold_bag
        stick.OFFICER_RIG.draw(c, pz)

    add("police", t_its, b11, lambda c, lt, t: sets.hallway(c, t, cam11b, police_mid), tin=("flash", 0.15),
        cues=[(t_its - 0.32, "scratch", 0.55), (t_its - 0.3, "final_hit", 0.4)])

    # ===== 12  every shop had her on camera (l12) ===============================
    a12, b12 = b11, cut("l13")
    tp = [s("l12"), wi("l12", 7), wi("l12", 9)]
    ts = [w("l12", "fake"), wi("l12", 7) + 0.4, wi("l12", 9) + 0.4]

    @functools.lru_cache(maxsize=3)
    def cctv(kind):
        r = skia.PictureRecorder()
        cv = r.beginRecording(skia.Rect.MakeLTRB(0, 0, W, H))
        cam = Cam(z=Track([(0, 1.0)]))

        def rita(c2):
            la = reach(150, 2000, 1.2, 1, 470, 1180, bend=1)
            pz = stick.pose(x=150, y=2000, s=1.2, view="3q", flip=1, expr="happy", la=la, blink=0.0)
            pz["hold_l"] = hold_bill(w=130, rot=-20, dx=24, dy=-10)
            stick.RITA_RIG.draw(c2, pz)
        sets.counter_scene(cv, 0.0, cam, kind, stick.pose(x=600, y=1420, s=1.05, blink=0.0), rita, gray=True)
        return r.finishRecordingAsPicture()

    def board(c, t):
        cz = 1.0 + 0.05 * prog(t, a12, b12)
        c.save(); c.translate(W / 2, H / 2); c.scale(cz, cz); c.translate(-W / 2, -H / 2)
        sets.corkboard(c, t)
        spots = [(430, 500, -4, "COFFEE CAM"), (650, 930, 5, "BAGEL CAM"), (450, 1370, -3, "BUS CAM")]
        for i, (kind, (px, py, rot, lab)) in enumerate(zip(("coffee", "bagel", "bus"), spots)):
            k = out_back(prog(t, tp[i] - 0.05, tp[i] + 0.35))
            if k <= 0:
                continue

            def drawp(cv, kind=kind):
                cv.save(); cv.scale(560 / W, 560 / W); cv.translate(40, -760)
                cv.drawPicture(cctv(kind)); cv.restore()
                text(cv, "CAM 0%d" % (i + 1), 16, 36, 24, "white", "mono")
            sets.photo(c, px + (1 - k) * 900, py, 680, 400, drawp, rot=rot, label=lab, stamp=prog(t, ts[i], ts[i] + 0.3) * 2)
        c.restore()

    add("board", a12, b12, lambda c, lt, t: board(c, t), tin=("whip", 0.22),
        cues=[(tp[0], "paper_slide", 0.6), (ts[0], "stamp", 0.9), (tp[1], "paper_slide", 0.5), (ts[1], "stamp", 0.8),
              (tp[2], "paper_slide", 0.5), (ts[2], "stamp", 0.8)])

    # ===== 13  You see: Pell's basement printer (l13) ==========================
    a13, b13 = b12, cut("l14")
    t_printer = w("l13", "printer")
    cam13 = Cam(x=Track([(a13, 40), (b13, 0)]), y=Track([(a13, -40), (b13, 30)]), z=Track([(a13, 1.0), (b13, 1.1, in_out_sine)]))

    def basement_mid(c, t):
        sets.bulb(c, 540, 300, t)
        pz = live(t, 21, x=240, y=1640, s=1.05, view="3q", flip=1, expr="grin" if t > t_printer else "smug",
                  la=reach(240, 1640, 1.05, 1, 430, 1110), look=(0.6, 0.3))
        stick.PELL_RIG.draw(c, pz)
        feed = ((t - a13) * 1.4) % 1.0
        sets.printer(c, 640, 1155, 1.0, t, feed=feed)
        n = 3 + int((t - a13) * 1.4)
        sets.money_stack(c, 900, 1150, n=min(n, 12), w=190, rot=4)

    def basement(c, t):
        cam13.push(c, t, 0.9)
        c.drawPicture(sets.basement_plate_pic())
        cam13.pop(c)
        cam13.push(c, t, 1.0)
        basement_mid(c, t)
        bright.lamp(c, 540, 330, 900, 0.9)
        cam13.pop(c)

    add("basement", a13, b13, lambda c, lt, t: basement(c, t), tin=("whipv", 0.3),
        cues=[(a13, "whoosh", 0.6), (a13 + 0.2, "printer", 0.6), (t_printer, "printer", 0.6)])

    # ===== 14  which shops actually check? (l14) ==============================
    a14, b14 = b13, cut("l15")
    items = [("COFFEE", w("l14", "spending")), ("BAGELS", w("l14", "needed")), ("BUS", w("l14", "shops"))]
    t_check = w("l14", "check")

    def pad(c, t):
        cz = 1.0 + 0.04 * prog(t, a14, b14)
        c.save(); c.translate(W / 2, H / 2); c.scale(cz, cz); c.translate(-W / 2, -H / 2)
        sets.notepad(c, t, a14, items)
        text(c, "DO THEY CHECK?", 540, 322, 50, "white", "black", align="center")
        pen = (900, 500)
        for i, (name, ti) in enumerate(items):
            k = prog(t, ti, ti + 0.45)
            if k <= 0:
                continue
            y = 560 + i * 200
            n = max(1, int(len(name) * k))
            text(c, name[:n], 300, y, 92, "#2a3fb8", "black")
            pen = (300 + 62 * n, y - 20)
            if t > t_check + i * 0.12:
                kk = out_back(prog(t, t_check + i * 0.12, t_check + i * 0.12 + 0.3))
                c.save(); c.translate(820, y - 30); c.scale(kk, kk)
                text(c, "?", 0, 34, 130, "#e0413d", "black", align="center")
                c.restore()
        c.save(); c.translate(*pen); c.rotate(30 + 6 * math.sin(t * 20))
        c.drawPath(rrect(-14, -230, 28, 220, 6), fill(PB["mustard"])); c.drawPath(rrect(-14, -230, 28, 220, 6), stroke(INK, 4))
        c.drawPath(poly([(-14, -10), (14, -10), (0, 20)]), fill("#f4d9b0")); c.drawPath(poly([(-14, -10), (14, -10), (0, 20)]), stroke(INK, 3))
        c.drawPath(rrect(-14, -250, 28, 26, 6), fill("#e05a6a"))
        c.restore()
        c.restore()

    add("notepad", a14, b14, lambda c, lt, t: pad(c, t), tin=("whip", 0.22),
        cues=[(items[0][1], "draw", 0.5), (items[1][1], "draw", 0.5), (items[2][1], "draw", 0.5), (t_check, "pop", 0.6)])

    # ===== 15  map: Rita tests them; next day Pell follows (l15 + l16) =========
    a15 = b14
    t_with = w("l16", "with") - 0.1
    route = [sets.SHOPS[k] for k in ("home", "coffee", "bagel", "bus")]
    r_t0, r_t1 = s("l15") + 0.2, e("l15") + 0.1
    p_t0, p_t1 = w("l16", "got"), t_with - 0.15
    t_next = s("l16")

    def along(u):
        u = clamp(u) * 3
        i = min(2, int(u))
        f = in_out_cubic(u - i) if u < 3 else 1.0
        a, b = route[i], route[i + 1]
        return (lerp(a[0], b[0], f), lerp(a[1], b[1], f)), i + (f if u < 3 else 1)

    def path_upto(u):
        pth = skia.Path(); pth.moveTo(*route[0])
        pos, seg = along(u)
        for j in range(1, int(seg) + 1):
            pth.lineTo(*route[j])
        pth.lineTo(*pos)
        return pth

    cam15 = Cam(x=Track([(a15, 0), (t_with, 30)]), y=Track([(a15, -20), (t_with, 20)]), z=Track([(a15, 1.0), (t_with, 1.06)]))

    def map_shot(c, t):
        cam15.push(c, t, 1.0)
        c.drawPicture(sets.map_plate_pic())
        labels = [("HOME", "#e0413d"), ("COFFEE", "#3c8a43"), ("BAGELS", "#f39a3d"), ("BUS", "#2fb3a6")]
        for i, (pt, (lab, col)) in enumerate(zip(route, labels)):
            if GM:
                break
            sets.map_pin(c, pt[0], pt[1], lab, col, k=out_back(prog(t, a15 + i * 0.1, a15 + i * 0.1 + 0.35)))
        ur = prog(t, r_t0, r_t1)
        if ur > 0 and not GM:
            c.drawPath(path_upto(ur), stroke("#e0413d", 12, dash=[24, 16]))
        up = prog(t, p_t0, p_t1)
        if up > 0 and not GM:
            c.drawPath(path_upto(up), stroke(PB["mustard"], 16))
        for j in range(1, 4):
            arr_r = r_t0 + (r_t1 - r_t0) * j / 3
            check_mark(c, route[j][0] + 70, route[j][1] - 150, out_back(prog(t, arr_r, arr_r + 0.25)))
            arr_p = p_t0 + (p_t1 - p_t0) * j / 3
            kk = out_back(prog(t, arr_p, arr_p + 0.3))
            if kk > 0:
                sets.money_stack(c, route[j][0] + 130, route[j][1] - 30, n=5, w=110 * kk)
        if ur > 0 and t < p_t0:
            pos, _ = along(ur)
            sets.face_token(c, pos[0] - 120, pos[1] - 190, stick.RITA_RIG, expr="happy")
        if up > 0:
            pos, _ = along(up)
            sets.face_token(c, pos[0] - 120, pos[1] - 190, stick.PELL_RIG, expr="smug", col=PB["mustard"])
        cam15.pop(c)
        if t > t_next:
            k = out_back(prog(t, t_next, t_next + 0.3))
            c.save(); c.translate(540, 290); c.scale(k, k)
            c.drawPath(rrect(-230, -50, 460, 100, 50), fill(INK))
            text(c, "NEXT DAY", 0, 22, 62, "#ffd84a", "black", align="center")
            c.restore()

    add("map", a15, t_with, lambda c, lt, t: map_shot(c, t), tin=("zoom", 0.25),
        cues=[(a15, "whoosh", 0.5), (r_t0, "draw", 0.5)] + [(r_t0 + (r_t1 - r_t0) * j / 3, "pop", 0.5) for j in (1, 2, 3)]
        + [(t_next, "whoosh", 0.4)] + [(p_t0 + (p_t1 - p_t0) * j / 3, "cash", 0.5) for j in (1, 2, 3)])

    # ===== 16  Pell slaps a whole stack on the counter (end of l16) =============
    a16, b16 = t_with, cut("l17")
    t_stack = w("l16", "stack") - 0.05
    cam16 = Cam(x=Track([(a16, -10)]), z=Track([(a16, 1.04), (t_stack, 1.06), (t_stack + 0.08, 1.14, out_cubic), (b16, 1.15)]),
                shake=lambda t: 0.5 * math.exp(-10 * (t - t_stack)) if t > t_stack else 0)

    def clerk16(t):
        return live(t, 10, x=600, y=1420, s=1.05, view="front", expr="shocked" if t > t_stack else "neutral",
                    la=(-20, 10), ra=(20, -10) if t < t_stack + 0.3 else (130, -30))

    def pell16(c, t):
        k = out_back(prog(t, a16, t_stack), 1.6)
        la = reach(150, 2000, 1.2, 1, lerp(420, 500, k), lerp(1760, 1180, k), bend=1)
        pz = live(t, 21, x=150, y=2000, s=1.2, view="3q", flip=1, expr="grin", look=(0.6, -0.2), la=la)
        pz["hold_l"] = hold_stack
        stick.PELL_RIG.draw(c, pz)

    add("stack", a16, b16, lambda c, lt, t: sets.counter_scene(c, t, cam16, "coffee", clerk16(t), lambda c2: pell16(c2, t)),
        tin=("whip", 0.2), cues=[(a16, "whoosh", 0.5), (t_stack, "slap", 1.0), (t_stack + 0.05, "cash", 0.8)])

    # ===== 17  the smudge? printer low on ink (l17) ============================
    a17 = b16
    t_his = w("l17", "His") - 0.1
    b17 = cut("l18")

    def smudge_zoom(c, t):
        c.drawPaint(skia.Paint(Shader=lin((0, 0), (0, H), ["#ffe39a", "#f7b955"])))
        z = lerp(1.0, 3.4, in_out_cubic(prog(t, a17, t_his - 0.05)))
        c.save(); c.translate(540, 900); c.scale(z, z)
        five_bill(c, 0, 0, w=800, smudge=1.0)
        c.restore()

    add("smudge2", a17, t_his, lambda c, lt, t: smudge_zoom(c, t), tin=("zoom", 0.2), cues=[(a17, "whoosh", 0.4)])
    t_low = w("l17", "low")

    def lowink(c, t):
        c.drawPicture(sets.basement_plate_pic())
        cz = 2.1 + 0.15 * prog(t, t_his, b17)
        c.save(); c.translate(W / 2, H / 2); c.scale(cz, cz); c.translate(-640, -1050)
        sets.printer(c, 640, 1155, 1.0, t, low_ink=1.0 if t > t_low - 0.2 else 0.0, feed=((t - t_his) * 0.8) % 1.0)
        if t > t_low - 0.2:
            on = 1.0 if (t % 0.7) < 0.4 else 0.35
            c.drawPath(rrect(735, 1003, 110, 52, 8), fill("#1d2a24"))
            text(c, "LOW INK", 790, 1038, 22, "#ff5a5a", "black", align="center", a=on)
        c.restore()
        bright.lamp(c, 540, 700, 1100, 0.7)

    add("lowink", t_his, b17, lambda c, lt, t: lowink(c, t), tin=("whip", 0.2),
        cues=[(t_his, "printer", 0.5), (t_low, "beep", 0.8), (t_low + 0.7, "beep", 0.7), (t_low + 1.4, "beep", 0.6)])

    # ===== 18  ending: cuffed outside; tilt up to Pell's window (l18) ==========
    a18 = b17
    t_from = w("l18", "From") - 0.25
    cam18 = Cam(x=Track([(a18, 0), (t_from, 0), (t_from + 1.3, 220, in_out_cubic), (END, 240)]),
                 y=Track([(a18, 640), (t_from, 600), (t_from + 1.3, -1500, in_out_cubic), (END, -1540)]),
                z=Track([(a18, 1.15), (t_from, 1.12), (t_from + 1.3, 1.5), (END, 1.62)]))

    def exterior(c, t):
        cam18.push(c, t, 0.95)
        c.drawPicture(sets.building_plate_pic())
        # Pell in the upstairs window (clipped), waving
        c.save(); c.clipPath(rrect(640, -760, 280, 340, 8), doAntiAlias=True)
        c.drawRect(skia.Rect.MakeLTRB(640, -760, 920, -420), fill("#f6d36b"))
        wave = 30 * math.sin(t * 8)
        pp = live(t, 21, x=780, y=-215, s=0.62, view="front", expr="happy", ra=(150 + wave, 10), la=(-14, 6))
        stick.PELL_RIG.draw(c, pp)
        c.restore()
        c.drawPath(rrect(640, -760, 280, 340, 8), stroke(INK, 6))
        c.drawPath(poly([(780, -760), (780, -420)], False), stroke(INK, 5))
        cam18.pop(c)
        cam18.push(c, t, 1.0)
        sets.police_car(c, 800, 1840, t, 0.9)
        cuff = stick.ik(40, 160, bend=1)
        pr = live(t, 4, x=420, y=1720, s=0.95, view="3q", flip=1, expr="sad", la=stick.ik(48, 150, bend=-1), ra=stick.ik(30, 150, bend=1), tilt=8)
        stick.RITA_RIG.draw(c, pr)
        c.drawPath(circle(420 + 40, 1720 - 205, 18), stroke("#c9d1d8", 6))
        po = live(t, 31, x=250, y=1730, s=1.0, view="3q", flip=1, expr="suspicious", la=reach(250, 1730, 1.0, 1, 380, 1430))
        stick.OFFICER_RIG.draw(c, po)
        cam18.pop(c)

    add("ending", a18, END, lambda c, lt, t: exterior(c, t), tin=("dip", 0.3),
        cues=[(a18, "cuffs", 0.7), (t_from + 0.2, "whoosh", 0.5), (t_from + 1.3, "boing", 0.5)])

    # ------------------------------------------------------------ overlay/audio
    chunks = bright.caption_chunks(T.lines)

    def overlay(c, t):
        if not GM:
            bright.captions(c, t, chunks)

    def post(c, t):
        bright.soft_vignette(c, 0.2)

    story = Story(shots, overlay=overlay, post=post, duration=END)
    story.gm = dict(cam=cam15, a15=a15, t_with=t_with, zoom_in=0.25, whip_out=0.2, route=route,
                    labels=[("HOME", "#e0413d"), ("COFFEE", "#3c8a43"), ("BAGELS", "#f39a3d"), ("BUS", "#2fb3a6")],
                    rita=(r_t0, r_t1), pell=(p_t0, p_t1), timing=T)
    story.audio_plan = dict(
        ambience=[(0, a18, "room", 0), (a4, b4, "street", -6), (a18, END, "street", 0)],
        music=[(0, 0.3), (a4, 0.45), (a6, 0.4), (a8, 0.55), (a10, 0.65), (t_its - 0.05, 0.65), (a13, 0.85), (a15, 0.9),
               (a18, 0.75), (END - 0.6, 0.6), (END, 0.0)],
        silences=[(t_its - 0.05, s("l13") - 0.05)])
    return story


def bright_trim(paint, k):
    from engine.gfx import trim
    return trim(paint, k)
