"""Cut the source into the edited base video (no overlays) + voice track.

Each segment is encoded separately (accurate seek), then joined with the concat
demuxer -- avoids buffering the whole source in one filter graph.

usage: python3 build_base.py <width> <height>
outputs: $WORK/base_<h>.mp4 (video only), $WORK/voice_raw.wav (48k mono)
"""
import os, subprocess, sys
from timeline import SEGMENTS, SRC, WORK, FPS, ENDCARD_SRC_T, ENDCARD_DUR, VOICE_GAIN, to_new

W, H = int(sys.argv[1]), int(sys.argv[2])
FADE = 0.012  # short audio fades at every cut to avoid clicks
tmp = os.path.join(WORK, f"segs_{H}")
os.makedirs(tmp, exist_ok=True)


def run(cmd):
    subprocess.run(cmd, check=True)


vparts, aparts = [], []
for i, (s, e, sp) in enumerate(SEGMENTS):
    dur = (e - s) / sp
    vp, ap = os.path.join(tmp, f"v{i:02}.mp4"), os.path.join(tmp, f"a{i:02}.wav")
    vf = f"setpts=PTS/{sp}," if sp != 1 else ""
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s}", "-i", SRC, "-t", f"{e - s}", "-an",
         "-vf", f"{vf}scale={W}:{H}:flags=lanczos,fps={FPS},setsar=1",
         "-frames:v", str(round(dur * FPS)),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", vp])
    tempo = f"atempo={sp}," if sp != 1 else ""
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s}", "-i", SRC, "-t", f"{e - s}", "-vn",
         "-af", f"{tempo}aresample=48000,pan=mono|c0=0.5*c0+0.5*c1,"
                f"afade=t=in:d={FADE},afade=t=out:st={dur - FADE:.3f}:d={FADE},"
                f"apad=whole_len={round(dur * 48000)},atrim=end_sample={round(dur * 48000)}",
         "-c:a", "pcm_s16le", ap])
    vparts.append(vp); aparts.append(ap)

# end card background: frozen frame of the logo reveal
still = os.path.join(WORK, "endcard_bg.png")
run(["ffmpeg", "-v", "error", "-y", "-ss", str(ENDCARD_SRC_T), "-i", SRC, "-frames:v", "1", still])
vp, ap = os.path.join(tmp, "v99.mp4"), os.path.join(tmp, "a99.wav")
run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", still, "-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS},setsar=1",
     "-frames:v", str(round(ENDCARD_DUR * FPS)), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
     "-pix_fmt", "yuv420p", vp])
run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", str(ENDCARD_DUR),
     "-c:a", "pcm_s16le", ap])
vparts.append(vp); aparts.append(ap)

for name, parts in (("v", vparts), ("a", aparts)):
    with open(os.path.join(tmp, f"{name}.txt"), "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)

base = os.path.join(WORK, f"base_{H}.mp4")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "v.txt"), "-c", "copy", base])
gain = ",".join(
    f"volume=enable='between(t,{to_new(s):.2f},{to_new(e):.2f})':volume={g}dB" for s, e, g in VOICE_GAIN)
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "a.txt"),
     "-af", gain, "-c:a", "pcm_s16le", os.path.join(WORK, "voice_raw.wav")])
for p in (base, os.path.join(WORK, "voice_raw.wav")):
    print(p, subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                            capture_output=True, text=True).stdout.strip())
