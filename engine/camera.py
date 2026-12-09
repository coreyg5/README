"""Continuous camera takes (rules measured in the animated-shorts kit, 03_CAMERA_GRAMMAR).

One take = one camera that keeps moving and TRAVELS between framings on narration words instead of cutting:
  * a move lands ON its word (the subject is reached on the noun/verb), length 0.6-1.0 s
  * ease: soft start, velocity peak at ~40 % of the move, longer settle; never linear, never a hard stop
  * between moves the camera never holds still: a slow creep-in plus a tiny drift
  * edit only at a place/time change or a punchline; use a 3-6 frame dissolve there (Shot tin=("dissolve", 0.15))

    cam = Take(t0, dict(x=0, y=0, z=1.1),
               beats=[(w("hook1", "dropped"), dict(x=40, z=1.35), 0.8),   # arrive on "dropped"
                      (w("hook1", "seat"), dict(x=-20, z=1.2), 0.7)],
               creep=0.012, shake=...)
"""
import math

from . import anim
from .core import Cam
from .gfx import W, H

PEAK = 0.4                           # velocity peak position inside a move
_P = math.log(0.5) / math.log(PEAK)  # remap so in_out_sine's midpoint lands at PEAK


def move_ease(u):
    u = anim.clamp(u)
    return anim.in_out_sine(u ** _P)


class Take(Cam):
    """A Cam whose framing is a list of beats. Each beat = (arrive_time, framing, move_seconds).
    framing keys: x, y (px offset of the subject plane), z (zoom), r (roll deg); missing keys keep the previous value."""

    def __init__(self, t0, start, beats=(), creep=0.025, drift=10.0, shake=None, seed=1, clamp_edges=True):
        super().__init__(shake=shake)
        self.t0 = t0
        self.clamp_edges = clamp_edges
        self.creep, self.drift, self.seed = creep, drift, seed
        cur = dict(x=0.0, y=0.0, z=1.0, r=0.0)
        cur.update(start)
        self.keys = [(t0, t0, dict(cur), dict(cur))]  # (move_start, arrive, from, to)
        for arrive, fr, dur in sorted(beats, key=lambda b: b[0]):
            nxt = dict(cur); nxt.update(fr)
            ms = max(arrive - dur, self.keys[-1][1])  # never start before the previous move has landed
            self.keys.append((ms, arrive, dict(cur), nxt))
            cur = nxt

    def frame(self, t):
        st = self.keys[0][3]
        for ms, ar, a, b in self.keys[1:]:
            if t < ms:
                break
            k = move_ease((t - ms) / max(1e-3, ar - ms))
            st = {key: a[key] + (b[key] - a[key]) * k for key in a}
            if t < ar:
                break
        return st

    def state(self, t):
        f = self.frame(t)
        lt = max(0.0, t - self.t0)
        z = f["z"] * (1 + self.creep * lt)                       # never still: slow creep-in
        dx = anim.noise(lt * 0.35, self.seed) * self.drift        # + a breath of hand-held drift
        dy = anim.noise(lt * 0.3, self.seed + 7) * self.drift * 0.6
        x, y = f["x"] + dx, f["y"] + dy
        if self.clamp_edges:  # never pan past the edge of a frame-sized set
            mx, my = W / 2 * max(0.0, 1 - 1 / z), H / 2 * max(0.0, 1 - 1 / z)
            x, y = max(-mx, min(mx, x)), max(-my, min(my, y))
        sh = self.shake(t)
        sx = anim.noise(t * 22, 3) * sh * 18
        sy = anim.noise(t * 22, 9) * sh * 18
        return x + sx, y + sy, z, f["r"] + anim.noise(t * 15, 5) * sh * 1.2
