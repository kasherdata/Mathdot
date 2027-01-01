"""Check actual Stage4 picture masks from the hosted artifact, not Unreal parity."""
import argparse
import hashlib
import io
import zipfile
from PIL import Image, ImageChops

def mask(im, channel):
    rgb = im.convert("RGB")
    data = bytearray(rgb.width * rgb.height)
    for i, pixel in enumerate(zip(rgb.tobytes()[::3], rgb.tobytes()[1::3], rgb.tobytes()[2::3])):
        v = pixel[channel]
        data[i] = 255 if v > 120 and v > pixel[(channel+1)%3]+60 and v > pixel[(channel+2)%3]+60 else 0
    return Image.frombytes("L", rgb.size, bytes(data))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("artifact")
    args = p.parse_args()
    with open(args.artifact, "rb") as f:
        print("artifact_sha256", hashlib.file_digest(f, "sha256").hexdigest())
    with zipfile.ZipFile(args.artifact) as z:
        for view in range(3):
            a, b = (Image.open(io.BytesIO(z.read(f"pictures/reimport_{s}_{view}.png"))).convert("RGB") for s in ("before","after"))
            assert a.size == b.size == (960,540)
            aa, bb = a.tobytes(), b.tobytes()
            changed = sum(1 for i in range(0,len(aa),3) if aa[i:i+3] != bb[i:i+3])
            assert changed > 0, "Expected new/moved source objects"
            print("view", view, "changed_pixels", changed)
            for channel in range(3):
                m, n = mask(a,channel), mask(b,channel)
                count = m.histogram()[255]
                assert count > 0 and not ImageChops.difference(m,n).getbbox(), "Missing/changed protected marker"
                print("RGB"[channel], count, n.histogram()[255], "identical")
if __name__ == "__main__":
    main()
