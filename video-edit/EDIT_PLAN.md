# Pelan Edit — Bunbee.co Click & Pay (lv_0_20261204135115.mp4)

**Status: DRAF UNTUK REVIEW. Belum render apa-apa.**

Sumber: 5:54 (353.9s), 1920×1080 30fps, video portrait atas canvas pink 16:9. Audio AAC mono (L=R).
Transcript penuh (bertimestamp, nama jenama dah dibetulkan): `transcript.srt`

---

## A. Struktur video (dari transcript)

| # | Masa | Bahagian | Isi |
|---|---|---|---|
| 1 | 0:00–1:03 | Skit masalah | Nak siapkan assignment → internet slow → data habis → bil elektrik belum bayar → "Is there a simpler way?" |
| 2 | 1:06–1:28 | Intro founder | Siti Nursyahirah, founder Bunbee.co Click & Pay |
| 3 | 1:28–1:40 | Logo reveal | Animasi lebah + "Your everyday payment solution" (tiada suara) |
| 4 | 1:40–2:32 | Masalah & nilai | Pelajar sibuk, tak perlu keluar rumah, cuma WhatsApp |
| 5 | 2:32–3:36 | Servis | Top-up dari RM5 (6 telco), bil TNB / Indah Water min RM10, kaedah bayaran |
| 6 | 3:37–4:37 | Cara guna | Langkah WhatsApp → sahkan & bayar → proses → resit |
| 7 | 4:38–5:37 | CTA + promo | Promo Disember: RM1 off top-up, RM3 off bil, 1–12 Dis 2026, T&C |
| 8 | 5:39–5:52 | Penutup | Testimoni + terima kasih |
| — | 5:52–5:54 | **Hitam / kosong** | Perlu end card |

**Yang dah ada dalam video:** logo Bunbee di penjuru, lower-third nama, transition tangan/kertas, poster RM5 + telco, logo e-wallet, screenshot WhatsApp, poster promo, ikon jam, QR WhatsApp, screenshot testimoni.

---

## B. Sound fix (paling penting)

| # | Masalah (diukur) | Cadangan |
|---|---|---|
| S1 | **Terlalu kuat:** −9.5 LUFS integrated. **True peak +0.2 dBTP, ada clipping.** | Normalize ke **−14 LUFS**, limiter true peak **−1.0 dBTP** |
| S2 | **4:40–5:25 (bahagian CTA/promo) kira-kira 2–3 LU lebih kuat** dari bahagian lain (−7.5 berbanding −10/−11 short-term) | Turunkan clip ni ~2.5 dB sebelum normalize |
| S3 | **Jeda antara ayat senyap digital** (−75 hingga −90 dB). Bunyi "putus-putus", macam kena noise gate | Tambah **BGM perlahan dengan ducking** sepanjang video (−20 hingga −24 dB bawah suara), atau room tone |
| S4 | Tiada BGM bawah suara (cuma ada muzik masa logo reveal) | BGM: skit (0:00–1:03) muzik "frust"/lo-fi → masuk muzik ceria lepas "simpler way?" → swell masa promo 4:55 → outro |
| S5 | Jeda panjang (rasa slow) | Pendekkan ke ~0.4–0.6s: **0:33.6** (1.6s), **2:43.2** (1.3s), **2:55.5–3:00** (jeda 1.7s + 2.0s dalam senarai telco), **3:35.7** (2.2s), **3:49.1** (1.3s), **4:13.9** (1.4s), **4:31.0** (1.3s). Jeda dalam skit (0:18.6, 1.4s) boleh kekal sebab dramatik |
| S6 | Logo reveal 1:28.5–1:40.1 (11.5s, termasuk 1.8s senyap di hujung) | Potong ke ~5–6s, atau sekurang-kurangnya buang senyap 1:38.3–1:40.1 |
| S7 | 5:52.3–5:53.9 audio jatuh, skrin hitam | Ganti dengan end card + muzik fade out |

---

## C. Motion graphics & SFX ikut timestamp

Masa = bila perkataan disebut (dari word timestamps). ✅ = elemen dah ada, cuma sync/kemas.

### 1. Skit (0:00–1:03)
| Masa | Dialog | Animasi | SFX |
|---|---|---|---|
| 0:00 | "complete my assignment" | Teks hook atas: *"Bila data habis time paling penting… 😩"* | keyboard typing |
| 0:08.4 | "why is my internet so slow?" | Ikon loading spinner atas tablet | — |
| 0:11.0 | "slow" | Teks "SLOW…" goyang | glitch kecil |
| 0:16.1 | "Still loading?" | Progress bar tersangkut 99% | — |
| 0:20.0 | "waiting for so long" | Jam fast-forward / emoji 💀 | tick-tock laju |
| 0:28.9–0:33 | "run out of mobile data" | Pop-up telefon: **"Data quota exhausted — 0 MB"** + zoom punch-in ke muka | fail buzzer / "bonk" |
| 0:41.4 | "assignments" | Checklist pop: 📄 Assignment ❌ | pop |
| 0:43.1 | "messages" | 💬 Messages ❌ | pop |
| 0:48.8 | "electric bill" | ⚡ Electric bill ❌ (bil merah "OVERDUE") | pop + "uh-oh" |
| 0:54.0 | "top-up or pay my bills" | Ikon kedai/jalan jem dipangkah | — |
| 0:56.7 | "simpler and more convenient way?" | Teks besar **"Ada cara lebih mudah?"** + whoosh ke transition | whoosh |

### 2. Intro founder (1:06–1:28)
| Masa | Dialog | Animasi |
|---|---|---|
| 1:06 | "my name is…" | ✅ Lower-third nama: semak masuk tepat ~1:06–1:07, keluar ~1:12 |
| 1:16.0 / 1:17.3 | "top-ups … bill payments" | 2 ikon pop: 📱 Top-up, 🧾 Bill payment |
| 1:20.8 / 1:22.1 / 1:23.3 | "easier, convenient, affordable" | 3 kata kinetik keluar satu-satu ikut perkataan |
| 1:25.8 | "students and busy individuals" | Ikon 🎓 + 💼 |
| 1:28.5 | (logo reveal) | ✅ Tambah **riser + chime** SFX, trim (lihat S6) |

### 3. Masalah & nilai (1:40–2:32)
| Masa | Dialog | Animasi |
|---|---|---|
| 1:47.1 / 1:48.4 / 1:50.5 | "classes, assignments, expenses" | 3 ikon bertimbun (📚 ✍️ 💸) |
| 1:57.0 | "stressful" | Teks "STRESS" shake + vignette merah ringan |
| 2:05.6 / 2:06.8 / 2:09.5 | "No traveling, no queues, no cash" | 3 ikon dipangkah satu-satu (🚗 🧍‍♂️🧍 💵) + "ding" setiap satu |
| 2:12.6 / 2:14.5 | "smartphone … WhatsApp" | Mockup telefon + chat bubble WhatsApp masuk |
| 2:21.5 / 2:23.2 / 2:25.2 | "friendly, transparent, convenient" | 3 badge/tick hijau |
| 2:31.6 | "time and money are very valuable" | Ikon ⏰ + 💰 |
| 2:32.6 | "So what service do we offer?" | **Title card section**: "OUR SERVICES" |

### 4. Servis (2:35–3:36)
| Masa | Dialog | Animasi |
|---|---|---|
| 2:38.9 | "from as low as RM5" | ✅ Poster RM5: tambah price tag **"RM5"** bounce |
| 2:48.8 → 2:57.7 | Celcom (2:48.8), Digi (2:50.7), U Mobile (~2:52), Tune Talk (2:52.9), Unifi (2:54.9), Yes (2:57.7) | **Logo telco pop satu-satu ikut sebutan** (sekarang poster statik) |
| 3:05.0 | "TNB electricity bills" | Logo TNB |
| 3:07.3 | "Indah Water bills" | Logo Indah Water |
| 3:10.7 | "only RM10" | Price tag "Min RM10" |
| 3:19.1 → 3:29.1 | DuitNow (3:19.1), MAE (3:20.3), TNG (3:23.6), Setel (3:26.2), GrabPay (3:27.0), ShopeePay (3:28.1), Boost (3:29.1) | ✅ Logo dah ada — **semak setiap logo masuk tepat masa perkataan** + pop SFX |

### 5. Cara guna (3:37–4:37)
| Masa | Dialog | Animasi |
|---|---|---|
| 3:37.4 | "let me show you how easy" | Title card: **"HOW IT WORKS"** |
| 3:43.1 | "First, contact us through WhatsApp" | Badge **STEP 1** + ✅ screenshot WhatsApp |
| 3:52–3:57 | "mobile number, provider, amount" | **Highlight/zoom** pada medan dalam screenshot |
| 4:02.9 | "confirm your order and make your payment" | Badge **STEP 2** + zoom ke QR bayaran dalam screenshot |
| 4:09.8 | "we will process" | Badge **STEP 3** + ikon loading → tick |
| 4:25.0 / 4:29.7 | "confirmation receipt" | Badge **STEP 4** + zoom ke resit |
| 4:34.4 / 4:35.4 / ~4:36.5 | "simple, convenient, hassle-free" | 3 kata kinetik |

### 6. CTA + promo (4:38–5:37)
| Masa | Dialog | Animasi | SFX |
|---|---|---|---|
| 4:45.6 | "RM5 … RM10" | 2 kad harga | — |
| 4:55.5 | "**But wait**" | Zoom punch-in + freeze sekejap | **record scratch** |
| 4:59.6 | "RM1 off" | ✅ Poster promo + stamp besar **"RM1 OFF"** | cash register "cha-ching" |
| 5:03.3 | "RM3 off" | Stamp **"RM3 OFF"** | cha-ching |
| 5:07.6 | "December promotion" | Banner "PROMO DISEMBER" | — |
| 5:15.0 | "hurry up" | ✅ Ikon jam: jadikan **kalendar 1–12 Dis 2026** + countdown | tick-tock |
| 5:30.1 | "WhatsApp" | ✅ QR: tambah anak panah "SCAN ME" + no. WhatsApp | — |
| 5:34.2 | "Terms and conditions apply" | Teks kecil "*T&C apply" bawah skrin | — |

### 7. Penutup (5:39–5:54)
| Masa | Animasi |
|---|---|
| 5:39.1 | ✅ Testimoni: tambah partikel ❤️ / ⭐ ringan |
| 5:48.1 | "Thank you" — teks kinetik "Thank you! 💛" |
| 5:52.3 | **End card** (ganti skrin hitam): logo + "Click & Pay" + WhatsApp + QR, 3–4s |

---

## D. Lain-lain cadangan
1. **Subtitle burn-in** dari `transcript.srt` (gaya pink/putih ikut brand) — loghat pekat, subtitle bantu orang faham + tengok tanpa bunyi.
2. **Ruang kosong kiri/kanan** canvas 16:9: guna untuk letak motion graphics di atas (logo, ikon, kad harga) supaya tak tutup muka.
3. **Ejaan untuk disahkan:** nama penuh dari lower-third "Siti Nursyahirah". Bil kedua didengar sebagai "Indah Water"; sahkan betul.
4. Kalau nak versi pendek (Reels/TikTok), skit 0:00–1:03 + promo 4:55–5:37 boleh jadi cut 60s.

---

## E. Soalan sebelum mula edit
1. Target platform? (YouTube / IG / TikTok / submission assignment) → tentukan loudness & aspect ratio.
2. Nak semua motion graphics atas, atau pilih bahagian tertentu sahaja?
3. Ada BGM / SFX pack sendiri, atau saya guna yang royalty-free?
4. Setuju potong jeda panjang (S5) & trim logo reveal (S6)? (Akan ubah durasi ~10–15s)
5. Subtitle burn-in: ya/tidak?
