"""THE LAST FARE - Part 1. Shot list bound to narration word timings (build/last_fare/timing.json)."""
import functools
import math
import os

import skia

from engine import anim, fx, props, rig, ui
from engine.anim import Track, prog, clamp, out_cubic, in_out_cubic, in_out_sine, out_expo, spring, noise
from engine.core import Cam, Shot, Story, Timing, blurred, push_in, static_cam, ROOT
from engine.gfx import W, H, fill, stroke, text, rrect, circle, poly, rect, lin
from . import sets

TIMING = os.path.join(ROOT, "build", "last_fare", "timing.json")
END_HOLD = 3.2


def build():
    T = Timing(TIMING)
    s, e, w = T.s, T.e, T.w

    def cut(lid, lead=0.12):
        return s(lid) - lead

    END = T.duration + END_HOLD
    shots = []

    def add(name, a, b, fn, tin=("cut", 0), cues=None):
        shots.append(Shot(name, a, b, fn, tin, cues))

    # ------------------------------------------------------------ 1 HOOK: cash drop
    t_drop = w("hook1", "dropped") - 0.05
    cam1 = Cam(x=Track([(0, 20), (cut("hook2"), -10, in_out_sine)]), y=Track([(0, -20), (cut("hook2"), 20, in_out_sine)]),
               z=Track([(0, 1.12), (t_drop, 1.17, in_out_sine), (t_drop + 0.5, 1.24, out_cubic), (cut("hook2"), 1.28)]),
               shake=lambda t: 0.5 * math.exp(-8 * max(0, t - t_drop - 0.42)) if t > t_drop + 0.42 else 0)

    def pass_reach(t):
        return 0.7 * clamp((t - t_drop + 0.9) / 0.5) * (1 - clamp((t - t_drop - 0.3) / 0.6))

    add("cash_drop", 0, cut("hook2"), lambda c, lt, t: sets.cab_side_set(c, t, cam1, dict(drop_t=t_drop, pass_lean=pass_reach)),
        cues=[(0.0, "rain_car", 0.0), (t_drop + 0.42, "thud", 0.9), (t_drop + 0.42, "boom", 0.5)])

    # ------------------------------------------------------------ 2 mirror snap
    a2 = cut("hook2")
    cam2 = Cam(z=Track([(a2, 0.95), (a2 + 0.35, 1.2, out_expo), (cut("rules"), 1.27, in_out_sine)]), y=Track([(a2, -110)]))
    add("mirror_snap", a2, cut("rules"), lambda c, lt, t: sets.mirror_set(c, t, cam2, dict(
        tilt=lambda t: -6 * out_cubic(prog(t, a2 + 0.5, a2 + 1.8)), shadow=lambda t: 1.0)),
        tin=("flash", 0.12), cues=[(a2, "whoosh", 0.7), (a2 + 0.15, "sub", 0.7)])

    # ------------------------------------------------------------ 3 map + rules
    a3 = cut("rules")
    t_400, t_addr, t_phone, t_stop = w("rules", "400"), w("rules", "one"), w("rules", "phones"), w("rules", "stops")
    cam3 = Cam(z=Track([(a3, 1.0), (cut("rent"), 1.08)]), y=Track([(a3, 0), (cut("rent"), -40)]), r=Track([(a3, -1.5), (cut("rent"), 1.0)]))

    def map_fn(c, lt, t):
        sets.map_set(c, t, cam3, dict(route=lambda t: out_cubic(prog(t, t_400 - 0.2, t_400 + 1.6)),
                                      dest=lambda t: prog(t, t_addr, t_addr + 0.3), car=True))
        sets.rules_card(c, t, [(t_400, "400 MILES", "road"), (t_addr, "1 ADDRESS", "pin"), (t_phone, "NO PHONES", "x"), (t_stop, "NO STOPS", "x")])

    add("map", a3, cut("rent"), map_fn, tin=("whip", 0.3),
        cues=[(a3, "whoosh", 0.8), (t_400, "click", 0.8), (t_400, "draw", 0.4), (t_addr, "click", 0.8), (t_phone, "click", 0.8), (t_stop, "click", 0.8)])

    # ------------------------------------------------------------ 4 hallway rent
    a4 = cut("rent")
    cam4 = Cam(x=Track([(a4, -560), (a4 + 1.8, 20, in_out_sine), (cut("fix"), 40, in_out_sine)]),
               z=Track([(a4, 1.3), (a4 + 1.8, 1.32), (cut("fix"), 1.45, in_out_sine)]), y=Track([(a4, 60), (cut("fix"), 30)]))
    t_late = w("rent", "late")

    def hall_fn(c, lt, t):
        sets.hall_set(c, t, cam4, dict(walk_end=1.7, t0=a4))
        ui.stamp(c, t, t_late, "3 MONTHS LATE", 540, 1190, size=58, rot=-6)

    add("hallway", a4, cut("fix"), hall_fn, tin=("dip", 0.3),
        cues=[(a4 + 0.1, "steps", 0.6), (a4, "hum", 0.3), (t_late, "stamp", 0.9)])

    # ------------------------------------------------------------ 5 fix everything (bars)
    a5 = cut("fix")
    cam5 = Cam(x=Track([(a5, -120), (cut("phone"), -150)]), y=Track([(a5, 40), (cut("phone"), 20)]), z=Track([(a5, 1.5), (cut("phone"), 1.6)]))

    def fix_fn(c, lt, t):
        blurred(c, lambda c: sets.cab_side_set(c, t, cam5, dict(drop_t=-10, drv=lambda t: dict(look=(0.6, 0.8), head_tilt=8, expr="thinking"))), 9, 0.45)
        ui.compare_bars(c, t, a5 + 0.2, [("RENT OWED", 4200, 50000, "#e8384f", "$4,200"),
                                          ("THIS ONE FARE", 50000, 50000, "#45e07a", "$50,000")], y=720)

    add("fix", a5, cut("phone"), fix_fn, tin=("fade", 0.25), cues=[(a5 + 0.2, "riser", 0.4), (a5 + 0.55, "cash", 0.6)])

    # ------------------------------------------------------------ 6 phone -> radio
    a6 = cut("phone")
    t_sw, t_radio = w("phone", "switch"), w("phone", "radio")
    cam6 = Cam(x=Track([(a6, -180), (t_radio - 0.5, -180), (t_radio + 0.1, 1100, in_out_cubic), (cut("nobody"), 1140)]),
               z=Track([(a6, 1.0), (t_radio - 0.5, 1.12), (t_radio + 0.1, 1.05), (cut("nobody"), 1.15)]), y=Track([(a6, -20)]))

    def hand_fn(t):
        if t < t_radio - 0.3:
            k = out_cubic(prog(t, a6, t_sw + 0.1))
            back = prog(t, t_sw + 0.8, t_sw + 1.3)
            return (360 + 260 * back, 1040 + 240 * (1 - k) + 400 * back, 1 - back)
        k = out_cubic(prog(t, t_radio - 0.1, t_radio + 0.3))
        return (1700, 1060 + 300 * (1 - k), k)

    add("phone_radio", a6, cut("nobody"), lambda c, lt, t: sets.dash_set(c, t, cam6, dict(
        phone_on=lambda t: 1 - prog(t, t_sw + 0.45, t_sw + 0.6), radio_on=lambda t: 1 - prog(t, t_radio + 0.5, t_radio + 0.58),
        hand=hand_fn, knob=lambda t: -60 * out_cubic(prog(t, t_radio + 0.2, t_radio + 0.5)))),
        tin=("whip", 0.28), cues=[(a6, "whoosh", 0.6), (t_sw + 0.45, "phone_off", 0.8), (t_radio + 0.3, "knob", 0.9), (t_radio + 0.5, "static_cut", 0.7)])

    # ------------------------------------------------------------ 7 overhead: nobody knows
    a7 = cut("nobody")
    cam7 = Cam(z=Track([(a7, 1.9), (cut("stat1") + 0.5, 0.95, in_out_sine)]), y=Track([(a7, 300), (cut("stat1") + 0.5, 0, in_out_sine)]),
               x=Track([(a7, 70)]))
    gps = lambda t: 1 - prog(t, w("nobody", "knows"), w("nobody", "knows") + 0.8)
    ov = lambda c, t: sets.overhead_set(c, t, cam7, dict(gps=gps))
    add("overhead", a7, cut("stat1"), lambda c, lt, t: ov(c, t), tin=("dip", 0.25), cues=[(a7, "drone_low", 0.5), (w("nobody", "knows"), "blip_down", 0.6)])

    # ------------------------------------------------------------ 8 stat card: taxi drivers
    a8 = cut("stat1")
    t_mur = w("stat1", "murdered")

    def stat1_fn(c, lt, t):
        blurred(c, lambda c: ov(c, t), 12, 0.5)
        ui.fact_card(c, t, a8 + 0.15, cut("mirror") - 0.25, "ON-THE-JOB\nHOMICIDE RISK", ["Taxi & for-hire drivers", "vs. all U.S. workers"],
                     big_count=(t_mur, 1.4, 1, 21, "", "x-33x"), big_sub="HIGHER", source="Source: OSHA fact sheet, 2010 (1998-2007 data)",
                     stamp_txt="DANGER", stamp_t=w("stat1", "20") + 0.1, accent="#c8283c", h=780)

    add("stat_taxi", a8, cut("mirror"), stat1_fn, cues=[(a8 + 0.15, "paper", 0.8), (t_mur, "tick_count", 0.5), (w("stat1", "20") + 0.1, "stamp", 0.9)])

    # ------------------------------------------------------------ 9 mirror: hasn't blinked
    a9 = cut("mirror")
    cam9 = Cam(z=Track([(a9, 1.2), (cut("thump"), 1.36, in_out_sine)]), y=Track([(a9, -110), (cut("thump"), -150)]))
    add("mirror_stare", a9, cut("thump"), lambda c, lt, t: sets.mirror_set(c, t, cam9, dict(shadow=lambda t: 0.5, noblink=True, sweep=True)),
        cues=[(a9, "tick", 0.55)])

    # ------------------------------------------------------------ 10 trunk thump (rear)
    a10 = cut("thump")
    t_th = w("thump", "thumps")
    jolt = lambda t: math.exp(-9 * (t - t_th)) * abs(math.sin((t - t_th) * 30)) if t >= t_th else 0.0
    cam10 = Cam(z=Track([(a10, 1.0), (t_th, 1.06), (t_th + 0.15, 1.2, out_expo), (cut("luggage"), 1.26)]), y=Track([(a10, 100), (cut("luggage"), 260)]),
                shake=lambda t: 1.0 * math.exp(-5 * (t - t_th)) if t >= t_th else 0.0)
    add("trunk", a10, cut("luggage"), lambda c, lt, t: sets.rear_set(c, t, cam10, dict(jolt=jolt)),
        tin=("cut", 0), cues=[(a10, "road", 0.5), (t_th, "trunk_thump", 1.0), (t_th, "music_cut", 1.0)])

    # ------------------------------------------------------------ 11 luggage (passenger shrug)
    a11 = cut("luggage")
    cam11 = Cam(x=Track([(a11, 250), (cut("nobags"), 270)]), y=Track([(a11, 60), (cut("nobags"), 40)]), z=Track([(a11, 1.55), (cut("nobags"), 1.65)]))
    shrug = lambda t: dict(la=(60 - 50 * math.sin(math.pi * prog(t, a11 + 0.2, a11 + 1.1)), -80), head_tilt=-10 * math.sin(math.pi * prog(t, a11 + 0.2, a11 + 1.1)))
    add("luggage", a11, cut("nobags"), lambda c, lt, t: sets.cab_side_set(c, t, cam11, dict(drop_t=-10, pass_pose=shrug, pass_dark=0.3)),
        cues=[(a11, "rain_car", 0.0)])

    # ------------------------------------------------------------ 12 flashback: no bags
    a12 = cut("nobags")
    cam12 = Cam(z=Track([(a12, 1.3), (cut("irs"), 1.4)]), x=Track([(a12, 60), (cut("irs"), 100)]), y=Track([(a12, 330)]))
    gray = skia.ColorFilters.Matrix([0.3, 0.55, 0.15, 0, 0.02,
                                     0.3, 0.55, 0.15, 0, 0.04,
                                     0.3, 0.55, 0.15, 0, 0.05,
                                     0, 0, 0, 1, 0])

    def fb_fn(c, lt, t):
        c.saveLayer(None, skia.Paint(ColorFilter=gray))
        sets.curb_set(c, t, cam12, {})
        c.restore()
        fx.scanlines(c, 0.12)
        z = cam12.z(t)
        k = w("nobags", "nothing")
        # hands positions under camera transform
        cam12.push(c, t, 1.0)
        for hx in (720 - 130, 720 + 130):
            ui.circle_mark(c, t, k, hx, 1700 - 182 * 1.25 + 20, 90, 90)
        cam12.pop(c)
        ui.name_tag(c, t, a12 + 0.1, "FLASHBACK  2:04 AM", "NO BAGS", 60, 330, col="red")

    add("flashback", a12, cut("irs"), fb_fn, tin=("flash", 0.18), cues=[(a12, "rewind", 0.8), (w("nobags", "nothing"), "shutter", 0.8)])

    # ------------------------------------------------------------ 13 IRS card
    a13 = cut("irs")
    cam13 = static_cam(1.0)
    t15 = w("irs", "15")

    def irs_fn(c, lt, t):
        blurred(c, lambda c: sets.cab_side_set(c, t, cam13, dict(drop_t=a1_drop_static())), 12, 0.5)
        ui.fact_card(c, t, a13 + 0.2, cut("promise") - 0.25, "FORM 8300", ["Cash over $10,000", "received by a business", "must be reported to the IRS"],
                     big_count=[(w("irs", "$10,000"), 1.0, 0, 10000, "$", "+"), (t15 - 0.3, 0.8, 0, 15, "", " DAYS")], big_sub="CASH LIMIT" if t < t15 - 0.3 else "FILING DEADLINE", source="Source: IRS.gov - Form 8300 instructions",
                     stamp_txt="REQUIRED", stamp_t=w("irs", "IRS"), accent="#1e6b5c", h=800)

    def a1_drop_static():
        return -10

    add("irs", a13, cut("promise"), irs_fn, tin=("whip", 0.28),
        cues=[(a13, "whoosh", 0.6), (a13 + 0.2, "paper", 0.8), (t15 - 0.3, "tick_count", 0.5), (w("irs", "IRS"), "stamp", 0.9)])

    # ------------------------------------------------------------ 14 promise: glove pushes card away
    a14 = cut("promise")
    cam14 = Cam(z=Track([(a14, 1.4), (cut("stateline"), 1.5)]), x=Track([(a14, 120)]), y=Track([(a14, 260)]))
    t_pw = w("promise", "paperwork") - 0.25

    def promise_fn(c, lt, t):
        blurred(c, lambda c: sets.cab_side_set(c, t, cam14, dict(drop_t=-10)), 10, 0.45)
        k = in_out_cubic(prog(t, t_pw, t_pw + 0.55))
        cx, cy = 540 - k * 900, 820 + k * 60
        c.save(); c.translate(cx, cy); c.rotate(-4 - k * 30)
        ui.paper_card(c, -260, -170, 520, 340)
        text(c, "FORM 8300", -220, -90, 60, "#141a1c", "black")
        for i in range(4):
            c.drawPath(poly([(-220, -40 + i * 40), (200 - i * 50, -40 + i * 40)], False), stroke("#9a9282", 10))
        c.restore()
        ui.stamp(c, t, w("promise", "no") - 0.05, "NO PAPERWORK", 560, 1130, size=58, rot=6)
        # gloved hand slides in
        hk = out_cubic(prog(t, t_pw - 0.6, t_pw))
        hx = 1300 - hk * 600 - k * 700
        if hx < 1400:
            c.save(); c.translate(hx, 860)
            sets.limb(c, [(600, -80), (120, -20), (0, 0)], 120, "#4b5457")
            sets.shape(c, sets.oval(-10, 0, 80, 66), "#15181a")
            c.restore()

    add("promise", a14, cut("stateline"), promise_fn, tin=("fade", 0.2),
        cues=[(t_pw, "paper_slide", 0.9), (w("promise", "no") - 0.05, "stamp", 0.8)])

    # ------------------------------------------------------------ 15 state line (side tracking)
    a15 = cut("stateline")
    t_cross = w("stateline", "cross") + 0.25
    cam15 = Cam(x=Track([(a15, -40), (cut("gas"), 40)]), y=Track([(a15, 420)]), z=Track([(a15, 1.25), (cut("gas"), 1.18)]))

    def state_fn(c, lt, t):
        sets.road_side_set(c, t, cam15, dict(sign_t=t_cross))
        # mini map inset
        k = prog(t, a15, cut("gas"))
        c.drawPath(rrect(660, 300, 370, 230, 20), fill("#081014", 0.85))
        c.drawPath(poly([(680, 470), (1010, 360)], False), stroke("#e8eef0", 3, 0.6, dash=(12, 8)))
        c.drawPath(poly([(700, 500), (980, 330)], False), stroke("#ffb347", 6))
        px, py = 700 + 280 * k, 500 - 170 * k
        c.drawPath(circle(px, py, 12), fill("#ffb347"))
        crossed = t > t_cross
        text(c, "STATE LINE" if not crossed else "CROSSED", 690, 336, 20, "#ff3d7f" if crossed else "#9fb3b5", "mono", track=0.1)

    add("state_line", a15, cut("gas"), state_fn, tin=("whip", 0.3), cues=[(a15, "whoosh", 0.6), (a15, "road", 0.6), (t_cross - 0.3, "pass_by", 0.8), (t_cross, "click", 0.6)])

    # ------------------------------------------------------------ 16 gas station POV
    a16 = cut("gas")
    t_cr = w("gas", "police")
    cam16 = Cam(z=Track([(a16, 1.05), (cut("keep1"), 1.2)]), x=Track([(a16, 0), (cut("keep1"), 90)]), y=Track([(a16, -40), (cut("keep1"), -90)]))

    def gas_fn(c, lt, t):
        sets.windshield_set(c, t, cam16, dict(station=lambda t: 0.35 + 0.6 * prog(t, a16, cut("keep1") + 0.6), fuel=lambda t: 0.06,
                                              warn=True, police_lights=0.0))
        n = ui.count(t, a16 + 0.1, 1.0, 40, 12)
        k = clamp((t - a16) * 4)
        c.drawPath(rrect(60, 330, 300, 140, 20), fill("#081014", 0.85 * k))
        text(c, "FUEL LEFT", 84, 372, 20, "#9fb3b5", "mono", a=k, track=0.1)
        text(c, f"{int(n)} MI", 84, 446, 64, "#e8384f", "black", a=k)
        if t > t_cr:
            ui.label_pill(c, "POLICE CRUISER", 760, 640, a=clamp((t - t_cr) * 5), bg="#16223a", size=30)

    add("gas", a16, cut("keep1"), gas_fn, tin=("cut", 0), cues=[(a16, "fuel_chime", 0.7), (a16, "road", 0.5), (t_cr, "radio_chatter", 0.4)])

    # ------------------------------------------------------------ 17 keep driving (lean in)
    a17 = cut("keep1")
    t_lean = w("keep1", "leans")
    t_kd = s("keep2")
    cam17 = Cam(x=Track([(a17, 200), (t_kd, 140), (cut("radio"), 120)]), y=Track([(a17, 0), (t_kd, -40), (cut("radio"), -30)]),
                z=Track([(a17, 1.25), (t_kd - 0.1, 1.45, in_out_sine), (t_kd + 0.25, 1.75, out_expo), (cut("radio"), 1.8)]))
    lean = lambda t: out_cubic(prog(t, t_lean, t_lean + 0.9))
    passing = lambda c, t: (sets.light_sweep(c, t, 1.4, 0.35, "#e9fff8"), props.siren_wash(c, t, 0.0))

    def station_sweep(c, t):
        k = prog(t, a17, a17 + 2.2)
        if 0 < k < 1:
            x = W + 300 - k * 1800
            c.drawPath(rect(x, 450, 420, 650), fill("#e9fff8", 0.45 * math.sin(k * math.pi), blur=60, blend=skia.BlendMode.kPlus))

    add("keep_driving", a17, cut("radio"), lambda c, lt, t: sets.cab_side_set(c, t, cam17, dict(
        drop_t=-10, pass_lean=lean, pass_shadow=0.95, pass_dark=0.25, pass_light=lambda t: 0.25 * lean(t), ext_sweep=station_sweep,
        drv=lambda t: dict(look=(-0.2, 0), expr="worried" if t > t_kd else "focused"))),
        tin=("cut", 0), cues=[(t_lean, "leather", 0.7), (t_kd - 0.05, "sub", 0.9), (t_kd, "heartbeat", 0.8)])

    # ------------------------------------------------------------ 18 radio crackles + BOLO
    a18 = cut("radio")
    t_pol = w("radio", "police")
    t_plate = w("radio", "plate") - 0.3
    cam18 = Cam(x=Track([(a18, 1140), (t_pol, 1100)]), y=Track([(a18, -20), (t_pol, -120, in_out_cubic)]),
                z=Track([(a18, 1.4), (a18 + 0.3, 1.2, out_expo), (cut("kidnap"), 1.26)]),
                shake=lambda t: 0.4 * math.exp(-6 * (t - a18 - 0.4)) if t > a18 + 0.4 else 0)

    def radio_fn(c, lt, t):
        on = 0.0
        if t > a18 + 0.4:
            on = anim.flicker(t, 5, rate=14, drop=0.3) if t < a18 + 1.4 else 1.0
        sets.dash_set(c, t, cam18, dict(phone_on=lambda t: 0.0, radio_on=lambda t: on, radio_col="#ff4a5a",
                                        radio_text="ALERT  BOLO"))
        ui.alert_bar(c, t, t_pol, 470, "TAXI SOUGHT", "DRIVER WANTED  -  PLATE 7KX-418",
                     "POLICE ASK DRIVERS TO REPORT A YELLOW CAB  -  DO NOT APPROACH  -  CALL 911  -  ")
        if t > t_plate:
            px = 90 + ui.text_w("DRIVER WANTED  -  ", "xbold", 30) + ui.text_w("PLATE 7KX-418", "xbold", 30) / 2
            ui.circle_mark(c, t, t_plate, px, 567, 150, 40, col="#ffcf40", w=6)

    add("radio_bolo", a18, cut("kidnap"), radio_fn, tin=("cut", 0),
        cues=[(a18 + 0.4, "static", 0.9), (t_pol, "alert", 0.8), (t_pol, "boom", 0.7), (t_plate, "shutter", 0.6)])

    # ------------------------------------------------------------ 19 kidnap: driver close-up
    a19 = cut("kidnap")
    t_kn = w("kidnap", "kidnapped")
    cam19 = Cam(z=Track([(a19, 1.0), (cut("federal"), 1.15, in_out_sine)]), y=Track([(a19, -200), (cut("federal"), -260)]),
                shake=lambda t: 0.6 * math.exp(-6 * (t - t_kn - 0.8)) if t > t_kn + 0.8 else 0.05)
    dclose = lambda c, t: sets.driver_close_set(c, t, cam19, dict(pale=lambda t: clamp(prog(t, a19, t_kn + 0.5) * 0.9),
                                                                  sweat=lambda t: prog(t, t_kn, t_kn + 0.6), shake=0.3, expr="scared",
                                                                  siren=lambda t: 0.0))
    add("kidnap", a19, cut("federal"), lambda c, lt, t: dclose(c, t), tin=("flash", 0.12),
        cues=[(a19, "sub", 0.8), (t_kn + 0.8, "trunk_thump", 0.9), (a19, "heartbeat", 0.7)])

    # ------------------------------------------------------------ 20 federal card
    a20 = cut("federal")

    def fed_fn(c, lt, t):
        blurred(c, lambda c: dclose(c, t), 12, 0.55)
        ui.fact_card(c, t, a20 + 0.15, cut("smile1") - 0.25, "KIDNAPPING", ["Across state lines", "= a federal case", "18 U.S.C. 1201(a)"],
                     big="LIFE", big_sub="MAXIMUM SENTENCE", source="Source: 18 U.S.C. 1201 (Cornell LII / DOJ)",
                     stamp_txt="FEDERAL CRIME", stamp_t=w("federal", "federal"), accent="#c8283c", h=800)

    add("federal", a20, cut("smile1"), fed_fn, cues=[(a20 + 0.15, "paper", 0.8), (w("federal", "federal"), "stamp", 1.0), (w("federal", "life"), "boom", 0.8)])

    # ------------------------------------------------------------ 21 smile reveal
    a21 = cut("smile1")
    t_fin = w("smile1", "finally")
    t_sm = w("smile1", "smiles")
    cam21 = Cam(z=Track([(a21, 1.2), (s("smile2"), 1.4, in_out_sine), (cut("exit"), 1.6, in_out_sine)]), y=Track([(a21, -110), (cut("exit"), -200)]))
    add("smile", a21, cut("exit"), lambda c, lt, t: sets.mirror_set(c, t, cam21, dict(
        shadow=lambda t: 1 - out_cubic(prog(t, t_fin - 0.2, t_fin + 0.6)), smile=lambda t: prog(t, t_sm, t_sm + 0.4) * 0.8,
        noblink=True, sweep=True, face_light=lambda t: 0.25 * prog(t, t_fin, t_fin + 0.5), expr="smirk")),
        tin=("dip", 0.25), cues=[(t_fin - 0.2, "riser", 0.6), (s("smile2"), "sub", 0.8), (s("smile2"), "drone_high", 0.6)])

    # ------------------------------------------------------------ 22 exit sign
    a22 = cut("exit")
    cam22 = Cam(z=Track([(a22, 1.0), (cut("drive"), 1.08)]))

    def exit_fn(c, lt, t):
        sets.rear_set(c, t, cam22, dict(sign=lambda t: 0.35 + 0.75 * prog(t, a22, cut("drive") + 0.2)))
        k = clamp((t - a22 - 0.3) * 4)
        d = ui.count(t, a22 + 0.3, cut("drive") - a22, 1.0, 0.7, fn=lambda x: x)
        c.drawPath(rrect(60, 330, 340, 140, 20), fill("#081014", 0.85 * k))
        text(c, "POLICE STATION", 84, 372, 20, "#9fb3b5", "mono", a=k, track=0.1)
        text(c, f"{d:.1f} MI", 84, 446, 64, "#45e07a", "black", a=k)

    add("exit_sign", a22, cut("drive"), exit_fn, tin=("whip", 0.3), cues=[(a22, "whoosh", 0.6), (a22, "road", 0.5), (a22 + 0.3, "tick", 0.6)])

    # ------------------------------------------------------------ 23 split: drive vs stop
    a23 = cut("drive")
    t_stopline = s("stop")
    camA = Cam(z=Track([(a23, 0.78), (cut("ask"), 0.84)]), y=Track([(a23, 420)]))
    camB = Cam(z=Track([(a23, 1.9), (cut("ask"), 2.1)]), y=Track([(a23, 560)]),
               shake=lambda t: 0.25 * max(0, math.sin(t * 3.1)) ** 12)

    def split_fn(c, lt, t):
        k = out_cubic(prog(t, t_stopline - 0.1, t_stopline + 0.5))
        mid = 960 - 260 * k
        top_h = mid
        c.save(); c.clipRect(skia.Rect.MakeLTRB(0, 0, W, top_h))
        c.translate(0, top_h / 2 - 960)
        sets.rear_set(c, t, camA, dict(dawn=0.9))
        c.restore()
        c.save(); c.clipRect(skia.Rect.MakeLTRB(0, top_h, W, H))
        c.translate(0, top_h + (H - top_h) / 2 - 960)
        sets.rear_set(c, t, camB, dict(siren=lambda t: 0.55, jolt=lambda t: max(0, math.sin(t * 3.1)) ** 12))
        c.restore()
        c.drawPath(poly([(0, top_h), (W, top_h)], False), stroke("white", 8))
        ka = clamp((t - a23) * 4)
        ui.label_pill(c, "FINISH THE DRIVE", W / 2, 360 + 0, a=ka, bg="#1e6b5c", size=40)
        cv = ui.count(t, w("drive", "$50K"), 1.0, 0, 50000)
        if t > w("drive", "$50K"):
            text(c, ui.fmt_num(cv, "+$"), W / 2, top_h - 60, 90, "#45e07a", "black", align="center", shadow_a=0.8)
        kb = clamp((t - t_stopline) * 4)
        ui.label_pill(c, "PULL IN", W / 2, top_h + 110, a=kb, bg="#c8283c", size=40)
        if t > w("stop", "unreported"):
            ui.stamp(c, t, w("stop", "unreported"), "UNREPORTED CASH", W / 2, top_h + 260, size=46, rot=-5)

    add("split", a23, cut("ask"), split_fn, tin=("dip", 0.25),
        cues=[(a23, "drone_high", 0.4), (t_stopline, "siren", 0.4), (t_stopline, "whoosh", 0.5), (w("stop", "unreported"), "stamp", 0.8)])

    # ------------------------------------------------------------ 24 choice
    a24 = cut("ask")
    cam24 = Cam(z=Track([(a24, 1.35), (a24 + 3, 1.05, in_out_sine), (END, 1.0)]), y=Track([(a24, 260), (a24 + 3, 120, in_out_sine)]))
    t_cards = w("ask", "finish")

    def choice_fn(c, lt, t):
        sets.overhead_set(c, t, cam24, dict(fork=True))
        fx.darken(c, 0.35 * clamp((t - t_cards) * 2))
        ui.section_title(c, t, a24 + 0.1, END + 5, "WHAT DO YOU DO?", y=980, size=84)
        ui.decision_cards(c, t, t_cards, dict(label="DRIVE", sub="FINISH THE RIDE\nKEEP THE $50K", col="#1fa596", icon="wheel"),
                          dict(label="STOP", sub="PULL INTO\nTHE STATION", col="#e8385f", icon="badge"), y=1090)
        if t > s("cta"):
            ui.label_pill(c, "COMMENT  DRIVE  OR  STOP", W / 2, 1650, a=clamp((t - s("cta")) * 4), bg="#ff3d7f", size=34)

    add("choice", a24, END, choice_fn, tin=("zoom", 0.4),
        cues=[(a24, "whoosh", 0.7), (t_cards, "pop", 0.8), (t_cards + 0.18, "pop", 0.8), (s("cta"), "click", 0.8), (END - 2.2, "final_hit", 0.9)])

    # ------------------------------------------------------------ overlay: HUD + captions + tags
    chunks = ui.build_caption_chunks(T.lines)
    risk_keys = [(0, 0), (w("mirror", "blinked"), 8), (t_th, 22), (w("nobags", "nothing"), 30), (t_cross, 41),
                 (t_kd, 58), (t_pol, 72), (t_kn, 80), (t_sm, 94)]
    miles_keys = [(0, 0), (t_400, 0), (t_th - 0.4, 140), (t_cross, 210), (a22, 268)]
    fare_t = w("hook1", "$50,000")

    def step_val(keys, t, dur=0.6):
        v = keys[0][1]
        for i in range(1, len(keys)):
            tk, vk = keys[i]
            if t >= tk:
                v = keys[i - 1][1] + (vk - keys[i - 1][1]) * out_cubic(prog(t, tk, tk + dur))
                if t >= tk + dur:
                    v = vk
        return v

    def flash_of(keys):
        return lambda t: max([math.exp(-3 * (t - tk)) for tk, _ in keys[1:] if t >= tk] + [0]) * (1 if t > 0.5 else 0)

    hud = ui.HUD([
        ("FARE", lambda t: ui.fmt_num(ui.count(t, fare_t, 1.2, 0, 50000), "$"), "#45e07a", lambda t: math.exp(-3 * (t - fare_t)) if t > fare_t else 0),
        ("MILES / 400", lambda t: f"{int(step_val(miles_keys, t, 1.0))}", "white", flash_of(miles_keys)),
        ("RISK", lambda t: f"{int(step_val(risk_keys, t))}%", "#ff3d7f", flash_of(risk_keys)),
    ])

    def overlay(c, t):
        hud_a = clamp((t - 0.4) * 3) * (1 - prog(t, a24, a24 + 0.4))
        if a12 <= t < a13:
            hud_a *= 0.0
        hud.draw(c, t, hud_a)
        ui.fiction_tag(c, clamp((t - 0.4) * 3))
        cy = ui.CAPTION_Y if t < a24 else 1820
        ui.captions(c, t, chunks, y=cy)

    def post(c, t):
        fx.vignette(c, 0.55)
        fx.grain(c, t, 0.07)

    story = Story(shots, overlay=overlay, duration=END, post=post)
    inside, out, hall = "rain_car", "rain_out", "hall"
    amb = [(0, a3, inside, 0), (a3, a4, inside, -8), (a4, a5, hall, -2), (a5, a7, inside, 0), (a7, a9, "road", 0), (a7, a9, out, -4),
           (a9, a10, inside, 0), (a10, a11, "road", 0), (a10, a11, out, -3), (a11, a12, inside, 0), (a12, a13, out, -6),
           (a13, a15, inside, -2), (a15, a17, "road", 0), (a15, a17, out, -3), (a17, a19, inside, 0), (a19, a22, inside, -1),
           (a22, END, "road", 0), (a22, END, out, -3)]
    music = [(0, 0.15), (a3, 0.3), (a7, 0.35), (a9, 0.45), (t_th - 0.05, 0.5), (a13, 0.45), (a15, 0.55), (a17, 0.65), (a18, 0.82),
             (a19, 0.88), (a21, 0.5), (a22, 0.72), (a23, 0.85), (a24, 0.6), (END - 2.2, 0.5), (END, 0.0)]
    silences = [(t_th, t_th + 1.3), (s("keep2") - 0.05, e("keep2") + 0.45)]
    story.audio_plan = dict(ambience=amb, music=music, silences=silences)
    return story
