"""Stick-figure character rig (bright cartoon series).

Look: big round white head, small oval eyes, thick short brows, black stick limbs with ball hands,
a small bean-shaped torso that carries the costume, one signature accessory per character.

Local coordinates: feet centre at (0, 0), up is negative y, 1 unit = 1 px at s=1 (1080x1920 frame).
Limb angles (deg): 0 = pointing down, +90 = screen-right, -90 = screen-left, 180 = up.
Second value of each limb tuple is the elbow/knee bend relative to the parent segment.
"""
import math

import skia

from . import anim
from .gfx import C, fill, stroke, shape, circle, oval, poly, smooth_path, mix, rrect

INK = "#16161c"
SKIN = "#fbfaf6"
SKIN_SH = "#d9dde3"

HEAD_R = 112
HEAD_Y = -514
SHO_Y = -372
SHO_X = 46
HIP_Y = -236
HIP_X = 18
UARM, FARM = 92, 88
THIGH, SHIN = 120, 116
LIMB_W = 10
HAND_R = 13
OUT = 6

# ------------------------------------------------------------------ cast ------
RITA = dict(name="RITA", hair="pony", hair_col="#b5532e", hair_sh="#8c3b1f",
            top="coat", top_col="#e0413d", top_sh="#b52c2e", trim="#8f1f26", button="#f6c34a",
            shoes="#2b2b33", glasses=False)
PELL = dict(name="MR. PELL", hair="comb", hair_col="#b9b4ab", hair_sh="#8f8a82",
            top="cardigan", top_col="#d9a441", top_sh="#b7832b", trim="#f4efe4", button="#6b4a2a",
            shoes="#5a3b28", glasses=True, bowtie="#2f6e8f")
OFFICER = dict(name="OFFICER", hair="cap", hair_col="#1f3f8f", hair_sh="#16306e",
               top="uniform", top_col="#2c55b8", top_sh="#1f3f8f", trim="#16306e", button="#f6c34a",
               shoes="#1b1b22", glasses=False, moustache=True)

# ------------------------------------------------------------------ faces -----
#   brow: (left_deg, right_deg) + = inner end raised (worried); raise_: lift in px
#   lid: 0 open .. 1 closed (top lid), eye: scale, mouth kind
EXPR = {
    "neutral":    dict(brow=(0, 0), raise_=0, lid=0.0, eye=1.0, mouth="small"),
    "happy":      dict(brow=(-4, -4), raise_=4, lid=0.0, eye=1.0, mouth="smile", closed=True),
    "grin":       dict(brow=(-6, -6), raise_=6, lid=0.0, eye=1.0, mouth="grin"),
    "puzzled":    dict(brow=(14, -16), raise_=4, lid=0.0, eye=1.0, mouth="squiggle"),
    "suspicious": dict(brow=(-18, -18), raise_=-6, lid=0.5, eye=1.0, mouth="flat"),
    "shocked":    dict(brow=(6, 6), raise_=24, lid=0.0, eye=1.25, mouth="O", glint=True),
    "scared":     dict(brow=(24, 24), raise_=14, lid=0.0, eye=1.1, mouth="wobble", glint=True),
    "smug":       dict(brow=(-10, 10), raise_=4, lid=0.45, eye=1.0, mouth="smirk"),
    "sad":        dict(brow=(22, 22), raise_=6, lid=0.25, eye=1.0, mouth="frown"),
    "thinking":   dict(brow=(10, -14), raise_=8, lid=0.15, eye=1.0, mouth="side"),
    "sleepy":     dict(brow=(4, 4), raise_=-2, lid=0.7, eye=1.0, mouth="small"),
    "angry":      dict(brow=(-26, -26), raise_=-4, lid=0.2, eye=1.0, mouth="frown"),
}


def _dir(a):
    r = math.radians(a)
    return math.sin(r), math.cos(r)


def chain(x, y, a1, l1, a2, l2):
    d1 = _dir(a1)
    j = (x + d1[0] * l1, y + d1[1] * l1)
    d2 = _dir(a1 + a2)
    return (x, y), j, (j[0] + d2[0] * l2, j[1] + d2[1] * l2)


def ik(dx, dy, l1=UARM, l2=FARM, bend=1):
    """2-bone IK: angles (shoulder, elbow_rel) reaching (dx, dy) from the joint (rig-local px)."""
    d = max(1e-3, min(math.hypot(dx, dy), l1 + l2 - 1e-3))
    base = math.degrees(math.atan2(dx, dy))
    a = math.degrees(math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))))
    b = math.degrees(math.acos(max(-1, min(1, (l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2)))))
    return (base + bend * a, -bend * (180 - b))


# ------------------------------------------------------------------ poses -----
def pose(**kw):
    p = dict(x=0, y=0, s=1.0, flip=1, view="front", lean=0.0, bob=0.0, breath=0.0, squash=0.0,
             la=(-12, 6), ra=(12, -6), ll=(3, 0), rl=(-3, 0), sit=False,
             head_tilt=0.0, head_turn=0.0, head_dx=0.0, head_dy=0.0, nod=0.0,
             look=(0.0, 0.0), blink=None, expr="neutral", talk=0.0, sweat=0.0, shake=0.0,
             t=0.0, seed=0, tint=None, hold_l=None, hold_r=None, behind=None)
    p.update(kw)
    return p


def idle(t, seed=0, amt=1.0):
    """Breathing + small sway + slight arm drift: nobody ever freezes."""
    n = anim.noise
    return dict(breath=0.5 + 0.5 * math.sin(t * 2.4 + seed), lean=1.5 * amt * n(t * 0.4, seed),
                head_tilt=2.5 * amt * n(t * 0.55, seed + 3), head_dx=2 * amt * n(t * 0.6, seed + 5),
                t=t, seed=seed)


def arms_idle(t, seed=0):
    n = anim.noise
    return dict(la=(-12 + 4 * n(t * 0.7, seed + 21), 6 + 6 * n(t * 0.5, seed + 22)),
                ra=(12 + 4 * n(t * 0.7, seed + 23), -6 + 6 * n(t * 0.5, seed + 24)))


def walk(phase, stride=1.0):
    s = math.sin(phase * 2 * math.pi)
    c = math.cos(phase * 2 * math.pi)
    return dict(ll=(30 * s * stride, max(0, -40 * c) * stride), rl=(-30 * s * stride, max(0, 40 * c) * stride),
                la=(-26 * s * stride, -18), ra=(26 * s * stride, -18),
                bob=-abs(s) * 9 * stride, lean=3 * stride)


def run(phase):
    s = math.sin(phase * 2 * math.pi)
    c = math.cos(phase * 2 * math.pi)
    return dict(ll=(55 * s, max(0, -85 * c) + 10), rl=(-55 * s, max(0, 85 * c) + 10),
                la=(-60 * s, -85), ra=(60 * s, -85), bob=-abs(s) * 20, lean=8)


def seated():
    return dict(sit=True, ll=(92, -90), rl=(88, -92))


# ------------------------------------------------------------------ rig -------
class Stick:
    def __init__(self, style):
        self.st = dict(style)

    # -- limbs ----------------------------------------------------------------
    def _limb(self, c, x, y, ang, l1, l2, far=False):
        a, j, e = chain(x, y, ang[0], l1, ang[1], l2)
        col = mix(INK, "#6a6f7a", 0.35) if far else INK
        c.drawPath(poly([a, j, e], False), stroke(col, LIMB_W))
        return e, ang[0] + ang[1]

    def _leg(self, c, x, y, ang, facing, far=False):
        e, _ = self._limb(c, x, y, ang, THIGH, SHIN, far)
        col = mix(self.st["shoes"], "#000000", 0.25) if far else self.st["shoes"]
        fw = 30 if facing == 0 else 36
        dx = 10 * facing
        shoe = skia.Path()
        shoe.addOval(skia.Rect.MakeLTRB(e[0] - fw + dx, e[1] - 12, e[0] + fw + dx, e[1] + 12))
        shape(c, shoe, col, INK, 4.5)

    def _arm(self, c, x, y, ang, hold=None, far=False):
        e, a = self._limb(c, x, y, ang, UARM, FARM, far)
        if hold:
            hold(c, e[0], e[1], a)
        c.drawPath(circle(e[0], e[1], HAND_R), fill(mix(INK, "#6a6f7a", 0.35) if far else INK))
        return e

    # -- torso ----------------------------------------------------------------
    def _torso(self, c, p, wsc, facing):
        st = self.st
        top = SHO_Y - 22 - p["breath"] * 3
        bot = {"coat": HIP_Y + 64, "cardigan": HIP_Y + 18, "uniform": HIP_Y + 10}[st["top"]]
        tw, bw = 54 * wsc, 66 * wsc
        body = smooth_path([(-tw, top + 26), (-tw * 0.55, top), (tw * 0.55, top), (tw, top + 26),
                            (bw, bot - 22), (bw * 0.8, bot), (-bw * 0.8, bot), (-bw, bot - 22)], True, 0.32)
        c.drawPath(body, fill(st["top_col"]))
        c.save(); c.clipPath(body, doAntiAlias=True)
        side = 1 if facing >= 0 else -1
        c.drawPath(poly([(side * tw * 0.35, top - 10), (side * (bw + 40), top - 10), (side * (bw + 40), bot + 10),
                         (side * bw * 0.25, bot + 10)]), fill(st["top_sh"], 0.55))
        cx = facing * tw * 0.35 if p["view"] != "front" else 0
        if p["view"] != "back":
            if st["top"] == "coat":
                for yy in (top + 70, top + 118):
                    c.drawPath(circle(cx + 8, yy, 6.5), fill(st["button"]))
                    c.drawPath(circle(cx + 8, yy, 6.5), stroke(INK, 3))
                c.drawPath(poly([(cx, top + 30), (cx, bot - 4)], False), stroke(st["trim"], 4))
                # pocket on the viewer-right hip (where the bills turn up)
                px = cx + 22 * wsc if facing >= 0 else cx - 52 * wsc
                c.drawPath(rrect(px, bot - 66, 36 * wsc, 7, 3), fill(st["trim"]))
                c.drawPath(poly([(-bw, HIP_Y - 6), (bw, HIP_Y - 6)], False), stroke(st["top_sh"], 12, cap="butt"))
            elif st["top"] == "cardigan":
                c.drawPath(poly([(cx - 30, top + 2), (cx, top + 64), (cx + 30, top + 2)]), fill(st["trim"]))
                c.drawPath(poly([(cx - 30, top + 2), (cx, top + 64), (cx + 30, top + 2)], False), stroke(INK, 3))
                c.drawPath(poly([(cx, top + 64), (cx, bot)], False), stroke(INK, 3))
                for yy in (top + 84, top + 112, top + 140):
                    c.drawPath(circle(cx + 9, yy, 5), fill(st["button"]))
                for k in range(4):  # knit ribbing at the hem
                    pass
                c.drawPath(poly([(-bw, bot - 12), (bw, bot - 12)], False), stroke(st["top_sh"], 8, cap="butt"))
            elif st["top"] == "uniform":
                c.drawPath(poly([(cx, top + 20), (cx, bot)], False), stroke(st["trim"], 3.5))
                c.drawPath(poly([(-bw, bot - 16), (bw, bot - 16)], False), stroke("#121218", 16, cap="butt"))
                c.drawPath(rrect(cx - 12, bot - 25, 24, 18, 3), fill(st["button"]))
                sx, sy = cx - 26 * facing - (22 if facing == 0 else 0), top + 60
                star = skia.Path()
                for i in range(10):
                    r = 13 if i % 2 == 0 else 5.5
                    a = -math.pi / 2 + i * math.pi / 5
                    (star.moveTo if i == 0 else star.lineTo)(sx + r * math.cos(a), sy + r * math.sin(a))
                star.close()
                c.drawPath(star, fill(st["button"])); c.drawPath(star, stroke(INK, 2.5))
        c.restore()
        c.drawPath(body, stroke(INK, OUT))
        # collar
        if st["top"] == "coat":
            col = smooth_path([(-tw * 0.75, top + 6), (-tw * 0.55, top - 12), (0, top + 24), (tw * 0.55, top - 12), (tw * 0.75, top + 6), (0, top + 40)], True, 0.25)
            shape(c, col, st["trim"], INK, 4)
        elif st["top"] == "uniform":
            for sgn in (-1, 1):
                col = poly([(sgn * 6, top + 2), (sgn * 40 * wsc, top - 6), (sgn * 26 * wsc, top + 28)])
                shape(c, col, st["top_sh"], INK, 3.5)
        if st.get("bowtie") and p["view"] != "back":
            bx, by = (facing * tw * 0.35 if p["view"] != "front" else 0), top + 4
            bt = poly([(bx - 16, by - 9), (bx, by), (bx - 16, by + 9)]); shape(c, bt, st["bowtie"], INK, 3)
            bt = poly([(bx + 16, by - 9), (bx, by), (bx + 16, by + 9)]); shape(c, bt, st["bowtie"], INK, 3)

    # -- head -----------------------------------------------------------------
    def _head(self, c, p, view, facing):
        st = self.st
        r = HEAD_R
        turn = {"front": 0.0, "3q": 0.5, "side": 1.0, "back": 0.0}[view] * facing + p["head_turn"]
        turn = max(-1, min(1, turn))
        c.save()
        c.translate(p["head_dx"], HEAD_Y + p["head_dy"] - p["breath"] * 3 + p["nod"] * 10)
        c.rotate(p["head_tilt"] + p["nod"] * 6 * (facing or 1))
        if st["hair"] == "pony" and view != "back":
            self._ponytail(c, turn, view)
        head = circle(0, 0, r)
        c.drawPath(head, fill(SKIN))
        c.save(); c.clipPath(head, doAntiAlias=True)
        sh = skia.Op(head, circle(-16, -18, r * 0.98), skia.PathOp.kDifference_PathOp)
        if sh is not None:
            c.drawPath(sh, fill(SKIN_SH, 0.9))
        c.restore()
        c.drawPath(head, stroke(INK, OUT))
        if view != "back":
            self._face(c, p, turn, r)
        self._hair(c, p, view, turn, r)
        c.restore()

    def _ponytail(self, c, turn, view):
        st = self.st
        if view == "back":
            tail = smooth_path([(-24, -44), (24, -44), (30, 40), (16, 128), (0, 150), (-16, 128), (-30, 40)], True, 0.35)
            tie = (0, -40)
        else:
            sd = -1 if turn >= 0 else 1
            ax, ay = sd * HEAD_R * 0.78, -58
            tail = smooth_path([(ax, ay - 18), (ax + sd * 56, ay - 8), (ax + sd * 96, ay + 46), (ax + sd * 90, ay + 122),
                                (ax + sd * 62, ay + 160), (ax + sd * 50, ay + 104), (ax + sd * 26, ay + 36), (ax, ay + 18)], True, 0.35)
            tie = (ax + sd * 14, ay)
        shape(c, tail, st["hair_col"], INK, 5)
        c.drawPath(circle(*tie, 15), fill("#f6c34a")); c.drawPath(circle(*tie, 15), stroke(INK, 4))

    def _hair(self, c, p, view, turn, r):
        st = self.st
        h = st["hair"]
        if h == "pony":
            fx = turn * 24
            if view == "back":
                c.save(); c.clipPath(rrect(-r - 10, -r - 10, 2 * r + 20, r * 1.45, 0), doAntiAlias=True)
                shape(c, circle(0, 0, r + 3), st["hair_col"], INK, 5)
                c.restore()
                self._ponytail(c, turn, view)
                return
            cap = smooth_path([(-r - 4, 6), (-r + 4, -60), (-40 + fx, -r - 8), (40 + fx, -r - 6), (r - 2, -56), (r + 4, 8),
                               (r - 18, -30), (40 + fx, -52), (fx + 4, -40), (-34 + fx, -56), (-r + 18, -34)], True, 0.3)
            c.save(); c.clipPath(circle(0, 0, r + 6), doAntiAlias=True)
            shape(c, cap, st["hair_col"], INK, 5)
            c.drawPath(poly([(-50 + fx, -r + 18), (-10 + fx, -r + 30)], False), stroke(st["hair_sh"], 6))
            c.restore()
        elif h == "comb":
            fx = turn * 30
            for side in (-1, 1):
                if abs(turn) > 0.8 and side == (1 if turn > 0 else -1):
                    continue
                tuft = smooth_path([(side * (r - 4) + fx * 0.2, -40), (side * (r + 10) + fx * 0.2, -10), (side * (r - 2) + fx * 0.2, 18),
                                    (side * (r - 22) + fx * 0.2, -6)], True, 0.4)
                shape(c, tuft, st["hair_col"], INK, 4)
            if view != "back":
                for i, dx in enumerate((-36, -10, 16)):
                    pa = skia.Path(); pa.moveTo(dx + fx - 10, -r + 6); pa.quadTo(dx + fx + 20, -r - 16, dx + fx + 52, -r + 14)
                    c.drawPath(pa, stroke(INK, 4))
            else:
                c.save(); c.clipPath(circle(0, 0, r - 3), doAntiAlias=True)
                c.drawRect(skia.Rect.MakeLTRB(-r, -24, r, 30), fill(st["hair_col"]))
                c.restore()
        elif h == "cap":
            fx = turn * 20
            crown = smooth_path([(-r + 6, -44), (-r - 10, -118), (-20 + fx, -r - 46), (60 + fx, -r - 40), (r + 14, -112), (r - 6, -44)], True, 0.3)
            shape(c, crown, st["hair_col"], INK, 5)
            c.drawPath(poly([(-r + 8, -58), (r - 8, -58)], False), stroke(st["hair_sh"], 18, cap="butt"))
            c.drawPath(poly([(-r + 6, -50), (r - 6, -50), (r - 6, -66), (-r + 6, -66)]), stroke(INK, 3.5))
            if view != "back":
                bx = fx * 1.6
                brim = smooth_path([(-r + 6 + bx, -46), (r - 6 + bx, -46), (r + 18 * (1 if turn >= 0 else 0) + bx, -26), (-r - 18 * (1 if turn < 0 else 0) + bx, -26)], True, 0.2)
                shape(c, brim, "#121218", INK, 4)
                sx, sy = fx * 1.2 + 4, -100
                star = skia.Path()
                for i in range(10):
                    rr = 15 if i % 2 == 0 else 6.5
                    a = -math.pi / 2 + i * math.pi / 5
                    (star.moveTo if i == 0 else star.lineTo)(sx + rr * math.cos(a), sy + rr * math.sin(a))
                star.close()
                c.drawPath(star, fill(st["button"])); c.drawPath(star, stroke(INK, 3))

    def _face(self, c, p, turn, r):
        st = self.st
        ex = EXPR.get(p["expr"], EXPR["neutral"])
        fx = turn * r * 0.46
        sp = 36 * (1 - abs(turn) * 0.42)
        lx, ly = p["look"][0] * 8, p["look"][1] * 6
        ey = 6 + ly
        bl = p["blink"] if p["blink"] is not None else anim.blink(p["t"], p["seed"])
        esc = ex["eye"]
        eyes = [(-sp, -1), (sp, 1)]
        if abs(turn) > 0.85:
            eyes = [(sp * 0.35 * (1 if turn > 0 else -1), 1 if turn > 0 else -1)]
        for (x, side) in eyes:
            x += fx + lx
            if ex.get("closed") and bl < 0.5:
                pa = skia.Path(); pa.moveTo(x - 11, ey + 4); pa.quadTo(x, ey - 10, x + 11, ey + 4)
                c.drawPath(pa, stroke(INK, 5.5))
                continue
            ew, eh = 9 * esc, 13.5 * esc * (1 - bl * 0.9)
            c.drawPath(oval(x, ey, ew, max(1.5, eh)), fill(INK))
            if ex.get("glint") and bl < 0.5:
                c.drawPath(circle(x + 3, ey - 5, 2.6), fill("white"))
            lid = ex["lid"]
            if lid > 0 and bl < 0.5:
                c.drawRect(skia.Rect.MakeLTRB(x - ew - 3, ey - eh - 4, x + ew + 3, ey - eh + 2 * eh * lid), fill(SKIN))
                c.drawPath(poly([(x - ew - 4, ey - eh + 2 * eh * lid), (x + ew + 4, ey - eh + 2 * eh * lid)], False), stroke(INK, 4.5))
        if st.get("glasses"):
            for (x, side) in eyes:
                x += fx
                c.drawPath(circle(x + lx * 0.3, ey, 24), stroke(INK, 4.5))
                c.drawPath(circle(x + lx * 0.3, ey, 24), fill("#bfe3f2", 0.18))
            if len(eyes) == 2:
                c.drawPath(poly([(eyes[0][0] + fx + 24, ey - 2), (eyes[1][0] + fx - 24, ey - 2)], False), stroke(INK, 4))
        # brows
        for i, (x, side) in enumerate(eyes):
            bx = x + fx + lx * 0.4
            by = ey - 30 - ex["raise_"] - (8 if st.get("glasses") else 0)
            ang = ex["brow"][0 if side < 0 else 1]
            inner = (bx - side * 13, by - math.sin(math.radians(ang)) * 10)
            outer = (bx + side * 13, by + math.sin(math.radians(ang)) * 10)
            c.drawPath(poly([inner, outer], False), stroke(INK, 7.5))
        # moustache (officer)
        mx, my = fx * 1.05, 50
        if st.get("moustache"):
            ms = smooth_path([(mx - 30, my - 4), (mx, my - 14), (mx + 30, my - 4), (mx + 22, my + 4), (mx, my - 2), (mx - 22, my + 4)], True, 0.3)
            c.drawPath(ms, fill("#3a2a22"))
            my += 10
        m = ex["mouth"]
        talk = p["talk"]
        if talk > 0.05:
            c.drawPath(oval(mx, my + 2, 12 + 4 * talk, 4 + 12 * talk), fill(INK))
            c.drawPath(oval(mx, my + 6 + 6 * talk, 6 + 2 * talk, 2 + 4 * talk), fill("#e05a6a"))
            return
        pa = skia.Path()
        if m == "small":
            pa.moveTo(mx - 9, my); pa.quadTo(mx, my + 4, mx + 9, my)
            c.drawPath(pa, stroke(INK, 5))
        elif m == "flat":
            c.drawPath(poly([(mx - 13, my), (mx + 13, my)], False), stroke(INK, 5))
        elif m == "smile":
            pa.moveTo(mx - 20, my - 4); pa.quadTo(mx, my + 16, mx + 20, my - 4)
            c.drawPath(pa, stroke(INK, 5.5))
        elif m == "grin":
            pa.moveTo(mx - 26, my - 6); pa.quadTo(mx, my + 30, mx + 26, my - 6); pa.close()
            c.drawPath(pa, fill(INK))
            c.save(); c.clipPath(pa, doAntiAlias=True)
            c.drawRect(skia.Rect.MakeLTRB(mx - 30, my - 8, mx + 30, my + 2), fill("white"))
            c.drawPath(oval(mx, my + 16, 12, 7), fill("#e05a6a"))
            c.restore()
        elif m == "smirk":
            pa.moveTo(mx - 14, my + 2); pa.quadTo(mx + 4, my + 8, mx + 18, my - 8)
            c.drawPath(pa, stroke(INK, 5))
        elif m == "frown":
            pa.moveTo(mx - 14, my + 6); pa.quadTo(mx, my - 6, mx + 14, my + 6)
            c.drawPath(pa, stroke(INK, 5))
        elif m == "O":
            c.drawPath(oval(mx, my + 4, 10, 14), fill(INK))
        elif m == "wobble":
            pa.moveTo(mx - 18, my + 4)
            for k in range(1, 7):
                pa.lineTo(mx - 18 + k * 6, my + 4 + (-5 if k % 2 else 3))
            c.drawPath(pa, stroke(INK, 4.5))
        elif m == "squiggle":
            pa.moveTo(mx - 14, my + 2); pa.cubicTo(mx - 6, my - 8, mx + 2, my + 10, mx + 14, my - 2)
            c.drawPath(pa, stroke(INK, 5))
        elif m == "side":
            c.drawPath(poly([(mx + 2, my + 2), (mx + 18, my - 3)], False), stroke(INK, 5))
        if p["sweat"] > 0:
            sx, sy = fx + 70, -40
            d = skia.Path(); d.moveTo(sx, sy - 18); d.quadTo(sx + 12, sy, sx, sy + 9); d.quadTo(sx - 12, sy, sx, sy - 18)
            shape(c, d, "#9fd8f0", INK, 3, a=min(1, p["sweat"]))

    # -- main -----------------------------------------------------------------
    def draw(self, c, pz):
        p = pose(**pz) if "la" not in pz else pz
        view = p["view"]
        facing = 0 if view in ("front", "back") else (1 if p["flip"] >= 0 else -1)
        c.save()
        jx = anim.noise(p["t"] * 40, p["seed"] + 11) * p["shake"] * 6
        c.translate(p["x"] + jx, p["y"] + p["bob"] * p["s"])
        sq = p["squash"]
        c.scale(p["s"] * (1 + sq * 0.5), p["s"] * (1 - sq))
        if p["tint"]:
            c.saveLayer(None, None)
        if p["behind"]:
            p["behind"](c)
        c.rotate(p["lean"] * (facing or 1))
        wsc = {"front": 1.0, "3q": 0.88, "side": 0.66, "back": 1.0}[view]
        hip_y = HIP_Y + (40 if p["sit"] else 0)
        # angles are authored for a figure facing screen-right; mirror for facing-left profiles
        m = -1 if facing < 0 else 1
        mir = lambda a: (a[0] * m, a[1] * m)
        if view in ("side", "3q"):
            self._leg(c, -HIP_X * 0.4 * m, hip_y, mir(p["rl"]), facing, far=True)
            self._arm(c, -SHO_X * wsc * 0.35 * m, SHO_Y, mir(p["ra"]), p["hold_r"], far=True)
            self._leg(c, HIP_X * 0.4 * m, hip_y, mir(p["ll"]), facing)
            self._torso(c, p, wsc, facing)
            self._head(c, p, view, facing or 1)
            self._arm(c, SHO_X * wsc * 0.5 * m, SHO_Y, mir(p["la"]), p["hold_l"])
        else:
            back = view == "back"
            self._leg(c, -HIP_X, hip_y, p["ll"], 0)
            self._leg(c, HIP_X, hip_y, p["rl"], 0)
            if back:
                self._arm(c, -SHO_X, SHO_Y, p["la"], p["hold_l"]); self._arm(c, SHO_X, SHO_Y, p["ra"], p["hold_r"])
            self._torso(c, p, wsc, 0)
            if not back:
                self._arm(c, -SHO_X, SHO_Y, p["la"], p["hold_l"]); self._arm(c, SHO_X, SHO_Y, p["ra"], p["hold_r"])
            self._head(c, p, view, 0)
        if p["tint"]:
            col, a = p["tint"]
            pt = fill(col, a); pt.setBlendMode(skia.BlendMode.kSrcATop)
            c.drawRect(skia.Rect.MakeLTRB(-400, -900, 400, 200), pt)
            c.restore()
        c.restore()


RITA_RIG = Stick(RITA)
PELL_RIG = Stick(PELL)
OFFICER_RIG = Stick(OFFICER)


# ------------------------------------------------------------------ sheet -----
def sheet(char, path, label, bg=("#ffe9a8", "#f7c86a")):
    """Character sheet: turnaround + action poses + expressions."""
    from .gfx import text, lin
    cols, cw, ch = 6, 360, 700
    poses = [
        ("FRONT", dict(view="front")),
        ("3/4", dict(view="3q")),
        ("SIDE", dict(view="side")),
        ("BACK", dict(view="back")),
        ("WALK", dict(view="side", **walk(0.25))),
        ("RUN", dict(view="side", expr="scared", **run(0.3))),
        ("SIT", dict(view="side", y=-40, la=(60, -60), ra=(52, -56), **seated())),
        ("SURPRISED", dict(view="front", expr="shocked", la=(-118, -24), ra=(118, 24))),
        ("SCARED", dict(view="front", expr="scared", sweat=1, la=(-138, -50), ra=(138, 50), lean=-3)),
        ("THINKING", dict(view="3q", expr="thinking", la=ik(14, -52, bend=1), look=(0.5, -0.6), head_tilt=-6)),
        ("HAPPY", dict(view="front", expr="happy", la=(-140, -18), ra=(140, 18))),
        ("SUSPICIOUS", dict(view="front", expr="suspicious", la=ik(92, 78, bend=-1), ra=ik(-92, 70, bend=1), look=(0.6, 0))),
    ]
    rows = (len(poses) + cols - 1) // cols
    s = skia.Surface(cols * cw, rows * ch + 120)
    c = s.getCanvas()
    c.drawPaint(skia.Paint(Shader=lin((0, 0), (0, rows * ch), list(bg))))
    text(c, f"CHARACTER SHEET  -  {label}", 40, 80, 54, INK, "black")
    for i, (name, kw) in enumerate(poses):
        cx = (i % cols) * cw + cw / 2
        cy = (i // cols) * ch + 120 + ch - 60
        c.drawOval(skia.Rect.MakeLTRB(cx - 100, cy - 12, cx + 100, cy + 12), fill("#000000", 0.18, blur=6))
        kw = dict(kw); kw.setdefault("blink", 0.0)
        char.draw(c, pose(x=cx, y=cy + kw.pop("y", 0), s=0.82, t=1.0, **kw))
        text(c, name, cx, (i // cols) * ch + 120 + 44, 30, "#7a3b12", "xbold", align="center")
    s.makeImageSnapshot().save(path, skia.kPNG)
