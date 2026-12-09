"""Timeline, camera, shots, transitions and the parallel frame renderer (skia -> ffmpeg)."""
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import skia

from . import anim, check, fx
from .anim import Track, prog, clamp, in_out_cubic, out_cubic
from .gfx import W, H, fill

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ timing ---
class Timing:
    """Access narration line/word times from build/<story>/timing.json."""

    def __init__(self, path):
        d = json.load(open(path))
        self.duration = d["duration"]
        self.lines = d["lines"]
        self.by_id = {l["id"]: l for l in self.lines}

    def s(self, lid):
        return self.by_id[lid]["start"]

    def e(self, lid):
        return self.by_id[lid]["end"]

    def w(self, lid, key):
        """Start time of a word in a line: key = index or (case-insensitive) word prefix."""
        words = self.by_id[lid]["words"]
        if isinstance(key, int):
            return words[key]["start"]
        k = key.lower()
        for wd in words:
            if wd["w"].lower().strip('".,?!:;').startswith(k):
                return wd["start"]
        raise KeyError(f"{key} not in {lid}")


# ------------------------------------------------------------------ camera ---
class Cam:
    """Keyframed 2-D camera. x/y = world point at screen centre offset (px), z = zoom, r = roll (deg)."""

    def __init__(self, x=None, y=None, z=None, r=None, shake=None, cx=W / 2, cy=H / 2):
        self.x = x or Track([(0, 0)])
        self.y = y or Track([(0, 0)])
        self.z = z or Track([(0, 1.0)])
        self.r = r or Track([(0, 0)])
        self.shake = shake or (lambda t: 0.0)
        self.cx, self.cy = cx, cy

    def state(self, t):
        sh = self.shake(t)
        sx = anim.noise(t * 22, 3) * sh * 18
        sy = anim.noise(t * 22, 9) * sh * 18
        return self.x(t) + sx, self.y(t) + sy, self.z(t), self.r(t) + anim.noise(t * 15, 5) * sh * 1.2

    def push(self, c, t, depth=1.0):
        """Enter camera space for a layer at the given parallax depth (0 = static, 1 = subject plane)."""
        x, y, z, r = self.state(t)
        check.cam_state(self, (x, y, z, r), depth)
        c.save()
        c.translate(self.cx, self.cy)
        c.rotate(r * min(1, depth))
        zz = 1 + (z - 1) * depth if depth <= 1 else z ** depth
        c.scale(zz, zz)
        c.translate(-self.cx - x * depth, -self.cy - y * depth)

    @staticmethod
    def pop(c):
        c.restore()


def static_cam(z=1.0):
    return Cam(z=Track([(0, z)]))


def push_in(dur, z0=1.0, z1=1.12, x=(0, 0), y=(0, 0), ease=anim.in_out_sine):
    return Cam(x=Track([(0, x[0]), (dur, x[1], ease)]), y=Track([(0, y[0]), (dur, y[1], ease)]),
               z=Track([(0, z0), (dur, z1, ease)]))


# ------------------------------------------------------------------ shots ----
class Shot:
    def __init__(self, name, start, end, draw, tin=("cut", 0.0), cues=None):
        self.name, self.start, self.end, self.fn = name, start, end, draw
        self.tin = tin
        self.cues = cues or []  # (abs_time, sfx, gain)

    def draw(self, c, t):
        self.fn(c, t - self.start, t)


def blurred(c, draw_fn, sigma=14, dim=0.55):
    """Draw something blurred + dimmed (backdrop for info cards)."""
    with check.mute():  # backdrop only: not checked as layout
        if sigma > 0.3:
            c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(sigma, sigma)))
            draw_fn(c)
            c.restore()
        else:
            draw_fn(c)
    fx.darken(c, dim)


class Story:
    def __init__(self, shots, overlay=None, duration=None, post=None):
        self.shots = sorted(shots, key=lambda s: s.start)
        self.overlay = overlay
        self.post = post
        self.duration = duration or self.shots[-1].end

    def shot_at(self, t):
        cur = self.shots[0]
        for s in self.shots:
            if s.start <= t:
                cur = s
        return cur

    def draw(self, c, t):
        c.clear(skia.ColorBLACK)
        i = self.shots.index(self.shot_at(t))
        sh = self.shots[i]
        kind, dur = sh.tin
        lt = t - sh.start
        if i > 0 and dur > 0 and lt < dur and kind != "cut":
            prev = self.shots[i - 1]
            k = in_out_cubic(lt / dur)
            if kind in ("fade", "dissolve"):
                prev.draw(c, t)
                c.saveLayer(None, skia.Paint(Alphaf=k))
                sh.draw(c, t)
                c.restore()
            elif kind == "dip":
                if lt < dur / 2:
                    prev.draw(c, t)
                    fx.darken(c, lt / (dur / 2), "#000000")
                else:
                    sh.draw(c, t)
                    fx.darken(c, 1 - (lt - dur / 2) / (dur / 2), "#000000")
            elif kind in ("whip", "whipv"):
                blur = math.sin(k * math.pi) * 60
                horiz = kind == "whip"
                for which, off in ((prev, -k), (sh, 1 - k)):
                    c.save()
                    if horiz:
                        c.translate(off * W, 0)
                    else:
                        c.translate(0, off * H)
                    c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur if horiz else 0.1, 0.1 if horiz else blur)))
                    which.draw(c, t)
                    c.restore()
                    c.restore()
            elif kind == "zoom":
                c.save()
                s = 1 + k * 0.6
                c.translate(W / 2, H / 2); c.scale(s, s); c.translate(-W / 2, -H / 2)
                c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(k * 30, k * 30)))
                prev.draw(c, t)
                c.restore(); c.restore()
                c.saveLayer(None, skia.Paint(Alphaf=k))
                c.save()
                s2 = 0.85 + 0.15 * k
                c.translate(W / 2, H / 2); c.scale(s2, s2); c.translate(-W / 2, -H / 2)
                sh.draw(c, t)
                c.restore(); c.restore()
            elif kind == "flash":
                sh.draw(c, t)
                fx.flash(c, (1 - lt / dur) * 0.85)
            else:
                sh.draw(c, t)
        else:
            sh.draw(c, t)
            if kind == "flash" and lt < dur:
                fx.flash(c, (1 - lt / dur) * 0.85)
        if self.post:
            self.post(c, t)
        if self.overlay:
            with check.layer("overlay"):
                self.overlay(c, t)

    def cues(self):
        out = []
        for s in self.shots:
            out.extend(s.cues)
        return sorted(out, key=lambda x: x[0])


# ------------------------------------------------------------------ render ---
def _render_segment(args):
    mod_name, f0, f1, scale, fps, out, crf, preset = args
    import importlib
    mod = importlib.import_module(mod_name)
    story = mod.build()
    w, h = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(fps),
           "-i", "-", "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        t = f / fps
        c.save()
        c.scale(w / W, h / H)
        story.draw(c, t)
        c.restore()
        arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
        p.stdin.write(arr.tobytes())
    p.stdin.close()
    p.wait()
    return out


def render(mod_name, out_mp4, scale=0.5, fps=30, t0=0.0, t1=None, workers=4, crf=20, preset="veryfast", audio=None):
    import importlib
    from multiprocessing import Pool
    mod = importlib.import_module(mod_name)
    story = mod.build()
    t1 = t1 if t1 is not None else story.duration
    f0, f1 = int(t0 * fps), int(t1 * fps)
    tmp = out_mp4 + ".parts"
    os.makedirs(tmp, exist_ok=True)
    n = max(1, workers)
    step = math.ceil((f1 - f0) / n)
    jobs = []
    for i in range(n):
        a, b = f0 + i * step, min(f1, f0 + (i + 1) * step)
        if a < b:
            jobs.append((mod_name, a, b, scale, fps, os.path.join(tmp, f"seg{i:02d}.mp4"), crf, preset))
    st = time.time()
    with Pool(len(jobs)) as pool:
        parts = pool.map(_render_segment, jobs)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    video_only = os.path.join(tmp, "video.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video_only], check=True)
    if audio:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video_only, "-ss", str(t0), "-t", str(t1 - t0), "-i", audio,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out_mp4], check=True)
    else:
        os.replace(video_only, out_mp4)
    print(f"rendered {out_mp4}  frames={f1 - f0}  {time.time() - st:.1f}s")
    return out_mp4


def still(mod_name, t, path, scale=0.5):
    import importlib
    mod = importlib.import_module(mod_name)
    story = mod.build()
    w, h = int(W * scale), int(H * scale)
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    c.scale(scale, scale)
    story.draw(c, t)
    surf.makeImageSnapshot().save(path, skia.kPNG)
