"""Composite base video (re-laid out per shot) + motion graphics + mixed audio.

usage: python3 render.py <W> <H> <out.mp4> [--draft] [--jobs N]
Frames are rendered in N parallel chunks (render_part.py), then joined with the mixed audio.
"""
import os, subprocess, sys
from timeline import WORK, TOTAL_DUR, FPS

W, H, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
DRAFT = "--draft" in sys.argv
JOBS = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3
HERE = os.path.dirname(os.path.abspath(__file__))
n = int(round(TOTAL_DUR * FPS))
bounds = [n * i // JOBS for i in range(JOBS + 1)]
procs, parts = [], []
for i in range(JOBS):
    a, b = bounds[i], bounds[i + 1]
    part = os.path.join(WORK, f"part_{H}_{i}.mp4")
    parts.append(part)
    procs.append(subprocess.Popen(["python3", os.path.join(HERE, "render_part.py"), str(W), str(H), str(a), str(b), part]
                                  + (["--draft"] if DRAFT else []), cwd=HERE))
for p in procs:
    p.wait()
    assert p.returncode == 0, "part failed"
lst = os.path.join(WORK, f"parts_{H}.txt")
open(lst, "w").writelines(f"file '{p}'\n" for p in parts)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(WORK, "mix.wav"),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                "-shortest", OUT], check=True)
print("wrote", OUT)
