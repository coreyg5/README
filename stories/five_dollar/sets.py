"""Background plates, set dressing and foreground layers for THE FIVE-DOLLAR MORNING.

Each set is split into layers drawn at different parallax depths:
  plate (wall, ceiling, floor)  depth 0.92
  mid   (door, hooks, props)    depth 1.0   <- characters live here
  fore  (plant, lamp edge)      depth 1.25, blurred
"""
import functools
import math

import skia

from engine import anim
from engine.bright import PB, P, night, lamp, five_bill, sparkle, INK
from engine.gfx import W, H, fill, stroke, shape, rrect, circle, oval, poly, smooth_path, lin, rad, record, text, mix

FLOOR_Y = 1430


# ------------------------------------------------------------------ entryway --
def _entry_plate(c):
    # ceiling strip + crown moulding
    c.drawRect(skia.Rect.MakeLTRB(-400, -400, W + 400, 210), fill("#fff1cf"))
    c.drawRect(skia.Rect.MakeLTRB(-400, 196, W + 400, 228), fill("#e9c98a"))
    c.drawPath(poly([(-400, 228), (W + 400, 228)], False), stroke(INK, 4))
    # wallpaper
    c.drawRect(skia.Rect.MakeLTRB(-400, 228, W + 400, 1040), fill(PB["wall"]))
    for i in range(-8, 28):
        x = i * 64
        c.drawRect(skia.Rect.MakeLTRB(x, 228, x + 22, 1040), fill(PB["wall2"], 0.7))
        for j in range(12):
            y = 270 + j * 66 + (33 if i % 2 else 0)
            c.drawPath(circle(x + 43, y, 5), fill("#fff6d8", 0.55))
    # wainscot (teal panels)
    c.drawRect(skia.Rect.MakeLTRB(-400, 1040, W + 400, FLOOR_Y), fill(PB["teal"]))
    c.drawRect(skia.Rect.MakeLTRB(-400, 1028, W + 400, 1056), fill("#f8efd8"))
    c.drawPath(poly([(-400, 1028), (W + 400, 1028)], False), stroke(INK, 4))
    c.drawPath(poly([(-400, 1056), (W + 400, 1056)], False), stroke(INK, 3))
    for i in range(-3, 9):
        x = i * 210 + 30
        r = rrect(x, 1090, 170, 290, 10)
        c.drawPath(r, fill(PB["teal2"], 0.55)); c.drawPath(r, stroke(PB["teal_dk"], 4))
    c.drawRect(skia.Rect.MakeLTRB(-400, FLOOR_Y - 34, W + 400, FLOOR_Y), fill("#f8efd8"))
    c.drawPath(poly([(-400, FLOOR_Y - 34), (W + 400, FLOOR_Y - 34)], False), stroke(INK, 3))
    # floor: wood planks in perspective
    c.drawRect(skia.Rect.MakeLTRB(-400, FLOOR_Y, W + 400, H + 400), fill(PB["floor"]))
    vx = W / 2
    for i in range(-14, 15):
        x0 = vx + i * 95
        x1 = vx + i * 260
        c.drawPath(poly([(x0, FLOOR_Y), (x1, H + 400)], False), stroke(PB["floor2"], 4))
    for k, y in enumerate((1500, 1600, 1730, 1890, 2080)):
        c.drawPath(poly([(-400, y), (W + 400, y)], False), stroke(PB["floor2"], 2.5, a=0.5))
    c.drawPath(poly([(-400, FLOOR_Y), (W + 400, FLOOR_Y)], False), stroke(INK, 4))
    # rug
    rug = poly([(150, 1560), (930, 1560), (1060, 1900), (20, 1900)])
    c.drawPath(rug, fill(PB["red"])); c.drawPath(rug, stroke(INK, 5))
    rug2 = poly([(195, 1590), (885, 1590), (995, 1870), (85, 1870)])
    c.drawPath(rug2, stroke(PB["mustard"], 8))
    # framed pictures + calendar
    for (x, y, w, h, col) in ((610, 330, 150, 120, "#8fd3f5"), (790, 300, 110, 150, "#f39a3d")):
        c.drawPath(rrect(x - 8, y - 8, w + 16, h + 16, 6), fill(PB["wood2"]))
        c.drawPath(rrect(x, y, w, h, 3), fill(col))
        c.drawPath(rrect(x - 8, y - 8, w + 16, h + 16, 6), stroke(INK, 4))
    c.drawPath(smooth_path([(620, 440), (660, 390), (700, 420), (740, 370), (760, 440)], False), stroke("#2f8a5a", 6))
    c.drawPath(circle(845, 360, 26), fill("#fff1a8")); c.drawPath(circle(845, 360, 26), stroke(INK, 3))


@functools.lru_cache(maxsize=1)
def entry_plate_pic():
    return record(_entry_plate)


def calendar(c, x, y, day=1, flip=0.0, a=1.0):
    """Wall calendar; flip 0..1 animates the top page tearing up."""
    c.drawPath(rrect(x, y, 170, 210, 8), fill("#ffffff"))
    c.drawPath(rrect(x, y, 170, 52, 8), fill(PB["red"]))
    c.drawPath(rrect(x, y, 170, 210, 8), stroke(INK, 4))
    text(c, "MAY", x + 85, y + 38, 30, "white", "black", align="center")
    c.save()
    if flip > 0:
        c.translate(x + 85, y + 52); c.scale(1, max(0.02, 1 - flip)); c.translate(-(x + 85), -(y + 52))
    text(c, str(day), x + 85, y + 170, 104, INK, "black", align="center")
    c.restore()
    for i in range(5):
        c.drawPath(circle(x + 25 + i * 30, y + 6, 6), fill(INK))


def door(c, x, y, w=380, h=880, t=0.0, slot_open=0.0, knock=0.0):
    """Front door with a brass mail slot (setup for the 3 a.m. grabber)."""
    c.drawPath(rrect(x - 26, y - 26, w + 52, h + 26, 6), fill("#fff6e0"))
    c.drawPath(rrect(x - 26, y - 26, w + 52, h + 26, 6), stroke(INK, 5))
    dx = anim.noise(t * 60, 4) * 6 * knock
    c.save(); c.translate(dx, 0)
    body = rrect(x, y, w, h, 4)
    c.drawPath(body, fill(PB["blue"]))
    c.drawPath(body, stroke(INK, 5))
    # window panes
    for i in range(3):
        r = rrect(x + 40 + i * 104, y + 50, 88, 170, 6)
        c.drawPath(r, fill(PB["sky"]))
        c.drawPath(poly([(x + 52 + i * 104, y + 200), (x + 116 + i * 104, y + 70)], False), stroke("white", 8, a=0.6))
        c.drawPath(r, stroke(INK, 4))
    for (yy, hh) in ((y + 280, 230), (y + 560, 260)):
        for i in range(2):
            r = rrect(x + 40 + i * 160, yy, 140, hh, 8)
            c.drawPath(r, fill(PB["blue_dk"], 0.5)); c.drawPath(r, stroke(INK, 3.5))
    # mail slot
    sx, sy, sw, sh = x + w / 2 - 80, y + 530, 160, 40
    c.drawPath(rrect(sx - 10, sy - 10, sw + 20, sh + 20, 8), fill(PB["brass_dk"]))
    c.drawPath(rrect(sx, sy, sw, sh, 4), fill("#1d1d24"))
    flap_h = sh * (1 - slot_open)
    c.drawPath(rrect(sx, sy, sw, max(4, flap_h), 4), fill(PB["brass"]))
    c.drawPath(rrect(sx - 10, sy - 10, sw + 20, sh + 20, 8), stroke(INK, 4))
    text(c, "MAIL", sx + sw / 2, sy + 28, 20, PB["brass_dk"], "black", align="center", a=1 - slot_open)
    # knob
    c.drawPath(circle(x + w - 54, y + 470, 22), fill(PB["brass"])); c.drawPath(circle(x + w - 54, y + 470, 22), stroke(INK, 4))
    c.drawPath(circle(x + w - 60, y + 463, 7), fill("white", 0.7))
    c.restore()


def hook_rack(c, x, y, t=0.0, items=("scarf", None, "umbrella")):
    board = rrect(x, y, 330, 46, 10)
    c.drawPath(board, fill(PB["wood"])); c.drawPath(board, stroke(INK, 4))
    for i in range(3):
        hx = x + 55 + i * 110
        c.drawPath(smooth_path([(hx, y + 24), (hx, y + 70), (hx + 18, y + 80)], False), stroke(INK, 13))
        c.drawPath(smooth_path([(hx, y + 24), (hx, y + 70), (hx + 18, y + 80)], False), stroke(PB["brass"], 7))
        it = items[i] if i < len(items) else None
        sway = 3 * anim.noise(t * 0.8, i + 3)
        if it == "scarf":
            c.save(); c.translate(hx, y + 70); c.rotate(sway)
            sc = smooth_path([(-30, 0), (30, 0), (26, 190), (6, 196), (4, 40), (-4, 40), (-8, 165), (-30, 160)], True, 0.25)
            shape(c, sc, PB["teal"], INK, 4)
            for k in range(4):
                c.drawPath(poly([(-28, 40 + k * 40), (28, 40 + k * 40)], False), stroke("#f8efd8", 8, a=0.8))
            c.restore()
        elif it == "umbrella":
            c.save(); c.translate(hx, y + 70); c.rotate(-sway)
            c.drawPath(smooth_path([(0, 0), (-14, 14), (0, 30)], False), stroke(INK, 7))
            um = smooth_path([(0, 30), (30, 120), (40, 230), (-40, 230), (-30, 120)], True, 0.3)
            shape(c, um, "#7a5cc7", INK, 4)
            c.drawPath(poly([(0, 30), (0, 250)], False), stroke(INK, 5))
            c.restore()


def plant(c, x, y, s=1.0, t=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    for i, (ang, ln) in enumerate(((-40, 260), (-15, 330), (10, 300), (35, 250), (-60, 200), (55, 210))):
        a = ang + 3 * anim.noise(t * 0.6, i)
        r = math.radians(a)
        tip = (math.sin(r) * ln, -math.cos(r) * ln)
        leaf = smooth_path([(0, 0), (tip[0] * 0.5 - 40 * math.cos(r), tip[1] * 0.5 - 40 * math.sin(r)), tip,
                            (tip[0] * 0.5 + 40 * math.cos(r), tip[1] * 0.5 + 40 * math.sin(r))], True, 0.4)
        shape(c, leaf, PB["green"] if i % 2 else PB["green_dk"], INK, 4)
    pot = poly([(-90, -10), (90, -10), (70, 170), (-70, 170)])
    shape(c, pot, PB["orange"], INK, 5)
    c.drawRect(skia.Rect.MakeLTRB(-96, -24, 96, 14), fill(PB["red_dk"]))
    c.restore()


def ceiling_lamp(c, x, y, t=0.0, on=1.0):
    sw = 2 * anim.noise(t * 0.5, 7)
    c.save(); c.translate(x, y); c.rotate(sw)
    c.drawPath(poly([(0, -400), (0, 60)], False), stroke(INK, 5))
    shade = smooth_path([(-90, 140), (-36, 60), (36, 60), (90, 140)], True, 0.2)
    shape(c, shade, PB["teal"], INK, 5)
    c.drawPath(oval(0, 142, 30, 12), fill("#fff4c8", 0.6 + 0.4 * on))
    c.restore()


def sunbeam(c, a=0.22):
    p = fill("#fff7d6", a, blur=26); p.setBlendMode(skia.BlendMode.kScreen)
    c.drawPath(poly([(-200, 200), (180, 200), (900, 1900), (300, 1900)]), p)


def entryway(c, t, cam, o):
    """o: dict of per-shot callables/values: night, slot_open, rita(c, t) [mid layer], extra(c, t), day."""
    nt = o.get("night", 0.0)
    nt = nt(t) if callable(nt) else nt
    cam.push(c, t, 0.92)
    c.drawPicture(entry_plate_pic())
    calendar(c, 840, 520, o.get("day", 1) if not callable(o.get("day")) else o["day"](t),
             o["flip"](t) if "flip" in o else 0.0)
    ceiling_lamp(c, 640, 0, t)
    cam.pop(c)
    cam.push(c, t, 1.0)
    door(c, 70, 560, t=t, slot_open=o["slot"](t) if "slot" in o else 0.0, knock=o["knock"](t) if "knock" in o else 0.0)
    hook_rack(c, 470, 900, t, o.get("hooks", ("scarf", None, None)))
    if "coat" in o:
        o["coat"](c, t)
    if "mid" in o:
        o["mid"](c, t)
    cam.pop(c)
    if nt <= 0:
        sunbeam(c, 0.16)
    cam.push(c, t, 1.25)
    c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(5, 5)))
    plant(c, 1010, 1790, 1.25, t)
    c.restore()
    cam.pop(c)
    if nt > 0:
        night(c, nt)
        cam.push(c, t, 0.92)
        lamp(c, 640, 150, 420, 0.7 * nt)
        cam.pop(c)


# ================================================================== CAST EXTRAS
from engine import stick as _stick

RITA_PJ = dict(_stick.RITA, top="cardigan", top_col="#9fd3f0", top_sh="#7ab6dc", trim="#9fd3f0", button="#ffffff", shoes="#e0413d")
BARISTA = dict(name="BARISTA", hair="comb", hair_col="#3a2a22", hair_sh="#2a1d18", top="cardigan", top_col="#3c8a43",
               top_sh="#2f6e36", trim="#f4efe4", button="#f4efe4", shoes="#222", glasses=False)
BAKER = dict(name="BAKER", hair="cap", hair_col="#ffffff", hair_sh="#dddddd", top="uniform", top_col="#f4efe4", top_sh="#d8d0bd",
             trim="#c9bfa8", button="#f39a3d", shoes="#222", glasses=False)
DRIVER = dict(name="DRIVER", hair="cap", hair_col="#2fb3a6", hair_sh="#1f8c84", top="uniform", top_col="#2fb3a6", top_sh="#1f8c84",
              trim="#166a66", button="#f6c34a", shoes="#222", glasses=True)
RITA_PJ_RIG = _stick.Stick(RITA_PJ)
CLERKS = {"coffee": _stick.Stick(BARISTA), "bagel": _stick.Stick(BAKER), "bus": _stick.Stick(DRIVER)}


# ================================================================== PROPS
def hanging_coat(c, x, y, t=0.0, inside_out=0.0, tape=0, bill_peek=0.0, sway=1.0):
    """Rita's red coat hanging from a hook at (x, y). tape: 0 none, 1 neat X, 2 peeled + re-stuck crooked."""
    st = _stick.RITA
    c.save(); c.translate(x, y); c.rotate(2.0 * sway * anim.noise(t * 0.7, 9))
    body = smooth_path([(-18, 0), (18, 0), (78, 40), (92, 120), (96, 380), (-96, 380), (-92, 120), (-78, 40)], True, 0.25)
    shape(c, body, st["top_col"], INK, 5)
    c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawPath(poly([(30, -10), (140, -10), (140, 400), (40, 400)]), fill(st["top_sh"], 0.5))
    c.restore()
    for sx in (-1, 1):  # sleeves hanging
        sl = smooth_path([(sx * 78, 40), (sx * 104, 70), (sx * 112, 300), (sx * 84, 304), (sx * 80, 110)], True, 0.3)
        shape(c, sl, st["top_sh"], INK, 4)
    col = smooth_path([(-40, 4), (0, 60), (40, 4), (22, -6), (0, 20), (-22, -6)], True, 0.2)
    shape(c, col, st["trim"], INK, 4)
    c.drawPath(poly([(0, 60), (0, 376)], False), stroke(st["trim"], 4))
    for yy in (120, 190, 260):
        c.drawPath(circle(10, yy, 8), fill(st["button"])); c.drawPath(circle(10, yy, 8), stroke(INK, 3))
    # pocket (viewer right)
    px, py = 52, 270
    if inside_out > 0:
        lin_ = smooth_path([(px - 26, py), (px + 26, py), (px + 22, py + 60 * inside_out), (px, py + 70 * inside_out), (px - 22, py + 60 * inside_out)], True, 0.4)
        shape(c, lin_, "#f4efe4", INK, 4)
    if bill_peek > 0:
        c.save(); c.clipPath(rrect(px - 60, py - 200, 120, 200, 0), doAntiAlias=True)
        five_bill(c, px + 4, py - 30 * bill_peek + 20, w=96, rot=-78)
        c.restore()
    c.drawPath(rrect(px - 30, py - 6, 60, 12, 4), fill(st["trim"])); c.drawPath(rrect(px - 30, py - 6, 60, 12, 4), stroke(INK, 3))
    if tape:
        for k, (a0, a1) in enumerate((((-40, -34), (40, 34)), ((-40, 34), (40, -34)))):
            if tape == 2 and k == 1:
                a0, a1 = (-36, 40), (44, -22)
            p0 = (px + a0[0], py + a0[1]); p1 = (px + a1[0], py + a1[1])
            c.drawPath(poly([p0, p1], False), stroke("#f2e6b8", 22, cap="butt", a=0.92))
            c.drawPath(poly([p0, p1], False), stroke(INK, 2, a=0.3, cap="butt"))
        if tape == 2:  # wrinkle where it was re-stuck
            c.drawPath(poly([(px - 6, py + 12), (px + 2, py + 2), (px + 8, py + 14)], False), stroke("#b9aa72", 3))
    c.restore()


def grabber(c, base, tip, open_=0.0, holding=True, glow=0.0):
    """Long metal reacher entering through the mail slot. base = slot point, tip = claw point."""
    bx, by = base; tx, ty = tip
    ang = math.degrees(math.atan2(ty - by, tx - bx))
    L = math.hypot(tx - bx, ty - by)
    c.save(); c.translate(bx, by); c.rotate(ang)
    c.drawPath(poly([(-500, 0), (L - 30, 0)], False), stroke(INK, 18))
    c.drawPath(poly([(-500, 0), (L - 30, 0)], False), stroke("#c9d1d8", 10))
    c.drawPath(poly([(-500, -3), (L - 30, -3)], False), stroke("#ffffff", 3, a=0.6))
    for k in range(1, 6):  # telescoping joints
        jx = L * k / 6
        c.drawPath(rrect(jx - 8, -10, 16, 20, 4), fill("#8f98a3")); c.drawPath(rrect(jx - 8, -10, 16, 20, 4), stroke(INK, 3))
    o = 10 + 22 * open_
    for sgn in (-1, 1):
        cl = smooth_path([(L - 34, sgn * 6), (L, sgn * o), (L + 26, sgn * (o - 10)), (L + 6, sgn * 2)], False, 0.3)
        c.drawPath(cl, stroke(INK, 12)); c.drawPath(cl, stroke("#8f98a3", 6))
    if holding:
        five_bill(c, L + 52, 0, w=110, rot=0)
    c.restore()


def phone(c, x, y, w=420, h=820, content=None, rec=True, t=0.0, a=1.0, stamp="03:00:00"):
    """Phone in screen space; content(c) draws the camera view into the screen rect (0,0,w,h)."""
    c.save(); c.translate(x, y)
    if a < 1:
        c.saveLayer(None, skia.Paint(Alphaf=a))
    c.drawPath(rrect(-14, -14, w + 28, h + 28, 54), fill("#000000", 0.35, blur=18))
    c.drawPath(rrect(-14, -14, w + 28, h + 28, 54), fill("#22232b"))
    c.drawPath(rrect(-14, -14, w + 28, h + 28, 54), stroke(INK, 5))
    scr = rrect(0, 0, w, h, 42)
    c.save(); c.clipPath(scr, doAntiAlias=True)
    c.drawRect(skia.Rect.MakeWH(w, h), fill("#0d0f14"))
    if content:
        content(c)
    if rec:
        blink = 1.0 if (t % 1.0) < 0.6 else 0.25
        c.drawPath(circle(48, 58, 13), fill("#ff3b3b", blink))
        text(c, "REC", 70, 68, 30, "white", "black")
        text(c, stamp, w - 28, 68, 26, "white", "mono", align="right")
        for (cx, cy, dx, dy) in ((26, 100, 1, 1), (w - 26, 100, -1, 1), (26, h - 26, 1, -1), (w - 26, h - 26, -1, -1)):
            c.drawPath(poly([(cx, cy + dy * 46), (cx, cy), (cx + dx * 46, cy)], False), stroke("white", 5, a=0.8))
    c.restore()
    c.drawPath(rrect(w / 2 - 60, 10, 120, 26, 13), fill("#000000"))
    if a < 1:
        c.restore()
    c.restore()


NIGHTVISION = skia.ColorFilters.Matrix([0.25, 0.5, 0.1, 0, 0.0,
                                         0.35, 0.75, 0.15, 0, 0.06,
                                         0.25, 0.5, 0.1, 0, 0.02,
                                         0, 0, 0, 1, 0])
GRAYCAM = skia.ColorFilters.Matrix([0.3, 0.55, 0.15, 0, 0.03, 0.3, 0.55, 0.15, 0, 0.03, 0.3, 0.55, 0.15, 0, 0.05, 0, 0, 0, 1, 0])


# ================================================================== COUNTERS (coffee / bagel / bus)
COUNTER = {
    "coffee": dict(wall="#c9894f", wall2="#b8763f", sign="COFFEE", sign_col="#3c8a43", counter="#7c4a24", top="#e9d3a8", menu=["LATTE  4", "DRIP   2", "MOCHA  5"]),
    "bagel": dict(wall="#2fb3a6", wall2="#1f8c84", sign="BAGELS", sign_col="#f39a3d", counter="#f4efe4", top="#c9894f", menu=["PLAIN  2", "SESAME 2", "EVERYTHING 3"]),
    "bus": dict(wall="#3d7de0", wall2="#2a58a8", sign="BUS PASS", sign_col="#f6c34a", counter="#8f98a3", top="#c9d1d8", menu=["DAY   5", "WEEK 20", "MONTH 60"]),
}


def _counter_plate(kind):
    k = COUNTER[kind]

    def draw(c):
        c.drawRect(skia.Rect.MakeLTRB(-400, -400, W + 400, H + 400), fill(k["wall"]))
        for i in range(-6, 24):
            c.drawRect(skia.Rect.MakeLTRB(i * 80, -400, i * 80 + 36, H + 400), fill(k["wall2"], 0.45))
        # sign
        c.drawPath(rrect(140, 240, 800, 170, 24), fill(INK))
        c.drawPath(rrect(150, 250, 780, 150, 18), fill(k["sign_col"]))
        text(c, k["sign"], 540, 358, 110, "white", "black", align="center", outline=INK, ow=10)
        text(c, k["sign"], 540, 358, 110, "white", "black", align="center")
        # menu board
        c.drawPath(rrect(560, 470, 380, 300, 14), fill("#1d2a24")); c.drawPath(rrect(560, 470, 380, 300, 14), stroke(INK, 6))
        for i, m in enumerate(k["menu"]):
            text(c, m, 590, 540 + i * 78, 40, "#f4efe4", "bold")
        if kind == "bus":
            c.drawPath(rrect(130, 480, 360, 270, 14), fill("#bfe3f2")); c.drawPath(rrect(130, 480, 360, 270, 14), stroke(INK, 6))
            c.drawPath(rrect(170, 560, 280, 110, 30), fill("#f6c34a")); c.drawPath(rrect(170, 560, 280, 110, 30), stroke(INK, 5))
            for wx in (190, 260, 330, 400):
                c.drawPath(rrect(wx, 575, 48, 40, 6), fill("#bfe3f2"))
            c.drawPath(circle(220, 675, 18), fill(INK)); c.drawPath(circle(400, 675, 18), fill(INK))
        else:
            for i in range(3):  # shelf with goods
                c.drawPath(rrect(130, 520 + i * 90, 360, 14, 4), fill(PB["wood_dk"]))
                for j in range(4):
                    gx = 160 + j * 86
                    if kind == "coffee":
                        c.drawPath(rrect(gx, 460 + i * 90, 50, 60, 8), fill(["#e0413d", "#f6c34a", "#2fb3a6", "#f4efe4"][(i + j) % 4]))
                        c.drawPath(rrect(gx, 460 + i * 90, 50, 60, 8), stroke(INK, 3.5))
                    else:
                        c.drawPath(oval(gx + 26, 500 + i * 90, 34, 20), fill("#d79a52")); c.drawPath(oval(gx + 26, 500 + i * 90, 34, 20), stroke(INK, 3.5))
                        c.drawPath(oval(gx + 26, 498 + i * 90, 10, 5), fill(k["wall"]))
    return draw


@functools.lru_cache(maxsize=4)
def counter_plate_pic(kind):
    return record(_counter_plate(kind))


def counter_front(c, kind):
    k = COUNTER[kind]
    c.drawPath(rrect(-100, 1180, W + 200, 60, 8), fill(k["top"])); c.drawPath(rrect(-100, 1180, W + 200, 60, 8), stroke(INK, 6))
    c.drawRect(skia.Rect.MakeLTRB(-100, 1240, W + 200, H + 400), fill(k["counter"]))
    c.drawPath(poly([(-100, 1240), (W + 200, 1240)], False), stroke(INK, 5))
    for i in range(-1, 8):
        c.drawPath(rrect(i * 180 + 30, 1290, 140, 300, 10), stroke(mix(k["counter"], "#000000", 0.25), 5))
    # register
    c.drawPath(rrect(700, 1040, 230, 150, 14), fill("#8f98a3")); c.drawPath(rrect(700, 1040, 230, 150, 14), stroke(INK, 5))
    c.drawPath(rrect(724, 1060, 180, 56, 6), fill("#1d2a24"))
    text(c, "$5.00", 814, 1102, 38, "#7cf29a", "mono", align="center")


def counter_scene(c, t, cam, kind, clerk_pose, rita_pose=None, extra=None, cash_drawer=0.0, gray=False):
    if gray:
        c.saveLayer(None, skia.Paint(ColorFilter=GRAYCAM))
    cam.push(c, t, 0.9)
    c.drawPicture(counter_plate_pic(kind))
    cam.pop(c)
    cam.push(c, t, 1.0)
    CLERKS[kind].draw(c, clerk_pose) if not callable(clerk_pose) else clerk_pose(c)
    counter_front(c, kind)
    if extra:
        extra(c, t)
    cam.pop(c)
    cam.push(c, t, 1.12)
    if rita_pose:
        rita_pose(c)
    cam.pop(c)
    if gray:
        c.restore()


# ================================================================== HALLWAY + STAIRS
def _hall_plate(c):
    c.drawRect(skia.Rect.MakeLTRB(-400, -1400, W + 400, H + 400), fill("#bfe3c9"))
    for i in range(-6, 24):
        c.drawRect(skia.Rect.MakeLTRB(i * 90, -1400, i * 90 + 8, 1100), fill("#a9d4b6"))
    c.drawRect(skia.Rect.MakeLTRB(-400, 1100, W + 400, 1500), fill(PB["wood"]))
    c.drawPath(poly([(-400, 1100), (W + 400, 1100)], False), stroke(INK, 4))
    c.drawRect(skia.Rect.MakeLTRB(-400, 1500, W + 400, H + 400), fill("#c9b48f"))
    c.drawPath(poly([(-400, 1500), (W + 400, 1500)], False), stroke(INK, 4))
    for i in range(-4, 14):
        c.drawPath(poly([(i * 120, 1500), (i * 200 - 300, H + 400)], False), stroke("#b39d78", 3))
    # Rita's door 1B (left)
    c.drawPath(rrect(60, 760, 300, 740, 6), fill(PB["blue"])); c.drawPath(rrect(60, 760, 300, 740, 6), stroke(INK, 5))
    c.drawPath(rrect(150, 820, 120, 60, 8), fill(PB["brass"])); c.drawPath(rrect(150, 820, 120, 60, 8), stroke(INK, 4))
    text(c, "1B", 210, 866, 40, INK, "black", align="center")
    c.drawPath(rrect(130, 1180, 160, 36, 6), fill(PB["brass_dk"]))
    c.drawPath(circle(320, 1140, 16), fill(PB["brass"])); c.drawPath(circle(320, 1140, 16), stroke(INK, 3))
    # staircase rising right to the upper floor
    steps = 9
    for i in range(steps):
        x0 = 520 + i * 70
        y0 = 1500 - i * 92
        c.drawRect(skia.Rect.MakeLTRB(x0, y0 - 92, W + 400, y0), fill("#d8a066" if i % 2 else "#c48a52"))
        c.drawPath(poly([(x0, y0 - 92), (W + 400, y0 - 92)], False), stroke(INK, 4))
        c.drawPath(poly([(x0, y0 - 92), (x0, y0)], False), stroke(INK, 4))
    # upper landing + Pell's door 2B
    c.drawRect(skia.Rect.MakeLTRB(-400, -1400, W + 400, -40), fill("#f6d36b"))
    c.drawRect(skia.Rect.MakeLTRB(-400, -60, W + 400, 0), fill(PB["wood"]))
    c.drawPath(poly([(-400, 0), (W + 400, 0)], False), stroke(INK, 5))
    c.drawPath(rrect(150, -760, 300, 700, 6), fill(PB["red"])); c.drawPath(rrect(150, -760, 300, 700, 6), stroke(INK, 5))
    c.drawPath(rrect(240, -700, 120, 60, 8), fill(PB["brass"])); c.drawPath(rrect(240, -700, 120, 60, 8), stroke(INK, 4))
    text(c, "2B", 300, -654, 40, INK, "black", align="center")
    # banister
    for i in range(steps):
        bx = 560 + i * 70
        c.drawPath(poly([(bx, 1460 - i * 92), (bx, 1260 - i * 92)], False), stroke(INK, 7))
    c.drawPath(poly([(520, 1270), (520 + steps * 70, 1270 - steps * 92)], False), stroke(PB["wood_dk"], 20))
    c.drawPath(poly([(520, 1270), (520 + steps * 70, 1270 - steps * 92)], False), stroke(INK, 3))


@functools.lru_cache(maxsize=1)
def hall_plate_pic():
    r = skia.PictureRecorder()
    cv = r.beginRecording(skia.Rect.MakeLTRB(-400, -1400, W + 400, H + 400))
    _hall_plate(cv)
    return r.finishRecordingAsPicture()


def hallway(c, t, cam, mid=None):
    cam.push(c, t, 0.95)
    c.drawPicture(hall_plate_pic())
    cam.pop(c)
    cam.push(c, t, 1.0)
    if mid:
        mid(c, t)
    cam.pop(c)
    sunbeam(c, 0.1)


# ================================================================== CORKBOARD
def corkboard(c, t):
    c.drawRect(skia.Rect.MakeLTRB(-400, -400, W + 400, H + 400), fill("#c98d55"))
    rng = [(anim.rnd(i, 3) * (W + 400) - 200, anim.rnd(i, 4) * (H + 400) - 200) for i in range(500)]
    for (x, y) in rng:
        c.drawPath(circle(x, y, 3), fill("#9e6a3a", 0.6))
    c.drawPath(rrect(30, 140, W - 60, 1680, 20), stroke(PB["wood_dk"], 30))


def photo(c, x, y, w, h, draw, rot=0.0, label=None, pin="#e0413d", a=1.0, stamp=0.0):
    c.save(); c.translate(x, y); c.rotate(rot)
    if a < 1:
        c.saveLayer(None, skia.Paint(Alphaf=a))
    c.drawPath(rrect(-w / 2 - 18, -h / 2 - 18, w + 36, h + 90, 6), fill("#000000", 0.3, blur=12))
    c.drawPath(rrect(-w / 2 - 18, -h / 2 - 18, w + 36, h + 90, 6), fill("#fbf8ef"))
    c.save(); c.clipPath(rrect(-w / 2, -h / 2, w, h, 2), doAntiAlias=True)
    c.translate(-w / 2, -h / 2)
    draw(c)
    c.restore()
    c.drawPath(rrect(-w / 2, -h / 2, w, h, 2), stroke(INK, 3))
    if label:
        text(c, label, 0, h / 2 + 52, 36, INK, "black", align="center")
    c.drawPath(circle(0, -h / 2 - 4, 16), fill(pin)); c.drawPath(circle(0, -h / 2 - 4, 16), stroke(INK, 3.5))
    if stamp > 0:
        k = 1 + 0.6 * (1 - anim.out_back(min(1, stamp)))
        c.save(); c.rotate(-14); c.scale(k, k)
        text(c, "FAKE", 0, 30, 96, "#e0413d", "black", align="center", a=min(1, stamp * 2), outline="#e0413d", ow=0)
        c.drawPath(rrect(-150, -60, 300, 116, 12), stroke("#e0413d", 9, a=min(1, stamp * 2)))
        c.restore()
    if a < 1:
        c.restore()
    c.restore()


# ================================================================== BASEMENT
def _basement_plate(c):
    c.drawRect(skia.Rect.MakeLTRB(-400, -400, W + 400, H + 400), fill("#8a9bc4"))
    for j in range(-3, 30):
        for i in range(-4, 14):
            x = i * 150 + (75 if j % 2 else 0)
            y = j * 70
            c.drawPath(rrect(x + 4, y + 4, 142, 62, 6), fill("#9fb0d6" if (i + j) % 3 else "#8798c2"))
    c.drawRect(skia.Rect.MakeLTRB(-400, 1460, W + 400, H + 400), fill("#6b7aa3"))
    c.drawPath(poly([(-400, 1460), (W + 400, 1460)], False), stroke(INK, 5))
    for (y, col) in ((180, "#c97a3a"), (230, "#8f98a3")):  # pipes
        c.drawPath(poly([(-400, y), (W + 400, y)], False), stroke(INK, 34)); c.drawPath(poly([(-400, y), (W + 400, y)], False), stroke(col, 24))
    # desk
    c.drawPath(rrect(80, 1180, 920, 50, 8), fill(PB["wood"])); c.drawPath(rrect(80, 1180, 920, 50, 8), stroke(INK, 5))
    for lx in (120, 940):
        c.drawPath(rrect(lx, 1230, 30, 240, 4), fill(PB["wood_dk"])); c.drawPath(rrect(lx, 1230, 30, 240, 4), stroke(INK, 4))


@functools.lru_cache(maxsize=1)
def basement_plate_pic():
    return record(_basement_plate)


def printer(c, x, y, s=1.0, t=0.0, low_ink=0.0, feed=None):
    """Desktop printer; feed(t)-> progress 0..1 of the current sheet; low_ink 0..1 blinking light amount."""
    c.save(); c.translate(x, y); c.scale(s, s)
    body = rrect(-220, -170, 440, 200, 26)
    c.drawPath(body, fill("#e9e4d6")); c.drawPath(body, stroke(INK, 6))
    c.drawPath(rrect(-170, -230, 340, 70, 10), fill("#d8d0bd")); c.drawPath(rrect(-170, -230, 340, 70, 10), stroke(INK, 5))
    c.drawPath(rrect(-180, -40, 360, 26, 8), fill("#2b2b33"))
    if feed is not None:
        k = feed
        c.save(); c.clipPath(rrect(-260, -40, 520, 400, 0), doAntiAlias=True)
        five_bill(c, 0, -20 + 150 * k, w=300, smudge=1.0)
        c.restore()
    c.drawPath(rrect(110, -140, 90, 46, 8), fill("#1d2a24"))
    on = 1.0 if (t % 0.7) < 0.4 else 0.15
    lc = "#ff3b3b" if low_ink > 0 else "#7cf29a"
    c.drawPath(circle(-170, -110, 14), fill(lc, on if low_ink > 0 else 1.0)); c.drawPath(circle(-170, -110, 14), stroke(INK, 3))
    if low_ink > 0:
        c.drawPath(circle(-170, -110, 40), fill("#ff3b3b", 0.35 * on * low_ink, blur=12))
    c.restore()


def bulb(c, x, y, t, a=1.0):
    sw = 3 * math.sin(t * 1.3)
    c.save(); c.translate(x, y); c.rotate(sw)
    c.drawPath(poly([(0, -500), (0, 0)], False), stroke(INK, 5))
    c.drawPath(circle(0, 34, 30), fill("#fff1a8")); c.drawPath(circle(0, 34, 30), stroke(INK, 4))
    c.drawPath(rrect(-16, -2, 32, 18, 3), fill("#8f98a3"))
    c.restore()


def money_stack(c, x, y, n=6, w=200, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot)
    for i in range(n):
        five_bill(c, (anim.rnd(i, 8) - 0.5) * 10, -i * 14, w=w, rot=(anim.rnd(i, 9) - 0.5) * 6)
    c.restore()


# ================================================================== NOTEPAD
def notepad(c, t, t0, items, checks=None):
    c.drawRect(skia.Rect.MakeLTRB(-400, -400, W + 400, H + 400), fill(PB["wood"]))
    for i in range(-6, 30):
        c.drawPath(poly([(-400, i * 70), (W + 400, i * 70 + 40)], False), stroke(PB["wood2"], 6, a=0.5))
    pad = rrect(150, 260, 780, 1100, 12)
    c.drawPath(pad, fill("#000000", 0.3, blur=16))
    c.drawPath(pad, fill("#fff1a8")); c.drawPath(pad, stroke(INK, 6))
    c.drawPath(rrect(150, 260, 780, 90, 12), fill("#e0413d")); c.drawPath(rrect(150, 260, 780, 90, 12), stroke(INK, 5))
    for i in range(12):
        y = 420 + i * 78
        c.drawPath(poly([(170, y), (910, y)], False), stroke("#8fb8e0", 3))
    c.drawPath(poly([(250, 360), (250, 1350)], False), stroke("#e0413d", 3, a=0.7))
    return pad


# ================================================================== MAP
SHOPS = {"home": (300, 1180), "coffee": (760, 980), "bagel": (700, 600), "bus": (300, 440)}


def _map_plate(c):
    c.drawRect(skia.Rect.MakeLTRB(-400, -400, W + 400, H + 400), fill("#f4efe4"))
    for i in range(-4, 14):
        for j in range(-4, 24):
            col = ["#cfe8c4", "#e9dcc4", "#f6e2b5", "#d9e6f2"][int(anim.rnd(i * 31 + j, 5) * 4)]
            c.drawPath(rrect(i * 220 + 40, j * 220 + 40, 160, 160, 18), fill(col))
            c.drawPath(rrect(i * 220 + 40, j * 220 + 40, 160, 160, 18), stroke("#c9bfa8", 3))
    c.drawPath(smooth_path([(-400, 1500), (200, 1420), (600, 1560), (1100, 1450), (1500, 1520)], False), stroke("#8fd3f5", 70))
    c.drawPath(rrect(820, 160, 300, 360, 30), fill("#9fd18a")); c.drawPath(rrect(820, 160, 300, 360, 30), stroke("#6fae63", 4))
    for (x, y) in ((900, 260), (1000, 320), (920, 420)):
        c.drawPath(circle(x, y, 34), fill("#5bb85a")); c.drawPath(circle(x, y, 34), stroke("#3c8a43", 4))


@functools.lru_cache(maxsize=1)
def map_plate_pic():
    return record(_map_plate)


def map_pin(c, x, y, label, col, k=1.0, icon=None):
    if k <= 0:
        return
    c.save(); c.translate(x, y); c.scale(k, k)
    pin = smooth_path([(0, 0), (-40, -60), (-36, -104), (0, -124), (36, -104), (40, -60)], True, 0.4)
    c.drawPath(pin, fill("#000000", 0.25, blur=8))
    shape(c, pin, col, INK, 5)
    c.drawPath(circle(0, -84, 22), fill("white"))
    w = text_w_safe(label, 34) + 40
    c.drawPath(rrect(-w / 2, 14, w, 52, 26), fill(INK))
    text(c, label, 0, 52, 34, "white", "black", align="center")
    c.restore()


def text_w_safe(s, size):
    from engine.gfx import text_w
    return text_w(s, "black", size)


def face_token(c, x, y, rig, r=56, expr="neutral", col="#e0413d"):
    """Round map token with the character's head."""
    c.drawPath(circle(x, y, r + 10), fill(col)); c.drawPath(circle(x, y, r + 10), stroke(INK, 5))
    c.save(); c.translate(x, y + 2); c.scale(r / 120, r / 120)
    c.translate(0, -_stick.HEAD_Y)
    rig._head(c, _stick.pose(expr=expr, blink=0.0), "front", 0)
    c.restore()


# ================================================================== EXTERIOR
def _building_plate(c):
    c.drawRect(skia.Rect.MakeLTRB(-400, -1600, W + 400, H + 400), fill("#8fd3f5"))
    for (x, y, r) in ((180, -1300, 80), (820, -1150, 110)):
        c.drawPath(circle(x, y, r), fill("white", 0.9)); c.drawPath(circle(x + r * 0.8, y + 10, r * 0.7), fill("white", 0.9))
    # siding
    c.drawRect(skia.Rect.MakeLTRB(60, -1000, 1020, 1500), fill("#9fd3f0"))
    for i in range(70):
        y = -1000 + i * 36
        c.drawPath(poly([(60, y), (1020, y)], False), stroke("#7ab6dc", 3))
    c.drawPath(rrect(60, -1000, 960, 2500, 0), stroke(INK, 6))
    c.drawPath(poly([(20, -1000), (540, -1300), (1060, -1000)]), fill(PB["red_dk"]))
    c.drawPath(poly([(20, -1000), (540, -1300), (1060, -1000)]), stroke(INK, 6))
    # upstairs windows (Pell = right)
    for wx in (160, 640):
        c.drawPath(rrect(wx, -760, 280, 340, 8), fill("#fff6d8")); c.drawPath(rrect(wx, -760, 280, 340, 8), stroke(INK, 6))
        c.drawPath(rrect(wx - 20, -430, 320, 30, 6), fill("#f4efe4")); c.drawPath(rrect(wx - 20, -430, 320, 30, 6), stroke(INK, 4))
    # downstairs window + door
    c.drawPath(rrect(640, 320, 280, 320, 8), fill("#fff6d8")); c.drawPath(rrect(640, 320, 280, 320, 8), stroke(INK, 6))
    c.drawPath(rrect(200, 700, 280, 800, 6), fill(PB["blue"])); c.drawPath(rrect(200, 700, 280, 800, 6), stroke(INK, 6))
    c.drawPath(rrect(150, 640, 380, 70, 6), fill(PB["red"])); c.drawPath(rrect(150, 640, 380, 70, 6), stroke(INK, 5))
    # ground: lawn + sidewalk + street
    c.drawRect(skia.Rect.MakeLTRB(-400, 1500, W + 400, 1620), fill("#5bb85a"))
    c.drawRect(skia.Rect.MakeLTRB(-400, 1620, W + 400, 1760), fill("#d9d3c4"))
    c.drawRect(skia.Rect.MakeLTRB(-400, 1760, W + 400, H + 400), fill("#5a5f6b"))
    for x in range(-300, 1400, 240):
        c.drawPath(rrect(x, 1850, 140, 16, 6), fill("#f6c34a"))
    c.drawPath(poly([(-400, 1500), (W + 400, 1500)], False), stroke(INK, 5))


@functools.lru_cache(maxsize=1)
def building_plate_pic():
    r = skia.PictureRecorder()
    cv = r.beginRecording(skia.Rect.MakeLTRB(-400, -1600, W + 400, H + 400))
    _building_plate(cv)
    return r.finishRecordingAsPicture()


def police_car(c, x, y, t, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    body = smooth_path([(-300, 0), (-300, -110), (-180, -130), (-110, -230), (130, -230), (200, -130), (300, -110), (300, 0)], True, 0.15)
    shape(c, body, "#f4efe4", INK, 6)
    c.save(); c.clipPath(body, doAntiAlias=True)
    c.drawRect(skia.Rect.MakeLTRB(-320, -120, 320, -40), fill("#1f3f8f"))
    c.restore()
    for wx in (-90, 40):
        c.drawPath(rrect(wx, -215, 110, 80, 10), fill("#bfe3f2")); c.drawPath(rrect(wx, -215, 110, 80, 10), stroke(INK, 4))
    text(c, "POLICE", 0, -62, 50, "white", "black", align="center")
    for wx in (-180, 180):
        c.drawPath(circle(wx, 0, 56), fill(INK)); c.drawPath(circle(wx, 0, 26), fill("#8f98a3"))
    ph = (t * 3) % 1
    c.drawPath(rrect(-60, -262, 60, 34, 8), fill("#e0413d", 1 if ph < 0.5 else 0.4))
    c.drawPath(rrect(0, -262, 60, 34, 8), fill("#3d7de0", 1 if ph >= 0.5 else 0.4))
    c.drawPath(rrect(-60, -262, 120, 34, 8), stroke(INK, 4))
    c.restore()
