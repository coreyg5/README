"""Code-rendered typography & infographics: HUD, captions, paper cards, stamps, counters, bars,
maps, broadcast alert bars, decision cards, tags and simple icons."""
import math

import skia

from . import anim
from .anim import prog, clamp, spring, out_cubic, out_back, out_expo, in_out_cubic
from .gfx import (trim, W, H, C, PAL, fill, stroke, text, text_w, rrect, poly, circle, oval, shape, lin, rad,
                  smooth_path, texture_overlay, font)

CAPTION_Y = 1395


# ------------------------------------------------------------------ helpers --
def fmt_num(v, prefix="", suffix="", decimals=0):
    if decimals:
        s = f"{v:,.{decimals}f}"
    else:
        s = f"{int(round(v)):,}"
    return f"{prefix}{s}{suffix}"


def count(t, t0, dur, a, b, fn=out_expo):
    return a + (b - a) * fn(prog(t, t0, t0 + dur))


def pop_in(t, t0, dur=0.45):
    """Spring scale 0->1 starting at t0."""
    if t < t0:
        return 0.0
    return max(0.0, spring(t - t0, freq=1.6, damp=6.5))


# ------------------------------------------------------------------ HUD ------
class HUD:
    """Persistent top-left status boxes. stats: list of (label, fn(t)->str, color, fn_flash(t)->0..1)."""

    def __init__(self, stats, y=118, x=44):
        self.stats = stats
        self.x, self.y = x, y

    def draw(self, c, t, a=1.0):
        if a <= 0:
            return
        x = self.x
        for (label, val, col, flash) in self.stats:
            v = val(t)
            fl = flash(t) if flash else 0
            w = max(text_w(v, "xbold", 40) + 36, text_w(label, "mono", 18, 0.08) + 36, 96)
            box = rrect(x, self.y, w, 92, 14)
            c.drawPath(box, fill("#081014", 0.72 * a))
            c.drawPath(box, stroke(col if fl > 0 else "#ffffff", 2, (0.10 + 0.8 * fl) * a))
            if fl > 0:
                c.drawPath(box, fill(col, 0.25 * fl * a, blur=10))
            text(c, label, x + 18, self.y + 30, 18, "#9fb3b5", "mono", a=a, track=0.08)
            text(c, v, x + 18, self.y + 76, 40, col, "xbold", a=a)
            x += w + 12


def fiction_tag(c, a=1.0):
    s = "FICTIONAL STORY"
    w = text_w(s, "mono", 19, 0.1) + 56
    x = W - 44 - w
    c.drawPath(rrect(x, 128, w, 44, 22), fill("#081014", 0.65 * a))
    c.drawPath(circle(x + 22, 150, 6), fill("pink", a))
    text(c, s, x + 38, 157, 19, "#c9d6d6", "mono", a=a, track=0.1)


# ------------------------------------------------------------------ captions -
def build_caption_chunks(lines, max_words=3, max_chars=20):
    """Group timed words into on-screen chunks (1-4 words)."""
    chunks = []
    for ln in lines:
        cur = []
        for w in ln["words"]:
            cur.append(w)
            txt = " ".join(x["w"] for x in cur)
            end_punct = w["w"][-1] in ".,?!:;\"" or w["w"].endswith("...")
            if len(cur) >= max_words or len(txt) >= max_chars or end_punct:
                chunks.append(cur)
                cur = []
        if cur:
            chunks.append(cur)
    out = []
    for i, ch in enumerate(chunks):
        start = ch[0]["start"]
        end = ch[-1]["end"] + 0.25
        if i + 1 < len(chunks):
            end = min(max(end, ch[-1]["end"] + 0.05), chunks[i + 1][0]["start"]) if chunks[i + 1][0]["start"] - ch[-1]["end"] < 0.6 else ch[-1]["end"] + 0.3
        out.append(dict(words=ch, start=start, end=end))
    return out


def captions(c, t, chunks, y=CAPTION_Y, size=66, a=1.0, key_col="pink"):
    for ch in chunks:
        if ch["start"] - 0.02 <= t < ch["end"]:
            words = ch["words"]
            sp = size * 0.28
            widths = [text_w(w["w"], "xbold", size) for w in words]
            total = sum(widths) + sp * (len(words) - 1)
            x = W / 2 - total / 2
            age = t - ch["start"]
            k = 0.9 + 0.1 * out_back(clamp(age / 0.18))
            c.save()
            c.translate(W / 2, y)
            c.scale(k, k)
            c.translate(-W / 2, -y)
            for w, ww in zip(words, widths):
                active = w["start"] - 0.03 <= t
                col = key_col if w.get("key") else "white"
                al = a * (1.0 if active else 0.55)
                text(c, w["w"], x, y, size, col, "xbold", a=al, shadow_a=0.85, shadow_blur=10, shadow_dy=4,
                     outline="#05090b", ow=7)
                text(c, w["w"], x, y, size, col, "xbold", a=al)
                x += ww + sp
            c.restore()
            break


# ------------------------------------------------------------------ cards ----
def card_motion(t, t_in, t_out=None, from_y=520, rot0=6, rot1=-1.5):
    """Returns (dy, rot, alpha) for a card sliding up with spring and leaving downward."""
    if t < t_in:
        return from_y, rot0, 0.0
    s = spring(t - t_in, freq=1.3, damp=6.0)
    dy = from_y * (1 - s)
    rot = rot0 + (rot1 - rot0) * s
    a = clamp((t - t_in) / 0.12)
    if t_out is not None and t > t_out:
        k = in_out_cubic(prog(t, t_out, t_out + 0.35))
        dy += k * 900
        rot += k * 8
        a *= 1 - k
    return dy, rot, a


def paper_card(c, x, y, w, h, a=1.0, col="paper", r=18):
    p = rrect(x, y, w, h, r)
    c.drawPath(p, fill("black", 0.55 * a, blur=24))
    c.drawPath(p, fill(col, a))
    texture_overlay(c, p, seed=3, a=0.18 * a, scale=1.5)
    c.drawPath(p, stroke("#bcb19a", 3, 0.8 * a))
    return p


def stamp(c, t, t0, s, x, y, size=54, col="red", rot=-8, a=1.0, pad=18):
    """Rubber stamp that slams in at t0."""
    if t < t0:
        return
    k = prog(t, t0, t0 + 0.16)
    sc = 1.9 - 0.9 * out_cubic(k)
    al = clamp(k * 2) * a
    w = text_w(s, "black", size, 0.04) + pad * 2
    h = size + pad * 1.4
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(sc, sc)
    box = rrect(-w / 2, -h / 2, w, h, 10)
    c.drawPath(box, stroke(col, 6, al))
    c.drawPath(box, fill(col, 0.08 * al))
    text(c, s, 0, size * 0.36, size, col, "black", align="center", a=al, track=0.04)
    c.restore()


def real_stat_tag(c, x, y, a=1.0):
    s = "REAL STAT"
    w = text_w(s, "mono", 18, 0.12) + 28
    c.drawPath(rrect(x, y, w, 34, 8), fill("#1b2a2e", a))
    text(c, s, x + 14, y + 24, 18, "#9fe0d4", "mono", a=a, track=0.12)


def fact_card(c, t, t_in, t_out, title, lines, big=None, big_sub=None, stamp_txt=None, source=None,
              stamp_t=None, big_count=None, w=820, h=760, cy=760, accent="red", sub=None):
    """Generic fact card. big_count: (t0, dur, a, b, prefix, suffix) animates big number."""
    dy, rot, al = card_motion(t, t_in, t_out)
    if al <= 0:
        return
    x = (W - w) / 2
    y = cy - h / 2 + dy
    c.save()
    c.translate(W / 2, cy + dy)
    c.rotate(rot)
    c.translate(-W / 2, -(cy + dy))
    paper_card(c, x, y, w, h, al)
    real_stat_tag(c, x + 40, y + 36, al)
    if sub:
        text(c, sub, x + 40 + 170, y + 60, 20, "#7a7262", "mono", a=al, track=0.08)
    ty = y + 150
    for ln in title.split("\n"):
        text(c, ln, x + 40, ty, 70, "#141a1c", "black", a=al)
        ty += 74
    ty += 10
    for i, ln in enumerate(lines):
        li = prog(t, t_in + 0.35 + i * 0.22, t_in + 0.6 + i * 0.22)
        text(c, ln, x + 40 + (1 - out_cubic(li)) * 40, ty, 36, "#3a3e3c", "bold", a=al * li)
        ty += 50
    if big_count:
        stages = big_count if isinstance(big_count, list) else [big_count]
        cur = stages[0]
        for stg in stages:
            if t >= stg[0]:
                cur = stg
        t0, dur, va, vb, pre, suf = cur
        v = count(t, t0, dur, va, vb)
        s = fmt_num(v, pre, suf)
        text(c, s, W / 2, y + h - 170, 150, accent, "black", align="center", a=al * clamp((t - t0) * 4))
    elif big:
        text(c, big, W / 2, y + h - 170, 150, accent, "black", align="center", a=al)
    if big_sub:
        text(c, big_sub, W / 2, y + h - 110, 34, "#3a3e3c", "xbold", align="center", a=al, track=0.06)
    if source:
        text(c, source, x + 40, y + h - 34, 19, "#8a8170", "mono", a=al)
    c.restore()
    if stamp_txt and stamp_t is not None:
        stamp(c, t, stamp_t, stamp_txt, x + w - 190, y + 250 + dy * 0, size=48, rot=-10, a=al)


def section_title(c, t, t0, t1, s, y=300, size=96):
    if not (t0 - 0.05 <= t <= t1 + 0.3):
        return
    k = out_back(prog(t, t0, t0 + 0.35))
    a = clamp((t - t0) * 6) * (1 - prog(t, t1, t1 + 0.3))
    c.save()
    c.translate(W / 2, y)
    c.scale(0.8 + 0.2 * k, 0.8 + 0.2 * k)
    text(c, s, 0, 0, size, "white", "black", align="center", a=a, shadow_a=0.9, shadow_blur=14, outline="#05090b", ow=8)
    text(c, s, 0, 0, size, "white", "black", align="center", a=a)
    c.restore()


def name_tag(c, t, t0, small, big, x, y, col="red", t1=None):
    if t < t0:
        return
    k = out_back(prog(t, t0, t0 + 0.3))
    a = clamp((t - t0) * 6)
    if t1 is not None:
        a *= 1 - prog(t, t1, t1 + 0.25)
    if a <= 0:
        return
    w = max(text_w(big, "black", 46) + 36, text_w(small, "mono", 16, 0.1) + 36)
    c.save()
    c.translate(x, y)
    c.scale(k, k)
    c.drawPath(rrect(0, 0, w, 96, 10), fill("#0a0f12", 0.9 * a))
    c.drawPath(rrect(0, 0, 8, 96, 4), fill(col, a))
    text(c, small, 22, 30, 16, "#ff8aa8" if col in ("red", "pink") else "#9fe0d4", "mono", a=a, track=0.1)
    text(c, big, 22, 78, 46, "white", "black", a=a)
    c.restore()


def label_pill(c, s, x, y, a=1.0, bg="#0a0f12", fg="white", size=24, align="center"):
    w = text_w(s, "xbold", size) + 30
    if align == "center":
        x -= w / 2
    c.drawPath(rrect(x, y - size - 4, w, size + 22, (size + 22) / 2), fill(bg, 0.88 * a))
    text(c, s, x + 15, y + 4, size, fg, "xbold", a=a)


def circle_mark(c, t, t0, cx, cy, rx, ry, col="red", w=7):
    """Hand-drawn circle that draws itself on."""
    if t < t0:
        return
    k = out_cubic(prog(t, t0, t0 + 0.4))
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry))
    pt = stroke(col, w)
    trim(pt, k)
    c.save()
    c.translate(cx, cy); c.rotate(-8); c.translate(-cx, -cy)
    c.drawPath(p, pt)
    c.restore()


# ------------------------------------------------------------------ bars -----
def compare_bars(c, t, t0, items, x=140, y=760, w=800, a=1.0):
    """items: list of (label, value, max, color, value_str)."""
    for i, (label, v, vmax, col, vs) in enumerate(items):
        ti = t0 + i * 0.35
        k = out_cubic(prog(t, ti, ti + 0.9))
        al = clamp((t - ti) * 5) * a
        yy = y + i * 150
        text(c, label, x, yy, 34, "white", "xbold", a=al, shadow_a=0.6)
        text(c, vs if k >= 0.999 else fmt_num(v * k, "$"), x + w, yy, 40, col, "black", align="right", a=al, shadow_a=0.6)
        c.drawPath(rrect(x, yy + 22, w, 34, 17), fill("#0b1418", 0.8 * al))
        bw = max(34, w * (v / vmax) * k)
        c.drawPath(rrect(x, yy + 22, bw, 34, 17), fill(col, al))
        c.drawPath(rrect(x, yy + 22, bw, 34, 17), fill(col, 0.5 * al, blur=12, blend=skia.BlendMode.kPlus))


# ------------------------------------------------------------------ alert ----
def alert_bar(c, t, t0, y, headline, sub, ticker, a=1.0):
    if t < t0:
        return
    k = out_cubic(prog(t, t0, t0 + 0.35))
    al = a * clamp((t - t0) * 5)
    c.save()
    c.translate((1 - k) * -W, 0)
    # LIVE / BOLO tab
    c.drawPath(rrect(60, y - 70, 190, 58, 8), fill("#d3243a", al))
    blink = 0.5 + 0.5 * math.sin(t * 9)
    c.drawPath(circle(92, y - 41, 9), fill("white", al * (0.4 + 0.6 * blink)))
    text(c, "BOLO", 112, y - 26, 38, "white", "black", a=al, track=0.04)
    c.drawPath(rect_path(40, y, W - 80, 130), fill("#f2efe8", al))
    c.drawPath(rect_path(40, y, 22, 130), fill("#d3243a", al))
    text(c, headline, 90, y + 62, 50, "#121518", "black", a=al)
    text(c, sub, 90, y + 108, 30, "#d3243a", "xbold", a=al)
    c.drawPath(rect_path(40, y + 130, W - 80, 56), fill("#0f2a52", al))
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(40, y + 130, W - 80, 56))
    tw = text_w(ticker, "xbold", 28) + 80
    off = (t - t0) * 160 % tw
    for i in range(3):
        text(c, ticker, 60 - off + i * tw, y + 168, 28, "white", "xbold", a=al)
    c.restore()
    c.restore()


def rect_path(x, y, w, h):
    p = skia.Path()
    p.addRect(skia.Rect.MakeXYWH(x, y, w, h))
    return p


# ------------------------------------------------------------------ icons ----
def icon_wheel(c, cx, cy, r, col="#123", w=10, a=1.0, rot=0):
    c.save(); c.translate(cx, cy); c.rotate(rot)
    c.drawPath(circle(0, 0, r), stroke(col, w, a))
    c.drawPath(circle(0, 0, r * 0.25), fill(col, a))
    for ang in (90, 210, 330):
        d = math.radians(ang)
        c.drawPath(poly([(0, 0), (math.cos(d) * r, math.sin(d) * r)], False), stroke(col, w * 0.9, a))
    c.restore()


def icon_badge(c, cx, cy, r, col="#123", a=1.0):
    pts = []
    for i in range(14):
        ang = math.radians(-90 + i * 360 / 14)
        rr = r if i % 2 == 0 else r * 0.62
        pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
    p = poly(pts)
    c.drawPath(p, fill(col, a))
    c.drawPath(circle(cx, cy, r * 0.42), fill("white", a))
    c.drawPath(circle(cx, cy, r * 0.22), fill(col, a))


def icon_phone(c, cx, cy, h, col="ink", screen="#0d1418", a=1.0, glow=0.0):
    w = h * 0.5
    body = rrect(cx - w / 2, cy - h / 2, w, h, w * 0.18)
    shape(c, body, "#20272b", a=a)
    sc = rrect(cx - w / 2 + 8, cy - h / 2 + 14, w - 16, h - 28, w * 0.1)
    c.drawPath(sc, fill(screen, a))
    if glow > 0:
        c.drawPath(sc, fill("#9fe0ff", glow * a))
        c.drawPath(sc, fill("#9fe0ff", glow * 0.6 * a, blur=30, blend=skia.BlendMode.kPlus))


def decision_cards(c, t, t0, left, right, y=1120, a=1.0, w=430, h=470, x0=85, gap=50):
    """left/right: dict(label, sub, col, icon in {'wheel','badge'}). Spring in from below."""
    for i, d in enumerate((left, right)):
        ti = t0 + i * 0.18
        if t < ti:
            continue
        s = spring(t - ti, freq=1.5, damp=6.0)
        al = clamp((t - ti) * 6) * a
        x = x0 + i * (w + gap)
        yy = y + (1 - s) * 500
        hover = math.sin((t - ti) * 2.2 + i * 1.5) * 6
        c.save()
        c.translate(x + w / 2, yy + h / 2 + hover)
        c.rotate((1 - s) * (8 if i else -8))
        c.translate(-(x + w / 2), -(yy + h / 2 + hover))
        box = rrect(x, yy + hover, w, h, 28)
        c.drawPath(box, fill("black", 0.55 * al, blur=26))
        c.drawPath(box, fill("#f4f1ea", al))
        c.drawPath(box, stroke(d["col"], 10, al))
        c.drawPath(box, stroke(d["col"], 10, 0.5 * al, blur=14))
        if d["icon"] == "wheel":
            icon_wheel(c, x + w / 2, yy + hover + 150, 78, "#16201f", 13, al, rot=math.sin(t * 1.5) * 12)
        else:
            icon_badge(c, x + w / 2, yy + hover + 150, 86, "#16201f", al)
        text(c, d["label"], x + w / 2, yy + hover + 345, 92, d["col"], "black", align="center", a=al)
        for j, ln in enumerate(d["sub"].split("\n")):
            text(c, ln, x + w / 2, yy + hover + 400 + j * 34, 25, "#4a504e", "mono", align="center", a=al, track=0.06)
        c.restore()


def person_icon(c, x, y, r, col, a=1.0):
    c.drawPath(circle(x, y - r * 0.55, r * 0.42), fill(col, a))
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - r * 0.62, y - r * 0.05, r * 1.24, r * 0.95), r * 0.45, r * 0.45))
    c.drawPath(p, fill(col, a))


def grid_card(c, t, t_in, t_out, title, lines, pct, t_fill, source, w=860, h=980, cy=790, col="#c8283c", sub_label=""):
    """Fact card with a 10x10 people grid that fills to pct (0-100) starting at t_fill."""
    dy, rot, al = card_motion(t, t_in, t_out)
    if al <= 0:
        return
    x = (W - w) / 2
    y = cy - h / 2 + dy
    c.save()
    c.translate(W / 2, cy + dy); c.rotate(rot); c.translate(-W / 2, -(cy + dy))
    paper_card(c, x, y, w, h, al)
    real_stat_tag(c, x + 40, y + 36, al)
    ty = y + 140
    for ln in title.split("\n"):
        text(c, ln, x + 40, ty, 60, "#141a1c", "black", a=al)
        ty += 64
    for i, ln in enumerate(lines):
        li = prog(t, t_in + 0.35 + i * 0.2, t_in + 0.6 + i * 0.2)
        text(c, ln, x + 40, ty + 6, 32, "#3a3e3c", "bold", a=al * li)
        ty += 44
    k = out_cubic(prog(t, t_fill, t_fill + 1.6))
    lit = int(round(pct * k))
    gx0, gy0, cell = x + 70, ty + 50, (w - 140) / 10
    for i in range(100):
        r_, c_ = i // 10, i % 10
        on = i < lit
        person_icon(c, gx0 + c_ * cell + cell / 2, gy0 + r_ * cell * 0.82 + cell * 0.5, cell * 0.36, col if on else "#c9c1b0", al)
    v = int(round(pct * k))
    text(c, f"{v}%", x + w - 40, y + 150, 120, col, "black", align="right", a=al * clamp((t - t_fill) * 4))
    if sub_label:
        text(c, sub_label, x + w - 40, y + 196, 24, "#3a3e3c", "xbold", align="right", a=al, track=0.06)
    text(c, source, x + 40, y + h - 30, 19, "#8a8170", "mono", a=al)
    c.restore()


def tracking_box(c, t, t0, cx, cy, w, h, label, col="#ffcf40"):
    """CCTV-style tracking brackets that snap onto a target."""
    if t < t0:
        return
    k = out_back(prog(t, t0, t0 + 0.35))
    a = clamp((t - t0) * 6)
    ww, hh = w * (1.6 - 0.6 * k), h * (1.6 - 0.6 * k)
    x0, y0, x1, y1 = cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2
    L = min(ww, hh) * 0.28
    for (px, py, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        c.drawPath(poly([(px, py + dy * L), (px, py), (px + dx * L, py)], False), stroke(col, 6, a, cap="square", join="miter"))
    label_pill(c, label, cx, y0 - 22, a=a, bg=col, fg="#141414", size=26)


# ---- checker: text on these cards sits on its own dark backing panel
def _as_panel(fn):
    import functools
    from . import check

    @functools.wraps(fn)
    def wrapped(*a, **k):
        with check.layer("panel"):
            return fn(*a, **k)
    return wrapped


for _n in ("fact_card", "grid_card", "alert_bar", "decision_cards"):
    globals()[_n] = _as_panel(globals()[_n])
