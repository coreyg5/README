"""Timing, easing, springs, keyframe tracks and deterministic noise."""
import math


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def prog(t, t0, t1):
    """0..1 progress of t across [t0, t1]."""
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


# --- easing -----------------------------------------------------------------
def linear(x):
    return x


def in_quad(x):
    return x * x


def out_quad(x):
    return 1 - (1 - x) * (1 - x)


def in_out_quad(x):
    return 2 * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 2 / 2


def out_cubic(x):
    return 1 - (1 - x) ** 3


def in_cubic(x):
    return x ** 3


def in_out_cubic(x):
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def in_out_sine(x):
    return -(math.cos(math.pi * x) - 1) / 2


def out_expo(x):
    return 1 if x >= 1 else 1 - 2 ** (-10 * x)


def out_back(x, s=1.70158):
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def spring(t, freq=2.2, damp=5.0):
    """Damped spring from 0 -> 1 starting at t=0 (overshoots, settles). t in seconds."""
    if t <= 0:
        return 0.0
    return 1 - math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def ease_val(t, t0, t1, a, b, fn=in_out_cubic):
    return lerp(a, b, fn(prog(t, t0, t1)))


class Track:
    """Keyframe track: Track([(t, value), (t, value, easefn), ...]). Value may be number or tuple."""

    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])

    def __call__(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        if t >= ks[-1][0]:
            return ks[-1][1]
        for i in range(len(ks) - 1):
            a, b = ks[i], ks[i + 1]
            if a[0] <= t <= b[0]:
                fn = b[2] if len(b) > 2 else in_out_cubic
                x = fn((t - a[0]) / (b[0] - a[0]))
                if isinstance(a[1], (tuple, list)):
                    return tuple(lerp(p, q, x) for p, q in zip(a[1], b[1]))
                return lerp(a[1], b[1], x)
        return ks[-1][1]


# --- noise ------------------------------------------------------------------
def _hash(i, seed=0):
    n = (int(i) * 374761393 + seed * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def rnd(i, seed=0):
    """Deterministic random in [0,1)."""
    return _hash(i, seed)


def noise(x, seed=0):
    """Smooth 1-D value noise in [-1, 1]."""
    i = math.floor(x)
    f = x - i
    a, b = _hash(i, seed), _hash(i + 1, seed)
    return (lerp(a, b, smooth(f)) * 2) - 1


def fbm(x, seed=0, octaves=3):
    v, amp, fr = 0.0, 0.5, 1.0
    for o in range(octaves):
        v += amp * noise(x * fr, seed + o * 17)
        amp *= 0.5
        fr *= 2.0
    return v


def flicker(t, seed=0, rate=9.0, drop=0.08):
    """Neon flicker 0..1: mostly on, with brief random dropouts."""
    i = int(t * rate)
    if _hash(i, seed + 99) < drop:
        return 0.15 + 0.3 * _hash(i, seed + 7)
    return 0.88 + 0.12 * noise(t * 23, seed)


def blink(t, seed=0, every=3.4):
    """Auto blink: returns eyelid closure 0..1."""
    period = every * (0.7 + 0.6 * _hash(int(t / every), seed))
    ph = (t % period)
    if ph < 0.13:
        return math.sin(ph / 0.13 * math.pi)
    return 0.0
