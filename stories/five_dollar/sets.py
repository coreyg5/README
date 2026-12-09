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
    hook_rack(c, 500, 610, t, o.get("hooks", ("scarf", None, "umbrella")))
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
