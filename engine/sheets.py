"""Character sheet generator: front / 3q / side / back + action poses."""
import os, sys
import skia
from . import rig, anim
from .gfx import W, fill, text, rrect, lin, C

def sheet(char, path, label, extra=None):
    cols, rows = 5, 2
    cw, ch = 420, 760
    s = skia.Surface(cols * cw, rows * ch + 120)
    c = s.getCanvas()
    c.drawPaint(skia.Paint(Shader=lin((0, 0), (0, rows * ch), ["#1a3238", "#0c1a20"])))
    text(c, f"CHARACTER SHEET  -  {label}", 40, 80, 54, "white", "black")
    poses = [
        ("FRONT", dict(view="front")),
        ("3/4", dict(view="3q")),
        ("SIDE", dict(view="side")),
        ("BACK", dict(view="back")),
        ("WALK", dict(view="side", **rig.walk(0.25))),
        ("RUN", dict(view="side", **rig.run(0.3))),
        ("SIT", dict(view="side", sit=True, y=-60, ll=(84, -84), rl=(80, -88), la=(40, -70), ra=(36, -66))),
        ("SURPRISED", dict(view="front", expr="surprised", la=(-40, -30), ra=(40, 30), hand_l="open", hand_r="open")),
        ("SCARED", dict(view="3q", expr="scared", sweat=1, pale=0.6, la=(30, -110), ra=(20, -100), lean=-6)),
        ("THINKING", dict(view="3q", expr="thinking", la=(10, -150), look=(0.6, -0.6), head_tilt=-6)),
    ]
    if extra:
        poses = extra
    for i, (name, kw) in enumerate(poses):
        cx = (i % cols) * cw + cw / 2
        cy = (i // cols) * ch + 120 + ch - 70
        c.drawOval(skia.Rect.MakeLTRB(cx - 110, cy - 14, cx + 110, cy + 14), fill("black", 0.35, blur=8))
        kw = dict(kw); kw.setdefault("blink", 0.0)
        char.draw(c, rig.base_pose(x=cx, y=cy + kw.pop("y", 0), s=1.0, t=1.0, **kw))
        text(c, name, cx, (i // cols) * ch + 120 + 50, 34, "#9fd0c8", "xbold", align="center")
    s.makeImageSnapshot().save(path, skia.kPNG)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "build/previews"
    os.makedirs(out, exist_ok=True)
    sheet(rig.DRIVER_RIG, f"{out}/sheet_driver.png", "YOU (NIGHT DRIVER)")
    sheet(rig.PASSENGER_RIG, f"{out}/sheet_passenger.png", "THE PASSENGER")
    print("ok")
