# How far pictures of the test scene are from the path traced one, for each ball and the ground.
# python judge.py TRUE.png PICTURE.png ...      Mean difference of 255, and the mean color of both in light (0 to 1).
import sys
import numpy as np
from PIL import Image
true = Image.open(sys.argv[1]).convert("RGB"); W, H = true.size; t = np.asarray(true).astype(float)
y, x = np.mgrid[0:H, 0:W] / H
f = 1 / np.tan(np.radians(18)); eye = np.array([0, 1.75, 5.2]); look = np.array([0, .42, -.7]); z = eye - look; z /= np.linalg.norm(z); r = np.cross([0, 1, 0], z); r /= np.linalg.norm(r); u = np.cross(z, r)
ray = ((x - .5 * W / H) * 2)[..., None] * r + ((.5 - y) * 2)[..., None] * u - f * z; ray /= np.linalg.norm(ray, axis=-1, keepdims=True)
parts = {}
for i, name in enumerate(["water", "varnish", "dust", "leaf", "gilded"]):
    c = np.array([(i - 2) * 1.35, .55, -.7]) - eye; b = ray @ c; parts[name] = c @ c - b * b < (.55 * .97) ** 2
hit = eye + ray * (-eye[1] / ray[..., 1])[..., None]; parts["ground"] = (ray[..., 1] < 0) & (hit[..., 2] > .1) & ~np.any(list(parts.values()), 0)
lin = lambda a: np.where(a / 255 <= .04045, a / 255 / 12.92, ((a / 255 + .055) / 1.055) ** 2.4)
print("%-26s" % "" + "".join("%-26s" % n for n in parts)); print("%-26s" % "path traced" + "".join("      %-20s" % ("%.3f %.3f %.3f" % tuple(lin(t[m]).mean(0))) for m in parts.values()))
for p in sys.argv[2:]:
    a = np.asarray(Image.open(p).convert("RGB").resize((W, H), Image.BOX)).astype(float)
    print("%-26s" % p[-25:] + "".join("%5.2f %-20s" % (np.abs(a[m] - t[m]).mean(), "%.3f %.3f %.3f" % tuple(lin(a[m]).mean(0))) for m in parts.values()))
