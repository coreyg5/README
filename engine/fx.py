"""Environmental effects: rain, glass droplets, fog, bokeh, light cones, vignette, grain, grading."""
import math

import skia

from . import anim
from .anim import rnd
from .gfx import W, H, C, fill, stroke, poly, circle, oval, rad, lin, grain_image


def rain(c, t, seed=1, n=160, speed=2600, angle=12, length=70, width=2.2, col="#b9d6d6", a=0.35,
         rect=(0, 0, W, H), depth_layers=3):
    """Falling rain streaks; several depth layers (far = thin/slow/faint)."""
    x0, y0, w, h = rect
    ang = math.radians(angle)
    dx, dy = math.sin(ang), math.cos(ang)
    for L in range(depth_layers):
        k = (L + 1) / depth_layers  # 1 = nearest
        cnt = int(n * (1.2 - k * 0.5))
        p = stroke(col, width * (0.5 + k * 0.8), a * (0.35 + 0.65 * k), cap="round")
        sp = speed * (0.55 + 0.45 * k)
        ln = length * (0.5 + 0.6 * k)
        path = skia.Path()
        for i in range(cnt):
            rx = rnd(i, seed + L * 31)
            ry = rnd(i, seed + L * 31 + 7)
            off = rnd(i, seed + L * 31 + 13)
            yy = (ry * (h + ln) + t * sp * (0.85 + 0.3 * off)) % (h + ln) - ln
            xx = (rx * (w + 200) + yy * dx / dy) % (w + 200) - 100
            path.moveTo(x0 + xx, y0 + yy)
            path.lineTo(x0 + xx + dx * ln, y0 + yy + dy * ln)
        c.drawPath(path, p)


def splashes(c, t, seed=3, n=40, rect=(0, 1500, W, 420), col="#cfe3e3", a=0.5):
    """Tiny ground splash rings."""
    x0, y0, w, h = rect
    for i in range(n):
        per = 0.5 + rnd(i, seed) * 0.6
        ph = ((t + rnd(i, seed + 1) * 5) % per) / per
        cycle = int((t + rnd(i, seed + 1) * 5) / per)
        x = x0 + rnd(i * 13 + cycle, seed + 2) * w
        y = y0 + rnd(i * 7 + cycle, seed + 3) * h
        r = 4 + ph * 18
        c.drawPath(oval(x, y, r, r * 0.3), stroke(col, 2, a * (1 - ph)))


def glass_drops(c, t, rect, seed=5, n=70, a=0.55, slide=10, col="#d4e8e8"):
    """Rain on a window/windshield: static beads + a few sliding drops with trails."""
    x0, y0, w, h = rect
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x0, y0, w, h), doAntiAlias=True)
    for i in range(n):
        x = x0 + rnd(i, seed) * w
        y = y0 + rnd(i, seed + 1) * h
        r = 2 + rnd(i, seed + 2) ** 2 * 7
        c.drawPath(circle(x, y, r), fill("#0a1418", a * 0.45))
        c.drawPath(circle(x - r * 0.3, y - r * 0.35, r * 0.45), fill(col, a))
    for i in range(slide):
        per = 2.5 + rnd(i, seed + 9) * 3
        ph = ((t + rnd(i, seed + 4) * 9) % per) / per
        x = x0 + rnd(i + int((t + rnd(i, seed + 4) * 9) / per) * 17, seed + 5) * w
        y = y0 + anim.in_quad(ph) * h * 1.1
        trail = poly([(x, y - 60 * ph - 10), (x + 1, y)], False)
        c.drawPath(trail, stroke(col, 3, a * 0.35))
        c.drawPath(circle(x, y, 5), fill(col, a * 0.9))
    c.restore()


def fog(c, t, seed=7, n=7, y=1200, h=500, col="#8fb1ab", a=0.12, speed=18, scale=1.0):
    for i in range(n):
        x = ((rnd(i, seed) * (W + 800) + t * speed * (0.5 + rnd(i, seed + 1))) % (W + 800)) - 400
        yy = y + (rnd(i, seed + 2) - 0.5) * h
        rx = (260 + rnd(i, seed + 3) * 260) * scale
        c.drawPath(oval(x, yy, rx, rx * 0.35), fill(col, a, blur=60 * scale))


def bokeh(c, t, lights, a=1.0, blur=14):
    """lights: list of (x, y, r, color, alpha, seed). Gently pulsing."""
    for (x, y, r, col, al, sd) in lights:
        k = 0.85 + 0.15 * anim.noise(t * 0.8, sd)
        c.drawPath(circle(x, y, r), fill(col, al * a * k, blur=blur, blend=skia.BlendMode.kPlus))


def light_cone(c, apex, left, right, col="#ffd9a0", a=0.25, blur=20):
    p = poly([apex, left, right])
    sh = lin(apex, ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2), [(col, a), (col, 0)])
    pt = skia.Paint(AntiAlias=True, Shader=sh)
    pt.setBlendMode(skia.BlendMode.kPlus)
    if blur:
        pt.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    c.drawPath(p, pt)


def vignette(c, a=0.65, inner=0.45):
    sh = rad((W / 2, H / 2), H * 0.62, [("black", 0), ("black", 0), ("black", a)], [0, inner, 1])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=sh))


def grain(c, t, a=0.06, fps=30):
    img = grain_image(int(t * fps) % 6)
    sh = img.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(), skia.Matrix.Scale(2, 2))
    p = skia.Paint(Shader=sh)
    p.setAlphaf(a)
    p.setBlendMode(skia.BlendMode.kOverlay)
    c.drawRect(skia.Rect.MakeWH(W, H), p)


def grade(c, shadows="#0b2a33", a=0.18, warm=None):
    """Teal shadow grade (multiply-ish) + optional warm screen lift."""
    p = fill(shadows, a)
    p.setBlendMode(skia.BlendMode.kMultiply)
    c.drawRect(skia.Rect.MakeWH(W, H), fill("#7fb6bf", a, blend=skia.BlendMode.kMultiply))
    if warm:
        col, wa = warm
        c.drawRect(skia.Rect.MakeWH(W, H), fill(col, wa, blend=skia.BlendMode.kScreen))


def flash(c, a, col="white"):
    if a > 0:
        c.drawRect(skia.Rect.MakeWH(W, H), fill(col, a))


def darken(c, a, col="#050b0e"):
    if a > 0:
        c.drawRect(skia.Rect.MakeWH(W, H), fill(col, a))


def scanlines(c, a=0.12, gap=6, rect=(0, 0, W, H)):
    x, y, w, h = rect
    p = skia.Path()
    yy = y
    while yy < y + h:
        p.addRect(skia.Rect.MakeXYWH(x, yy, w, gap / 2))
        yy += gap
    c.drawPath(p, fill("black", a))


def lightning(t, strikes, dur=0.35):
    """Returns flash intensity for thunder strikes at given times."""
    v = 0.0
    for s in strikes:
        d = t - s
        if 0 <= d < dur:
            v = max(v, (1 - d / dur) * (0.6 + 0.4 * math.sin(d * 60)))
    return max(0.0, v)
