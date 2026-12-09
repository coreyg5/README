"""Bright cartoon series toolkit: palette, day/night lighting, 1-2 word captions, shared props.

Night is the same set as day with a blue wash, then warm practical lights added back on top
(the look of the reference videos).
"""
import math

import skia

from . import anim
from .anim import clamp, out_back, spring
from .gfx import W, H, C, fill, stroke, text, text_w, rrect, circle, oval, poly, smooth_path, lin, rad, mix, shape

INK = "#16161c"

PB = {
    "wall": "#f6d36b", "wall2": "#efc152", "wall_sh": "#d9a53c",
    "cream": "#fff4d6", "paper": "#fff8e8",
    "teal": "#2fb3a6", "teal2": "#1f8c84", "teal_dk": "#166a66",
    "blue": "#3d7de0", "blue_dk": "#2a58a8", "sky": "#8fd3f5",
    "red": "#e0413d", "red_dk": "#a82a2e",
    "orange": "#f39a3d", "mustard": "#e7b33f",
    "wood": "#c9894f", "wood2": "#a96a37", "wood_dk": "#7c4a24",
    "floor": "#d8a066", "floor2": "#c48a52",
    "green": "#5bb85a", "green_dk": "#3c8a43",
    "brass": "#f3c24c", "brass_dk": "#b98a22",
    "cash": "#9fd18a", "cash2": "#6fae63", "cash_ink": "#2f6a3a",
    "night": "#1e2f8f", "night2": "#2a3fb8", "lamp": "#ffd27a",
}


def P(k):
    return PB.get(k, k)


# ------------------------------------------------------------------ lighting --
def night(c, amt=1.0, rect=(0, 0, W, H)):
    """Wash whatever is already drawn into the blue night version."""
    if amt <= 0:
        return
    r = skia.Rect.MakeXYWH(*rect)
    pm = fill(PB["night"], 0.78 * amt); pm.setBlendMode(skia.BlendMode.kMultiply)
    c.drawRect(r, pm)
    ps = fill("#3a52d6", 0.22 * amt); ps.setBlendMode(skia.BlendMode.kScreen)
    c.drawRect(r, ps)


def lamp(c, x, y, r, a=1.0, col=None):
    """Warm practical light added back after the night wash."""
    col = col or PB["lamp"]
    sh = rad((x, y), r, [(col, 0.55 * a), (col, 0.18 * a), (col, 0.0)], [0, 0.4, 1])
    p = skia.Paint(AntiAlias=True, Shader=sh); p.setBlendMode(skia.BlendMode.kScreen)
    c.drawCircle(x, y, r, p)


def moonbeam(c, pts, a=0.25):
    p = fill("#9fc4ff", a, blur=18); p.setBlendMode(skia.BlendMode.kScreen)
    c.drawPath(poly(pts), p)


def soft_vignette(c, a=0.28):
    sh = rad((W / 2, H * 0.46), H * 0.72, [("#000000", 0), ("#000000", 0), ("#1a1030", a)], [0, 0.55, 1])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=sh))


def bloom_tint(c, col="#ffdca0", a=0.06):
    p = fill(col, a); p.setBlendMode(skia.BlendMode.kSoftLight)
    c.drawRect(skia.Rect.MakeWH(W, H), p)


# ------------------------------------------------------------------ captions --
CAP_Y = 1300


def caption_chunks(lines, max_words=2, max_chars=13):
    """1-2 word chunks like the reference."""
    chunks = []
    for ln in lines:
        cur = []
        for w in ln["words"]:
            cur.append(w)
            txt = " ".join(x["w"] for x in cur)
            if len(cur) >= max_words or len(txt) >= max_chars or w["w"][-1] in ".,?!:;\"":
                chunks.append(cur); cur = []
        if cur:
            chunks.append(cur)
    out = []
    for i, ch in enumerate(chunks):
        st, en = ch[0]["start"], ch[-1]["end"]
        if i + 1 < len(chunks):
            nxt = chunks[i + 1][0]["start"]
            en = nxt if nxt - en < 0.7 else en + 0.25
        else:
            en += 0.5
        out.append(dict(text=" ".join(w["w"] for w in ch), start=st, end=en, key=any(w.get("key") for w in ch)))
    return out


def captions(c, t, chunks, y=CAP_Y, size=74, a=1.0):
    for ch in chunks:
        if ch["start"] - 0.02 <= t < ch["end"]:
            age = t - ch["start"]
            k = 0.82 + 0.18 * out_back(clamp(age / 0.16), 2.4)
            c.save(); c.translate(W / 2, y); c.scale(k, k); c.translate(-W / 2, -y)
            s = ch["text"]
            col = "#ffd84a" if ch["key"] else "white"
            text(c, s, W / 2, y, size, "#000000", "black", align="center", a=0.45 * a, shadow_a=0)
            text(c, s, W / 2, y + 5, size, "#000000", "black", align="center", a=0.5 * a, outline="#000000", ow=16)
            text(c, s, W / 2, y, size, col, "black", align="center", a=a, outline=INK, ow=13)
            text(c, s, W / 2, y, size, col, "black", align="center", a=a)
            c.restore()
            return


def fiction_tag(c, a=1.0, y=110):
    s = "FICTIONAL STORY"
    w = text_w(s, "xbold", 22, 0.08) + 44
    x = W - 40 - w
    c.drawPath(rrect(x, y, w, 46, 23), fill("#16161c", 0.55 * a))
    text(c, s, x + 22, y + 31, 22, "white", "xbold", a=a, track=0.08)


# ------------------------------------------------------------------ props -----
def five_bill(c, x, y, w=300, rot=0.0, a=1.0, smudge=0.0, crisp=1.0, glint=0.0, fake_mark=0.0):
    """Cartoon five-dollar bill (stylised, deliberately not a currency replica). (x, y) = centre."""
    h = w * 0.45
    c.save(); c.translate(x, y); c.rotate(rot)
    if a < 1:
        c.saveLayer(None, skia.Paint(Alphaf=a))
    body = rrect(-w / 2, -h / 2, w, h, w * 0.035)
    c.drawPath(body, fill("#000000", 0.18, blur=10))
    c.drawPath(body, fill(PB["cash"]))
    c.drawPath(rrect(-w / 2 + w * 0.04, -h / 2 + w * 0.04, w * 0.92, h - w * 0.08, w * 0.02), stroke(PB["cash_ink"], w * 0.012))
    # portrait oval (generic stick-portrait, big nose so the smudge reads)
    pr = h * 0.33
    c.drawPath(oval(0, 0, pr * 0.85, pr), fill("#c9e7b9"))
    c.drawPath(oval(0, 0, pr * 0.85, pr), stroke(PB["cash_ink"], w * 0.012))
    c.drawPath(circle(0, -pr * 0.12, pr * 0.42), fill(PB["cash2"]))
    c.drawPath(smooth_path([(-pr * 0.5, pr * 0.95), (-pr * 0.35, pr * 0.35), (pr * 0.35, pr * 0.35), (pr * 0.5, pr * 0.95)], True, 0.3), fill(PB["cash2"]))
    c.drawPath(smooth_path([(-pr * 0.42, -pr * 0.1), (-pr * 0.3, pr * 0.32), (0, pr * 0.42), (pr * 0.3, pr * 0.32), (pr * 0.42, -pr * 0.1)], False, 0.3),
               stroke(PB["cash_ink"], w * 0.01))  # beard line
    c.drawPath(circle(pr * 0.03, -pr * 0.08, pr * 0.07), fill(PB["cash_ink"]))  # nose
    if smudge > 0:
        sm = fill("#1d3a24", 0.75 * smudge, blur=w * 0.008)
        c.drawPath(oval(pr * 0.08, -pr * 0.05, pr * 0.16, pr * 0.11), sm)
    for sx in (-1, 1):
        for sy in (-1, 1):
            text(c, "5", sx * (w / 2 - w * 0.1), sy * (h / 2 - w * 0.09) + w * 0.035, w * 0.11, PB["cash_ink"], "black", align="center")
    text(c, "FIVE", -w * 0.3, w * 0.02, w * 0.075, PB["cash_ink"], "black", align="center")
    text(c, "FIVE", w * 0.3, w * 0.02, w * 0.075, PB["cash_ink"], "black", align="center")
    if glint > 0:
        g = skia.Paint(AntiAlias=True, Shader=lin((-w / 2 + glint * w * 1.6 - w * 0.5, 0), (-w / 2 + glint * w * 1.6 - w * 0.2, 0),
                                                 [("#ffffff", 0), ("#ffffff", 0.7), ("#ffffff", 0)]))
        c.save(); c.clipPath(body, doAntiAlias=True); c.drawRect(skia.Rect.MakeLTRB(-w, -h, w, h), g); c.restore()
    c.drawPath(body, stroke(INK, max(3, w * 0.014)))
    if a < 1:
        c.restore()
    c.restore()


def sparkle(c, x, y, r, t, a=1.0, col="white"):
    """4-point twinkle star for 'crisp/new' accents."""
    k = max(0.0, math.sin(t * 6.0))
    rr = r * (0.6 + 0.4 * k)
    pa = skia.Path()
    for i in range(8):
        q = rr if i % 2 == 0 else rr * 0.22
        ang = i * math.pi / 4
        (pa.moveTo if i == 0 else pa.lineTo)(x + q * math.cos(ang), y + q * math.sin(ang))
    pa.close()
    c.drawPath(pa, fill(col, a * (0.5 + 0.5 * k)))
