"""Frame checker: runs the story frame by frame and reports layout problems with code, not by eye.

Hard gates (must be 0 before a final render):
  TEXT_ON_CHAR     story text (labels, stamps, counters, cards) overlaps a character
  TEXT_ON_VEHICLE  story text overlaps a vehicle
  TEXT_ON_HUD      story text overlaps the HUD / FICTIONAL STORY tag
  TEXT_ON_CAPTION  story text overlaps the caption band
Warnings:
  HEAD_CUT         a character's head is more than 40 % outside the frame
Camera stats (from the cameras actually used, per frame):
  % of time moving > 10 %/s of frame width, % drifting > 2 %/s, hard cuts / dissolves / whips, average shot length.

python -m engine.check <story module> [t0 t1] [--step 2]
"""
import contextlib
import re
import importlib
import math
import sys

import skia

from .gfx import W, H

# ------------------------------------------------------------------ recorder --
_rec = None          # list of items while a check is running, else None
_mute = 0            # >0 while drawing blurred backdrops (not visible as layout)
_layer = "story"     # "story" | "overlay"
_canvas_scale = 1.0
_cams = []           # (cam, state) pushed this frame at depth 1


def active():
    return _rec is not None and _mute == 0


@contextlib.contextmanager
def mute():
    global _mute
    _mute += 1
    try:
        yield
    finally:
        _mute -= 1


@contextlib.contextmanager
def layer(name):
    global _layer
    old, _layer = _layer, name
    try:
        yield
    finally:
        _layer = old


def _box(c, l, t, r, b):
    m = c.getTotalMatrix()
    rr = m.mapRect(skia.Rect.MakeLTRB(l, t, r, b))
    k = 1.0 / _canvas_scale
    return (rr.left() * k, rr.top() * k, rr.right() * k, rr.bottom() * k)


def add(c, kind, l, t, r, b, name=""):
    """Record an item drawn on canvas c with local bounds (l, t, r, b)."""
    if not active():
        return
    _rec.append(dict(kind=kind, layer=_layer, box=_box(c, l, t, r, b), name=name))


def cam_state(cam, state, depth):
    if active() and depth == 1.0:
        _cams.append((id(cam), state))


# ------------------------------------------------------------------ geometry --
def _inter(a, b, pad=0):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _on_screen(b):
    return b[2] > 0 and b[0] < W and b[3] > 0 and b[1] < H


def _frac_outside(b):
    w, h = b[2] - b[0], b[3] - b[1]
    if w <= 0 or h <= 0:
        return 0
    iw = max(0, min(b[2], W) - max(b[0], 0))
    ih = max(0, min(b[3], H) - max(b[1], 0))
    return 1 - iw * ih / (w * h)


def frame_issues(items):
    out = []
    story_txt = [i for i in items if i["kind"] == "text" and i["layer"] in ("story", "panel") and _on_screen(i["box"])]
    hud = [i for i in items if i["kind"] == "text" and i["layer"] == "overlay" and i["box"][1] < 400]
    cap = [i for i in items if i["kind"] == "text" and i["layer"] == "overlay" and i["box"][1] >= 400]
    chars = [i for i in items if i["kind"] == "char"]
    cars = [i for i in items if i["kind"] == "vehicle"]
    for tx in story_txt:
        if tx["layer"] == "panel":  # text on its own dark backing panel may sit over the scene
            chars_, cars_ = [], []
        else:
            chars_, cars_ = chars, cars
        for ch in chars_:
            if _inter(tx["box"], ch["box"]):
                out.append(("TEXT_ON_CHAR", f'"{tx["name"]}" x {ch["name"]}'))
        for v in cars_:
            if _inter(tx["box"], v["box"]):
                out.append(("TEXT_ON_VEHICLE", f'"{tx["name"]}" x {v["name"]}'))
        for hb in hud:
            if _inter(tx["box"], hb["box"], 8):
                out.append(("TEXT_ON_HUD", f'"{tx["name"]}"'))
                break
        for cb in cap:
            if _inter(tx["box"], cb["box"], 8):
                out.append(("TEXT_ON_CAPTION", f'"{tx["name"]}" x caption'))
                break
    for i in items:
        if i["kind"] == "head" and _on_screen(i["box"]) and _frac_outside(i["box"]) > 0.4:
            out.append(("HEAD_CUT", i["name"]))
    return out


HARD = ("TEXT_ON_CHAR", "TEXT_ON_VEHICLE", "TEXT_ON_HUD", "TEXT_ON_CAPTION")


# ------------------------------------------------------------------ runner ----
def run(mod_name, t0=0.0, t1=None, fps=30, step=1, scale=0.25, quiet=False):
    """Draw every `step`-th frame at low resolution and collect issues + camera motion."""
    global _rec, _canvas_scale, _cams
    story = importlib.import_module(mod_name).build()
    t1 = story.duration if t1 is None else t1
    w, h = int(W * scale), int(H * scale)
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    _canvas_scale = scale
    issues = {}       # (code, detail) -> [first_t, last_t, frames]
    speeds = []       # (t, %/s of frame width) or None at a shot change
    prev = None
    f0, f1 = int(t0 * fps), int(t1 * fps)
    for f in range(f0, f1, step):
        t = f / fps
        _rec, _cams = [], []
        c.save(); c.scale(scale, scale)
        story.draw(c, t)
        c.restore()
        items, cams = _rec, _cams
        _rec = None
        for code, det in frame_issues(items):
            k = (code, re.sub(r"\d[\d,.]*", "#", det))  # group count-ups: "+$4,729" -> "+$#"
            if k not in issues:
                issues[k] = [t, t, 0]
            issues[k][1] = t
            issues[k][2] += 1
        cur = cams[0] if cams else None
        if prev and cur and prev[0] == cur[0]:
            (x0, y0, z0, _), (x1, y1, z1, _) = prev[1], cur[1]
            dt = step / fps
            px = math.hypot((x1 - x0) * z1, (y1 - y0) * z1) + abs(z1 - z0) * H / 2
            speeds.append(px / W * 100 / dt)
        prev = cur
    # shot / edit stats
    shots = [s for s in story.shots if s.end > t0 and s.start < t1]
    kinds = {"cut": 0, "dissolve": 0, "whip": 0, "other": 0}
    for s in shots[1:]:
        k = s.tin[0]
        if k == "cut" or s.tin[1] == 0:
            kinds["cut"] += 1
        elif k in ("fade", "dissolve"):
            kinds["dissolve"] += 1
        elif k in ("whip", "whipv"):
            kinds["whip"] += 1
        else:
            kinds["other"] += 1
    n = max(1, len(speeds))
    sp = sorted(speeds)
    stats = dict(
        seconds=round(t1 - t0, 2), shots=len(shots), avg_shot=round((t1 - t0) / max(1, len(shots)), 2), edits=kinds,
        moving_10=round(100 * sum(v > 10 for v in speeds) / n), drifting_2=round(100 * sum(v > 2 for v in speeds) / n),
        fast_60=round(100 * sum(v > 60 for v in speeds) / n), median_speed=round(sp[len(sp) // 2], 1) if sp else 0)
    hard = sum(v[2] for k, v in issues.items() if k[0] in HARD)
    if not quiet:
        report(issues, stats, hard)
    return issues, stats, hard


def report(issues, stats, hard):
    print("== camera / edit stats ==")
    for k, v in stats.items():
        print(f"  {k:13s} {v}")
    print("  (reference: avg shot ~4.2 s, moving>10%/s 77 %, drifting>2%/s 97 %)")
    print("== issues ==" if issues else "== issues: none ==")
    for (code, det), (a, b, nf) in sorted(issues.items(), key=lambda kv: kv[1][0]):
        flag = "FAIL" if code in HARD else "warn"
        print(f"  {flag} {code:16s} {a:6.2f}-{b:6.2f}s  {nf:4d} fr  {det}")
    print(f"== hard-gate frames: {hard} ==")


if __name__ == "__main__":
    a = sys.argv[1:]
    step = 1
    if "--step" in a:
        i = a.index("--step"); step = int(a[i + 1]); del a[i:i + 2]
    mod = a[0]
    t0 = float(a[1]) if len(a) > 1 else 0.0
    t1 = float(a[2]) if len(a) > 2 else None
    from engine import check as _self  # same module instance the drawing hooks use
    _, _, hard = _self.run(mod, t0, t1, step=step)
    sys.exit(1 if hard else 0)
