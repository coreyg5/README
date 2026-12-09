"""Reusable 2D character rig.

Characters: big round white head, dot eyes, brows for emotion, simple clothing, thick outlines.
Local coordinates: feet centre at (0, 0); up is negative y. 1 unit = 1 px at scale 1 (1080p).

Angles (degrees) for limbs: 0 = pointing straight down, +90 = pointing screen-right, -90 = screen-left,
180 = up. Elbow / knee angles are relative to the parent segment.
"""
import math

import skia

from . import anim
from .gfx import C, PAL, fill, stroke, shape, limb, circle, oval, poly, smooth_path, lin, rad, mix

HEAD_R = 90
HEAD_Y = -446
NECK_Y = -368
SHO_Y = -340
SHO_W = 72
HIP_Y = -182
HIP_W = 42
UARM, FARM, ARM_W = 84, 80, 42
THIGH, SHIN, LEG_W = 92, 86, 48

EXPR = {
    #            brow_l, brow_r (deg, + = inner end up/worried), brow_raise, eye_scale, mouth
    "neutral":   dict(brow=(0, 0), raise_=0, eye=1.0, mouth=None),
    "worried":   dict(brow=(18, 18), raise_=4, eye=1.0, mouth="frown"),
    "scared":    dict(brow=(26, 26), raise_=14, eye=0.78, mouth="o_small"),
    "surprised": dict(brow=(4, 4), raise_=22, eye=0.75, mouth="o"),
    "thinking":  dict(brow=(12, -14), raise_=6, eye=1.0, mouth="line"),
    "angry":     dict(brow=(-24, -24), raise_=-4, eye=1.0, mouth="frown"),
    "focused":   dict(brow=(-10, -10), raise_=0, eye=1.0, mouth=None),
    "smirk":     dict(brow=(-14, 6), raise_=0, eye=1.0, mouth="smirk"),
    "smile":     dict(brow=(-6, -6), raise_=2, eye=1.0, mouth="grin"),
    "pale":      dict(brow=(22, 22), raise_=10, eye=0.8, mouth="line"),
}

DRIVER = dict(
    name="YOU", hat="flatcap", hat_col="#3d463f", hat_band="#2b322d",
    jacket="#5d6b46", jacket_sh="#46523a", collar="#2f3a2b", coat_long=False, collar_up=False,
    pants="#27384a", shoes="#3a2a22", gloves="#2c3134", glove_tips=False, scarf=None,
)
PASSENGER = dict(
    name="PASSENGER", hat="fedora", hat_col="#22272b", hat_band="#5a1d26",
    jacket="#4b5457", jacket_sh="#384043", collar="#3e4649", coat_long=True, collar_up=True,
    pants="#24292d", shoes="#141618", gloves="#15181a", glove_tips=False, scarf=None,
)


def _dir(a):
    r = math.radians(a)
    return math.sin(r), math.cos(r)


def _chain(x, y, a1, l1, a2, l2):
    d1 = _dir(a1)
    j = (x + d1[0] * l1, y + d1[1] * l1)
    d2 = _dir(a1 + a2)
    e = (j[0] + d2[0] * l2, j[1] + d2[1] * l2)
    return (x, y), j, e


# ----------------------------------------------------------------- poses -----
def base_pose(**kw):
    p = dict(x=0, y=0, s=1.0, flip=1, view="front", lean=0.0, bob=0.0, breath=0.0,
             la=(8, -6), ra=(-8, 6), ll=(4, 0), rl=(-4, 0), sit=False,
             head_tilt=0.0, head_turn=0.0, head_dx=0.0, head_dy=0.0,
             look=(0.0, 0.0), blink=None, expr="neutral", sweat=0.0, pale=0.0, shake=0.0,
             eye_shadow=0.0, hand_l="fist", hand_r="fist", t=0.0, seed=0,
             light=None, rim=None, ambient=None, smile=0.0)
    p.update(kw)
    return p


def idle(t, seed=0, amt=1.0):
    """Breathing + micro sway so characters never freeze."""
    return dict(breath=0.5 + 0.5 * math.sin(t * 2.2 + seed), lean=1.2 * amt * anim.noise(t * 0.35, seed),
                head_tilt=2.0 * amt * anim.noise(t * 0.5, seed + 3), head_dx=1.5 * amt * anim.noise(t * 0.6, seed + 5))


def walk(phase, stride=1.0):
    s = math.sin(phase * 2 * math.pi)
    c = math.cos(phase * 2 * math.pi)
    return dict(ll=(26 * s * stride, max(0, -30 * c) * stride + 4), rl=(-26 * s * stride, max(0, 30 * c) * stride + 4),
                la=(-22 * s * stride, -14), ra=(22 * s * stride, 14), bob=-abs(math.sin(phase * 2 * math.pi)) * 10 * stride,
                lean=3 * stride)


def run(phase):
    s = math.sin(phase * 2 * math.pi)
    c = math.cos(phase * 2 * math.pi)
    return dict(ll=(48 * s, max(0, -70 * c) + 10), rl=(-48 * s, max(0, 70 * c) + 10),
                la=(-55 * s, -70), ra=(55 * s, 70), bob=-abs(s) * 22, lean=12)


def seated():
    """Seated side-ish pose (thighs forward)."""
    return dict(sit=True, ll=(80, -78), rl=(76, -82))


# ----------------------------------------------------------------- drawing ---
class Character:
    def __init__(self, style):
        self.st = dict(style)

    # -- parts --------------------------------------------------------------
    def _leg(self, c, hx, hy, ang, dark=False):
        st = self.st
        pcol = mix(st["pants"], "#000000", 0.35) if dark else st["pants"]
        a = ang
        (x0, y0), j, e = _chain(hx, hy, a[0], THIGH, a[1], SHIN)
        limb(c, [(x0, y0), j, e], LEG_W, pcol)
        # shoe: oriented along foot direction (forward = +x in local after flip)
        scol = mix(st["shoes"], "#000000", 0.35) if dark else st["shoes"]
        sh = skia.Path()
        sh.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(e[0] - 18, e[1] - 12, 54, 26), 13, 13))
        shape(c, sh, scol)

    def _arm(self, c, sx, sy, ang, hand="fist", dark=False):
        st = self.st
        jcol = mix(st["jacket"], "#000000", 0.35) if dark else st["jacket"]
        (x0, y0), j, e = _chain(sx, sy, ang[0], UARM, ang[1], FARM)
        limb(c, [(x0, y0), j, e], ARM_W, jcol)
        # cuff
        d = _dir(ang[0] + ang[1])
        cx, cy = e[0] - d[0] * 12, e[1] - d[1] * 12
        c.drawPath(poly([(cx - d[1] * 18, cy + d[0] * 18), (cx + d[1] * 18, cy - d[0] * 18)], False), stroke(st["collar"], 9, cap="butt"))
        gcol = mix(st["gloves"], "#000000", 0.3) if dark else st["gloves"]
        hx, hy = e[0] + d[0] * 10, e[1] + d[1] * 10
        if hand == "open":
            p = oval(0, 0, 21, 25)
            c.save(); c.translate(hx, hy); c.rotate(-(ang[0] + ang[1]))
            shape(c, p, gcol)
            c.drawPath(oval(-17, -4, 7, 11), fill(gcol)); c.drawPath(oval(-17, -4, 7, 11), stroke("ink", 4))
            c.restore()
        else:
            shape(c, circle(hx, hy, 20), gcol)
        if st.get("glove_tips") and not dark:
            c.drawPath(circle(hx + d[0] * 9, hy + d[1] * 9, 9), fill(PAL["skin"]))
        return hx, hy

    def _torso(self, c, p, wscale):
        st = self.st
        sw = SHO_W * wscale
        hw = HIP_W * wscale + 6
        top = SHO_Y - 14 + p["breath"] * -3
        bot = HIP_Y + 18
        if st["coat_long"]:
            bot = HIP_Y + 110
        body = smooth_path([(-sw - 8, top + 20), (-sw + 6, top - 2), (0, top - 10), (sw - 6, top - 2), (sw + 8, top + 20),
                            (hw + 10 + (14 if st["coat_long"] else 0), bot - 10), (hw + (18 if st["coat_long"] else 0), bot), (0, bot + 4),
                            (-hw - (18 if st["coat_long"] else 0), bot), (-hw - 10 - (14 if st["coat_long"] else 0), bot - 10)], True, 0.35)
        shape(c, body, st["jacket"])
        # side shading
        c.save(); c.clipPath(body, doAntiAlias=True)
        c.drawPath(poly([(sw * 0.35, top - 20), (sw + 40, top - 20), (hw + 60, bot + 20), (hw * 0.2, bot + 20)]), fill(st["jacket_sh"], 0.9))
        c.restore()
        c.drawPath(body, stroke("ink", 5))
        if p["view"] in ("front", "3q"):
            off = 0 if p["view"] == "front" else sw * 0.3
            if st["coat_long"]:
                # lapels + belt
                c.drawPath(poly([(off - 4, top - 4), (off - 2, bot)], False), stroke("ink", 4))
                c.drawPath(poly([(-hw - 16, HIP_Y - 10), (hw + 16, HIP_Y - 10)], False), stroke(st["jacket_sh"], 14, cap="butt"))
                c.drawPath(poly([(-hw - 16, HIP_Y - 10), (hw + 16, HIP_Y - 10)], False), stroke("ink", 3, a=0.6, cap="butt"))
            else:
                c.drawPath(poly([(off, top + 4), (off, bot - 4)], False), stroke("ink", 3.5, a=0.8))
                c.drawPath(poly([(-hw - 6, bot - 14), (hw + 6, bot - 14)], False), stroke(st["collar"], 12, cap="butt"))
        # collar
        if st["collar_up"]:
            col = smooth_path([(-40 * wscale, top + 6), (-44 * wscale, top - 46), (-14, top - 18), (14, top - 18), (44 * wscale, top - 46), (40 * wscale, top + 6), (0, top + 18)], True, 0.3)
            shape(c, col, st["collar"])
        else:
            col = smooth_path([(-36 * wscale, top + 2), (-30 * wscale, top - 14), (30 * wscale, top - 14), (36 * wscale, top + 2), (0, top + 16)], True, 0.4)
            shape(c, col, st["collar"])

    def _head(self, c, p, view):
        st = self.st
        r = HEAD_R
        turn = p["head_turn"] if view != "side" else 1.0
        if view == "3q":
            turn = 0.45 + p["head_turn"] * 0.5
        hx, hy = p["head_dx"], HEAD_Y + p["head_dy"] - p["breath"] * 3
        c.save()
        c.translate(hx, hy)
        c.rotate(p["head_tilt"])
        # neck
        c.drawPath(poly([(0, 40), (0, 95)], False), stroke("ink", 36))
        c.drawPath(poly([(0, 40), (0, 95)], False), stroke(mix(PAL["skin"], "#7c8a8c", 0.45), 26))
        skin = mix(PAL["skin"], "#9fb4bd", 0.45 * p["pale"]) if p["pale"] else PAL["skin"]
        head = circle(0, 0, r)
        c.drawPath(head, fill(skin))
        # cel shading crescent on the side away from light
        lx = p.get("light") or (-0.6, -0.7)
        c.save(); c.clipPath(head, doAntiAlias=True)
        sh = circle(-lx[0] * 44 + 8, -lx[1] * 44 + 8, r * 1.05)
        inv = skia.Path(); inv.addCircle(lx[0] * 18, lx[1] * 18, r * 1.0)
        shade = skia.Op(head, inv, skia.PathOp.kDifference_PathOp)
        if shade is not None:
            c.drawPath(shade, fill(PAL["skin_sh"], 0.85))
        if p.get("rim"):
            rc, side = p["rim"]
            rim = skia.Op(head, circle(-side * 16, 4, r), skia.PathOp.kDifference_PathOp)
            if rim is not None:
                c.drawPath(rim, fill(rc, 0.85))
        c.restore()
        c.drawPath(head, stroke("ink", 6))
        if view != "back":
            self._face(c, p, turn, r)
        self._hat(c, p, view, turn, r)
        c.restore()

    def _face(self, c, p, turn, r):
        ex = EXPR.get(p["expr"], EXPR["neutral"])
        fx = turn * r * 0.42
        spacing = 32 * (1 - abs(turn) * 0.45)
        ey = 12 + p["look"][1] * 6
        lx = p["look"][0] * 7
        bl = p["blink"] if p["blink"] is not None else anim.blink(p["t"], p["seed"])
        esc = ex["eye"]
        eyes = [(-spacing, ey), (spacing, ey)]
        if abs(turn) > 0.85:
            eyes = [(spacing * 0.4 * (1 if turn > 0 else -1), ey)]
        # eye shadow band (hat brim shadow) drawn before eyes are revealed
        for i, (x, y) in enumerate(eyes):
            x += fx + lx
            h = 11 * esc * (1 - bl * 0.92)
            c.drawPath(oval(x, y, 7.5 * esc, max(1.2, h)), fill("ink"))
            if esc < 0.9 and bl < 0.5:
                c.drawPath(circle(x + 2, y - 3, 2), fill("white", 0.9))
        # brows
        braise = ex["raise_"]
        for i, side in enumerate((-1, 1)):
            if abs(turn) > 0.85 and side == (-1 if turn > 0 else 1):
                continue
            bx = side * spacing + fx + lx * 0.5
            by = ey - 22 - braise
            ang = ex["brow"][i]
            # inner end is toward centre: worried -> inner up
            dx = 12
            inner = (bx - side * dx, by - math.sin(math.radians(ang)) * 9)
            outer = (bx + side * dx, by + math.sin(math.radians(ang)) * 9)
            c.drawPath(poly([inner, outer], False), stroke("ink", 6.5))
        # mouth
        m = ex["mouth"]
        mx, my = fx * 1.05, 46
        if p.get("smile", 0) > 0:
            m = "grin" if p["smile"] > 0.5 else "smirk"
        if m == "line":
            c.drawPath(poly([(mx - 10, my), (mx + 10, my)], False), stroke("ink", 4.5))
        elif m == "frown":
            pa = skia.Path(); pa.moveTo(mx - 12, my + 4); pa.quadTo(mx, my - 6, mx + 12, my + 4)
            c.drawPath(pa, stroke("ink", 4.5))
        elif m == "o":
            c.drawPath(oval(mx, my + 2, 8, 11), fill("ink"))
        elif m == "o_small":
            c.drawPath(oval(mx, my, 5, 6), fill("ink"))
        elif m == "smirk":
            pa = skia.Path(); pa.moveTo(mx - 12, my); pa.quadTo(mx + 2, my + 6, mx + 14, my - 6)
            c.drawPath(pa, stroke("ink", 4.5))
        elif m == "grin":
            pa = skia.Path(); pa.moveTo(mx - 20, my - 4); pa.quadTo(mx, my + 18, mx + 20, my - 4); pa.close()
            shape(c, pa, "#1a1a1a", ow=3)
            c.save(); c.clipPath(pa, doAntiAlias=True); c.drawRect(skia.Rect.MakeXYWH(mx - 22, my - 8, 44, 8), fill("white")); c.restore()
        # sweat
        if p["sweat"] > 0:
            sx, sy = fx + 52, -30 + (1 - p["sweat"]) * -10
            d = skia.Path(); d.moveTo(sx, sy - 16); d.quadTo(sx + 10, sy, sx, sy + 8); d.quadTo(sx - 10, sy, sx, sy - 16)
            shape(c, d, "#bfe6f0", ow=3, a=min(1, p["sweat"] * 2))

    def _hat(self, c, p, view, turn, r):
        st = self.st
        hat = st["hat"]
        if not hat:
            return
        hx = turn * 10
        if hat == "flatcap":
            fwd = 1 if view == "side" else turn
            crown = smooth_path([(-r - 4, -30), (-r + 6, -70), (-34 + fwd * 14, -r - 14), (34 + fwd * 18, -r - 8), (r + 6 + fwd * 14, -58), (r + 10 + fwd * 18, -36), (0, -36)], True, 0.35)
            shape(c, crown, st["hat_col"])
            c.save(); c.clipPath(crown, doAntiAlias=True)
            c.drawPath(poly([(-r - 10, -44), (r + 30, -44)], False), stroke(st["hat_band"], 9, cap="butt"))
            c.drawPath(poly([(-20 + fwd * 20, -r - 10), (-10 + fwd * 20, -46)], False), stroke(st["hat_band"], 3, a=0.8))
            c.restore()
            if view != "back":
                bx = fwd * 30 + (r * 0.45 if view == "side" else 0)
                bw = 60 if view != "side" else 50
                brim = smooth_path([(bx - bw, -38), (bx + bw, -38), (bx + bw - 6, -24), (bx - bw + 6, -24)], True, 0.2)
                shape(c, brim, mix(st["hat_col"], "#000000", 0.3))
            c.drawPath(circle(fwd * 16, -r - 10, 7), fill(st["hat_band"]))
        elif hat == "fedora":
            # shadow band over eyes (passenger is unreadable until reveal)
            es = p.get("eye_shadow", 0)
            if es > 0:
                c.save(); c.clipPath(circle(0, 0, r - 3), doAntiAlias=True)
                c.drawRect(skia.Rect.MakeLTRB(-r, -40, r, 26), fill("#0d1418", es * 0.92, blur=6))
                c.restore()
            crown = smooth_path([(-58, -32), (-62, -96), (-30, -r - 30), (0, -r - 22), (30, -r - 30), (62, -96), (58, -32)], True, 0.3)
            shape(c, crown, st["hat_col"])
            c.drawPath(poly([(-59, -46), (59, -46)], False), stroke(st["hat_band"], 14, cap="butt"))
            brim = smooth_path([(-r - 42, -30), (-40, -44), (40, -44), (r + 42, -30), (r + 20, -18), (0, -24), (-r - 20, -18)], True, 0.35)
            shape(c, brim, mix(st["hat_col"], "#000000", 0.15))

    # -- main ---------------------------------------------------------------
    def draw(self, c, pose):
        p = base_pose(**pose) if "la" not in pose else pose
        view = p["view"]
        c.save()
        sx = p["s"] * p["flip"]
        shake = p["shake"]
        jx = anim.noise(p["t"] * 40, p["seed"] + 11) * shake * 6
        c.translate(p["x"] + jx, p["y"] + p["bob"] * p["s"])
        c.scale(sx, p["s"])
        from . import check
        if check.active():
            nm = self.st.get("name", "char")
            check.add(c, "char", -150, HEAD_Y - HEAD_R - 110, 150, 10, nm)
            hx, hy = p["head_dx"], HEAD_Y + p["head_dy"]
            check.add(c, "head", hx - HEAD_R, hy - HEAD_R, hx + HEAD_R, hy + HEAD_R, nm + " head")
        # lighting layer (ambient tint / key light applied atop the whole character)
        layer = p.get("ambient") or p.get("key")
        if layer:
            c.saveLayer(None, None)
        c.rotate(p["lean"])
        wscale = {"front": 1.0, "3q": 0.86, "side": 0.62, "back": 1.0}[view]
        hip_y = HIP_Y
        if p["sit"]:
            pass
        # ---------- back limbs (side/3q far side)
        if view in ("side", "3q"):
            self._leg(c, -HIP_W * 0.4 * wscale, hip_y, p["rl"], dark=True)
            self._arm(c, -SHO_W * wscale * 0.5, SHO_Y + 4, p["ra"], p["hand_r"], dark=True)
            self._leg(c, HIP_W * 0.4 * wscale, hip_y, p["ll"])
            self._torso(c, p, wscale)
            self._head(c, p, view)
            self._arm(c, SHO_W * wscale * 0.45, SHO_Y + 4, p["la"], p["hand_l"])
        else:
            self._leg(c, -HIP_W, hip_y, p["ll"])
            self._leg(c, HIP_W, hip_y, p["rl"])
            self._torso(c, p, wscale)
            self._arm(c, -SHO_W * wscale, SHO_Y + 4, p["la"], p["hand_l"])
            self._arm(c, SHO_W * wscale, SHO_Y + 4, p["ra"], p["hand_r"])
            self._head(c, p, view)
        if layer:
            amb = p.get("ambient")
            if amb:
                col, a = amb
                c.drawRect(skia.Rect.MakeLTRB(-400, -900, 400, 200), fill(col, a, blend=skia.BlendMode.kSrcATop))
            key = p.get("key")
            if key:
                col, a, side = key  # side: -1 light from left, +1 from right
                sh = lin((-200 * side, 0), (200 * side, 0), [(col, a), (col, 0)])
                pk = skia.Paint(AntiAlias=True, Shader=sh); pk.setBlendMode(skia.BlendMode.kSrcATop)
                c.drawRect(skia.Rect.MakeLTRB(-400, -900, 400, 200), pk)
            c.restore()
        c.restore()


DRIVER_RIG = Character(DRIVER)
PASSENGER_RIG = Character(PASSENGER)


def ik(dx, dy, l1=UARM, l2=FARM, bend=1):
    """2-bone IK in rig-local space. Returns (shoulder_angle, elbow_relative) to reach (dx, dy)."""
    d = math.hypot(dx, dy)
    d = max(1e-3, min(d, l1 + l2 - 1e-3))
    base = math.degrees(math.atan2(dx, dy))
    ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a = math.degrees(math.acos(max(-1, min(1, ca))))
    cb = (l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2)
    b = math.degrees(math.acos(max(-1, min(1, cb))))
    return (base + bend * a, -bend * (180 - b))
