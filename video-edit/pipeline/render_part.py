"""Render frames [a, b) of the edited timeline: base frame -> layout (compose.py) -> graphics overlay.

usage: python3 render_part.py W H a b out.mp4 [--draft]
Base frames come from base_{H}.mp4, graphics (RGBA) from a gfx.py subprocess.
"""
import os, subprocess, sys
import numpy as np
from timeline import WORK, FPS, ENDCARD_START, from_new
from compose import compose

W, H, A, B, OUT = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
DRAFT = "--draft" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
n = B - A
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{A / FPS:.4f}", "-i", os.path.join(WORK, f"base_{H}.mp4"),
                        "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
gfx = subprocess.Popen(["python3", os.path.join(HERE, "gfx.py"), str(W), str(H), "--start", str(A), "--end", str(B)]
                       + (["--draft"] if DRAFT else []), stdout=subprocess.PIPE, cwd=HERE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21" if DRAFT else "16",
                        "-pix_fmt", "yuv420p", "-r", str(FPS), OUT], stdin=subprocess.PIPE)
fb, gb = W * H * 3, W * H * 4
last = None
for i in range(A, B):
    raw = dec.stdout.read(fb)
    if len(raw) == fb:
        last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    fr = last
    T = i / FPS
    if T < ENDCARD_START:
        fr = compose(fr, from_new(T))
    g = np.frombuffer(gfx.stdout.read(gb), np.uint8).reshape(H, W, 4)
    al = g[..., 3:4].astype(np.uint16)
    if al.any():
        fr = ((fr.astype(np.uint16) * (255 - al) + g[..., :3].astype(np.uint16) * al + 127) // 255).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(fr).tobytes())
    if (i - A) % 600 == 0:
        print(f"[{A}-{B}] {i - A}/{n}", file=sys.stderr, flush=True)
enc.stdin.close()
enc.wait(); dec.wait(); gfx.wait()
assert enc.returncode == 0
