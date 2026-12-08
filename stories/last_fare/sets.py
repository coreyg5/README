"""Environments for THE LAST FARE. Each set draws in 1080x1920 world space under a camera,
using separate background / midground / character / foreground layers with parallax."""
import functools
import math

import skia

from engine import anim, fx, props, rig, ui
from engine.anim import prog, clamp, out_cubic, in_out_cubic, spring, Track, noise, rnd
from engine.gfx import (trim, W, H, C, PAL, fill, stroke, shape, poly, smooth_path, rrect, rect, circle, oval, lin, rad,
                        mix, text, text_w, record, limb, soft_light)

DRIVER, PASS = rig.DRIVER_RIG, rig.PASSENGER_RIG


def bg_grad(c, top, bot, y0=-400, y1=H + 400):
    c.drawRect(skia.Rect.MakeLTRB(-600, y0, W + 600, y1), skia.Paint(Shader=lin((0, y0), (0, y1), [top, bot])))


def light_sweep(c, t, period=2.6, a=0.16, col="#ffd9a0", direction=1, region=(-300, 300, W + 600, 1700)):
    """Passing streetlight sweeping across an interior."""
    ph = (t % period) / period
    x0, y0, x1, y1 = region
    span = x1 - x0 + 800
    x = x0 - 400 + ph * span if direction > 0 else x1 + 400 - ph * span
    p = poly([(x - 120, y0), (x + 60, y0), (x + 260, y1), (x + 80, y1)])
    c.drawPath(p, fill(col, a * math.sin(ph * math.pi), blur=50, blend=skia.BlendMode.kPlus))


# =============================================================== CAB (side) ==
WIN_F = [(170, 560), (600, 545), (600, 1000), (70, 1000)]
WIN_R = [(660, 545), (1010, 565), (1050, 1000), (660, 1000)]


@functools.lru_cache(maxsize=1)
def _cab_shell():
    def d(c):
        wins = skia.Path()
        wins.addPath(smooth_path(WIN_F, True, 0.08))
        wins.addPath(smooth_path(WIN_R, True, 0.08))
        full = rect(-500, -400, W + 1000, H + 800)
        shell = skia.Op(full, wins, skia.PathOp.kDifference_PathOp)
        c.drawPath(shell, skia.Paint(AntiAlias=True, Shader=lin((0, 300), (0, 1700), ["#1b343a", "#12262c", "#0b181c"], [0, 0.4, 1])))
        # roof liner
        c.drawPath(rect(-500, -400, W + 1000, 900), fill("#22393e"))
        c.drawPath(poly([(-500, 500), (W + 500, 500)], False), stroke("ink", 5))
        c.drawPath(poly([(-500, 470), (W + 500, 470)], False), stroke("#2c464b", 8))
        # B pillar & window frames
        c.drawPath(rect(600, 520, 60, 520), fill("#15272c"))
        c.drawPath(smooth_path(WIN_F, True, 0.08), stroke("ink", 10))
        c.drawPath(smooth_path(WIN_R, True, 0.08), stroke("ink", 10))
        c.drawPath(smooth_path(WIN_F, True, 0.08), stroke("#2b464c", 4))
        # grab handle
        shape(c, rrect(760, 490, 140, 26, 13), "#1a2c31", ow=4)
        # door panels
        for x0, x1 in ((-500, 630), (630, 1400)):
            pan = rrect(x0 + 20, 1020, x1 - x0 - 40, 520, 30)
            shape(c, pan, "#16292e", ow=5)
            c.drawPath(rrect(x0 + 60, 1080, x1 - x0 - 120, 70, 30), fill("#0d1b1f"))
            c.drawPath(rrect(x0 + 60, 1080, x1 - x0 - 120, 70, 30), stroke("ink", 4))
        c.drawPath(circle(380, 1330, 70), fill("#0c171b")); c.drawPath(circle(380, 1330, 70), stroke("ink", 5))
        for k in range(5):
            c.drawPath(circle(380, 1330, 14 + k * 11), stroke("#1d3035", 3))
        shape(c, rrect(470, 1110, 90, 22, 10), "#8a9496", ow=3)
        # dashboard block (left)
        dash = smooth_path([(-500, 930), (120, 940), (250, 1000), (260, 1260), (-500, 1300)], True, 0.2)
        shape(c, dash, "#111f23", ow=6)
        c.drawPath(rrect(60, 980, 120, 40, 10), fill("#ffb860", 0.55))
        c.drawPath(rrect(40, 960, 160, 80, 20), fill("#ffb860", 0.35, blur=26, blend=skia.BlendMode.kPlus))
        # driver seat back + headrest
        seat = smooth_path([(450, 1500), (440, 1060), (470, 950), (560, 930), (590, 1040), (585, 1500)], True, 0.25)
        shape(c, seat, "#1e3338", ow=6)
        shape(c, rrect(455, 800, 120, 120, 34), "#1e3338", ow=6)
        c.drawPath(poly([(490, 920), (490, 950)], False), stroke("#7d8a8c", 8))
        c.drawPath(poly([(540, 920), (540, 950)], False), stroke("#7d8a8c", 8))
        # rear bench back
        bench = smooth_path([(980, 1550), (960, 1000), (1000, 900), (1200, 890), (1250, 1550)], True, 0.2)
        shape(c, bench, "#1b2f34", ow=6)
    return record(d)


@functools.lru_cache(maxsize=1)
def _cab_fg_seat():
    def d(c):
        cush = smooth_path([(-400, 1500), (200, 1440), (900, 1430), (1500, 1470), (1500, 2400), (-400, 2400)], True, 0.25)
        c.drawPath(cush, skia.Paint(AntiAlias=True, Shader=lin((0, 1430), (0, 1920), ["#2b464c", "#15282d", "#0a1418"])))
        c.drawPath(cush, stroke("ink", 7))
        for k in range(4):
            y = 1520 + k * 90
            c.drawPath(poly([(-400, y + 20), (500, y), (1500, y + 30)], False), stroke("#0f1d21", 4, dash=(14, 10)))
        c.drawPath(poly([(-100, 1470), (500, 1452), (1100, 1462)], False), stroke("#4f6e73", 5, 0.6))
    return record(d)


def exterior_city(c, t, speed=950, dark=0.0, tint="#0f2a30", sweep=None):
    bg_grad(c, "#0b1820", "#173038", 450, 1100)
    props.draw_city(c, t, speed, y=95, seed=1, blur=(16, 2.5))
    fx.rain(c, t, seed=4, n=60, speed=2200, angle=-24, length=60, a=0.35, rect=(0, 480, W, 600))
    c.drawRect(skia.Rect.MakeLTRB(0, 450, W, 1100), fill(tint, 0.25))
    if dark:
        c.drawRect(skia.Rect.MakeLTRB(0, 450, W, 1100), fill("#03080a", dark))
    if sweep:
        sweep(c, t)


def cab_side_set(c, t, cam, st):
    """st keys: drop_t, pass_lean (fn), pass_reveal, drv (fn t->pose dict), cash (bool), ext_speed, pass_light"""
    cam.push(c, t, 1.0)
    # exterior through windows
    wins = skia.Path()
    wins.addPath(smooth_path(WIN_F, True, 0.08))
    wins.addPath(smooth_path(WIN_R, True, 0.08))
    c.save(); c.clipPath(wins, doAntiAlias=True)
    exterior_city(c, t, st.get("ext_speed", 950), st.get("ext_dark", 0.0), sweep=st.get("ext_sweep"))
    fx.glass_drops(c, t, (40, 540, 1020, 470), seed=8, n=60, slide=8, a=0.45)
    c.restore()
    c.drawPicture(_cab_shell())
    # back-seat passenger (dark, fedora)
    pl = st.get("pass_lean", lambda t: 0.0)(t)
    pp = rig.base_pose(x=840 - pl * 210, y=1355 + pl * 10, s=0.98, flip=-1, view="side", sit=True,
                       ll=(80, -82), rl=(76, -86), la=(50, -60), ra=(40, -70), t=t, seed=4,
                       eye_shadow=st.get("pass_shadow", 1.0), lean=-pl * 14,
                       ambient=("#071014", st.get("pass_dark", 0.45)), expr="neutral", look=(-1, 0))
    pp.update(rig.idle(t, 4, 0.5))
    if st.get("pass_pose"):
        pp.update(st["pass_pose"](t))
    if st.get("pass_light"):
        pp["key"] = ("#ffb070", st["pass_light"](t), -1)
    PASS.draw(c, pp)
    # driver
    dp = rig.base_pose(x=330, y=1326, s=1.0, flip=-1, view="side", sit=True, ll=(84, -86), rl=(80, -90),
                       t=t, seed=1, key=("#ffb060", 0.28, -1), ambient=("#0a1a20", 0.18))
    dp.update(rig.idle(t, 1, 0.6))
    # hands on the wheel via IK (rig-local: +x = facing direction)
    sway = noise(t * 0.7, 2) * 6
    dp["la"] = rig.ik(150, 92 + sway, bend=-1)
    dp["ra"] = rig.ik(138, 120 + sway, bend=-1)
    if st.get("drv"):
        dp.update(st["drv"](t))
    DRIVER.draw(c, dp)
    # steering wheel (edge-on) & column
    c.drawPath(poly([(240, 1180), (140, 1080)], False), stroke("ink", 30))
    c.drawPath(poly([(240, 1180), (140, 1080)], False), stroke("#1d2a2e", 20))
    shape(c, oval(150, 1070, 26, 150), "#141c1f", ow=5)
    c.drawPath(oval(150, 1070, 14, 132), fill("#0b1214"))
    # dash glow onto driver
    soft_light(c, 120, 1000, 380, "#ff9e4a", 0.22)
    light_sweep(c, t, 2.7, 0.10)
    # cash brick dropping onto the passenger seat
    if st.get("cash", True):
        dt = st.get("drop_t", -10)
        if t >= dt:
            k = t - dt
            fall = clamp(k / 0.42)
            y = 1150 + 370 * anim.in_quad(fall)
            x = 690 - 150 * fall
            rot = -40 + 52 * fall
            if fall >= 1:
                bounce = math.exp(-7 * (k - 0.42)) * abs(math.sin((k - 0.42) * 16)) * 40
                y = 1520 - bounce
                rot = 12 - math.exp(-6 * (k - 0.42)) * 8 * math.sin((k - 0.42) * 14)
            props.cash_brick(c, x, y, rot=rot)
            c.drawPath(oval(x, 1560, 150, 18), fill("black", 0.4 * fall, blur=10))
    c.drawPicture(_cab_fg_seat())
    if st.get("cash", True) and t >= st.get("drop_t", -10):
        k = t - st["drop_t"]
        if k >= 0.42:
            bounce = math.exp(-7 * (k - 0.42)) * abs(math.sin((k - 0.42) * 16)) * 40
            props.cash_brick(c, 540, 1520 - bounce, rot=12 - math.exp(-6 * (k - 0.42)) * 8 * math.sin((k - 0.42) * 14))
    cam.pop(c)


# =============================================================== MIRROR =====
def mirror_set(c, t, cam, st):
    """Rear-view mirror close-up. st: shadow(fn), smile(fn), tilt(fn), sweep(bool), siren(fn)"""
    # windshield world (depth 0.4)
    cam.push(c, t, 0.4)
    bg_grad(c, "#0a161c", "#16313a")
    # road ahead out of focus: taillights bokeh + street lamps passing
    lights = [(420, 1180, 26, "#ff3344", 0.9, 1), (470, 1185, 26, "#ff3344", 0.9, 2), (700, 1150, 14, "#ff6655", 0.6, 3),
              (735, 1152, 14, "#ff6655", 0.6, 4), (240, 1250, 40, "#ffd29a", 0.35, 5)]
    c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(10, 10)))
    c.drawRect(skia.Rect.MakeLTRB(-400, 1200, W + 400, 2400), fill("#0b1619"))
    for i in range(6):
        ph = ((t * 0.55 + i / 6) % 1)
        x = 540 + (ph ** 2) * 900 * (1 if i % 2 else -1)
        y = 1050 - ph * 300
        c.drawPath(circle(x, y, 20 + ph * 50), fill("#ffcf8a", 0.6 * (1 - ph) + 0.1, blend=skia.BlendMode.kPlus))
    c.restore()
    fx.bokeh(c, t, lights, blur=18)
    cam.pop(c)
    # glass rain on windshield (depth 0.7)
    cam.push(c, t, 0.7)
    fx.glass_drops(c, t, (-300, -300, W + 600, H + 600), seed=21, n=120, slide=14, a=0.35)
    cam.pop(c)
    # roof & mirror (depth 1)
    cam.push(c, t, 1.0)
    c.drawPath(rect(-500, -500, W + 1000, 820), skia.Paint(AntiAlias=True, Shader=lin((0, -300), (0, 320), ["#1d3338", "#0c191d"])))
    c.drawPath(poly([(-500, 320), (W + 500, 320)], False), stroke("ink", 8))
    shape(c, rrect(510, 290, 60, 150, 20), "#121c1f")
    mx, my, mw, mh = 120, 520, 840, 340
    frame = rrect(mx - 22, my - 22, mw + 44, mh + 44, 70)
    shape(c, frame, "#14191b", ow=7)
    glass = rrect(mx, my, mw, mh, 54)
    c.save(); c.clipPath(glass, doAntiAlias=True)
    # reflection: rear window + back seat + passenger
    bg_grad(c, "#122a30", "#0b171b", my, my + mh)
    rw = smooth_path([(mx + 60, my - 40), (mx + mw - 60, my - 40), (mx + mw - 120, my + 120), (mx + 120, my + 120)], True, 0.1)
    c.drawPath(rw, fill("#081216"))
    c.save(); c.clipPath(rw, doAntiAlias=True)
    for i in range(3):
        ph = ((t * 0.35 + i * 0.37) % 1)
        hx = mx + 200 + i * 230 + noise(t * 0.4, i) * 20
        c.drawPath(circle(hx, my + 70, 18 + 10 * ph), fill("#fff1c8", 0.5 + 0.3 * ph, blur=10, blend=skia.BlendMode.kPlus))
    sir = st.get("siren")
    if sir:
        props.siren_wash(c, t, sir(t))
    c.restore()
    c.drawPath(rw, stroke("ink", 5))
    sh = st.get("shadow", lambda t: 1.0)(t)
    sm = st.get("smile", lambda t: 0.0)(t)
    tilt = st.get("tilt", lambda t: 0.0)(t)
    pp = rig.base_pose(x=540 + st.get("px", 0), y=my + 860, s=1.5, view="front", t=t, seed=6, eye_shadow=sh,
                       blink=0.0 if st.get("noblink") else None, smile=sm, head_tilt=tilt,
                       expr=st.get("expr", "neutral"), ambient=("#06101a", 0.35 - 0.25 * (1 - sh)), la=(10, 0), ra=(-10, 0))
    pp.update({k: v for k, v in rig.idle(t, 6, 0.3).items() if k != "head_tilt"})
    if st.get("lean"):
        pp["s"] = 1.5 + st["lean"](t) * 0.25
    PASS.draw(c, pp)
    if st.get("face_light"):
        fl = st["face_light"](t)
        c.drawPath(circle(540, my + 860 - 446 * 1.5, 200), fill("#ffb070", fl, blur=40, blend=skia.BlendMode.kPlus))
    # mirror glass sheen
    c.drawPath(poly([(mx + 80, my + mh), (mx + 300, my), (mx + 380, my), (mx + 160, my + mh)]), fill("white", 0.06))
    c.drawPath(rect(mx, my, mw, mh), fill("#5fa4a0", 0.08))
    c.restore()
    c.drawPath(glass, stroke("#47575a", 4))
    if st.get("sweep"):
        light_sweep(c, t, 3.2, 0.12, region=(-200, 300, W + 200, 1100))
    cam.pop(c)
    # foreground: steering wheel top + gloved hands (anchors the lower frame)
    cam.push(c, t, 1.3)
    wy = 1330 + noise(t * 0.8, 9) * 6
    c.drawPath(oval(540, wy + 260, 520, 330), stroke("ink", 70))
    c.drawPath(oval(540, wy + 260, 520, 330), stroke("#141c1f", 56))
    c.drawPath(oval(540, wy + 260, 520, 330), stroke("#2b393d", 6))
    for hx in (240, 840):
        hy = wy - 40 + (abs(hx - 540) / 300) * 60
        shape(c, circle(hx, hy, 58), "#2c3134", ow=6)
        limb(c, [(hx + (hx - 540) * 0.5, hy + 400), (hx, hy + 40)], 110, "#5d6b46")
        shape(c, circle(hx, hy, 58), "#2c3134", ow=6)
    c.drawRect(skia.Rect.MakeLTRB(-400, 1500, W + 400, 2600), fill("#06100f", 0.25))
    cam.pop(c)


# =============================================================== MAP ========
ROUTE_PTS = [(300, 1240), (330, 1120), (420, 1000), (450, 860), (600, 760), (640, 620), (760, 500), (800, 380)]


@functools.lru_cache(maxsize=1)
def _map_base():
    def d(c):
        c.drawRect(skia.Rect.MakeLTRB(-400, -400, W + 400, H + 400), fill("#0b1820"))
        # terrain blobs
        for i in range(40):
            x = rnd(i, 3) * W
            y = 200 + rnd(i, 4) * 1200
            r = 60 + rnd(i, 5) * 140
            c.drawPath(circle(x, y, r), fill("#11252c", 0.7, blur=30))
        # grid streets around the city (bottom)
        for i in range(-6, 7):
            c.drawPath(poly([(300 + i * 46, 1080), (300 + i * 46, 1420)], False), stroke("#1d3a44", 3))
        for j in range(8):
            c.drawPath(poly([(20, 1100 + j * 44), (580, 1100 + j * 44)], False), stroke("#1d3a44", 3))
        for i in range(30):
            bx = 40 + rnd(i, 7) * 500
            by = 1110 + rnd(i, 8) * 300
            c.drawPath(rect(bx, by, 30, 30), fill("#163038"))
        # river
        rv = smooth_path([(-100, 900), (200, 950), (520, 880), (760, 960), (1200, 900)], False, 0.6)
        c.drawPath(rv, stroke("#12303a", 34))
        # secondary roads
        for k in range(5):
            p = smooth_path([(rnd(k, 10) * W, 200 + k * 220), (rnd(k, 11) * W, 300 + k * 220), (rnd(k, 12) * W, 380 + k * 220)], False, 0.6)
            c.drawPath(p, stroke("#183540", 5))
        # highway
        c.drawPath(smooth_path(ROUTE_PTS, False, 0.6), stroke("#21434d", 22))
        c.drawPath(smooth_path(ROUTE_PTS, False, 0.6), stroke("#0b1820", 4, dash=(18, 16)))
        # state line
        c.drawPath(poly([(-100, 760), (1200, 540)], False), stroke("#e8eef0", 4, 0.55, dash=(26, 18)))
        text(c, "STATE LINE", 860, 586, 24, "#cfe0e0", "mono", a=0.8, track=0.12)
        text(c, "CITY", 210, 1460, 30, "#7fa7a8", "mono", track=0.2)
    return record(d)


def map_set(c, t, cam, st):
    """st: route(fn t->0..1), dest_t, car(bool), cross_flash(fn)"""
    cam.push(c, t, 1.0)
    c.drawPicture(_map_base())
    path = smooth_path(ROUTE_PTS, False, 0.6)
    k = st.get("route", lambda t: 1.0)(t)
    if k > 0:
        p = stroke("#ffb347", 12)
        trim(p, k)
        g = stroke("#ffb347", 26, 0.5, blur=14, blend=skia.BlendMode.kPlus)
        trim(g, k)
        c.drawPath(path, g)
        c.drawPath(path, p)
        meas = skia.PathMeasure(path, False)
        pos, tan = meas.getPosTan(meas.getLength() * max(0.001, k))
        if st.get("car", True):
            c.drawPath(circle(pos.x(), pos.y(), 26 + 6 * math.sin(t * 6)), fill("#ffb347", 0.35, blur=8))
            props.cab_top(c, pos.x(), pos.y(), s=0.22, rot=math.degrees(math.atan2(tan.x(), -tan.y())), beams=False)
    # pickup pin & destination pin
    def pin(x, y, col, label, a):
        if a <= 0:
            return
        c.save(); c.translate(x, y); c.scale(a, a)
        pp = skia.Path(); pp.moveTo(0, 0); pp.cubicTo(-34, -40, -34, -86, 0, -86); pp.cubicTo(34, -86, 34, -40, 0, 0)
        shape(c, pp, col, ow=4)
        c.drawPath(circle(0, -58, 12), fill("white"))
        c.restore()
        ui.label_pill(c, label, x, y - 110 * a, a=min(1, a))
    pin(300, 1240, "#2fb5a8", "PICKUP 2:04 AM", clamp((t - 0.2) * 4))
    da = st.get("dest", lambda t: 1.0)(t)
    if da > 0:
        pulse = (t * 1.2) % 1
        c.drawPath(circle(800, 380, 30 + pulse * 70), stroke("#ff3d7f", 4, (1 - pulse) * da))
    pin(800, 380, "#ff3d7f", "1 ADDRESS", out_cubic(da) if da < 1 else 1)
    if k > 0.1:
        mid = skia.PathMeasure(path, False)
        pos, _ = mid.getPosTan(mid.getLength() * 0.45)
        ui.label_pill(c, "400 MI", pos.x() + 120, pos.y(), a=clamp((k - 0.1) * 4), bg="#ffb347", fg="#141414", size=30)
    cam.pop(c)


def rules_card(c, t, items, y=1495):
    """items: list of (t_on, text, icon 'x'|'pin'|'road')."""
    a = clamp((t - items[0][0] + 0.2) * 4)
    if a <= 0:
        return
    box = rrect(70, y, W - 140, 300, 26)
    c.drawPath(box, fill("#081014", 0.85 * a))
    c.drawPath(box, stroke("#ffffff", 2, 0.12 * a))
    text(c, "THE RULES", 110, y + 52, 26, "#9fb3b5", "mono", a=a, track=0.14)
    for i, (ton, s, ic) in enumerate(items):
        k = out_cubic(prog(t, ton, ton + 0.3))
        if k <= 0:
            continue
        col = i % 2
        row = i // 2
        x = 110 + col * 450 + (1 - k) * 40
        yy = y + 120 + row * 110
        cc = "#ff3d7f" if ic == "x" else "#ffb347"
        c.drawPath(circle(x + 26, yy - 14, 26), fill(cc, k))
        if ic == "x":
            c.drawPath(poly([(x + 14, yy - 26), (x + 38, yy - 2)], False), stroke("#141414", 6, k))
            c.drawPath(poly([(x + 38, yy - 26), (x + 14, yy - 2)], False), stroke("#141414", 6, k))
        else:
            c.drawPath(circle(x + 26, yy - 14, 9), fill("#141414", k))
        text(c, s, x + 70, yy, 44, "white", "black", a=k)


# =============================================================== HALLWAY ====
@functools.lru_cache(maxsize=1)
def _hall():
    def d(c):
        c.drawRect(skia.Rect.MakeLTRB(-1200, -400, 2600, 2400), skia.Paint(Shader=lin((0, 200), (0, 1500), ["#24403f", "#1a3131"])))
        for i in range(-30, 60):
            c.drawPath(poly([(i * 60, 300), (i * 60, 1300)], False), stroke("#1d3536", 6, 0.6))
        c.drawPath(rect(-1200, 1180, 3800, 30), fill("#132526"))
        c.drawPath(rect(-1200, 1300, 3800, 900), skia.Paint(Shader=lin((0, 1300), (0, 1920), ["#3b3428", "#191612"])))
        c.drawPath(poly([(-1200, 1300), (2600, 1300)], False), stroke("ink", 6))
        for i in range(-10, 30):
            c.drawPath(poly([(i * 160, 1300), (i * 160 - 300, 1920)], False), stroke("#2a251d", 4))
        for k, dx in enumerate((-700, 560, 1700)):
            door = rect(dx, 520, 300, 780)
            shape(c, door, "#4a3a2c", ow=7)
            c.drawPath(rect(dx + 30, 560, 240, 300), stroke("#3a2d22", 5))
            c.drawPath(rect(dx + 30, 900, 240, 360), stroke("#3a2d22", 5))
            shape(c, circle(dx + 260, 930, 16), "#c9a35a", ow=4)
            num = ["3B", "3C", "3D"][k]
            shape(c, rrect(dx + 110, 440, 80, 56, 8), "#c9a35a", ow=3)
            text(c, num, dx + 150, 482, 34, "#2a2018", "black", align="center")
        # fluorescent fixtures
        for x in (-400, 700, 1800):
            shape(c, rrect(x - 140, 150, 280, 40, 12), "#d8e6e2", ow=5)
    return record(d)


def notice(c, x, y, t, a=1.0, flap=1.0):
    c.save()
    c.translate(x, y)
    c.rotate(-3 + math.sin(t * 5.3) * 2.5 * flap)
    p = poly([(0, 0), (220, 0), (220, 300 - math.sin(t * 7) * 10 * flap), (0, 300)])
    c.drawPath(p, fill("black", 0.4, blur=10))
    shape(c, p, "#f1ebdc", ow=4)
    c.drawPath(rect(80, -10, 60, 24), fill("#c9c39a", 0.9))
    text(c, "PAST", 110, 60, 40, "#c32638", "black", align="center")
    text(c, "DUE", 110, 104, 40, "#c32638", "black", align="center")
    text(c, "$4,200", 110, 170, 46, "#151a1c", "black", align="center")
    for k in range(4):
        c.drawPath(poly([(24, 205 + k * 22), (196 - (k % 2) * 40, 205 + k * 22)], False), stroke("#8a8578", 5))
    c.restore()


def hall_set(c, t, cam, st):
    cam.push(c, t, 1.0)
    c.drawPicture(_hall())
    ta = t
    fl = anim.flicker(t, 3, rate=11, drop=0.12)
    for x in (-400, 700, 1800):
        c.drawPath(circle(x, 180, 320), fill("#cfe8e2", 0.22 * fl, blur=80, blend=skia.BlendMode.kPlus))
        fx.light_cone(c, (x, 190), (x - 500, 1400), (x + 500, 1400), "#cfe8e2", 0.08 * fl, 30)
    notice(c, 600, 700, t)
    # driver walk -> stop -> look at notice
    walk_end = st.get("walk_end", 1.7)
    t = t - st.get("t0", 0.0)
    if t < walk_end:
        ph = t * 1.05
        x = -150 + t / walk_end * 620
        pose = dict(view="side", **rig.walk(ph % 1, 1.0))
    else:
        x = 470
        k = prog(t, walk_end, walk_end + 0.4)
        pose = dict(view="3q", head_turn=0.3, look=(0.8, -0.3), expr="worried" if k > 0.5 else "neutral")
    p = rig.base_pose(x=x, y=1560, s=1.18, t=t, seed=2, ambient=("#0c1a1d", 0.15), **pose)
    if t >= walk_end:
        p.update(rig.idle(t, 2, 0.8))
    c.drawPath(oval(x, 1565, 120, 18), fill("black", 0.45, blur=10))
    DRIVER.draw(c, p)
    cam.pop(c)
    c.drawRect(skia.Rect.MakeWH(W, H), fill("#081215", 0.15 + 0.12 * (1 - fl)))


# =============================================================== OVERHEAD ===
@functools.lru_cache(maxsize=2)
def _forest(seed=1):
    def d(c):
        c.drawRect(skia.Rect.MakeLTRB(-1200, -2400, 2400, 4400), fill("#0d1c1c"))
        for i in range(900):
            x = -1100 + rnd(i, seed) * 3300
            y = -2300 + rnd(i, seed + 1) * 6600
            if abs(x - 540) < 230:
                continue
            r = 30 + rnd(i, seed + 2) * 46
            col = mix("#0f2422", "#1d3a33", rnd(i, seed + 3))
            c.drawPath(circle(x + 8, y + 10, r), fill("#050c0c", 0.6))
            c.drawPath(circle(x, y, r), fill(col))
            c.drawPath(circle(x - r * 0.3, y - r * 0.3, r * 0.45), fill("#2a4a40", 0.35))
        c.drawRect(skia.Rect.MakeLTRB(540 - 190, -2400, 540 + 190, 4400), fill("#1a2226"))
        c.drawPath(poly([(540 - 175, -2400), (540 - 175, 4400)], False), stroke("#c9c6b8", 6, 0.6))
        c.drawPath(poly([(540 + 175, -2400), (540 + 175, 4400)], False), stroke("#c9c6b8", 6, 0.6))
    return record(d, pad=2500)


def overhead_set(c, t, cam, st):
    """Top-down highway; st: gps(fn->0..1), fork(bool)"""
    cam.push(c, t, 1.0)
    scroll = (t * 520) % 1200
    c.save(); c.translate(0, scroll - 1200)
    c.drawPicture(_forest(1))
    c.restore()
    # lane dashes
    for k in range(-4, 14):
        y = (k * 180 + t * 520) % (18 * 180) - 4 * 180
        c.drawPath(rect(534, y - 1200, 12, 90), fill("#e9e2c8", 0.85))
    if st.get("fork"):
        fork_overlay(c, t, st)
    cx, cy = 540 + 70, 1050 + noise(t * 0.8, 2) * 6
    props.cab_top(c, cx, cy, s=0.9, rot=noise(t * 0.5, 3) * 1.5)
    g = st.get("gps", lambda t: 0.0)(t)
    if g > 0:
        pulse = (t * 1.5) % 1
        c.drawPath(circle(cx, cy, 40 + pulse * 120), stroke("#4fb0ff", 6, g * (1 - pulse)))
        c.drawPath(circle(cx, cy, 22), fill("#4fb0ff", g))
        c.drawPath(circle(cx, cy, 22), stroke("white", 5, g))
    cam.pop(c)
    cam.push(c, t, 1.25)
    fx.fog(c, t, seed=9, n=8, y=900, h=1600, a=0.16, speed=-60, scale=1.4)
    cam.pop(c)
    fx.rain(c, t, seed=31, n=110, speed=900, angle=5, length=16, width=2, a=0.28)


def fork_overlay(c, t, st):
    # exit ramp branching left with police glow; main road continuing
    ramp = smooth_path([(380, 1500), (360, 700), (200, 300), (-400, -200)], False, 0.6)
    c.drawPath(ramp, stroke("#1a2226", 300))
    c.drawPath(ramp, stroke("#c9c6b8", 6, 0.6, dash=(30, 20)))
    ph = (t * 2.2) % 1
    red = 1 if ph < 0.5 else 0.2
    c.drawPath(circle(60, 120, 420), fill("#ff2a3a", 0.35 * red, blur=90, blend=skia.BlendMode.kPlus))
    c.drawPath(circle(60, 120, 420), fill("#2a7bff", 0.35 * (1.2 - red), blur=90, blend=skia.BlendMode.kPlus))
    ui.label_pill(c, "EXIT 9  -  POLICE", 300, 380, bg="#1f6b43", size=34)
    ui.label_pill(c, "DESTINATION  190 MI", 760, 150, bg="#0a0f12", size=30)


# =============================================================== ROAD SIDE ==
def road_side_set(c, t, cam, st):
    """Side tracking shot of cab moving right. st: sign_t (time sign passes centre), sign_lines"""
    v = 1400
    cam.push(c, t, 0.15)
    bg_grad(c, "#0a151b", "#1b343b", 0, 1300)
    c.drawPath(circle(820, 420, 70), fill("#d9e8e4", 0.18, blur=30))
    hills = smooth_path([(-600, 1150), (-200, 960), (200, 1040), (600, 900), (1000, 1010), (1500, 920), (1800, 1150)], False, 0.5)
    hp = skia.Path(hills); hp.lineTo(1800, 1500); hp.lineTo(-600, 1500); hp.close()
    c.drawPath(hp, fill("#0e1e22"))
    cam.pop(c)
    cam.push(c, t, 0.45)
    off = (t * v * 0.35) % 400
    for i in range(-3, 8):
        h = 300 + rnd(i + int((t * v * 0.35) // 400), 7) * 220
        props.pine(c, i * 200 - off * 0.5 * 2 + 100, 1200, h, "#0b181a")
    cam.pop(c)
    fx.fog(c, t, seed=4, n=6, y=1150, h=200, a=0.2, speed=-200)
    cam.push(c, t, 1.0)
    c.drawRect(skia.Rect.MakeLTRB(-600, 1230, W + 600, 2400), fill("#121b1e"))
    c.drawPath(poly([(-600, 1240), (W + 600, 1240)], False), stroke("#2f3d40", 8))
    for k in range(-2, 12):
        x = (k * 260 - t * v) % (14 * 260) - 2 * 260
        c.drawPath(rect(x, 1500, 140, 14), fill("#d7d2bd", 0.8))
    # wet reflections
    c.drawPath(rect(-600, 1580, W + 1200, 300), fill("#0e1619"))
    sign_t = st.get("sign_t")
    if sign_t is not None:
        sx = 540 + (sign_t - t) * v * 0.9
        props.road_sign(c, sx, 820, st.get("sign_lines", [("NOW LEAVING", 44), ("STATE LINE", 60)]), w=520, h=260, col="#1f4f6b")
    props.cab_side(c, 540, 1560, t, s=0.95, speed=1.6)
    c.drawPath(oval(540, 1660, 380, 40), fill("#ff2f3f", 0.12, blur=30, blend=skia.BlendMode.kPlus))
    c.drawPath(oval(940, 1640, 220, 30), fill("#fff0c0", 0.18, blur=30, blend=skia.BlendMode.kPlus))
    cam.pop(c)
    cam.push(c, t, 1.4)
    off2 = (t * v * 1.6) % 700
    for i in range(-1, 4):
        props.pole(c, i * 700 - off2, 2000, 1500, "#060c0e")
    cam.pop(c)
    fx.rain(c, t, seed=12, n=170, speed=2400, angle=-18, length=80, a=0.35)


# =============================================================== REAR ROAD ==
VP = (540, 840)


def road_persp(c, t, speed=1.0, dawn=0.0):
    sky = ["#0a151b", "#1b343b"] if dawn <= 0 else [mix("#0a151b", "#2a3f5a", dawn), mix("#1b343b", "#e08a5a", dawn)]
    bg_grad(c, sky[0], sky[1], -400, VP[1] + 40)
    if dawn > 0:
        c.drawPath(circle(VP[0], VP[1] + 10, 260), fill("#ffb070", 0.5 * dawn, blur=90, blend=skia.BlendMode.kPlus))
    c.drawRect(skia.Rect.MakeLTRB(-600, VP[1], W + 600, H + 600), fill("#0d1719"))
    road = poly([(VP[0] - 20, VP[1]), (VP[0] + 20, VP[1]), (W + 500, H + 200), (-500, H + 200)])
    c.drawPath(road, fill("#161f22"))
    for side in (-1, 1):
        c.drawPath(poly([(VP[0] + side * 22, VP[1]), (VP[0] + side * 1060, H + 200)], False), stroke("#c9c6b8", 6, 0.55))
    # dashes moving toward camera
    for k in range(10):
        z = ((k / 10) + t * 0.55 * speed) % 1
        z2 = z + 0.035
        y1 = VP[1] + (z ** 2.2) * 1300
        y2 = VP[1] + (z2 ** 2.2) * 1300
        w1, w2 = 2 + z * 14, 2 + z2 * 14
        c.drawPath(poly([(VP[0] - w1, y1), (VP[0] + w1, y1), (VP[0] + w2, y2), (VP[0] - w2, y2)]), fill("#e9e2c8", 0.8))
    # trees on both sides streaming outward
    for k in range(14):
        z = ((k / 14) + t * 0.4 * speed) % 1
        for side in (-1, 1):
            x = VP[0] + side * (80 + z ** 1.8 * 1500)
            y = VP[1] + 10 + z ** 1.8 * 200
            h = 60 + z ** 1.8 * 1500
            props.pine(c, x, y, h, mix("#0b181a", "#050c0d", z), a=min(1, z * 4))
    fx.fog(c, t, seed=3, n=6, y=VP[1], h=160, a=0.22, speed=30)


def rear_set(c, t, cam, st):
    """Behind the cab. st: jolt(fn), sign(fn -> 0..1 approach), dawn, siren(fn)"""
    cam.push(c, t, 0.3)
    road_persp(c, t, 1.0, st.get("dawn", 0.0))
    cam.pop(c)
    cam.push(c, t, 1.0)
    sg = st.get("sign")
    if sg:
        k = sg(t)
        if 0 < k < 1.2:
            s = 0.1 + k ** 1.8 * 0.95
            y = VP[1] - 90 - k ** 1.8 * 330
            c.save(); c.translate(VP[0] + 40 + k ** 1.8 * 160, y); c.scale(s, s)
            props.road_sign(c, 0, 0, [("EXIT 9", 70), ("POLICE STATION", 52), ("1 MILE", 52)], w=720, h=400, glow_a=0.15)
            c.restore()
    # reflections
    c.drawPath(rect(540 - 340, 1740, 110, 300), fill("#ff2f3f", 0.18, blur=20, blend=skia.BlendMode.kPlus))
    c.drawPath(rect(540 + 230, 1740, 110, 300), fill("#ff2f3f", 0.18, blur=20, blend=skia.BlendMode.kPlus))
    j = st.get("jolt", lambda t: 0.0)(t)
    props.cab_rear(c, 540, 1740 + j * 10, t, s=0.85, trunk_jolt=j)
    sir = st.get("siren")
    if sir:
        props.siren_wash(c, t, sir(t))
    cam.pop(c)
    fx.rain(c, t, seed=15, n=150, speed=2300, angle=4, length=70, a=0.33)


# =============================================================== WINDSHIELD POV ==
def windshield_set(c, t, cam, st):
    """Driver POV: road ahead, gas station approaching, fuel gauge. st: station(fn 0..1), fuel(fn), warn(bool)"""
    cam.push(c, t, 0.35)
    road_persp(c, t, 1.0)
    k = st.get("station", lambda t: 0.0)(t)
    if k > 0:
        s = 0.15 + k ** 2.2 * 1.6
        x = VP[0] + 120 + k ** 2.2 * 700
        y = VP[1] + 20 + k ** 2.2 * 120
        c.save(); c.translate(x, y); c.scale(s, s)
        canopy = rrect(-380, -420, 760, 70, 10)
        c.drawPath(rect(-380, -350, 760, 360), fill("#cfe8e2", 0.12, blur=30, blend=skia.BlendMode.kPlus))
        shape(c, canopy, "#e8ecea", ow=6)
        c.drawPath(rect(-370, -360, 740, 14), fill("#e8384f"))
        for px in (-260, 260):
            shape(c, rect(px - 14, -350, 28, 350), "#9aa4a6", ow=4)
        c.drawPath(rrect(-420, -470, 840, 160, 40), fill("#e9fff8", 0.25, blur=40, blend=skia.BlendMode.kPlus))
        shape(c, rrect(380, -620, 150, 260, 12), "#1b2629", ow=5)
        text(c, "GAS", 455, -540, 54, "#ffcf6a", "black", align="center")
        text(c, "24H", 455, -470, 44, "#45e0d0", "black", align="center")
        props.police_car_side(c, -40, 0, t, s=0.55, lights=st.get("police_lights", 0.0), flip=-1)
        c.restore()
    cam.pop(c)
    cam.push(c, t, 0.8)
    fx.glass_drops(c, t, (-300, -300, W + 600, 1700), seed=2, n=110, slide=12, a=0.4)
    # wiper sweep
    wp = (t % 2.4) / 2.4
    if wp < 0.5:
        ang = -70 + 140 * math.sin(wp * 2 * math.pi) ** 2 if wp < 0.25 else 70 - 140 * math.sin((wp - 0.25) * 2 * math.pi) ** 2
        c.save(); c.translate(260, 1500); c.rotate(ang)
        c.drawPath(poly([(0, 0), (0, -760)], False), stroke("ink", 18))
        c.restore()
    cam.pop(c)
    cam.push(c, t, 1.0)
    # roof
    c.drawPath(smooth_path([(-500, -500), (W + 500, -500), (W + 500, 260), (540, 300), (-500, 260)], True, 0.3), fill("#152a30"))
    c.drawPath(poly([(-500, 255), (540, 296), (W + 500, 255)], False), stroke("ink", 8))
    # dashboard
    dash = smooth_path([(-500, 1420), (200, 1360), (880, 1360), (W + 500, 1420), (W + 500, 2400), (-500, 2400)], True, 0.3)
    shape(c, dash, "#0f1c20", ow=7)
    # gauge cluster
    gx, gy = 540, 1730
    shape(c, rrect(gx - 330, gy - 170, 660, 300, 80), "#081114", ow=6)
    for i, (lbl, val) in enumerate((("MPH", st.get("mph", lambda t: 0.62)(t)), ("FUEL", st.get("fuel", lambda t: 0.08)(t)))):
        cx = gx - 160 + i * 320
        c.drawPath(circle(cx, gy, 120), fill("#0c171a"))
        c.drawPath(circle(cx, gy, 120), stroke("#2fb5a8", 4, 0.6))
        for k in range(9):
            a = math.radians(-220 + k * 260 / 8)
            c.drawPath(poly([(cx + math.cos(a) * 100, gy + math.sin(a) * 100), (cx + math.cos(a) * 116, gy + math.sin(a) * 116)], False),
                       stroke("#e8384f" if (lbl == "FUEL" and k < 2) else "#9fd0c8", 5))
        a = math.radians(-220 + val * 260)
        c.drawPath(poly([(cx, gy), (cx + math.cos(a) * 104, gy + math.sin(a) * 104)], False), stroke("#ff5a3c", 7))
        c.drawPath(circle(cx, gy, 14), fill("#2a3538"))
        text(c, lbl, cx, gy + 70, 26, "#9fd0c8", "mono", align="center")
        c.drawPath(circle(cx, gy, 120), fill("#2fb5a8", 0.08, blur=20, blend=skia.BlendMode.kPlus))
    if st.get("warn"):
        on = 1 if (t * 2.5) % 1 < 0.6 else 0.15
        c.drawPath(circle(gx + 160, gy - 40, 16), fill("#ffb020", on))
        c.drawPath(circle(gx + 160, gy - 40, 50), fill("#ffb020", 0.4 * on, blur=20, blend=skia.BlendMode.kPlus))
    cam.pop(c)


def gloved_hand(c, x, y, ang=-25, sleeve="#5d6b46", glove="#2c3134", s=1.0):
    """Big insert hand: sleeve from bottom-right, fingerless glove, index finger pointing at (x, y)."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    arm = rrect(-75, 150, 150, 900, 60)
    shape(c, arm, sleeve, ow=7)
    c.drawPath(rect(-70, 150, 140, 40), fill("#2f3a2b"))
    c.drawPath(rect(-70, 150, 140, 40), stroke("ink", 5))
    palm = rrect(-82, -10, 164, 175, 60)
    shape(c, palm, glove, ow=7)
    for k in range(3):
        fx_ = -55 + k * 42 + 20
        shape(c, rrect(fx_ - 19, -20, 38, 60, 19), glove, ow=6)
    finger = rrect(-78, -120, 44, 140, 22)
    shape(c, finger, PAL["skin"], ow=6)
    shape(c, rrect(-80, -40, 48, 60, 18), glove, ow=6)
    thumb = rrect(-118, 30, 70, 44, 22)
    shape(c, thumb, glove, ow=6)
    c.restore()


# =============================================================== DASH CLOSE-UP (phone / radio)
def dash_set(c, t, cam, st):
    """Phone in mount (x~360) and radio unit (x~1500). st: phone_on(fn), radio_on(fn), hand(fn->(x,y,a) or None), radio_text"""
    cam.push(c, t, 0.4)
    bg_grad(c, "#0d1c22", "#16323a")
    props.draw_city(c, t, -600, y=-300, seed=2, blur=(30, 30), a=0.7, dark=0.35)
    cam.pop(c)
    cam.push(c, t, 1.0)
    dash = smooth_path([(-800, 1150), (400, 1100), (1400, 1080), (2600, 1120), (2600, 2600), (-800, 2600)], True, 0.3)
    c.drawPath(dash, skia.Paint(AntiAlias=True, Shader=lin((0, 1080), (0, 1900), ["#1a2d32", "#0a1417"])))
    c.drawPath(dash, stroke("ink", 8))
    # phone mount + phone
    shape(c, rrect(330, 1000, 60, 220, 16), "#1a2326")
    on = st.get("phone_on", lambda t: 1.0)(t)
    c.save(); c.translate(360, 760)
    body = rrect(-170, -330, 340, 660, 50)
    shape(c, body, "#1d2427", ow=7)
    sc = rrect(-150, -305, 300, 610, 36)
    c.drawPath(sc, fill("#050a0c"))
    if on > 0:
        c.save(); c.clipPath(sc, doAntiAlias=True)
        c.drawPath(sc, fill("#0f2f3c", on))
        text(c, "DISPATCH", 0, -220, 34, "white", "black", align="center", a=on)
        c.drawPath(circle(-74, -170, 9), fill("#45e07a", on))
        text(c, "ONLINE", -56, -160, 26, "#45e07a", "xbold", a=on)
        c.drawPath(rrect(-120, -110, 240, 150, 20), fill("#163e4c", on))
        text(c, "2:14 AM", 0, -45, 50, "white", "black", align="center", a=on)
        text(c, "SHIFT 6H 12M", 0, 5, 22, "#9fd0c8", "mono", align="center", a=on)
        c.drawPath(rrect(-120, 140, 240, 80, 40), fill("#e8384f", on))
        text(c, "GO OFFLINE", 0, 192, 30, "white", "black", align="center", a=on)
        c.restore()
        c.drawPath(sc, fill("#7fd8ff", 0.25 * on, blur=50, blend=skia.BlendMode.kPlus))
    c.restore()
    # radio unit
    rx, ry = 1500, 1000
    shape(c, rrect(rx - 330, ry - 150, 660, 300, 24), "#11191c", ow=7)
    ron = st.get("radio_on", lambda t: 1.0)(t)
    disp = rrect(rx - 250, ry - 90, 360, 110, 12)
    c.drawPath(disp, fill("#061012"))
    if ron > 0:
        col = st.get("radio_col", "#45e0d0")
        c.drawPath(disp, fill(col, 0.12 * ron))
        text(c, st.get("radio_text", "CH 4  DISPATCH"), rx - 70, ry - 20, 40, col, "mono", align="center", a=ron)
        c.drawPath(disp, fill(col, 0.25 * ron, blur=30, blend=skia.BlendMode.kPlus))
        c.drawPath(circle(rx - 225, ry + 60, 8), fill("#e8384f", ron))
    knob_ang = st.get("knob", lambda t: 0.0)(t)
    shape(c, circle(rx + 200, ry - 30, 70), "#2a3336", ow=6)
    c.save(); c.translate(rx + 200, ry - 30); c.rotate(knob_ang)
    c.drawPath(poly([(0, -20), (0, -60)], False), stroke("#cfd8d8", 8))
    c.restore()
    for k in range(6):
        shape(c, rrect(rx - 250 + k * 62, ry + 60, 48, 40, 8), "#1f2a2d", ow=3)
    # hand
    hd = st.get("hand")
    if hd:
        hx, hy, ha = hd(t)
        if ha > 0:
            gloved_hand(c, hx, hy, ang=-28)
    cam.pop(c)


# =============================================================== CURB FLASHBACK
def curb_set(c, t, cam, st):
    cam.push(c, t, 0.4)
    bg_grad(c, "#101a1e", "#22343a")
    props.draw_city(c, 0.5, 0, y=-120, seed=3, blur=(6, 6), dark=0.25)
    cam.pop(c)
    cam.push(c, t, 1.0)
    c.drawRect(skia.Rect.MakeLTRB(-600, 1380, W + 600, 2400), fill("#1c2427"))
    c.drawRect(skia.Rect.MakeLTRB(-600, 1380, W + 600, 1420), fill("#3a4447"))
    fx.light_cone(c, (880, 380), (520, 1450), (1240, 1450), "#ffd9a0", 0.22, 30)
    c.drawPath(poly([(900, 1400), (900, 380), (860, 360)], False), stroke("#0a1214", 16))
    props.cab_side(c, 180, 1760, 0, s=1.05, bob=False)
    pp = rig.base_pose(x=720, y=1700, s=1.25, view="front", t=t, seed=7, eye_shadow=1.0,
                       la=(28, -8), ra=(-28, 8), hand_l="open", hand_r="open")
    pp.update(rig.idle(t, 7, 0.4))
    PASS.draw(c, pp)
    cam.pop(c)


# =============================================================== DRIVER CLOSE-UP
def driver_close_set(c, t, cam, st):
    """Extreme close-up of driver; st: pale(fn), sweat(fn), siren(fn), expr"""
    cam.push(c, t, 0.3)
    bg_grad(c, "#0c1a20", "#1a333a")
    props.draw_city(c, t, 900, y=-300, seed=1, blur=(26, 18), dark=0.2)
    cam.pop(c)
    cam.push(c, t, 1.0)
    shape(c, rrect(680, 1000, 420, 1200, 120), "#1e3338", ow=7)
    pl = st.get("pale", lambda t: 0.0)(t)
    sw = st.get("sweat", lambda t: 0.0)(t)
    look = (noise(t * 2.2, 3) * 0.9, 0.1 * noise(t, 4))
    p = rig.base_pose(x=460, y=2050, s=2.5, view="3q", flip=-1, t=t, seed=11, expr=st.get("expr", "pale"), pale=pl, sweat=sw,
                      look=look, shake=st.get("shake", 0.3), key=("#ffb060", 0.25, -1), la=(10, 0), ra=(-10, 0))
    p.update(rig.idle(t, 11, 0.5))
    DRIVER.draw(c, p)
    sir = st.get("siren")
    if sir:
        props.siren_wash(c, t, sir(t))
    cam.pop(c)


# =============================================================== PICKUP CURB (trunk loading + witness)
CAB_X, CAB_Y, CAB_S = 650, 1500, 0.95
WIN_X, WIN_Y, WIN_W, WIN_H = 760, 330, 230, 290  # witness window in the building behind


@functools.lru_cache(maxsize=1)
def _pickup_bg():
    def d(c):
        bg_grad(c, "#0c171c", "#1b3036")
        # building facade behind the curb
        c.drawRect(skia.Rect.MakeLTRB(-600, -200, W + 600, 1250), fill("#162a2f"))
        for i in range(-4, 9):
            for j in range(4):
                x, y = i * 260 + 40, 60 + j * 300
                if abs(x - WIN_X) < 10 and abs(y - WIN_Y + 270) < 10:
                    continue
                c.drawPath(rect(x, y, 150, 200), fill("#0c1a1e"))
                c.drawPath(rect(x, y, 150, 200), stroke("#0a1316", 6))
                if rnd(i * 7 + j, 33) > 0.82:
                    c.drawPath(rect(x + 8, y + 8, 134, 184), fill("#6f8f8a", 0.18))
        c.drawRect(skia.Rect.MakeLTRB(-600, 1250, W + 600, 1290), fill("#24383d"))
        # sidewalk + street
        c.drawRect(skia.Rect.MakeLTRB(-600, 1290, W + 600, 1420), fill("#2a3538"))
        c.drawRect(skia.Rect.MakeLTRB(-600, 1420, W + 600, 2400), fill("#141c1f"))
        c.drawRect(skia.Rect.MakeLTRB(-600, 1412, W + 600, 1428), fill("#46565a"))
        # street lamp
        c.drawPath(poly([(1000, 1420), (1000, 420), (930, 400)], False), stroke("#0a1214", 18))
        shape(c, rrect(880, 385, 70, 26, 10), "#1b2629", ow=4)
    return record(d)


def witness_window(c, t, lit=1.0, glow=0.0):
    x, y, w, h = WIN_X, WIN_Y, WIN_W, WIN_H
    c.drawPath(rect(x - 10, y - 10, w + 20, h + 20), fill("#0a1316"))
    c.drawPath(rect(x, y, w, h), skia.Paint(AntiAlias=True, Shader=lin((x, y), (x, y + h), ["#ffd79a", "#f0a85a"])))
    # curtain
    sway = math.sin(t * 1.3) * 6
    c.drawPath(smooth_path([(x, y), (x + 70 + sway, y), (x + 50 + sway, y + h * 0.6), (x + 62, y + h), (x, y + h)], True, 0.3), fill("#a8543e"))
    # silhouette (head + shoulders) at the window
    sx = x + 140
    c.drawPath(oval(sx, y + h - 30, 70, 60), fill("#1a1210"))
    c.drawPath(circle(sx, y + h - 120, 42), fill("#1a1210"))
    c.drawPath(rect(x - 10, y + h / 2 - 5, w + 20, 10), fill("#0a1316"))
    c.drawPath(rect(x + w / 2 - 5, y - 10, 10, h + 20), fill("#0a1316"))
    c.drawPath(rect(x - 40, y - 40, w + 80, h + 80), fill("#ffb860", 0.18 * lit + 0.25 * glow, blur=40, blend=skia.BlendMode.kPlus))


def curb_load_set(c, t, cam, st):
    """Pickup at the curb. st: lift(fn t->0..1 bag), lid(fn t->0..1), witness_view(bool), win_glow(fn)"""
    cam.push(c, t, 0.6)
    c.drawPicture(_pickup_bg())
    witness_window(c, t, 1.0, st.get("win_glow", lambda t: 0.0)(t))
    cam.pop(c)
    cam.push(c, t, 1.0)
    fx.light_cone(c, (935, 410), (520, 1500), (1360, 1500), "#ffd9a0", 0.2, 30)
    lift = st.get("lift", lambda t: 1.0)(t)
    lid = st.get("lid", lambda t: 0.0)(t)
    wv = st.get("witness_view", False)
    props.cab_side(c, CAB_X, CAB_Y, t, s=CAB_S, bob=False, trunk_open=lid, driver_in=True, driver_lit=0.8 if wv else 0.2,
                   speed=0)
    # passenger + bag (behind the trunk, left of the car)
    px, py = CAB_X - 560, CAB_Y - 10
    if lift < 1.0:
        # bag path: ground -> chest -> over the trunk opening
        k = anim.in_out_cubic(lift)
        bx = px + 70 + 150 * k
        by = py - 60 - 260 * math.sin(k * math.pi * 0.62)
        if k > 0.75:
            by = py - 60 - 240 + (k - 0.75) * 4 * 70
        rot = -10 + 20 * k
    pose = rig.base_pose(x=px, y=py, s=1.05, view="side", flip=1, t=t, seed=7, eye_shadow=1.0,
                         ambient=("#060d10", 0.5 if wv else 0.2), lean=8)
    if lift < 1.0:
        dx, dy = (bx - px) / 1.05, (by - py) / 1.05
        sho = rig.SHO_Y
        pose["la"] = rig.ik(dx - 10, dy - sho, bend=-1)
        pose["ra"] = rig.ik(dx + 30, dy - sho + 10, bend=-1)
        pose["lean"] = 10 + 10 * math.sin(k * math.pi)
    else:
        pose.update(rig.idle(t, 7, 0.5))
    PASS.draw(c, pose)
    if lift < 1.0:
        props.duffel(c, bx, by + 40, w=260, h=120, col="#1e2422", rot=rot)
    if wv:
        # from the witness's angle the passenger is lost in the shadow of the open lid
        c.drawPath(oval(px + 40, py - 260, 200, 330), fill("#03080a", 0.75, blur=40))
    cam.pop(c)
    fx.rain(c, t, seed=41, n=150, speed=2300, angle=-10, length=70, a=0.33)
    fx.splashes(c, t, rect=(0, 1440, W, 300))


# =============================================================== DASH PHOTO (daughter)
def child_portrait(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    shape(c, rrect(-70, 60, 140, 140, 50), "#f2c94c", ow=5)          # yellow shirt
    for side in (-1, 1):
        shape(c, circle(side * 78, -40, 30), "#3a2a22", ow=5)        # pigtails
        c.drawPath(circle(side * 60, -48, 9), fill("#e8384f"))
    shape(c, circle(0, -10, 72), PAL["skin"], ow=5)
    c.drawPath(smooth_path([(-66, -30), (-40, -78), (0, -88), (40, -78), (66, -30), (30, -60), (-30, -60)], True, 0.3), fill("#3a2a22"))
    for ex in (-24, 24):
        c.drawPath(oval(ex, -8, 7, 9), fill("ink"))
    m = skia.Path(); m.moveTo(-18, 22); m.quadTo(0, 40, 18, 22)
    c.drawPath(m, stroke("ink", 5))
    c.drawPath(circle(-42, 14, 10), fill("#ff8fa8", 0.5))
    c.drawPath(circle(42, 14, 10), fill("#ff8fa8", 0.5))
    c.restore()


def photo_set(c, t, cam, st):
    cam.push(c, t, 0.4)
    bg_grad(c, "#0d1c22", "#16323a")
    props.draw_city(c, t, -700, y=-350, seed=2, blur=(34, 30), a=0.8, dark=0.3)
    cam.pop(c)
    cam.push(c, t, 1.0)
    dash = smooth_path([(-800, 1050), (400, 980), (1400, 990), (2600, 1050), (2600, 2600), (-800, 2600)], True, 0.3)
    c.drawPath(dash, skia.Paint(AntiAlias=True, Shader=lin((0, 980), (0, 1900), ["#1b2f35", "#0a1417"])))
    c.drawPath(dash, stroke("ink", 8))
    # speedometer edge (right)
    c.drawPath(circle(1060, 1350, 230), fill("#081114"))
    c.drawPath(circle(1060, 1350, 230), stroke("#2fb5a8", 5, 0.6))
    for k in range(10):
        a = math.radians(140 + k * 14)
        c.drawPath(poly([(1060 + math.cos(a) * 190, 1350 + math.sin(a) * 190), (1060 + math.cos(a) * 220, 1350 + math.sin(a) * 220)], False), stroke("#9fd0c8", 6))
    # polaroid
    c.save(); c.translate(500, 1060); c.rotate(-7 + math.sin(t * 1.1) * 0.6)
    c.drawPath(rrect(-210, -260, 420, 500, 8), fill("black", 0.5, blur=18))
    shape(c, rrect(-200, -250, 400, 480, 6), "#f4efe3", ow=5)
    ph = rrect(-170, -220, 340, 330, 4)
    c.drawPath(ph, skia.Paint(AntiAlias=True, Shader=lin((0, -220), (0, 110), ["#9fd3d0", "#f6d79a"])))
    c.save(); c.clipPath(ph, doAntiAlias=True)
    c.drawPath(circle(110, -150, 50), fill("#fff1c2", 0.9))
    child_portrait(c, 0, 10, 1.15)
    c.restore()
    c.drawPath(ph, stroke("ink", 3))
    text(c, "Maya, age 7", 0, 190, 40, "#3a3330", "semi", align="center")
    for tx, rot in ((-170, -30), (170, 30)):
        c.save(); c.translate(tx, -250); c.rotate(rot)
        c.drawPath(rect(-50, -16, 100, 32), fill("#efe6c2", 0.7))
        c.restore()
    c.restore()
    soft_light(c, 900, 1350, 600, "#ff9e4a", 0.18)
    light_sweep(c, t, 2.2, 0.16, region=(-300, 300, W + 300, 1900))
    cam.pop(c)
