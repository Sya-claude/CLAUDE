"""Write the transcript on the EDITED timeline: transcript_edited.srt + TRANSCRIPT_EDITED.md (review sheet)."""
import os
from timeline import to_new, SEGMENTS, ENDCARD_START, TOTAL_DUR
import layout

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def tt(s):
    return int(s[:2]) * 3600 + int(s[3:5]) * 60 + float(s[6:].replace(",", "."))


def fmt(t, srt=True):
    h, m = int(t // 3600), int(t % 3600 // 60)
    s = t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",") if srt else f"{m:02d}:{s:05.2f}"


cues = []
for blk in open(os.path.join(ROOT, "transcript.srt")).read().strip().split("\n\n"):
    ln = blk.splitlines()
    a, b = ln[1].split(" --> ")
    cues.append((tt(a), tt(b), " ".join(ln[2:])))

with open(os.path.join(ROOT, "transcript_edited.srt"), "w") as f:
    for i, (a, b, text) in enumerate(cues, 1):
        f.write(f"{i}\n{fmt(to_new(a))} --> {fmt(to_new(b))}\n{text}\n\n")

SECTIONS = [(0, "1. Skit pembukaan"), (65.9, "2. Intro founder"), (88.9, "3. Logo reveal"), (99.85, "4. Masalah & nilai"),
            (152.6, "5. Servis"), (217.3, "6. Cara guna"), (272.0, "7. Rumusan & harga"), (295.0, "8. Promo Disember"),
            (339.0, "9. Penutup")]
POS = {"left": "KIRI", "right": "KANAN", "centre": "TENGAH"}
md = ["# Transkrip bertanda masa — timeline video yang telah diedit", "",
      f"Durasi baharu: **{fmt(TOTAL_DUR, False)}** (asal 05:53.87). Masa = kedudukan dalam draf; "
      "masa asal dalam kurungan.", "",
      "## Potongan (jeda yang dibuang)", "", "| Asal | Dibuang | Catatan |", "|---|---|---|"]
for (a0, b0, s0), (a1, b1, s1) in zip(SEGMENTS, SEGMENTS[1:]):
    if a1 - b0 > 0.05:
        md.append(f"| {fmt(b0, False)} → {fmt(a1, False)} | {a1 - b0:.2f} s | jeda dipotong (di draf {fmt(to_new(a1), False)}) |")
for a, b, sp in SEGMENTS:
    if sp != 1:
        md.append(f"| {fmt(a, False)} – {fmt(b, False)} | {(b - a) - (b - a) / sp:.2f} s | logo reveal dipercepat {sp:g}x |")
md += ["", "## Susun atur footage (kiri / tengah / kanan, zoom)", "", "| Draf | Asal | Susunan |", "|---|---|---|"]
for sh in sorted(layout.SHOTS, key=lambda s: s.t0):
    if sh.label == "how-it-works":
        if sh.t0 > 217:
            continue
        lab, t1 = "Cara guna: presenter KIRI, skrin WhatsApp KANAN (0.8x) bawah stepper 4 langkah", layout.HIW[-1][1]
    else:
        lab, t1 = sh.label, sh.t1
    md.append(f"| {fmt(to_new(sh.t0), False)} – {fmt(to_new(t1), False)} | {fmt(sh.t0, False)} | {lab} |")
md.append(f"| (lain-lain) | | footage asal, tengah, tiada ubah |")
md.append(f"| {fmt(ENDCARD_START, False)} – {fmt(TOTAL_DUR, False)} | baharu | end card: logo + QR WhatsApp (~4 s penuh) |")
md += ["", "## Dialog", ""]
si = 0
for a, b, text in cues:
    while si < len(SECTIONS) and a >= SECTIONS[si][0] - 0.5:
        md += ["", f"### {SECTIONS[si][1]}", "", "| Draf | Asal | Dialog |", "|---|---|---|"]
        si += 1
    md.append(f"| {fmt(to_new(a), False)} | {fmt(a, False)} | {text} |")
open(os.path.join(ROOT, "TRANSCRIPT_EDITED.md"), "w").write("\n".join(md) + "\n")
print("ok")
