"""givemotion layer for THE FIVE-DOLLAR MORNING.

The skia render stays the base plate (stick figures, sets, camera). givemotion renders the HTML layer on top of it:
word-timed captions with a sliding highlight, key-word slams, the hook title, and the map's pins and routes.

python -m stories.five_dollar.gm draft   # 540x960 base plate + givemotion layer + mix -> build/five_dollar/gm_draft_540x960.mp4
python -m stories.five_dollar.gm final   # 1080x1920 version -> build/five_dollar/five_dollar_morning_gm_1080x1920.mp4
python -m stories.five_dollar.gm page    # only (re)write the page + data (for check / still / review)
"""
import json
import os
import shutil
import subprocess
import sys

os.environ["FD_GM"] = "1"  # base plate without captions / map routes (read by story.py at import)

from engine import core  # noqa: E402
from engine.anim import in_out_cubic, clamp  # noqa: E402

MOD = "stories.five_dollar.story"
HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(core.ROOT, "build", "five_dollar")
GMDIR = os.path.join(B, "gm")
GIVEMOTION = os.environ.get("GIVEMOTION_DIR", "/home/user/coreyg5/givemotion")
FPS = 30
W, H = 1080, 1920

# Spoken words that land as slams (matched lower-case, punctuation stripped), one per line id.
SLAMS = {"l01": "five-dollar", "l11": "police", "l12": "fake", "l16": "stack", "l17": "ink"}


def chunks(T, max_words=2, max_chars=13):
    """Same phrase breaks as engine.bright.caption_chunks, keeping each word's time."""
    out = []
    for ln in T.lines:
        cur = []
        for w in ln["words"]:
            cur.append(w)
            txt = " ".join(x["w"] for x in cur)
            title = w["w"] in ("Mr.", "Mrs.", "Ms.", "Dr.")  # keep "Mr. Pell," together
            if not title and (len(cur) >= max_words or len(txt) >= max_chars or w["w"][-1] in ".,?!:;\""):
                out.append((ln["id"], cur)); cur = []
        if cur:
            out.append((ln["id"], cur))
    merged = []  # a phrase whose words have no length (a Whisper glitch) joins the one before it
    for lid, ch in out:
        if merged and merged[-1][0] == lid and ch[-1]["end"] - ch[0]["start"] < 0.12:
            merged[-1] = (lid, merged[-1][1] + ch)
        else:
            merged.append((lid, ch))
    out = merged
    res = []
    for i, (lid, ch) in enumerate(out):
        end = ch[-1]["end"]
        if i + 1 < len(out):
            nxt = out[i + 1][1][0]["start"]
            end = nxt if nxt - end < 0.7 else end + 0.25
        else:
            end += 0.5
        words = []
        for w in ch:
            bare = w["w"].lower().strip('".,?!:;')
            words.append(dict(text=w["w"], start=round(w["start"], 3), end=round(w["end"], 3), key=bool(w.get("key")),
                              slam=SLAMS.get(lid) == bare))
        res.append(dict(start=round(ch[0]["start"], 3), end=round(end, 3), words=words))
    return res


def map_track(g):
    """Per-frame screen transform of the map world: screen = z * world + (tx, ty); op = opacity, blur in px."""
    cam, a15, t_with = g["cam"], g["a15"], g["t_with"]
    zin, wout = g["zoom_in"], g["whip_out"]
    f0, f1 = int(a15 * FPS), int((t_with + wout) * FPS) + 1
    rows = []
    for f in range(f0, f1 + 1):
        t = f / FPS
        x, y, z, _ = cam.state(t)
        tx, ty, op, blur = W / 2 - z * (W / 2 + x), H / 2 - z * (H / 2 + y), 1.0, 0.0
        lt = t - a15
        if 0 <= lt < zin:  # Story 'zoom' transition: new shot scales 0.85 -> 1 about the centre and fades in
            k = in_out_cubic(lt / zin)
            s2 = 0.85 + 0.15 * k
            z, tx, ty, op = z * s2, W / 2 + s2 * (tx - W / 2), H / 2 + s2 * (ty - H / 2), k
        if t >= t_with:  # next shot whips in: the map slides out to the left, blurred
            k = in_out_cubic(clamp((t - t_with) / wout))
            tx -= k * W
            import math
            blur = math.sin(k * math.pi) * 60
        rows.append([round(t, 4), round(z, 5), round(tx, 2), round(ty, 2), round(op, 3), round(blur, 1)])
    return rows


def page():
    import importlib
    story = importlib.import_module(MOD).build()
    g = story.gm
    T = g["timing"]
    data = dict(duration=round(story.duration, 3), chunks=chunks(T), map=dict(
        frames=map_track(g), a15=g["a15"], t_with=g["t_with"],
        route=[list(p) for p in g["route"]], labels=[list(l) for l in g["labels"]],
        rita=list(g["rita"]), pell=list(g["pell"])))
    os.makedirs(GMDIR, exist_ok=True)
    html = open(os.path.join(HERE, "overlay.html")).read()
    html = html.replace("__DURATION__", f"{story.duration:.3f}").replace("/*__DATA__*/{}", json.dumps(data))
    out = os.path.join(GMDIR, "index.html")
    open(out, "w").write(html)
    print("page ->", out)
    return story


def gm(*args):
    subprocess.run(["npx", "givemotion", *args], cwd=GIVEMOTION, check=True)


def build(final=False):
    story = page()
    scale = 1.0 if final else 0.5
    base = os.path.join(GMDIR, "base.mp4")
    core.render(MOD, base, scale=scale, crf=12 if final else 16, preset="slow" if final else "veryfast")
    layer = os.path.join(GMDIR, "layer.mp4")
    gm("render", os.path.join(GMDIR, "index.html"), "-o", layer, "--muted", "--scale", str(scale),
       "--quality", "max" if final else "standard", "--motion-blur", "auto")
    name = "five_dollar_morning_gm_1080x1920.mp4" if final else "gm_draft_540x960.mp4"
    out = os.path.join(B, name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", layer, "-i", os.path.join(B, "mix.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17" if final else "21",
                    "-preset", "slow" if final else "veryfast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-t", f"{story.duration:.3f}", out], check=True)
    print("video ->", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "page"
    if cmd == "page":
        page()
    elif cmd == "draft":
        build(False)
    elif cmd == "final":
        build(True)
