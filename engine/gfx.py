"""Drawing primitives on top of skia-python: palette, paints, outlined shapes, glows, text."""
import functools
import os

import numpy as np
import skia

W, H = 1080, 1920

# ---------------------------------------------------------------- palette ----
PAL = {
    "ink": "#0a1216",
    "night": "#071015",
    "navy": "#0d1c25",
    "deep": "#10242c",
    "teal": "#1c3c42",
    "teal2": "#285056",
    "teal3": "#3a6a6c",
    "sea": "#5d8e8a",
    "fog": "#8fb1ab",
    "green": "#3c5b4b",
    "olive": "#56613f",
    "amber": "#ffc36b",
    "orange": "#f0954a",
    "warm": "#ffdca0",
    "pink": "#ff3d7f",
    "red": "#e8384f",
    "blood": "#b3202f",
    "cash": "#86b07c",
    "cash2": "#5a8a5b",
    "paper": "#efe8d8",
    "paper2": "#d9d0bc",
    "skin": "#f3f0e8",
    "skin_sh": "#c3cccb",
    "white": "#ffffff",
    "black": "#000000",
    "teal_ui": "#2fb5a8",
}


def hexrgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def C(c, a=1.0):
    """Color from palette key, hex string or rgb tuple -> skia int color."""
    if isinstance(c, int):
        return c
    if isinstance(c, str):
        c = PAL.get(c, c)
        r, g, b = hexrgb(c)
    else:
        r, g, b = c[:3]
    a = max(0.0, min(1.0, a))
    return skia.ColorSetARGB(int(a * 255), int(r), int(g), int(b))


def mix(c1, c2, t):
    a = hexrgb(PAL.get(c1, c1)) if isinstance(c1, str) else c1
    b = hexrgb(PAL.get(c2, c2)) if isinstance(c2, str) else c2
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- paints -----
def fill(c, a=1.0, blur=0.0, blend=None, shader=None):
    p = skia.Paint(AntiAlias=True, Color=C(c, a))
    if blur > 0:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend is not None:
        p.setBlendMode(blend)
    if shader is not None:
        p.setShader(shader)
        p.setAlphaf(a)
    return p


def stroke(c, w, a=1.0, cap="round", join="round", blur=0.0, dash=None, blend=None):
    p = skia.Paint(AntiAlias=True, Color=C(c, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w)
    p.setStrokeCap({"round": skia.Paint.kRound_Cap, "butt": skia.Paint.kButt_Cap, "square": skia.Paint.kSquare_Cap}[cap])
    p.setStrokeJoin({"round": skia.Paint.kRound_Join, "miter": skia.Paint.kMiter_Join, "bevel": skia.Paint.kBevel_Join}[join])
    if blur > 0:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make(list(dash), 0))
    if blend is not None:
        p.setBlendMode(blend)
    return p


def _cc(c):
    """color spec: 'key' | '#hex' | (r,g,b) | ('key', alpha) | ((r,g,b), alpha)"""
    if isinstance(c, tuple) and len(c) == 2:
        return C(c[0], c[1])
    return C(c)


def lin(p0, p1, cols, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], [_cc(c) for c in cols], pos)


def rad(center, r, cols, pos=None):
    return skia.GradientShader.MakeRadial(skia.Point(*center), r, [_cc(c) for c in cols], pos)


# ---------------------------------------------------------------- paths ------
def poly(pts, closed=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


def smooth_path(pts, closed=True, tension=0.5):
    """Catmull-Rom -> cubic bezier through points."""
    p = skia.Path()
    n = len(pts)
    if n < 3:
        return poly(pts, closed)
    p.moveTo(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        p.cubicTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        p.close()
    return p


def rrect(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p


def oval(cx, cy, rx, ry):
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry))
    return p


def circle(cx, cy, r):
    p = skia.Path()
    p.addCircle(cx, cy, r)
    return p


def rect(x, y, w, h):
    p = skia.Path()
    p.addRect(skia.Rect.MakeXYWH(x, y, w, h))
    return p


# ---------------------------------------------------------------- shapes -----
OUT = 5.0  # default outline width at 1080p


def shape(c, path, col, outline="ink", ow=OUT, a=1.0, shader=None):
    """Flat fill + dark outline (the core illustration look)."""
    if shader is not None:
        c.drawPath(path, fill(col, a, shader=shader))
    else:
        c.drawPath(path, fill(col, a))
    if outline and ow > 0:
        c.drawPath(path, stroke(outline, ow, a))


def glow(c, path, col, blur=30, a=0.6, blend=skia.BlendMode.kPlus):
    c.drawPath(path, fill(col, a, blur=blur, blend=blend))


def soft_light(c, cx, cy, r, col, a=0.5, blend=skia.BlendMode.kPlus):
    """Radial light pool."""
    sh = rad((cx, cy), r, [(col, a), (col, a * 0.35), (col, 0.0)], [0, 0.45, 1])
    p = skia.Paint(AntiAlias=True, Shader=sh)
    p.setBlendMode(blend)
    c.drawCircle(cx, cy, r, p)


def shadow(c, path, a=0.45, blur=18, dx=0, dy=10):
    c.save()
    c.translate(dx, dy)
    c.drawPath(path, fill("black", a, blur=blur))
    c.restore()


def limb(c, pts, width, col, outline="ink", ow=OUT):
    """Thick rounded limb through points (outline under fill)."""
    path = poly(pts, closed=False)
    if outline:
        c.drawPath(path, stroke(outline, width + ow * 2))
    c.drawPath(path, stroke(col, width))


# ---------------------------------------------------------------- text -------
FONT_DIR = "/usr/share/fonts/opentype/inter"
FONTS = {
    "black": f"{FONT_DIR}/Inter-Black.otf",
    "xbold": f"{FONT_DIR}/Inter-ExtraBold.otf",
    "bold": f"{FONT_DIR}/Inter-Bold.otf",
    "semi": f"{FONT_DIR}/Inter-SemiBold.otf",
    "med": f"{FONT_DIR}/Inter-Medium.otf",
    "display": f"{FONT_DIR}/InterDisplay-Black.otf",
    "mono": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
}


@functools.lru_cache(maxsize=None)
def typeface(name):
    path = FONTS.get(name, name)
    if not os.path.exists(path):
        path = FONTS["bold"]
    return skia.Typeface.MakeFromFile(path)


@functools.lru_cache(maxsize=512)
def font(name, size):
    f = skia.Font(typeface(name), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    return f


def text_w(s, name, size, track=0.0):
    f = font(name, size)
    return f.measureText(s) + track * size * max(0, len(s) - 1)


def text(c, s, x, y, size, col="white", name="xbold", align="left", a=1.0, track=0.0,
         outline=None, ow=0, shadow_a=0.0, shadow_blur=8, shadow_dy=4):
    """Draw string; (x,y) baseline. align left/center/right. track = letter spacing in em."""
    f = font(name, size)
    w = text_w(s, name, size, track)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    def _draw(paint, dx=0, dy=0):
        if track == 0:
            c.drawString(s, x + dx, y + dy, f, paint)
        else:
            cx = x + dx
            for ch in s:
                c.drawString(ch, cx, y + dy, f, paint)
                cx += f.measureText(ch) + track * size
    if shadow_a > 0:
        _draw(fill("black", shadow_a * a, blur=shadow_blur), 0, shadow_dy)
    if outline and ow > 0:
        p = stroke(outline, ow, a)
        _draw(p)
    _draw(fill(col, a))
    from . import check
    if check.active() and a >= 0.15:
        check.add(c, "text", x, y - size * 0.8, x + w, y + size * 0.25, s)
    return w


# ---------------------------------------------------------------- textures ---
@functools.lru_cache(maxsize=8)
def grain_image(seed, w=540, h=960):
    rng = np.random.default_rng(seed)
    n = rng.normal(128, 38, (h, w)).clip(0, 255).astype(np.uint8)
    rgba = np.dstack([n, n, n, np.full_like(n, 255)])
    return skia.Image.fromarray(rgba)


@functools.lru_cache(maxsize=4)
def paper_image(seed=1, w=512, h=512):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 8, w // 8))
    import cv2
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    n += rng.normal(0, 0.35, (h, w))
    n = ((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)
    rgba = np.dstack([n, n, n, np.full_like(n, 255)])
    return skia.Image.fromarray(rgba)


def texture_overlay(c, rect_path, seed=1, a=0.08, blend=skia.BlendMode.kOverlay, scale=2.0):
    img = paper_image(seed)
    sh = img.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Matrix.Scale(scale, scale))
    p = skia.Paint(AntiAlias=True, Shader=sh)
    p.setAlphaf(a)
    p.setBlendMode(blend)
    c.drawPath(rect_path, p)


def record(fn, w=W, h=H, pad=400):
    """Record drawing into a reusable skia Picture (for static background plates)."""
    r = skia.PictureRecorder()
    cv = r.beginRecording(skia.Rect.MakeLTRB(-pad, -pad, w + pad, h + pad))
    fn(cv)
    return r.finishRecordingAsPicture()


def trim(paint, a, b=None):
    """Apply a trim path effect (draw-on) when it is not a no-op."""
    if b is None:
        a, b = 0.0, a
    eff = skia.TrimPathEffect.Make(max(0.0, a), min(1.0, b))
    if eff is not None:
        paint.setPathEffect(eff)
    return paint
