# Pelan Edit — Rakaman skrin app (Screenrecorder-2026-12-19-20-21-59-144.mp4)

**Status: DRAF UNTUK REVIEW. Belum render apa-apa.**

## A. Apa yang ada dalam rakaman

- 1:12 (72.2s), 1280×2772 (potret tinggi), ~24 fps.
- **Audio senyap sepenuhnya (−70 LUFS).** Tiada suara, jadi tiada apa nak ditranscribe. Semua muzik dan SFX perlu dibuat baru.

| Masa | Skrin | Catatan |
|---|---|---|
| 0:00–0:01 | Home | Notifikasi "Saved screen recording" + "Login is successful". **Baki wallet nampak** |
| 0:02 | Prepaid, loading | Spinner |
| 0:03–0:08 | Prepaid → E-Reload, grid telco | Skrol sikit |
| 0:09 | Keyboard nombor terbuka | Nombor telefon tak ditaip |
| 0:10–0:27 | E-Reload grid | **Kebanyakannya diam/ulang** (~17s) |
| 0:28–0:31 | Pilihan amaun (Yes) | RM 5 · RM 10 · RM 30 · RM 50 · RM 100 |
| 0:32–0:37 | **Pin-Reload** grid | ONEXOX, Altel, iTalk, unifi, Touch 'n Go eWallet, Celcom, Digi, Hotlink, Tune Talk, U Mobile, Grab Driver, redONE, Yes, Eastel |
| 0:38–0:40 | **Internet** | Celcom, Digi, Tune Talk, Hotlink, U Mobile |
| 0:41–0:43 | Home | Baki wallet nampak |
| 0:44–0:46 | **Bill Payment → Electricity & Water** | SAMB, SAP, TNB, Sarawak Energy, SESB, Indah Water, SAINS, SADA, SATU, Ranhill SAJ, dll. |
| 0:47 | Bill Payment → Internet | TM, maxis, yes, astro, unifi |
| 0:48–0:50 | Bill Payment → Postpaid Bills | redONE, XOX, Celcom, maxis, unifi, yes, U Mobile, Digi |
| 0:51–0:54 | Bill Payment → Assessment | MPSJ, Sepang, MPPD, dll. |
| 0:55–0:56 | Home | Baki wallet nampak |
| 0:57–0:61 | **Favourite Transactions** | **Data peribadi: nama rumah/alamat + no. akaun** |
| 0:62–0:66 | Bill Payment Details, Air Pahang | **No. akaun pelanggan nampak**, taip amaun RM 10, keyboard |
| 0:67–0:68 | Bill Payment Confirmation | RM 10.00, butang "Confirm & Pay", no. akaun nampak |
| 0:69 | **"Insufficient credit balance"** | Transaksi gagal |
| 0:70–0:72 | Home | Tamat |

## B. Masalah yang mesti dibaiki

| # | Masalah | Cadangan |
|---|---|---|
| P1 | Baki wallet nampak (0:00, 0:41, 0:55, 0:70) | Potong, atau blur kotak wallet |
| P2 | Favourite Transactions 0:57–0:61, nama + no. akaun sebenar | **Buang terus** |
| P3 | No. akaun Air Pahang 0:62–0:68 | Blur sepanjang klip |
| P4 | Error "Insufficient credit balance" 0:69 | **Buang.** Iklan berhenti pada tekan "Confirm & Pay". Saya **tak** buat skrin "berjaya" palsu |
| P5 | Notifikasi rakaman skrin + "Login is successful" 0:00–0:01 | Potong |
| P6 | 17s E-Reload yang diam (0:10–0:27) + keyboard (0:09, 0:64–0:66) | Potong |
| P7 | Audio senyap | Muzik + SFX baru, −14 LUFS / −1 dBTP |
| P8 | Saiz 1280×2772 tak muat 9:16 | Letak dalam mockup telefon atas latar biru gelap (gaya GIF tadi), output 1080×1920 |

## C. Versi baru (~35s) — gaya sama dengan GIF: telefon + panel logo 3D terapung

| Out | Sumber | Isi | Motion graphics | SFX |
|---|---|---|---|---|
| 0:00–0:03 | Home 0:01 (wallet blur) | Telefon masuk dari gelap | Riak sentuh pada ikon **Prepaid** | Pad lembut, tik |
| 0:03–0:09 | E-Reload 0:06 | Grid 11 telco | Logo terangkat jadi panel 3D, label **E-Reload** | Whoosh + chime naik |
| 0:09–0:12 | Amaun 0:28–0:31 | RM 5 / 10 / 30 / 50 / 100 | Butang amaun terapung keluar dari skrin satu-satu | 5 tik |
| 0:12–0:16 | Pin-Reload 0:32–0:37 (laju 1.5×) | 14 logo | Logo keluar jadi dinding panel, label **Pin-Reload** | Swish, beat masuk |
| 0:16–0:18 | Internet 0:38–0:40 | 5 telco | Label **Internet**, panel kecil | Pop |
| 0:18–0:25 | Bill Payment 0:44–0:54 (laju 1.5–2×) | 4 tab | Setiap tab jadi cip bercahaya: **Electricity & Water · Internet · Postpaid Bills · Assessment**, logo pilihan keluar ikut kategori | Tik setiap tab |
| 0:25–0:30 | Air Pahang 0:62–0:68 (no. akaun blur, keyboard dipotong) | Amaun RM 10 → Confirmation | Zoom ke "RM 10.00", riak sentuh pada **Confirm & Pay** | Riser |
| 0:30–0:35 | Grafik | "**Your Network. Your Reload. Your Choice.**" + butang **Reload Now** | Panel masuk balik ke telefon, CTA berdenyut | Hit × 3, ding |

Semua logo dan teks diambil terus dari rakaman. Tiada harga, promo atau maklumat baru.
