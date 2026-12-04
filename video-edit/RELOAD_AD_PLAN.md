# Pelan Iklan — "Your Network. Your Reload. Your Choice." (Prepaid E-Reload)

**Status: DRAF UNTUK REVIEW. Belum render apa-apa.**

Sumber yang ada: **satu screenshot sahaja** (`1.jpg`, 923×2000, skrin "Prepaid → E-Reload → Select telco to continue").
**Tiada fail video diterima**, jadi belum ada apa-apa untuk ditranscribe. Timestamp di bawah ialah cadangan storyboard;
bila video sampai, saya transcribe dulu, kemudian ikat setiap animasi/SFX pada perkataan yang betul.

---

## A. Apa yang mesti kekal tepat (dari screenshot)

| Item | Isi tepat |
|---|---|
| Tajuk skrin | Prepaid |
| Tab | E-Reload (aktif), Pin-Reload, Internet, International Reload |
| Arahan | "Select telco to continue" |
| Telco (11, ikut susunan grid) | Prabayar NJOI · Hotlink · U Mobile · Tune Talk (Mobile Prepaid) · XOX Mobile · Celcom · Digi · redONE · Yes · Eastel · Vibe |
| Butang | Continue |

Peraturan: logo dipotong terus dari screenshot (tiada lukis semula, tiada tukar warna, tiada regang). Tiada harga, nilai reload,
promo atau nama app yang tak ada dalam screenshot. Status bar (18:57, bateri 30%, "1 device") dibuang atau diganti status bar bersih.

**Keputusan (dah dijawab):**
1. Logo lama Celcom dan Digi: **kekal macam dalam screenshot.**
2. Kebenaran guna logo telco: **ada.**
3. Nama/logo app di end card: **tak perlu.** Video habis pada CTA "Reload Now".
4. Logo HD: **dah buat.** 11 logo dipotong dari screenshot dan di-upscale 4× (EDSR), lebih kurang 900 px setiap satu.
   Fail: `assets/logos_hd/`. Bandingan zoom (kiri = besar biasa, kanan = HD): `assets/compare_zoom.png`.
   Bentuk dan warna tak berubah. Logo yang memang kabur dalam screenshot (Yes, tulisan kecil "back to basics" redONE,
   "MOBILE PREPAID" Tune Talk) jadi lebih tajam tapi masih lembut sedikit. Elakkan zoom logo-logo ni lebih dari ~600 px tinggi.
5. Telco untuk shot 6: **U Mobile.**

---

## B. Format cadangan

- **9:16, 1080×1920, 30fps, ~20 saat** (Reels/TikTok/Shorts). Versi 15s dan 6s boleh dipotong dari yang sama.
- Latar: biru gelap ke hitam (#05122B → #000), satu cahaya utama dari atas kiri, rim light biru (#0A4DA2, ambil dari butang Continue).
- Tipografi: satu font sans geometri (cth. Inter / Manrope), tajuk SemiBold, huruf jarak sedikit. Teks putih, aksen biru.
- Efek holografik: hanya pinggir panel bercahaya nipis + pantulan kaca lembut. Tiada grid sci-fi, tiada scanline, tiada data berlari.

---

## C. Storyboard + motion graphics + SFX

| # | Masa | Visual | Motion graphics | SFX / muzik |
|---|---|---|---|---|
| 1 | 0:00–0:02 | Telefon (skrin dari screenshot) dalam gelap, perlahan muncul | Dolly-in perlahan, skrin menyala dari hitam | Muzik mula: pad lembut + pulse rendah |
| 2 | 0:02–0:04 | Tangan sentuh tab **E-Reload** | Riak cahaya kecil di titik sentuh, garis bawah biru bercahaya | "tik" halus UI |
| 3 | 0:04–0:07 | 11 logo terangkat keluar dari grid | Setiap kotak naik ikut susunan grid (stagger 0.08s), jadi panel kaca 3D terapung di depan telefon, bayang lembut | whoosh lembut + chime naik bertingkat |
| 4 | 0:07–0:09 | Panel tersusun jadi lengkung (arc) depan penonton | Parallax kedalaman, panel berpusing sikit ikut kamera | Muzik masuk beat |
| 5 | 0:09–0:11 | Tangan **swipe** panel ke kiri | Panel bergerak dengan inersia, ikon gesture (2 jari) pudar masuk/keluar | swish |
| 6 | 0:11–0:13 | Tangan **pinch-out** panel **U Mobile** | Panel dibesarkan ke tengah, panel lain kabur ke belakang (depth of field) | "pop" lembut |
| 7 | 0:13–0:15 | Dari panel U Mobile, 4 panel kecil keluar: **E-Reload · Pin-Reload · Internet · International Reload** | Garis cahaya oren nipis (warna U Mobile) **menyambung** panel U Mobile ke 4 pilihan servis | 4 tik berturut-turut |
| 8 | 0:15–0:17 | Tajuk muncul | "**Your Network. Your Reload. Your Choice.**" tiga baris, setiap baris masuk ikut beat (fade + naik 20 px) | 3 hit lembut ikut beat |
| 9 | 0:17–0:20 | Semua panel kembali masuk ke telefon, skrin tunjuk butang **Continue** | Butang jadi CTA besar "**Reload Now**", denyut cahaya sekali | Riser pendek → "ding" sahkan, muzik resolve |

Teks pada skrin selain tajuk & CTA: tiada (atau hanya "Select telco to continue" pada shot 3, ambil dari screenshot).

---

## D. Bunyi

- Muzik: korporat moden/elektronik lembut, 100–110 BPM, tanpa vokal. Bebas royalti, atau sintesis macam pipeline Bunbee.
- SFX UI senyap dan pendek (−18 hingga −22 dB bawah muzik). Elak bunyi laser/sci-fi.
- Kalau ada voiceover: duck muzik ~8 dB bila VO bercakap.
- Master: **−14 LUFS**, true peak **−1 dBTP**.

---

## E. Kalau video dihantar

1. Transcribe (word timestamps), betulkan nama telco dalam transcript.
2. Ukur loudness, clipping, senyap, jeda panjang.
3. Petakan storyboard C ke perkataan sebenar, tulis jadual sound fix macam `EDIT_PLAN.md`.
4. Hantar balik untuk review. Render hanya lepas anda luluskan.
