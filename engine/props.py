"""Reusable props & set pieces: city strip, cab (side / rear / top), cash, signs, trees, poles, station."""
import functools
import math

import skia

from . import anim
from .anim import rnd
from .gfx import (W, H, C, PAL, fill, stroke, shape, poly, smooth_path, rrect, circle, oval, rect, lin, rad, mix,
                  text, text_w, record, soft_light, glow)

CAB = "#c99b3e"
CAB_SH = "#9c7526"


# ------------------------------------------------------------------ city -----
@functools.lru_cache(maxsize=4)
def city_strip(seed=1, length=2600, ground=1000, tall=900, signs=True):
    """Tileable strip of night buildings (Picture), x in [0, length]."""
    def draw(c):
        x = 0
        i = 0
        while x < length:
            bw = 140 + rnd(i, seed) * 170
            bh = 260 + rnd(i, seed + 1) * tall
            top = ground - bh
            base = mix("#0f2229", "#1d3a40", rnd(i, seed + 2))
            shape(c, rect(x, top, bw, bh + 20), base, ow=3)
            # roof detail
            if rnd(i, seed + 3) > 0.5:
                shape(c, rect(x + bw * 0.2, top - 26, bw * 0.25, 26), base, ow=3)
            # windows
            cols = int(bw // 38)
            rows = int(bh // 56)
            for r in range(rows):
                for k in range(cols):
                    v = rnd(i * 997 + r * 31 + k, seed + 4)
                    wx = x + 14 + k * 38
                    wy = top + 22 + r * 56
                    if wx + 20 > x + bw - 8:
                        continue
                    if v > 0.72:
                        col = "#ffcf7a" if v > 0.86 else "#7fd0c6"
                        c.drawPath(rect(wx, wy, 20, 30), fill(col, 0.85))
                        c.drawPath(rect(wx - 6, wy - 6, 32, 42), fill(col, 0.25, blur=10, blend=skia.BlendMode.kPlus))
                    else:
                        c.drawPath(rect(wx, wy, 20, 30), fill("#0a171c", 0.9))
            # neon sign
            if signs and rnd(i, seed + 5) > 0.62:
                word = ["BAR", "24H", "PAWN", "HOTEL", "OPEN", "DINER", "LOANS"][int(rnd(i, seed + 6) * 7)]
                ncol = ["#ff3d7f", "#ff5a4e", "#45e0d0", "#ffb347"][int(rnd(i, seed + 7) * 4)]
                sx = x + bw * 0.5
                sy = ground - 300 - rnd(i, seed + 8) * 200
                vertical = rnd(i, seed + 9) > 0.5 and len(word) <= 5
                if vertical:
                    bh2 = len(word) * 58 + 30
                    c.drawPath(rrect(sx - 36, sy, 72, bh2, 10), fill("#0a1114", 0.95))
                    c.drawPath(rrect(sx - 36, sy, 72, bh2, 10), stroke(ncol, 4, 0.8))
                    for j, ch in enumerate(word):
                        text(c, ch, sx, sy + 62 + j * 58, 50, ncol, "black", align="center")
                    c.drawPath(rrect(sx - 50, sy - 10, 100, bh2 + 20, 20), fill(ncol, 0.35, blur=34, blend=skia.BlendMode.kPlus))
                else:
                    tw = text_w(word, "black", 54) + 40
                    c.drawPath(rrect(sx - tw / 2, sy, tw, 80, 10), fill("#0a1114", 0.95))
                    text(c, word, sx, sy + 60, 54, ncol, "black", align="center")
                    c.drawPath(rrect(sx - tw / 2 - 10, sy - 10, tw + 20, 100, 20), fill(ncol, 0.35, blur=34, blend=skia.BlendMode.kPlus))
            x += bw + 6 + rnd(i, seed + 10) * 30
            i += 1
        # street lamps
        for j in range(int(length // 520) + 1):
            lx = j * 520 + 140
            c.drawPath(poly([(lx, ground + 20), (lx, ground - 420), (lx + 60, ground - 440)], False), stroke("#0a1418", 10))
            c.drawPath(circle(lx + 66, ground - 432, 12), fill("#ffd9a0"))
            c.drawPath(circle(lx + 66, ground - 432, 120), fill("#ffb860", 0.25, blur=50, blend=skia.BlendMode.kPlus))
        # wet street
        c.drawPath(rect(0, ground, length, 600), fill("#0b161b"))
    return record(draw, length, 1600, 0)


def draw_city(c, t, speed, y=0, seed=1, blur=(14, 2), a=1.0, dark=0.0, length=2600):
    """Scrolling city through a window. speed px/s (+ = world moves right)."""
    pic = city_strip(seed)
    off = (t * speed) % length
    c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(*blur), Alphaf=a))
    for k in (-1, 0, 1):
        c.save()
        c.translate(off + k * length - length * 0.3, y)
        c.drawPicture(pic)
        c.restore()
    c.restore()
    if dark:
        c.drawRect(skia.Rect.MakeLTRB(-500, -500, W + 500, H + 500), fill("#050b0e", dark))


# ------------------------------------------------------------------ cash -----
def cash_brick(c, x, y, w=260, h=110, rot=0, a=1.0, band=True):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    # stack edge
    shape(c, rrect(-w / 2, -h / 2 + 16, w, h, 10), "#4f7a52", a=a)
    for i in range(5):
        c.drawPath(poly([(-w / 2 + 6, -h / 2 + 30 + i * 12), (w / 2 - 6, -h / 2 + 30 + i * 12)], False), stroke("#2e4a33", 2, a))
    top = rrect(-w / 2, -h / 2, w, h * 0.62, 10)
    shape(c, top, PAL["cash"], a=a)
    c.drawPath(oval(0, -h / 2 + h * 0.31, 26, 22), stroke("#4c7a50", 4, a))
    text(c, "100", -w / 2 + 14, -h / 2 + 30, 22, "#3f6a45", "black", a=a)
    text(c, "100", w / 2 - 14, -h / 2 + h * 0.58, 22, "#3f6a45", "black", align="right", a=a)
    if band:
        c.drawPath(rect(-22, -h / 2 - 2, 44, h + 20), fill("#e9dcc0", a))
        c.drawPath(rect(-22, -h / 2 - 2, 44, h + 20), stroke("ink", 3, a))
        c.drawPath(rect(-22, -h / 2 + 28, 44, 10), fill("#c4374a", a))
    c.restore()


def duffel(c, x, y, w=300, h=170, col="#2a2f2b", a=1.0, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot)
    body = smooth_path([(-w / 2, 0), (-w / 2 + 20, -h * 0.8), (w / 2 - 20, -h * 0.8), (w / 2, 0), (w / 2 - 20, h * 0.2), (-w / 2 + 20, h * 0.2)], True, 0.5)
    shape(c, body, col, a=a)
    c.drawPath(poly([(-w / 2 + 30, -h * 0.55), (w / 2 - 30, -h * 0.55)], False), stroke("#555", 4, a))
    hd = skia.Path(); hd.moveTo(-50, -h * 0.8); hd.quadTo(0, -h * 1.3, 50, -h * 0.8)
    c.drawPath(hd, stroke("ink", 16, a)); c.drawPath(hd, stroke(col, 9, a))
    c.restore()


# ------------------------------------------------------------------ cab ------
def wheel(c, x, y, r, t, speed=1.0):
    shape(c, circle(x, y, r), "#15191b", ow=5)
    c.drawPath(circle(x, y, r * 0.58), fill("#6d7578"))
    c.drawPath(circle(x, y, r * 0.58), stroke("ink", 4))
    ang = t * speed * 360 * 3
    c.save(); c.translate(x, y); c.rotate(ang)
    for k in range(5):
        c.rotate(72)
        c.drawPath(poly([(0, 0), (0, r * 0.52)], False), stroke("#3a4245", 6))
    c.restore()
    c.drawPath(circle(x, y, r * 0.16), fill("#2a3134"))


def _veh(c, l, t, r, b, name):
    from . import check
    if check.active():
        check.add(c, "vehicle", l, t, r, b, name)


def cab_side(c, x, y, t, s=1.0, speed=1.0, lights=True, bob=True, dark=0.0, sign_on=1.0, trunk_open=0.0, driver_in=False, driver_lit=0.0):
    """Side view sedan facing right. (x, y) = ground point under car centre."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    _veh(c, -432, -280, 432, 10, "cab")
    b = (math.sin(t * 9) * 2.5 + anim.noise(t * 3, 4) * 3) if bob else 0
    # shadow
    c.drawPath(oval(0, 4, 420, 26), fill("black", 0.55, blur=12))
    c.save(); c.translate(0, b)
    body = smooth_path([(-430, -60), (-420, -150), (-300, -165), (-180, -270), (120, -272), (230, -170), (400, -150), (432, -90), (420, -45), (-420, -45)], True, 0.22)
    shape(c, body, CAB, ow=6)
    c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawPath(rect(-460, -110, 920, 80), fill(CAB_SH))
    c.drawPath(poly([(-460, -160), (460, -160)], False), stroke("#e8c46a", 5, 0.6))
    # checker band
    for k in range(18):
        c.drawPath(rect(-360 + k * 40, -128, 20, 14), fill("#1b1b1b" if k % 2 == 0 else "#efe6cf"))
    c.restore()
    c.drawPath(body, stroke("ink", 6))
    # windows
    win = smooth_path([(-262, -170), (-170, -255), (110, -257), (200, -172)], True, 0.15)
    shape(c, win, "#10242b", ow=5)
    c.save(); c.clipPath(win, doAntiAlias=True)
    if driver_in:
        c.drawPath(oval(95, -150, 70, 40), fill("#3e4a33"))
        c.drawPath(circle(95, -200, 40), fill(PAL["skin"]))
        c.drawPath(circle(95, -200, 40), stroke("ink", 4))
        c.drawPath(circle(112, -198, 4.5), fill("ink"))
        cap = smooth_path([(52, -212), (58, -240), (95, -248), (132, -236), (140, -214)], True, 0.3)
        c.drawPath(cap, fill("#3d463f")); c.drawPath(cap, stroke("ink", 3))
        c.drawPath(rrect(110, -218, 46, 9, 4), fill("#2b322d"))
        if driver_lit:
            c.drawPath(circle(95, -200, 70), fill("#ffd9a0", 0.35 * driver_lit, blur=20, blend=skia.BlendMode.kPlus))
    c.drawPath(poly([(-200, -150), (-120, -270), (-80, -270), (-160, -150)]), fill("#6fa3a0", 0.25))
    c.restore()
    c.drawPath(poly([(-30, -258), (-24, -168)], False), stroke("ink", 12))
    # door lines & handles
    c.drawPath(poly([(-30, -165), (-34, -50)], False), stroke("ink", 3.5))
    c.drawPath(poly([(200, -165), (206, -50)], False), stroke("ink", 3.5))
    c.drawPath(rrect(-120, -150, 40, 10, 5), fill("ink"))
    c.drawPath(rrect(100, -150, 40, 10, 5), fill("ink"))
    if trunk_open > 0:
        c.drawPath(rrect(-425, -172, 130, 26, 6), fill("#07100f"))
        c.save(); c.translate(-292, -168); c.rotate(-trunk_open * 78)
        lid = smooth_path([(0, 0), (-138, 6), (-140, -14), (-4, -22)], True, 0.1)
        shape(c, lid, CAB_SH, ow=5)
        c.restore()
    # roof sign
    sign = rrect(-90, -310, 170, 42, 10)
    shape(c, sign, "#f3e7c4" if sign_on > 0.5 else "#8a8270", ow=5)
    text(c, "TAXI", -5, -279, 30, "#20262a", "black", align="center")
    if sign_on > 0.5:
        c.drawPath(rrect(-110, -330, 210, 82, 30), fill("#ffd98a", 0.35 * sign_on, blur=26, blend=skia.BlendMode.kPlus))
    # lights
    if lights:
        c.drawPath(rrect(400, -125, 30, 30, 8), fill("#fff2c8"))
        c.drawPath(rrect(-432, -125, 24, 34, 6), fill("#ff2f3f"))
        c.drawPath(circle(-430, -108, 60), fill("#ff2f3f", 0.45, blur=26, blend=skia.BlendMode.kPlus))
        c.drawPath(circle(420, -110, 70), fill("#fff0c0", 0.4, blur=26, blend=skia.BlendMode.kPlus))
    c.restore()
    wheel(c, -255, -42, 64, t, speed)
    wheel(c, 265, -42, 64, t, speed)
    if dark:
        c.drawPath(oval(0, -150, 470, 200), fill("#050b0e", dark, blur=30))
    c.restore()


def cab_rear(c, x, y, t, s=1.0, trunk_jolt=0.0, plate="7KX-418", brake=0.0, dark=0.0):
    """Rear view of the cab. (x, y) = ground point under centre."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    _veh(c, -400, -475, 400, 10, "cab (rear)")
    b = math.sin(t * 8) * 2 + anim.noise(t * 2.5, 6) * 3
    c.drawPath(oval(0, 6, 420, 30), fill("black", 0.6, blur=14))
    # tyres
    shape(c, rrect(-360, -120, 90, 125, 18), "#121517")
    shape(c, rrect(270, -120, 90, 125, 18), "#121517")
    c.save(); c.translate(0, b)
    body = smooth_path([(-400, -60), (-395, -250), (-300, -300), (-240, -470), (240, -470), (300, -300), (395, -250), (400, -60), (0, -45)], True, 0.18)
    shape(c, body, CAB, ow=6)
    c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawPath(rect(-420, -150, 840, 110), fill(CAB_SH))
    c.restore(); c.drawPath(body, stroke("ink", 6))
    # rear window
    rw = smooth_path([(-215, -455), (215, -455), (270, -315), (-270, -315)], True, 0.1)
    shape(c, rw, "#0f2328", ow=5)
    c.save(); c.clipPath(rw, doAntiAlias=True)
    c.drawPath(circle(-60, -380, 46), fill("#0a1215"))  # passenger head silhouette
    c.drawPath(poly([(-130, -360), (-100, -455), (-60, -455), (-90, -360)]), fill("#7fb0ad", 0.15))
    c.restore()
    # trunk lid (jolts)
    j = trunk_jolt
    c.save(); c.translate(0, -j * 16); c.rotate(-j * 1.2)
    lid = smooth_path([(-300, -300), (300, -300), (330, -205), (-330, -205)], True, 0.1)
    shape(c, lid, mix(CAB, "#000000", 0.08), ow=5)
    c.drawPath(rrect(-26, -250, 52, 16, 6), fill("ink"))
    c.restore()
    # tail lights
    for sx in (-1, 1):
        tl = rrect(sx * 330 - 50, -250, 100, 60, 12)
        shape(c, tl, "#ff2f3f", ow=4)
        c.drawPath(circle(sx * 330, -220, 90 + brake * 40), fill("#ff2f3f", 0.5 + brake * 0.3, blur=30, blend=skia.BlendMode.kPlus))
    # plate
    pl = rrect(-110, -175, 220, 72, 8)
    shape(c, pl, "#f2efe6", ow=4)
    text(c, plate, 0, -124, 46, "#1c2a44", "black", align="center")
    # bumper
    shape(c, rrect(-410, -100, 820, 56, 20), "#2a2f31", ow=5)
    c.restore()
    if dark:
        c.drawPath(oval(0, -250, 460, 300), fill("#050b0e", dark, blur=30))
    c.restore()


def cab_top(c, x, y, s=1.0, rot=0, t=0.0, beams=True):
    """Top-down cab facing up (-y)."""
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    if beams:
        cone = poly([(-40, -150), (40, -150), (190, -720), (-190, -720)])
        sh = lin((0, -150), (0, -720), [("#ffe6b0", 0.5), ("#ffe6b0", 0.0)])
        p = skia.Paint(AntiAlias=True, Shader=sh); p.setBlendMode(skia.BlendMode.kPlus)
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
        c.drawPath(cone, p)
    c.drawPath(rrect(-80, -150, 160, 310, 40), fill("black", 0.6, blur=14))
    body = rrect(-70, -150, 140, 300, 40)
    shape(c, body, CAB, ow=5)
    shape(c, rrect(-55, -80, 110, 60, 14), "#10242b", ow=4)
    shape(c, rrect(-55, 40, 110, 50, 14), "#10242b", ow=4)
    shape(c, rrect(-30, -10, 60, 26, 6), "#f3e7c4", ow=3)
    for sx in (-1, 1):
        c.drawPath(circle(sx * 45, -146, 10), fill("#fff3cc"))
        c.drawPath(circle(sx * 48, 146, 10), fill("#ff2f3f"))
        c.drawPath(circle(sx * 48, 150, 34), fill("#ff2f3f", 0.5, blur=16, blend=skia.BlendMode.kPlus))
    c.restore()


# ------------------------------------------------------------------ roadside -
def pine(c, x, y, h, col="#0d1c1e", a=1.0):
    w = h * 0.42
    pts = [(x, y - h)]
    tiers = 5
    for i in range(1, tiers + 1):
        yy = y - h + h * i / tiers
        ww = w * i / tiers
        pts.append((x + ww, yy))
        pts.append((x + ww * 0.45, yy - h * 0.04))
    pts.append((x + 8, y))
    pts.append((x - 8, y))
    for i in range(tiers, 0, -1):
        yy = y - h + h * i / tiers
        ww = w * i / tiers
        pts.append((x - ww * 0.45, yy - h * 0.04))
        pts.append((x - ww, yy))
    c.drawPath(poly(pts), fill(col, a))


def pole(c, x, y, h, col="#0b1416"):
    c.drawPath(poly([(x, y), (x, y - h)], False), stroke(col, 16))
    c.drawPath(poly([(x - 60, y - h + 30), (x + 60, y - h + 30)], False), stroke(col, 10))


def road_sign(c, x, y, lines, w=420, h=230, col="#1f6b43", a=1.0, glow_a=0.0, post=True):
    if post:
        c.drawPath(poly([(x - w * 0.3, y + h / 2), (x - w * 0.3, y + h / 2 + 500)], False), stroke("#2a3134", 14, a))
        c.drawPath(poly([(x + w * 0.3, y + h / 2), (x + w * 0.3, y + h / 2 + 500)], False), stroke("#2a3134", 14, a))
    p = rrect(x - w / 2, y - h / 2, w, h, 18)
    shape(c, p, col, a=a, ow=6)
    c.drawPath(rrect(x - w / 2 + 10, y - h / 2 + 10, w - 20, h - 20, 12), stroke("#f2f2ea", 4, a))
    n = len(lines)
    for i, (s, size) in enumerate(lines):
        yy = y - h / 2 + (i + 1) * h / (n + 1) + size * 0.35
        text(c, s, x, yy, size, "#f2f2ea", "black", align="center", a=a)
    if glow_a:
        c.drawPath(p, fill("#e8ffe8", glow_a, blur=20, blend=skia.BlendMode.kPlus))


def police_car_side(c, x, y, t, s=1.0, lights=1.0, flip=1):
    c.save(); c.translate(x, y); c.scale(s * flip, s)
    _veh(c, -412, -270, 412, 10, "police car")
    c.drawPath(oval(0, 4, 400, 24), fill("black", 0.55, blur=12))
    body = smooth_path([(-410, -55), (-400, -150), (-280, -162), (-170, -262), (120, -262), (220, -165), (390, -145), (412, -85), (400, -45), (-400, -45)], True, 0.22)
    shape(c, body, "#e9ecee", ow=6)
    c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawPath(rect(-440, -150, 900, 110), fill("#16223a"))
    c.restore(); c.drawPath(body, stroke("ink", 6))
    win = smooth_path([(-250, -168), (-160, -245), (100, -247), (190, -170)], True, 0.15)
    shape(c, win, "#10242b", ow=5)
    text(c, "POLICE", 0, -82, 52, "#e9ecee", "black", align="center")
    bar = rrect(-80, -290, 160, 30, 8)
    shape(c, bar, "#222", ow=4)
    ph = (t * 2.2) % 1
    red = lights * (1 if ph < 0.5 else 0.15)
    blue = lights * (0.15 if ph < 0.5 else 1)
    c.drawPath(rrect(-76, -287, 72, 24, 6), fill("#ff2a3a", 0.3 + 0.7 * red))
    c.drawPath(rrect(4, -287, 72, 24, 6), fill("#2a7bff", 0.3 + 0.7 * blue))
    c.drawPath(circle(-40, -275, 220), fill("#ff2a3a", 0.35 * red, blur=60, blend=skia.BlendMode.kPlus))
    c.drawPath(circle(40, -275, 220), fill("#2a7bff", 0.35 * blue, blur=60, blend=skia.BlendMode.kPlus))
    wheel(c, -245, -40, 62, 0, 0)
    wheel(c, 255, -40, 62, 0, 0)
    c.restore()


def siren_wash(c, t, a=0.3, rate=2.2):
    ph = (t * rate) % 1
    red = 1 if ph < 0.5 else 0.15
    blue = 1 - red + 0.15
    c.drawRect(skia.Rect.MakeWH(W, H), fill("#ff2a3a", a * red * 0.5, blend=skia.BlendMode.kPlus))
    c.drawRect(skia.Rect.MakeWH(W, H), fill("#2a7bff", a * blue * 0.5, blend=skia.BlendMode.kPlus))


# ---- checker: text drawn inside props (roof signs, cash bands, plates) is part of the world, not a label
def _as_prop(fn):
    import functools
    from . import check

    @functools.wraps(fn)
    def wrapped(*a, **k):
        with check.layer("prop"):
            return fn(*a, **k)
    return wrapped


for _n in ("city_strip", "draw_city", "cash_brick", "duffel", "wheel", "cab_side", "cab_rear", "cab_top", "pine", "pole",
           "road_sign", "police_car_side", "siren_wash"):
    globals()[_n] = _as_prop(globals()[_n])
