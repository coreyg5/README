"""THE LAST FARE - Part 1 (v2). Shot list bound to narration word timings (build/last_fare/timing.json).

Story spine (setup -> payoff):
  he loads the trunk while you wait (load)  ->  the bag moves (thump/kick)  ->  news: driver forced a man into the trunk
  a witness in a window (load, background)  ->  "from there... it looked like you" (witness)
  you switch the radio off (phone)          ->  you secretly switch it back on (sneak) -> the news (news)
  he overpays (hook)                        ->  "Now you know why I paid so much" (smile)
"""
import math
import os

import skia

from engine import anim, fx, props, rig, ui
from engine.anim import Track, prog, clamp, out_cubic, out_back, in_out_cubic, in_out_sine, out_expo, spring, noise
from engine.camera import Take
from engine.core import Cam, Shot, Story, Timing, blurred, static_cam, ROOT
from engine.gfx import W, H, fill, stroke, text, rrect, circle, poly, rect, lin
from . import sets

TIMING = os.path.join(ROOT, "build", "last_fare", "timing.json")
END_HOLD = 3.2

GRAY = skia.ColorFilters.Matrix([0.3, 0.55, 0.15, 0, 0.02,
                                 0.3, 0.55, 0.15, 0, 0.04,
                                 0.3, 0.55, 0.15, 0, 0.05,
                                 0, 0, 0, 1, 0])


def flashback(c, draw):
    c.saveLayer(None, skia.Paint(ColorFilter=GRAY))
    draw(c)
    c.restore()
    fx.scanlines(c, 0.12)


def build():
    T = Timing(TIMING)
    s, e, w = T.s, T.e, T.w

    def cut(lid, lead=0.12):
        return s(lid) - lead

    END = T.duration + END_HOLD
    shots = []

    def add(name, a, b, fn, tin=("cut", 0), cues=None):
        shots.append(Shot(name, a, b, fn, tin, cues))

    # ================================================================== HOOK
    # 1 cash drop ------------------------------------------------------------
    t_drop = w("hook1", "dropped") - 0.05
    cam1 = Take(0, dict(x=-40, y=40, z=1.12), beats=[
        (w("hook1", "stranger"), dict(x=170, y=-30, z=1.55), 0.8),       # push in on the stranger
        (w("hook1", "$50"), dict(x=20, y=250, z=1.5), 0.6),               # follow the cash down to the seat
        (w("hook1", "passenger"), dict(x=0, y=120, z=1.22), 0.9)],       # pull back: you + him + the money
                shake=lambda t: 0.5 * math.exp(-8 * max(0, t - t_drop - 0.42)) if t > t_drop + 0.42 else 0)
    reach = lambda t: 0.7 * clamp((t - t_drop + 0.9) / 0.5) * (1 - clamp((t - t_drop - 0.3) / 0.6))
    add("cash_drop", 0, cut("load"), lambda c, lt, t: sets.cab_side_set(c, t, cam1, dict(drop_t=t_drop, pass_lean=reach)),
        cues=[(t_drop + 0.42, "thud", 0.9), (t_drop + 0.42, "boom", 0.5)])

    # 2 loading the trunk at the curb (witness window visible, unremarked) ----
    a2 = cut("load")
    t_heavy = w("load", "heavy")
    t_slam = w("load", "trunk") + 0.15
    cam2 = Take(a2, dict(x=-120, y=250, z=1.15), beats=[
        (w("load", "loaded"), dict(x=-150, y=330, z=1.38), 0.8),         # push in on the bag
        (t_slam, dict(x=-60, y=230, z=1.2), 0.9)],                       # pull back on the slam: the window is in
                shake=lambda t: 0.6 * math.exp(-9 * (t - t_slam)) if t > t_slam else 0)
    lift2 = lambda t: prog(t, a2 + 0.2, t_slam - 0.35)
    lid2 = lambda t: 1.0 if t < t_slam - 0.15 else 1 - out_cubic(prog(t, t_slam - 0.15, t_slam))
    load_draw = lambda c, t, cam, **kw: sets.curb_load_set(c, t, cam, dict(lift=lift2, lid=lid2, **kw))
    add("load_trunk", a2, cut("hook2"), lambda c, lt, t: load_draw(c, t, cam2), tin=("dissolve", 0.15),
        cues=[(a2, "whoosh", 0.6), (t_heavy - 0.2, "leather", 0.6), (t_slam, "trunk_thump", 1.0)])

    # 3 mirror snap -------------------------------------------------------------
    a3 = cut("hook2")
    cam3 = Take(a3, dict(x=0, y=-110, z=1.0), beats=[
        (w("hook2", "wants"), dict(z=1.24), 0.35),
        (w("hook2", "ride"), dict(z=1.34, y=-130), 0.6)], clamp_edges=False)
    add("mirror_snap", a3, cut("rules"), lambda c, lt, t: sets.mirror_set(c, t, cam3, dict(
        tilt=lambda t: -6 * out_cubic(prog(t, a3 + 0.5, a3 + 1.6)), shadow=lambda t: 1.0)),
        tin=("flash", 0.12), cues=[(a3, "whoosh", 0.7), (a3 + 0.15, "sub", 0.7)])

    # ================================================================== STAKES
    # 4 map + rules ---------------------------------------------------------------
    a4 = cut("rules")
    t_400, t_addr, t_phn, t_stp = w("rules", "400"), w("rules", "one"), w("rules", "phones"), w("rules", "stops")
    cam4 = Take(a4, dict(x=0, y=0, z=1.0, r=-1.5), beats=[
        (t_400, dict(z=1.08, y=-50), 0.6),
        (t_addr, dict(z=1.13, y=-90, r=0.0), 0.7),     # pin label below the HUD tag, PICKUP label above the captions
        (t_phn, dict(z=1.17, y=-95), 0.6),
        (t_stp, dict(z=1.2, y=-95, r=1.0), 0.6)], creep=0.012, clamp_edges=False)

    def map_fn(c, lt, t):
        sets.map_set(c, t, cam4, dict(route=lambda t: out_cubic(prog(t, t_400 - 0.2, t_400 + 1.6)),
                                      dest=lambda t: prog(t, t_addr, t_addr + 0.3)))
        sets.rules_card(c, t, [(t_400, "400 MILES", "road"), (t_addr, "1 ADDRESS", "pin"), (t_phn, "NO PHONES", "x"), (t_stp, "NO STOPS", "x")])

    add("map", a4, cut("rent"), map_fn, tin=("whip", 0.3),
        cues=[(a4, "whoosh", 0.8), (t_400, "click", 0.8), (t_400, "draw", 0.4), (t_addr, "click", 0.8), (t_phn, "click", 0.8), (t_stp, "click", 0.8)])

    # 5 hallway: rent ---------------------------------------------------------------
    a5 = cut("rent")
    cam5 = Cam(x=Track([(a5, -560), (a5 + 1.8, 20, in_out_sine), (cut("photo"), 40, in_out_sine)]),
               z=Track([(a5, 1.3), (a5 + 1.8, 1.32), (cut("photo"), 1.45, in_out_sine)]), y=Track([(a5, 60), (cut("photo"), 30)]))
    t_late = w("rent", "late")

    def hall_fn(c, lt, t):
        sets.hall_set(c, t, cam5, dict(walk_end=1.7, t0=a5))
        ui.stamp(c, t, t_late, "3 MONTHS LATE", 540, 1190, size=58, rot=-6)

    add("hallway", a5, cut("photo"), hall_fn, tin=("dip", 0.3), cues=[(a5 + 0.1, "steps", 0.6), (t_late, "stamp", 0.9)])

    # 6 daughter's photo ---------------------------------------------------------------
    a6 = cut("photo")
    cam6 = Cam(z=Track([(a6, 1.15), (cut("fix"), 1.35, in_out_sine)]), x=Track([(a6, -60), (cut("fix"), -40)]), y=Track([(a6, 120), (cut("fix"), 100)]))
    add("photo", a6, cut("fix"), lambda c, lt, t: sets.photo_set(c, t, cam6, {}), tin=("fade", 0.3),
        cues=[(a6, "drone_high", 0.25)])

    # 7 fix everything (bars) ---------------------------------------------------------------
    a7 = cut("fix")
    cam7 = Cam(z=Track([(a7, 1.35), (cut("yes"), 1.4)]), x=Track([(a7, -40)]), y=Track([(a7, 100)]))

    def fix_fn(c, lt, t):
        blurred(c, lambda c: sets.photo_set(c, t, cam7, {}), 10, 0.5)
        ui.compare_bars(c, t, a7 + 0.15, [("RENT OWED", 4200, 50000, "#e8384f", "$4,200"),
                                           ("THIS ONE FARE", 50000, 50000, "#45e07a", "$50,000")], y=720)

    add("fix", a7, cut("yes"), fix_fn, cues=[(a7 + 0.15, "riser", 0.4), (a7 + 0.5, "cash", 0.6)])

    # 8 so you say yes: cab pulls into the night ------------------------------------------------
    a8 = cut("yes")
    cam8 = Cam(x=Track([(a8, 160), (cut("phone"), 260)]), y=Track([(a8, 420)]), z=Track([(a8, 1.3), (cut("phone"), 1.2)]))
    add("say_yes", a8, cut("phone"), lambda c, lt, t: sets.road_side_set(c, t, cam8, {}), tin=("whip", 0.25),
        cues=[(a8, "whoosh", 0.6), (a8 + 0.1, "pass_by", 0.6)])

    # ================================================================== FIRST DANGER
    # 9 phone -> radio off -------------------------------------------------------------------
    a9 = cut("phone")
    t_sw, t_rad = w("phone", "switch"), w("phone", "radio")
    cam9 = Cam(x=Track([(a9, -180), (t_rad - 0.5, -180), (t_rad + 0.1, 1100, in_out_cubic), (cut("nobody"), 1140)]),
               z=Track([(a9, 1.0), (t_rad - 0.5, 1.12), (t_rad + 0.1, 1.05), (cut("nobody"), 1.15)]), y=Track([(a9, -20)]))

    def hand9(t):
        if t < t_rad - 0.3:
            k = out_cubic(prog(t, a9, t_sw + 0.1))
            back = prog(t, t_sw + 0.8, t_sw + 1.3)
            return (360 + 260 * back, 1040 + 240 * (1 - k) + 400 * back, 1 - back)
        k = out_cubic(prog(t, t_rad - 0.1, t_rad + 0.3))
        return (1700, 1060 + 300 * (1 - k), k)

    add("phone_radio", a9, cut("nobody"), lambda c, lt, t: sets.dash_set(c, t, cam9, dict(
        phone_on=lambda t: 1 - prog(t, t_sw + 0.45, t_sw + 0.6), radio_on=lambda t: 1 - prog(t, t_rad + 0.5, t_rad + 0.58),
        hand=hand9, knob=lambda t: -60 * out_cubic(prog(t, t_rad + 0.2, t_rad + 0.5)))),
        tin=("whip", 0.28), cues=[(a9, "whoosh", 0.6), (t_sw + 0.45, "phone_off", 0.8), (t_rad + 0.3, "knob", 0.9), (t_rad + 0.5, "static_cut", 0.7)])

    # 10 overhead: nobody knows ----------------------------------------------------------------
    a10 = cut("nobody")
    cam10 = Cam(z=Track([(a10, 1.9), (cut("stat1") + 0.5, 0.95, in_out_sine)]), y=Track([(a10, 300), (cut("stat1") + 0.5, 0, in_out_sine)]), x=Track([(a10, 70)]))
    gps = lambda t: 1 - prog(t, w("nobody", "knows"), w("nobody", "knows") + 0.8)
    ov = lambda c, t: sets.overhead_set(c, t, cam10, dict(gps=gps))
    add("overhead", a10, cut("stat1"), lambda c, lt, t: ov(c, t), tin=("dip", 0.25), cues=[(w("nobody", "knows"), "blip_down", 0.6)])

    # 11 stat: taxi homicide risk -----------------------------------------------------------------
    a11 = cut("stat1")
    t_mur = w("stat1", "murdered")

    def stat1_fn(c, lt, t):
        blurred(c, lambda c: ov(c, t), 12, 0.5)
        ui.fact_card(c, t, a11 + 0.15, cut("thump") - 0.25, "ON-THE-JOB\nHOMICIDE RISK", ["Taxi & for-hire drivers", "vs. all U.S. workers"],
                     big_count=(t_mur, 1.4, 1, 21, "", "x-33x"), big_sub="HIGHER", source="Source: OSHA fact sheet, 2010 (1998-2007 data)",
                     stamp_txt="DANGER", stamp_t=w("stat1", "20") + 0.1, accent="#c8283c", h=780)

    add("stat_taxi", a11, cut("thump"), stat1_fn, cues=[(a11 + 0.15, "paper", 0.8), (t_mur, "tick_count", 0.5), (w("stat1", "20") + 0.1, "stamp", 0.9)])

    # ================================================================== THE TRUNK
    # 12 the bag moves -------------------------------------------------------------------------
    a12 = cut("thump")
    t_mv = w("thump", "moves")
    jolt = lambda t: math.exp(-9 * (t - t_mv)) * abs(math.sin((t - t_mv) * 30)) if t >= t_mv else 0.0
    cam12 = Cam(z=Track([(a12, 1.0), (t_mv, 1.06), (t_mv + 0.15, 1.2, out_expo), (cut("luggage"), 1.26)]), y=Track([(a12, 100), (cut("luggage"), 260)]),
                shake=lambda t: 1.0 * math.exp(-5 * (t - t_mv)) if t >= t_mv else 0.0)
    add("trunk", a12, cut("luggage"), lambda c, lt, t: sets.rear_set(c, t, cam12, dict(jolt=jolt)),
        cues=[(t_mv, "trunk_thump", 1.0)])

    # 13 luggage (shrug) ---------------------------------------------------------------------------
    a13 = cut("luggage")
    cam13 = Cam(x=Track([(a13, 250), (cut("kick"), 270)]), y=Track([(a13, 60), (cut("kick"), 40)]), z=Track([(a13, 1.55), (cut("kick"), 1.65)]))
    shrug = lambda t: dict(la=(60 - 50 * math.sin(math.pi * prog(t, a13 + 0.1, a13 + 1.0)), -80), head_tilt=-10 * math.sin(math.pi * prog(t, a13 + 0.1, a13 + 1.0)))
    add("luggage", a13, cut("kick"), lambda c, lt, t: sets.cab_side_set(c, t, cam13, dict(drop_t=-10, pass_pose=shrug, pass_dark=0.3)))

    # 14 luggage doesn't kick (driver close-up + 2nd thump) ------------------------------------------
    a14 = cut("kick")
    t_kick = w("kick", "kick")
    cam14 = Cam(z=Track([(a14, 1.0), (cut("stateline"), 1.12)]), y=Track([(a14, -200)]),
                shake=lambda t: 0.8 * math.exp(-6 * (t - t_kick)) if t > t_kick else 0.05)
    add("kick", a14, cut("stateline"), lambda c, lt, t: sets.driver_close_set(c, t, cam14, dict(
        pale=lambda t: 0.3, sweat=lambda t: prog(t, t_kick, t_kick + 0.5), expr="scared", shake=0.2)),
        cues=[(t_kick, "trunk_thump", 0.9)])

    # 15 state line ------------------------------------------------------------------------------
    a15 = cut("stateline")
    t_cross = w("stateline", "cross") + 0.25
    cam15 = Cam(x=Track([(a15, -40), (cut("gas"), 40)]), y=Track([(a15, 320)]), z=Track([(a15, 1.25), (cut("gas"), 1.18)]))

    def state_fn(c, lt, t):
        sets.road_side_set(c, t, cam15, dict(sign_t=t_cross))
        k = prog(t, a15, cut("gas"))
        c.drawPath(rrect(660, 300, 370, 230, 20), fill("#081014", 0.85))
        c.drawPath(poly([(680, 470), (1010, 360)], False), stroke("#e8eef0", 3, 0.6, dash=(12, 8)))
        c.drawPath(poly([(700, 500), (980, 330)], False), stroke("#ffb347", 6))
        c.drawPath(circle(700 + 280 * k, 500 - 170 * k, 12), fill("#ffb347"))
        crossed = t > t_cross
        text(c, "STATE LINE" if not crossed else "CROSSED", 690, 336, 20, "#ff3d7f" if crossed else "#9fb3b5", "mono", track=0.1)

    add("state_line", a15, cut("gas"), state_fn, tin=("whip", 0.3), cues=[(a15, "whoosh", 0.6), (t_cross - 0.3, "pass_by", 0.8), (t_cross, "click", 0.6)])

    # ================================================================== PRESSURE
    # 16 gas station POV ---------------------------------------------------------------------------
    a16 = cut("gas")
    t_pc = w("gas", "police")
    cam16 = Cam(z=Track([(a16, 1.05), (cut("keep1"), 1.2)]), x=Track([(a16, 0), (cut("keep1"), 90)]), y=Track([(a16, -40), (cut("keep1"), -90)]))

    def gas_fn(c, lt, t):
        sets.windshield_set(c, t, cam16, dict(station=lambda t: 0.35 + 0.6 * prog(t, a16, cut("keep1") + 0.6), fuel=lambda t: 0.06, warn=True))
        n = ui.count(t, a16 + 0.1, 1.0, 40, 12)
        k = clamp((t - a16) * 4)
        c.drawPath(rrect(60, 330, 300, 140, 20), fill("#081014", 0.85 * k))
        text(c, "FUEL LEFT", 84, 372, 20, "#9fb3b5", "mono", a=k, track=0.1)
        text(c, f"{int(n)} MI", 84, 446, 64, "#e8384f", "black", a=k)
        if t > t_pc:
            ui.label_pill(c, "POLICE CAR", 760, 640, a=clamp((t - t_pc) * 5), bg="#16223a", size=30)

    add("gas", a16, cut("keep1"), gas_fn, cues=[(a16, "fuel_chime", 0.7), (t_pc, "radio_chatter", 0.4)])

    # 17 keep driving ---------------------------------------------------------------------------
    a17 = cut("keep1")
    t_lean = w("keep1", "leans")
    t_kd = s("keep2")
    cam17 = Cam(x=Track([(a17, 200), (t_kd, 140), (cut("sneak"), 120)]), y=Track([(a17, 0), (t_kd, -40), (cut("sneak"), -30)]),
                z=Track([(a17, 1.25), (t_kd - 0.1, 1.45, in_out_sine), (t_kd + 0.25, 1.75, out_expo), (cut("sneak"), 1.8)]))
    lean = lambda t: out_cubic(prog(t, t_lean, t_lean + 0.8))

    def station_sweep(c, t):
        k = prog(t, a17, a17 + 2.0)
        if 0 < k < 1:
            c.drawPath(rect(W + 300 - k * 1800, 450, 420, 650), fill("#e9fff8", 0.45 * math.sin(k * math.pi), blur=60, blend=skia.BlendMode.kPlus))

    add("keep_driving", a17, cut("sneak"), lambda c, lt, t: sets.cab_side_set(c, t, cam17, dict(
        drop_t=-10, pass_lean=lean, pass_shadow=0.95, pass_dark=0.25, pass_light=lambda t: 0.25 * lean(t), ext_sweep=station_sweep,
        drv=lambda t: dict(look=(-0.2, 0), expr="worried" if t > t_kd else "focused"))),
        cues=[(t_lean, "leather", 0.7), (t_kd - 0.05, "sub", 0.9), (t_kd, "heartbeat", 0.8)])

    # 18 sneak: he looks away, you turn the radio back on --------------------------------------------
    a18 = cut("sneak")
    t_away = w("sneak", "looks")
    t_turn = w("sneak", "turn") - 0.1
    cam18a = Cam(x=Track([(a18, 150), (t_turn, 110)]), y=Track([(a18, 0)]), z=Track([(a18, 1.3), (t_turn, 1.4)]))
    away = lambda t: out_cubic(prog(t, t_away - 0.2, t_away + 0.4))

    def sneak_a(c, lt, t):
        sets.cab_side_set(c, t, cam18a, dict(drop_t=-10, pass_dark=0.35, pass_lean=lambda t: 0.15,
                                              pass_pose=lambda t: dict(view="back", x=808 + 70 * away(t), head_tilt=8) if away(t) > 0.3 else {},
                                              drv=lambda t: dict(look=(0.9 * away(t), 0.1), expr="focused")))
        if away(t) > 0.3:
            cam18a.push(c, t, 1.0)
            ui.label_pill(c, "NOT WATCHING", 800, 1010, a=clamp((t - t_away) * 5), bg="#c8283c", size=30)
            cam18a.pop(c)

    add("sneak_look", a18, t_turn, sneak_a, cues=[(t_away, "leather", 0.5)])
    cam18b = Cam(x=Track([(t_turn, 1180), (cut("news"), 1140)]), y=Track([(t_turn, -40)]), z=Track([(t_turn, 1.35), (cut("news"), 1.25)]))
    t_on = w("sneak", "on")

    def hand18(t):
        k = out_cubic(prog(t, t_turn, t_turn + 0.45))
        back = prog(t, t_on + 0.4, t_on + 0.9)
        return (1680, 1040 + 320 * (1 - k) + 380 * back, k * (1 - back))

    add("sneak_radio", t_turn, cut("news"), lambda c, lt, t: sets.dash_set(c, t, cam18b, dict(
        phone_on=lambda t: 0.0, radio_on=lambda t: prog(t, t_on - 0.1, t_on + 0.05), radio_text="NEWS  101.3", radio_col="#ffb347",
        hand=hand18, knob=lambda t: -60 + 60 * out_cubic(prog(t, t_on - 0.3, t_on)))),
        cues=[(t_on - 0.1, "knob", 0.9), (t_on, "static", 0.5)])

    # ================================================================== THE TWIST
    # 19 news broadcast + your plate --------------------------------------------------------------
    a19 = cut("news", 0.05)
    t_plate = w("news", "7KX")
    t_drv = w("news", "driver")
    cam19 = Cam(x=Track([(a19, 1140)]), y=Track([(a19, -40), (a19 + 0.8, -120, in_out_cubic)]),
                z=Track([(a19, 1.25), (cut("remember"), 1.32)]),
                shake=lambda t: 0.5 * math.exp(-6 * (t - s("plate"))) if t > s("plate") else 0)

    def news_fn(c, lt, t):
        sets.dash_set(c, t, cam19, dict(phone_on=lambda t: 0.0, radio_on=lambda t: 1.0, radio_text="NEWS  101.3", radio_col="#ffb347"))
        ui.alert_bar(c, t, a19 + 0.3, 470, "BREAKING NEWS", "YELLOW CAB  -  PLATE 7KX-418",
                     "WITNESSES SAY THE DRIVER FORCED A MAN INTO THE TRUNK  -  DO NOT APPROACH  -  CALL 911  -  ")
        if t > t_plate:
            px = 90 + ui.text_w("YELLOW CAB  -  ", "xbold", 30) + ui.text_w("PLATE 7KX-418", "xbold", 30) / 2
            ui.circle_mark(c, t, t_plate, px, 567, 150, 40, col="#ffcf40", w=6)
        if t > s("plate") - 0.1:
            k = out_back(prog(t, s("plate") - 0.1, s("plate") + 0.25))
            c.save(); c.translate(W / 2, 960); c.scale(k, k)
            c.drawPath(rrect(-300, -95, 600, 190, 16), fill("#f2efe6"))
            c.drawPath(rrect(-300, -95, 600, 190, 16), stroke("ink", 8))
            text(c, "7KX-418", 0, 50, 130, "#1c2a44", "black", align="center")
            c.restore()

    add("news", a19, cut("remember"), news_fn,
        cues=[(a19 + 0.3, "alert", 0.7), (t_plate, "shutter", 0.6), (t_drv, "boom", 0.6), (s("plate") - 0.1, "stamp", 0.9)])

    # 20 flashback: the pickup -------------------------------------------------------------------
    a20 = cut("remember")
    t_wheel = w("remember", "wheel")
    cam20 = Cam(x=Track([(a20, -120), (cut("witness"), 0)]), y=Track([(a20, 250), (cut("witness"), 220)]), z=Track([(a20, 1.2), (cut("witness"), 1.3)]))
    lift20 = lambda t: prog(t, a20 + 0.3, a20 + 2.6)
    lid20 = lambda t: 1.0

    def remember_fn(c, lt, t):
        flashback(c, lambda c: sets.curb_load_set(c, t, cam20, dict(lift=lift20, lid=lid20)))
        ui.name_tag(c, t, a20 + 0.1, "FLASHBACK  2:04 AM", "THE PICKUP", 60, 330, col="red")
        if t > t_wheel - 0.1:
            cam20.push(c, t, 1.0)
            ui.tracking_box(c, t, t_wheel - 0.1, sets.CAB_X + 95 * sets.CAB_S, sets.CAB_Y - 200 * sets.CAB_S, 150, 150, "YOU")
            cam20.pop(c)

    add("remember", a20, cut("witness"), remember_fn, tin=("flash", 0.18), cues=[(a20, "rewind", 0.8), (t_wheel - 0.1, "shutter", 0.7)])

    # 21 witness in the window -> witness view --------------------------------------------------------
    a21 = cut("witness")
    t_watch = w("witness", "watching")
    t_from = w("witness", "from") - 0.1
    cam21 = Cam(x=Track([(a21, 0), (t_watch, 300, in_out_cubic)]), y=Track([(a21, 220), (t_watch, -480, in_out_cubic)]),
                z=Track([(a21, 1.3), (t_watch, 1.75, in_out_cubic), (t_from, 1.85)]))

    def witness_a(c, lt, t):
        flashback(c, lambda c: sets.curb_load_set(c, t, cam21, dict(lift=lambda t: 1.0, lid=lambda t: 1.0,
                                                                     win_glow=lambda t: prog(t, t_watch, t_watch + 0.4))))
        cam21.push(c, t, 0.6)
        ui.circle_mark(c, t, t_watch, sets.WIN_X + sets.WIN_W / 2, sets.WIN_Y + sets.WIN_H / 2, 170, 200, col="#e8384f", w=8)
        cam21.pop(c)
        ui.name_tag(c, t, a21 + 0.2, "ACROSS THE STREET", "A WITNESS", 60, 330, col="red")

    add("witness_window", a21, t_from, witness_a, cues=[(t_watch, "shutter", 0.6), (t_watch, "sub", 0.6)])
    cam21b = Cam(x=Track([(t_from, 40), (cut("stat2"), 60)]), y=Track([(t_from, 180), (cut("stat2"), 160)]),
                 z=Track([(t_from, 1.05), (cut("stat2"), 1.2, in_out_sine)]))
    t_you = w("witness", "you")

    def witness_b(c, lt, t):
        flashback(c, lambda c: sets.curb_load_set(c, t, cam21b, dict(lift=lambda t: 1.0, lid=lambda t: 1.0, witness_view=True)))
        # viewfinder framing: what the witness saw
        k = clamp((t - t_from) * 4)
        for (px, py, dx, dy) in ((70, 260, 1, 1), (W - 70, 260, -1, 1), (70, 1700, 1, -1), (W - 70, 1700, -1, -1)):
            c.drawPath(poly([(px, py + dy * 90), (px, py), (px + dx * 90, py)], False), stroke("white", 6, k))
        text(c, "WITNESS VIEW", 100, 320, 26, "white", "mono", a=k, track=0.12)
        cam21b.push(c, t, 1.0)
        ui.tracking_box(c, t, t_you - 0.15, sets.CAB_X + 95 * sets.CAB_S, sets.CAB_Y - 200 * sets.CAB_S, 160, 160, "THE DRIVER?", col="#e8384f")
        cam21b.pop(c)

    add("witness_view", t_from, cut("stat2"), witness_b, tin=("flash", 0.12), cues=[(t_from, "shutter", 0.7), (t_you - 0.15, "boom", 0.7)])

    # 22 stat: eyewitness misidentification ---------------------------------------------------------------
    a22 = cut("stat2")
    t_69 = w("stat2", "69%")

    def stat2_fn(c, lt, t):
        blurred(c, lambda c: flashback(c, lambda c: sets.curb_load_set(c, t, cam21b, dict(lift=lambda t: 1.0, lid=lambda t: 1.0, witness_view=True))), 12, 0.55)
        ui.grid_card(c, t, a22 + 0.15, cut("smile1") - 0.25, "EYEWITNESS\nMISTAKES", ["Share of DNA exonerations", "involving misidentification"],
                     69, t_69 - 0.2, "Source: Innocence Project (252 of 367 DNA exonerations)", sub_label="OF CASES")

    add("stat_eyewitness", a22, cut("smile1"), stat2_fn, cues=[(a22 + 0.15, "paper", 0.8), (t_69 - 0.2, "tick_count", 0.6)])

    # 23 smile reveal ---------------------------------------------------------------------------------
    a23 = cut("smile1")
    t_fin = w("smile1", "finally")
    t_sm = w("smile1", "smiles")
    cam23 = Cam(z=Track([(a23, 1.2), (s("smile2"), 1.4, in_out_sine), (cut("exit"), 1.6, in_out_sine)]), y=Track([(a23, -110), (cut("exit"), -200)]))
    add("smile", a23, cut("exit"), lambda c, lt, t: sets.mirror_set(c, t, cam23, dict(
        shadow=lambda t: 1 - out_cubic(prog(t, t_fin - 0.2, t_fin + 0.6)), smile=lambda t: prog(t, t_sm, t_sm + 0.4) * 0.8,
        noblink=True, sweep=True, face_light=lambda t: 0.25 * prog(t, t_fin, t_fin + 0.5), expr="smirk")),
        tin=("dip", 0.25), cues=[(t_fin - 0.2, "riser", 0.6), (s("smile2"), "sub", 0.8), (s("smile2"), "drone_high", 0.6)])

    # ================================================================== THE CHOICE
    # 24 exit sign --------------------------------------------------------------------------------------
    a24 = cut("exit")
    cam24 = Cam(z=Track([(a24, 1.0), (cut("drive"), 1.08)]))

    def exit_fn(c, lt, t):
        sets.rear_set(c, t, cam24, dict(sign=lambda t: 0.35 + 0.75 * prog(t, a24, cut("drive") + 0.2)))
        k = clamp((t - a24 - 0.3) * 4)
        d = ui.count(t, a24 + 0.3, cut("drive") - a24, 1.0, 0.7, fn=lambda x: x)
        c.drawPath(rrect(60, 330, 340, 140, 20), fill("#081014", 0.85 * k))
        text(c, "POLICE STATION", 84, 372, 20, "#9fb3b5", "mono", a=k, track=0.1)
        text(c, f"{d:.1f} MI", 84, 446, 64, "#45e07a", "black", a=k)

    add("exit_sign", a24, cut("drive"), exit_fn, tin=("whip", 0.3), cues=[(a24, "whoosh", 0.6), (a24 + 0.3, "tick", 0.6)])

    # 25 split: keep driving vs pull in (+ federal) ------------------------------------------------------
    a25 = cut("drive")
    t_stopl = s("stop")
    t_fed = w("federal", "federal")
    camA = Cam(z=Track([(a25, 0.78), (cut("ask"), 0.84)]), y=Track([(a25, 420)]))
    camB = Cam(z=Track([(a25, 1.9), (cut("ask"), 2.1)]), y=Track([(a25, 560)]),
               shake=lambda t: 0.25 * max(0, math.sin(t * 3.1)) ** 12)

    def split_fn(c, lt, t):
        k = out_cubic(prog(t, t_stopl - 0.1, t_stopl + 0.5))
        top_h = 1100 - 400 * k
        c.save(); c.clipRect(skia.Rect.MakeLTRB(0, 0, W, top_h))
        c.translate(0, top_h / 2 - 960)
        sets.rear_set(c, t, camA, dict(dawn=0.9))
        c.restore()
        c.save(); c.clipRect(skia.Rect.MakeLTRB(0, top_h, W, H))
        c.translate(0, top_h + (H - top_h) / 2 - 960)
        sets.rear_set(c, t, camB, dict(siren=lambda t: 0.55 * clamp((t - t_stopl + 0.2) * 3), jolt=lambda t: max(0, math.sin(t * 3.1)) ** 12))
        c.restore()
        if t < t_stopl - 0.1:
            c.drawRect(skia.Rect.MakeLTRB(0, top_h, W, H), fill("#050b0e", 0.45))
        c.drawPath(poly([(0, top_h), (W, top_h)], False), stroke("white", 8))
        ui.label_pill(c, "KEEP DRIVING", W / 2, 360, a=clamp((t - a25) * 4), bg="#1e6b5c", size=40)
        if t > w("drive", "$50K"):
            cv = ui.count(t, w("drive", "$50K"), 1.0, 0, 50000)
            text(c, ui.fmt_num(cv, "+$"), W / 2, 520, 90, "#45e07a", "black", align="center", shadow_a=0.8)
        ui.label_pill(c, "PULL IN", W / 2, top_h + 110, a=clamp((t - t_stopl) * 4), bg="#c8283c", size=40)
        kp = clamp((t - w("stop", "kidnapped") + 0.1) * 5)
        if kp > 0:
            c.drawPath(rrect(150, top_h + 170, W - 300, 330, 26), fill("#081014", 0.82 * kp))
        ui.stamp(c, t, w("stop", "kidnapped"), "KIDNAPPED MAN", W / 2, top_h + 260, size=44, rot=-5)
        ui.stamp(c, t, t_fed, "FEDERAL  -  UP TO LIFE", W / 2, top_h + 410, size=48, rot=4)

    add("split", a25, cut("ask"), split_fn, tin=("dip", 0.25),
        cues=[(a25, "drone_high", 0.4), (t_stopl, "siren", 0.4), (t_stopl, "whoosh", 0.5), (w("stop", "kidnapped"), "stamp", 0.8),
              (t_fed, "stamp", 1.0), (w("federal", "life"), "boom", 0.8)])

    # 26 choice -------------------------------------------------------------------------------------------
    a26 = cut("ask")
    cam26 = Cam(z=Track([(a26, 1.35), (a26 + 3, 1.05, in_out_sine), (END, 1.0)]), y=Track([(a26, 260), (a26 + 3, 120, in_out_sine)]))
    t_cards = w("ask", "finish")

    def choice_fn(c, lt, t):
        sets.overhead_set(c, t, cam26, dict(fork=True))
        fx.darken(c, 0.35 * clamp((t - t_cards) * 2))
        ui.section_title(c, t, a26 + 0.1, END + 5, "WHAT DO YOU DO?", y=560, size=84)
        ui.decision_cards(c, t, t_cards, dict(label="DRIVE", sub="FINISH THE RIDE\nKEEP THE $50K", col="#1fa596", icon="wheel"),
                          dict(label="STOP", sub="PULL INTO\nTHE STATION", col="#e8385f", icon="badge"), y=650, w=380, h=450, x0=80, gap=40)
        if t > s("cta"):
            ui.label_pill(c, "COMMENT  DRIVE  OR  STOP", W / 2, 1210, a=clamp((t - s("cta")) * 4), bg="#ff3d7f", size=34)

    add("choice", a26, END, choice_fn, tin=("zoom", 0.4),
        cues=[(a26, "whoosh", 0.7), (t_cards, "pop", 0.8), (t_cards + 0.18, "pop", 0.8), (s("cta"), "click", 0.8), (END - 2.2, "final_hit", 0.9)])

    # ================================================================== OVERLAY: HUD + captions + tag
    chunks = ui.build_caption_chunks(T.lines)
    risk_keys = [(0, 0), (t_slam, 5), (t_mv, 22), (t_kick, 30), (t_cross, 41), (t_kd, 55), (t_drv, 72), (s("plate"), 80), (t_you, 88), (t_sm, 94)]
    miles_keys = [(0, 0), (t_400, 0), (t_mv - 0.4, 140), (t_cross, 210), (a24, 268)]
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
    no_hud = [(a2, a3), (a6, a8), (a20, a22)]

    def overlay(c, t):
        hud_a = clamp((t - 0.4) * 3) * (1 - prog(t, a26, a26 + 0.4))
        for (x0, x1) in no_hud:
            if x0 <= t < x1:
                hud_a = 0
        hud.draw(c, t, hud_a)
        ui.fiction_tag(c, clamp((t - 0.4) * 3))
        ui.captions(c, t, chunks, y=ui.CAPTION_Y)

    def post(c, t):
        fx.vignette(c, 0.55)
        fx.grain(c, t, 0.07)

    story = Story(shots, overlay=overlay, duration=END, post=post)
    inside, out = "rain_car", "rain_out"
    story.audio_plan = dict(
        ambience=[(0, a2, inside, 0), (a2, a3, out, -2), (a3, a4, inside, 0), (a4, a5, inside, -8), (a5, a6, "hall", -2),
                  (a6, a8, inside, -2), (a8, a9, "road", 0), (a8, a9, out, -4), (a9, a10, inside, 0), (a10, a12, "road", 0), (a10, a12, out, -4),
                  (a12, a13, "road", 0), (a12, a13, out, -3), (a13, a15, inside, 0), (a15, a17, "road", 0), (a15, a17, out, -3),
                  (a17, a20, inside, 0), (a20, a23, out, -6), (a23, a24, inside, 0), (a24, END, "road", 0), (a24, END, out, -3)],
        music=[(0, 0.15), (a4, 0.3), (a6, 0.2), (a9, 0.35), (a12, 0.5), (a15, 0.55), (a17, 0.65), (a19, 0.85), (a20, 0.6),
               (a21, 0.7), (a23, 0.5), (a24, 0.72), (a25, 0.85), (a26, 0.6), (END - 2.2, 0.5), (END, 0.0)],
        silences=[(t_mv, t_mv + 1.3), (s("keep2") - 0.05, e("keep2") + 0.45), (s("plate") - 0.05, s("plate") + 0.9)])
    return story
