"""Build a clean background plate (pink stripes + corner logo, no presenter) from the source.

The source background is static. Per pixel we take the temporal median over many
frames, then replace pixels that are rarely background (presenter almost always there)
with the same row shifted by whole stripe periods (stripes are vertical, period 160 px).

outputs: $WORK/plate_1080.png, $WORK/logo_rgba.png (corner logo cut out, alpha), $WORK/plate_nologo_1080.png
"""
import os, subprocess
import numpy as np
import cv2
from timeline import SRC, WORK

W, H = 1920, 1080
PERIOD = 160


def frames(step=0.9):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", SRC],
                               capture_output=True, text=True).stdout)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"fps=1/{step}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    out = []
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        out.append(np.frombuffer(b, np.uint8).reshape(H, W, 3)[::4, ::4].copy())   # quarter-res for the statistics
    return np.stack(out)


def main():
    F = frames()
    Fi = F.astype(np.int16)
    r, g, b = Fi[..., 0], Fi[..., 1], Fi[..., 2]
    pinkish = (r > 228) & (r - g > 8) & (r - g < 34) & (np.abs(g - b) < 14)     # background pink only
    cnt = pinkish.sum(0)
    # median over background-coloured samples only
    Fm = np.where(pinkish[..., None], Fi, np.int16(-1)).astype(np.float32)
    Fm[Fm < 0] = np.nan
    med = np.nanmedian(Fm, axis=0)
    close = ((np.abs(Fi - np.nan_to_num(med)[None]).max(-1) < 5) & pinkish).sum(0)
    reliable = (cnt >= 40) & (close >= 0.8 * cnt)
    plate = med.copy()
    h, w = reliable.shape
    per = PERIOD // 4
    for y in range(h):
        bad = np.where(~reliable[y])[0]
        for x in bad:
            for k in range(1, 12):
                for xx in (x - k * per, x + k * per):
                    if 0 <= xx < w and reliable[y, xx]:
                        plate[y, x] = med[y, xx]
                        break
                else:
                    continue
                break
    full = cv2.resize(plate, (W, H), interpolation=cv2.INTER_CUBIC)
    # corner logo: take it at full res from a frame where nothing covers it (it is static)
    src = subprocess.run(["ffmpeg", "-v", "error", "-ss", "200", "-i", SRC, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fr = np.frombuffer(src, np.uint8).reshape(H, W, 3).astype(np.float32)
    LX, LY = 660, 210                                                    # logo lives in [0:LX, 0:LY]
    full[:LY, :LX] = fr[:LY, :LX]
    assert not np.isnan(full).any(), "unfilled plate pixels"
    # logo-free plate: rebuild the logo box from stripes one/two periods to the right
    nologo = full.copy()
    for x in range(LX):
        sx = x + PERIOD * ((LX - x) // PERIOD + 1)
        nologo[:LY, x] = full[:LY, sx]
    a = np.clip((np.abs(full - nologo).max(-1) - 4) / 14, 0, 1)
    a = cv2.GaussianBlur(a, (0, 0), 0.8)
    logo = np.dstack([full[:LY, :LX], a[:LY, :LX, None] * 255]).astype(np.uint8)
    cv2.imwrite(os.path.join(WORK, "plate_1080.png"), cv2.cvtColor(np.clip(full, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(WORK, "plate_nologo_1080.png"), cv2.cvtColor(np.clip(nologo, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(WORK, "logo_rgba.png"), cv2.cvtColor(logo, cv2.COLOR_RGBA2BGRA))
    print("frames", len(F), "unreliable px %.1f%%" % (100 * (~reliable).mean()))


if __name__ == "__main__":
    main()
