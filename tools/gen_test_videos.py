#!/usr/bin/env python3
"""Generate .braw test videos for bloodvid: synthetic, photo-real, and noise."""
import os, random, struct, sys
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "testdata")
os.makedirs(OUT, exist_ok=True)

def write_braw(path, w, h, fps, frames):
    with open(path, "wb") as f:
        f.write(b"BRAW")
        f.write(struct.pack("<IIII", w, h, fps, len(frames)))
        for fr in frames:
            assert len(fr) == w * h * 3
            f.write(fr)
    print(path, w, h, len(frames), "frames", os.path.getsize(path), "bytes")

# 1) synthetic: gradient + moving box + 10 frozen frames + noise stripe
W, H, N = 96, 64, 60
frames = []
for t in range(N):
    buf = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            buf[i] = (x * 2 + y) & 255
            buf[i + 1] = (y * 3) & 255
            buf[i + 2] = (x + y * 2) & 255
            if 10 + t <= x < 30 + t and 20 <= y < 36:
                buf[i], buf[i + 1], buf[i + 2] = 230, 40, 180
            if y == H - 3:
                buf[i] = (x * 37 + t * 91) & 255
    frames.append(bytes(buf))
for k in range(10):  # frozen stretch -> SKIP frames
    frames[30 + k] = frames[29]
write_braw(os.path.join(OUT, "synth.braw"), W, H, 30, frames)

# 2) photo-real: workspace screenshots, resized, slow pan across a wide crop
shots = []
ws = os.path.expanduser("~/workspace")
for name in sorted(os.listdir(ws)):
    if name.endswith(".png"):
        p = os.path.join(ws, name)
        if os.path.getsize(p) > 20000:
            shots.append(p)
    if len(shots) >= 4:
        break
frames = []
W2, H2 = 160, 90
for si, p in enumerate(shots):
    img = Image.open(p).convert("RGB").resize((W2 * 2, H2))
    for t in range(8):
        left = min(t * 6, W2)
        frames.append(img.crop((left, 0, left + W2, H2)).tobytes())
write_braw(os.path.join(OUT, "photo.braw"), W2, H2, 24, frames)

# 3) worst case: pure noise (incompressible — RAW fallback must hold it)
rng = random.Random(42)
W3, H3 = 64, 64
frames = [bytes(rng.randrange(256) for _ in range(W3 * H3 * 3)) for _ in range(20)]
write_braw(os.path.join(OUT, "noise.braw"), W3, H3, 30, frames)
