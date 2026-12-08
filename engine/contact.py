"""Render a contact sheet (grid of stills) for a story module at given times."""
import importlib, sys
import skia
from .gfx import W, H, text

def contact(mod_name, times, path, cols=4, scale=0.25, label=True):
    story = importlib.import_module(mod_name).build()
    w, h = int(W * scale), int(H * scale)
    rows = (len(times) + cols - 1) // cols
    big = skia.Surface(cols * w, rows * h)
    bc = big.getCanvas(); bc.clear(skia.ColorBLACK)
    surf = skia.Surface(w, h); c = surf.getCanvas()
    for i, t in enumerate(times):
        c.save(); c.scale(scale, scale); story.draw(c, t); c.restore()
        img = surf.makeImageSnapshot()
        x, y = (i % cols) * w, (i // cols) * h
        bc.drawImage(img, x, y)
        if label:
            text(bc, f"{t:.1f}s", x + 10, y + 30, 24, "#ffcf40", "mono", shadow_a=1)
    big.makeImageSnapshot().save(path, skia.kPNG)

if __name__ == "__main__":
    mod, path = sys.argv[1], sys.argv[2]
    times = [float(x) for x in sys.argv[3].split(",")]
    contact(mod, times, path)
