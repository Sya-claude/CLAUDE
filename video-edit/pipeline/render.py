"""Composite base video + motion graphics + mixed audio.

usage: python3 render.py <W> <H> <out.mp4> [--draft] [--jobs N]
Overlay frames are rendered in N parallel chunks, each piped straight into ffmpeg.
"""
import os, subprocess, sys
from timeline import WORK, TOTAL_DUR, FPS

W, H, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
DRAFT = "--draft" in sys.argv
JOBS = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3
HERE = os.path.dirname(os.path.abspath(__file__))
base = os.path.join(WORK, f"base_{H}.mp4")
n = int(round(TOTAL_DUR * FPS))
crf = "21" if DRAFT else "16"
bounds = [n * i // JOBS for i in range(JOBS + 1)]
procs, parts = [], []
for i in range(JOBS):
    a, b = bounds[i], bounds[i + 1]
    part = os.path.join(WORK, f"part_{H}_{i}.mp4")
    parts.append(part)
    g = subprocess.Popen(["python3", os.path.join(HERE, "gfx.py"), str(W), str(H), "--start", str(a), "--end", str(b)]
                         + (["--draft"] if DRAFT else []), stdout=subprocess.PIPE, cwd=HERE)
    f = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-ss", f"{a / FPS:.4f}", "-i", base,
                          "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto:shortest=1,format=yuv420p[v]",
                          "-map", "[v]", "-frames:v", str(b - a), "-c:v", "libx264", "-preset", "medium",
                          "-crf", crf, "-r", str(FPS), part], stdin=g.stdout)
    g.stdout.close()
    procs.append((g, f))
for g, f in procs:
    f.wait(); g.wait()
    assert f.returncode == 0, "ffmpeg failed"
lst = os.path.join(WORK, f"parts_{H}.txt")
open(lst, "w").writelines(f"file '{p}'\n" for p in parts)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(WORK, "mix.wav"),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                "-shortest", OUT], check=True)
print("wrote", OUT)
