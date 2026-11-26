# Plan — Theme 2: Astryx Neutral untuk MATA SIDIK

> **Status: IMPLEMENTED (core) — 2026-11-26.** Theme 2, switch tema/mode, token layer, sweep komponen/halaman, chart, dan dokumentasi sudah diimplementasikan. QA visual dilakukan pada login, dashboard, upload, submissions, master, dan panduan; screenshot panduan belum direkam ulang.
> **Tanggal:** 2026-11-26
> **Sumber acuan:** `README.md`, `docs/rules.md`, `docs/01`–`docs/06`, `docs/final-plan-by-template.md`, `docs/schema.md`, `docs/implementation.md`, `assets/diagrams/README.md`, kode `frontend/`, serta dokumentasi dan paket Astryx `0.7.17`.
> **Aturan yang mengikat:** [`rules.md`](rules.md). Jika plan ini bertentangan dengan `rules.md`, berhenti dan minta keputusan manusia.
> **Nama file:** permintaan pengguna adalah `plan-astryx.md`; sesuai `rules.md` §3 dokumen proyek ditempatkan di `docs/`, sehingga file ini berada di `docs/plan-astryx.md`.

---

## 0. Ringkasan keputusan yang diusulkan

| # | Usulan | Alasan singkat |
| --- | --- | --- |
| D1 | Theme 2 = **Astryx Neutral sebagai bahasa visual/token CSS**, bukan memasang komponen React Astryx | Aplikasi memakai Svelte 5; Astryx adalah React 19 + StyleX. Memasang komponen Astryx berarti menambah React dan melanggar batas stack. Theme Astryx sendiri berupa CSS custom property, sehingga bisa dipakai lintas framework. |
| D2 | Token Astryx **dipotong dan di-vendor** ke repo, bukan menjadikan `@astryxdesign/theme-neutral` dependency runtime | Paket theme memiliki peer dependency `react >=19` dan `@astryxdesign/core`. Menariknya ke aplikasi Svelte akan membawa React dan CSS komponen yang tidak terpakai. |
| D3 | Theme 1 **Neobrutalisme tetap default** dan tidak boleh berubah tampilan | Menjaga pengguna yang sudah terbiasa; theme 2 bersifat opt-in sampai lolos QA. |
| D4 | Theme 2 mendukung **Terang, Gelap, dan Ikuti perangkat**; theme 1 tetap terang | Astryx Neutral menyediakan light/dark. Theme 1 belum punya desain dark yang disetujui, jadi jangan dipaksakan. |
| D5 | Preferensi tema disimpan di **localStorage per browser**, tanpa backend | Tidak ada kebutuhan bisnis untuk sinkron antarperangkat; tidak perlu migrasi/API baru. |
| D6 | Atribut di `<html>`: `data-theme="neobrutalism\|astryx"` dan `data-mode="light\|dark"` | Satu sumber status tema; CSS, dialog, chart, dan komponen native ikut berubah tanpa reload. |
| D7 | Komponen memakai **alias token aplikasi** (`--app-*`) yang dipetakan dari token Astryx | Menjaga makna lama (`primary`, `secondary`, `info`) dan mencegah komponen bergantung langsung pada nama internal vendor. |
| D8 | Nilai light/dark Astryx **ditulis sebagai blok `[data-mode]`**, bukan `light-dark()` | Menurunkan kebutuhan browser dan membuat hasil deterministik untuk QA. Nilai warna tetap sama dengan Astryx. |
| D9 | Font theme 2: **Figtree** (via `@fontsource-variable/figtree` atau file woff2 berlisensi OFL) | Astryx Neutral memakai Figtree 14px/base 1.2. Ini perlu persetujuan karena menambah satu paket font. |
| D10 | Label UI memakai nama asli **“Neobrutalism”** dan **“Astryx”** (pembaruan 2026-11-26, menggantikan label “Klasik”/“Netral”) | Nama tema harus dikenali pengguna dan sesuai implementasi token. |

### 0.1 Status implementasi

| Hal | Status |
| --- | --- |
| Token theme 1 + theme 2 | Selesai di `frontend/src/lib/theme/tokens.css`; Astryx memakai warna aksi semantik (biru/kuning/status) |
| Provenance Astryx 0.7.17 | Selesai di `frontend/src/lib/theme/UPSTREAM.md` |
| Switch tema/mode + localStorage + boot script | Selesai di `frontend/src/lib/theme/index.ts`, `frontend/src/lib/components/layout/theme-switcher.svelte`, `frontend/src/app.html` |
| Theme 2 light/dark/system | Selesai; theme 1 tetap terang |
| Sweep komponen dan halaman | Selesai untuk komponen UI, layout, login, dashboard, SPM, upload, submissions, master, pengajuan IKU, faktor, audit, admin, profil, panduan, laporan, visualisasi, input tahunan |
| Chart | `MultiBarChart`, `PreviewChart`, dan SVG visualisasi memakai token |
| Font Figtree | Ditambahkan via `@fontsource-variable/figtree@5.3.0` |
| Verifikasi | `npm run check` 0 error/0 warning; `npm run build` lulus; screenshot login/dashboard/upload/submissions/master/laporan/visualisasi light/dark dan panel tema mobile dicek; switch, reload, mode system, dan theme 1→terang diuji |
| Screenshot panduan | Belum direkam ulang; masih memakai screenshot lama |

**Belum diputuskan:** apakah theme 2 harus menjadi default pada rilis berikutnya, dan kapan screenshot panduan direkam ulang. Lihat §12.

---

## 1. Tujuan, ruang lingkup, dan non-goals

### 1.1 Tujuan

1. Menambahkan **theme tampilan kedua** yang mengambil bahasa visual Astryx Neutral: permukaan netral, border tipis, radius lembut, bayangan halus, tipografi Figtree, dan mode gelap.
2. Menyediakan **switch tema** yang instan, persisten, dan tidak memuat ulang halaman.
3. Menjaga theme 1 (neobrutalisme) tetap utuh secara visual.
4. Menjaga seluruh aturan produk: label UI berbahasa Indonesia, akses per peran, alur data, kalkulasi, dan traceability **tidak berubah**.
5. Membuat theme 2 dapat dirawat: token terpusat, tidak ada warna hardcode baru di halaman.

### 1.2 In scope

| Area | Cakupan |
| --- | --- |
| Tampilan | Warna, tipografi, radius, border, shadow, motion, focus ring, scrollbar, selection, chart |
| Shell | Header, sidebar, footer, halaman login, halaman panduan publik |
| Komponen | Button, card, badge, status badge, input, select, textarea, label, table, modal, page header, empty state, spinner, progress steps |
| Halaman | Dashboard, detail SPM, upload, submissions, master, pengajuan IKU, faktor/TL, audit, admin, profil, panduan |
| Preferensi | Switch tema + mode, localStorage, sinkron antar-tab, hormati `prefers-color-scheme` |
| Dokumentasi | Plan ini; setelah implementasi, update `docs/implementation.md` dan README |

### 1.3 Non-goals

- **Bukan** migrasi komponen ke React/Astryx. Tidak ada React, `@astryxdesign/core`, atau StyleX di aplikasi.
- **Bukan** perubahan backend, API, database, auth, workflow, kalkulasi, atau label bisnis.
- **Bukan** dark mode untuk theme 1.
- **Bukan** perubahan data chart; komponen chart memakai shadcn-svelte Chart/LayerChart dan tetap membaca token tema.
- **Bukan** perubahan diagram WebP, logo, atau citra merek.
- **Bukan** penyimpanan preferensi tema di profil pengguna/server.
- **Bukan** pembuatan kategori dashboard ke-9 atau keputusan bisnis lain.

---

## 2. Fakta yang diverifikasi

### 2.1 Fakta tentang Astryx

| Fakta | Bukti/sumber |
| --- | --- |
| Astryx adalah design system open source Meta, MIT, status **Beta** | `https://github.com/meta/astryx` README; `https://astryx.atmeta.com/` |
| Dibangun untuk **React 19+ dan StyleX** | README Astryx; halaman Getting Started |
| Memiliki 150+ komponen (README) dan situs menyebut 190+; 7 theme siap pakai | README Astryx; halaman Themes |
| Theme adalah **kumpulan override CSS custom property**; komponen bisa di-override dengan `className`/CSS biasa | README Astryx bagian “Customize without wrapping” |
| Theme Neutral: muted/minimal, Figtree, light + dark | `@astryxdesign/theme-neutral@0.7.17` README dan `src/neutralTheme.ts` |
| Theme package memakai `[data-astryx-theme="neutral"]`, `@scope`, dan `light-dark()` | `dist/theme.css` paket 0.7.17 |
| `@astryxdesign/theme-neutral@0.7.17` memiliki peer dependency `react >=19` dan `@astryxdesign/core@0.7.17` | `npm view @astryxdesign/theme-neutral@0.7.17 peerDependencies` |
| Jembatan Tailwind Astryx memakai `@theme` Tailwind v4; aplikasi memakai Tailwind 3.4.19 | `@astryxdesign/core/src/tailwind-theme.css`; `frontend/package.json` |
| Astryx memakai Lucide untuk ikon | README theme Neutral |
| Browser Tier 2 Astryx: Chrome 114+, Safari 17+, Firefox 125+ untuk `light-dark()`; Tier 3 tidak dijamin | `https://astryx.atmeta.com/docs/browser-support` |
| Astryx memakai skala tipe 14px × 1.2, radius 10/12/28px, motion 125/300ms | `dist/theme.css` dan `src/neutralTheme.ts` 0.7.17 |
| `theme.css` paket Neutral berukuran 30.284 byte | `wc -c` pada paket 0.7.17 |

**Konsekuensi:** theme 2 dapat diambil sebagai **token + aturan visual**, tanpa memasang runtime Astryx. Ini satu-satunya cara yang konsisten dengan Svelte 5 dan `rules.md` §4.

### 2.2 Fakta tentang frontend MATA SIDIK saat ini

| Fakta | Bukti |
| --- | --- |
| Frontend Svelte 5 + SvelteKit + Vite, adapter-static, `ssr = false` | `frontend/package.json`; `frontend/src/routes/+layout.ts` |
| Tailwind CSS **3.4.19**, bukan Tailwind 4 | `frontend/package.json` |
| UI memakai pola shadcn-svelte + neobrutalism | `docs/implementation.md:12-13`; `README.md:379` |
| Warna theme 1 di-hardcode di `tailwind.config.js` (primary `#FFDB33`, secondary `#90A8FF`, accent `#FF90E8`, dst.) | `frontend/tailwind.config.js` |
| `app.css` hanya memakai CSS variable untuk background/ink/selection/focus; warna Tailwind tidak membaca variable tersebut | `frontend/src/app.css` |
| Belum ada theme switch, `data-theme`, atau mode gelap | pemindaian `frontend/src` |
| `meta name="theme-color"` masih tetap `#FFDB33` | `frontend/src/app.html` |
| Font yang sudah ada: Space Grotesk Variable dan JetBrains Mono | `frontend/package.json`; `frontend/src/app.css` |
| Ikon memakai `@lucide/svelte` 1.72.0 | `frontend/package.json` |
| Chart utama memakai palet neobrutalisme hardcode dan stroke hitam | `frontend/src/lib/components/dashboard/multi-bar-chart.svelte:11,39-72` |
| Panduan pengguna memakai screenshot WebP statis; tidak ikut berubah saat tema berganti | `frontend/src/routes/user-guide/+page.svelte`; `frontend/src/lib/components/user-guide/screenshot.svelte` |

**Hitungan hardcode theme 1 (pemindaian `grep`, 2026-11-26):**

| Pola | Jumlah | Arti |
| --- | ---: | --- |
| `border-black` | 168 | Border literal tidak bisa ikut tema |
| `border-2` | 106 | Ketebalan border literal |
| `shadow-nb` + `shadow-nbsm` + `shadow-nblg` | 47 | Shadow keras literal |
| `font-mono` | 141 | Mono dipakai untuk label, tabel, tombol, metadata |
| `uppercase` | 61 | Banyak label dipaksa kapital |
| `text-[10px]` | 98 | Metadata sangat kecil |
| `bg-black`, `bg-white`, `text-white` | 5 + 3 + 3 | Warna literal di beberapa tempat |
| Baris route | 3.888 | Ukuran sweep halaman |
| Baris komponen UI primitif | 530 | Titik pertama yang harus distandarkan |

**Kesimpulan teknis:** mengganti isi `:root` saja **tidak cukup**. Theme switch memerlukan tiga lapisan: token, utility/komponen semantik, dan sweep halaman.

### 2.3 Fakta batasan yang tidak boleh dilanggar

| Batasan | Konsekuensi untuk plan |
| --- | --- |
| Frontend Svelte 5 + Vite; jangan menambah framework UI baru tanpa persetujuan | Tidak memakai React/Astryx components |
| Tanpa dependency baru tanpa persetujuan | Figtree harus disetujui; token Astryx di-vendor, bukan package runtime |
| Label UI memakai nama tema asli | Switch memakai “Neobrutalism”/“Astryx”; hindari istilah implementasi seperti “CSS variable”/“theme provider” |
| Tidak ada Mermaid/Graphviz/ASCII flow | Plan ini memakai tabel; implementasi tidak menambah diagram alur |
| Jangan commit/push kecuali diminta | Plan ini tidak melakukan commit |
| Jangan mengubah data final atau workflow | Theme hanya presentasi; tidak menyentuh backend |

---

## 3. Keputusan arsitektur

### 3.1 Opsi integrasi Astryx

| Opsi | Isi | Kelebihan | Kekurangan | Putusan |
| --- | --- | --- | --- | --- |
| **A. Token-only (rekomendasi)** | Ambil nilai token + aturan visual Astryx Neutral, tulis ulang sebagai CSS variable dan komponen Svelte yang sudah ada | Tetap Svelte; tanpa React; bundle kecil; bisa switch; theme 1 aman | Perlu sweep hardcode; tidak otomatis ikut update Astryx | **Dipilih** |
| B. Install `@astryxdesign/theme-neutral` + import `theme.css` | Pakai CSS theme resmi | Token selalu sinkron | Peer dependency menarik React/core; CSS 30KB berisi override komponen React yang tidak dipakai; `@scope`/`light-dark()` menaikkan syarat browser | Ditolak untuk sekarang |
| C. Pakai komponen React Astryx di dalam Svelte | React island/rewrite | Komponen resmi | Menambah React 19 + StyleX; melanggar batas stack; menulis ulang UI | Ditolak |

**Rekomendasi:** Opsi A. Theme 2 adalah **“Astryx Neutral visual language”**, bukan “Astryx runtime”.

### 3.2 Kontrak token tiga lapis

| Lapis | Contoh | Fungsi |
| --- | --- | --- |
| 1. Token upstream (snapshot) | `--color-background-body`, `--color-text-primary`, `--radius-container`, `--shadow-med` | Nilai mentah Astryx; disimpan sebagai referensi dan dokumentasi |
| 2. Alias aplikasi | `--app-bg`, `--app-surface`, `--app-text`, `--app-border`, `--app-primary`, `--app-info-surface`, `--app-radius-card` | Kontrak yang dipakai komponen; menjaga makna lama |
| 3. Personality | `--app-border-width`, `--app-card-shadow`, `--app-label-transform`, `--app-hover-shift`, `--app-body-image` | Hal yang membedakan theme 1 vs 2 dan tidak bisa diwakili satu warna |

Dengan tiga lapis ini:

- Theme 1 memetakan nilai lamanya ke alias yang sama.
- Theme 2 memetakan nilai Astryx ke alias yang sama.
- Komponen tidak perlu tahu tema mana yang aktif.
- Nama internal Astryx tidak bocor ke seluruh kode aplikasi.

### 3.3 Mekanisme switch

| Hal | Keputusan |
| --- | --- |
| Atribut | `<html data-theme="neobrutalism\|astryx" data-mode="light\|dark">` |
| Default | `neobrutalism` + `light` |
| Preferensi | `localStorage` key `matasidik.theme.v1`, `matasidik.mode.v1` |
| Mode | `light`, `dark`, `system`; `system` diselesaikan ke `light`/`dark` oleh JS |
| Reaksi OS | `matchMedia('(prefers-color-scheme: dark)')`; hanya berlaku saat preferensi `system` |
| Sinkron tab | event `storage` |
| Flash | inline script di `app.html` sebelum `%sveltekit.head%` |
| Meta theme-color | theme 1 `#FFDB33`; theme 2 light `#F1F1F1`; theme 2 dark `#1B1B1B` |
| SSR | Tidak ada (`ssr = false`), tetapi kode tetap tidak boleh menyentuh `window` saat modul dimuat |

### 3.4 Matriks tema × mode

| Tema | Terang | Gelap | Ikuti perangkat |
| --- | --- | --- | --- |
| Neobrutalism (neobrutalisme) | ✅ default | ❌ tidak didukung; paksa terang | ❌ diselesaikan ke terang |
| Astryx (Astryx) | ✅ | ✅ | ✅ default untuk theme 2 |

Ketika pengguna memilih theme 2, mode default adalah `system`. Ketika kembali ke theme 1, tampilan dipaksa terang tetapi preferensi mode theme 2 tetap tersimpan.

### 3.5 Kompatibilitas browser

**Fakta:** Astryx sendiri memakai `light-dark()` dan hanya menjamin Tier 2 (Chrome 114+, Safari 17+, Firefox 125+).

**Rekomendasi:** token theme 2 ditulis sebagai blok `[data-mode="light"]` dan `[data-mode="dark"]`, bukan `light-dark()`. Alasannya:

1. Perangkat Puskesmas bisa lebih lama dari baseline Astryx.
2. QA screenshot menjadi deterministik.
3. Tidak perlu `@scope` atau fitur CSS baru.
4. Nilai warna tetap identik dengan Astryx.

Jika pemilik proyek memutuskan hanya mendukung browser modern, mekanisme bisa disederhanakan menjadi `light-dark()` tanpa mengubah nilai.

---

## 4. Spesifikasi visual Astryx Neutral

Nilai di bawah diambil dari `@astryxdesign/theme-neutral@0.7.17` (`dist/theme.css`, `src/neutralTheme.ts`). Ini **fakta** untuk versi tersebut; versi Astryx berikutnya bisa berbeda.

### 4.1 Warna inti

| Token/Alias | Light | Dark |
| --- | --- | --- |
| `--color-background-body` | `#f1f1f1` | `#1b1b1b` |
| `--color-background-surface` | `#ffffff` | `#262626` |
| `--color-background-card` | `#ffffff` | `#1b1b1b` |
| `--color-background-popover` | `#ffffff` | `#1b1b1b` |
| `--color-background-muted` | `#f1f1f1` | `#1b1b1b` |
| `--color-accent` | `#1b1b1b` | `#f1f1f1` |
| `--color-accent-muted` | `#d4d4d4` | `#474747` |
| `--color-on-accent` | `#ffffff` | `#111111` |
| `--color-text-primary` | `#000000` | `#ffffff` |
| `--color-text-secondary` | `#474747` | `#9e9e9e` |
| `--color-text-disabled` | `#919191` | `#525252` |
| `--color-text-accent` | `#1b1b1b` | `#f1f1f1` |
| `--color-border` | `#00000014` | `#ffffff1a` |
| `--color-border-emphasized` | `#d4d4d4` | `#525252` |
| `--color-overlay` | `#00000080` | `#000000cc` |
| `--color-overlay-hover` | `#0000000d` | `#ffffff0d` |
| `--color-overlay-pressed` | `#0000001a` | `#ffffff1a` |
| `--color-success` | `#198100` | `#64af4c` |
| `--color-success-muted` | `#bce0bb` | `#90ca903d` |
| `--color-text-success` | `#2f7d33` | `#90ca90` |
| `--color-warning` | `#ffce2f` | `#ffce2f` |
| `--color-warning-muted` | `#fae19e` | `#e2b6233d` |
| `--color-text-warning` | `#836700` | `#eec448` |
| `--color-error` | `#c9303a` | `#ff705d` |
| `--color-error-muted` | `#ffc4be` | `#ff98903d` |
| `--color-text-error` | `#c0262c` | `#ffaea7` |
| `--color-info` | `#0074e2` | `#6d9cfe` |
| `--color-info-muted` | `#b9d7ff` | `#88bcff3d` |
| `--color-text-info` | `#0067ce` | `#a1caff` |
| `--color-shadow` | `#0000001a` | `#0000004d` |

### 4.2 Warna hue untuk badge, kartu statistik, dan status

| Hue | Background light/dark | Border light/dark | Text light/dark |
| --- | --- | --- | --- |
| Blue | `#b9d7ff` / `#253c5a` | `#a1caff` / `#5aa0f8` | `#003978` / `#a1caff` |
| Green | `#bce0bb` / `#2b422b` | `#aad4a9` / `#6ab26b` | `#00490b` / `#90ca90` |
| Yellow | `#fae19e` / `#453a1c` | `#e3c36c` / `#c29900` | `#4b3900` / `#eec448` |
| Red | `#ffc4be` / `#5b2b28` | `#ffaea7` / `#fa6762` | `#76000c` / `#ffaea7` |
| Orange | `#ffc7a1` / `#503424` | `#ffc7a1` / `#df843f` | `#622700` / `#ffb37e` |
| Purple | `#f7d5ff` / `#4a2f51` | `#f3bfff` / `#d885eb` | `#5c0e6c` / `#eaacf8` |
| Pink | `#ffc0d7` / `#572b3d` | `#ffc0d7` / `#fc78b1` | `#70003f` / `#ffa9ca` |
| Teal | `#a9e2d6` / `#28413c` | `#90d7c8` / `#4fb1a0` | `#00463d` / `#90d7c8` |
| Cyan | `#9ae2f4` / `#274046` | `#85d5e9` / `#49adc4` | `#004351` / `#85d5e9` |
| Gray | `#e2e2e2` / `#303030` | `#d4d4d4` / `#262626` | `#1b1b1b` / `#d4d4d4` |

### 4.3 Tipografi

| Aspek | Nilai Astryx Neutral |
| --- | --- |
| Body/heading | Figtree, fallback `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif` |
| Code | `ui-monospace, "SF Mono", Monaco, Consolas, "Liberation Mono", "Courier New", monospace` |
| Base/ratio | 14px × 1.2 |
| Font size | 6, 7, 8, 10, 12, 14, 17, 20, 24, 29, 35, 42 px |
| Heading 1 | 24px / 600 / 1.3333 |
| Heading 2 | 20px / 600 / 1.4 |
| Heading 3 | 17px / 700 / 1.4118 |
| Heading 4 | 14px / 700 / 1.4286 |
| Heading 5 | 12px / 600 / 1.6667 |
| Heading 6 | 10px / 600 / 1.6 |
| Body | 14px / 400 / 1.4286 |
| Label | 14px / 500 / 1.4286 |
| Supporting | 12px / 400 / 1.6667 |
| Large | 17px / 600 / 1.4118 |
| Display 1/2/3 | 42/35/29px, weight 400, leading 1.2381/1.2571/1.3793 |
| Line-height | Mengikuti target 1.5/1.4/1.25 dan grid 4px |

**Catatan implementasi:** jangan mengubah `html { font-size: 14px }`; itu akan mengecilkan semua spacing Tailwind berbasis `rem`. Ukuran body 14px dicapai lewat kelas teks/komponen, bukan root font-size. Untuk tabel padat, gunakan 13px sebagai adaptasi data-dense; ini penyimpangan sadar dari 14px dan harus dicatat.

### 4.4 Bentuk, elevasi, kontrol, dan fokus

| Token | Nilai |
| --- | --- |
| `--radius-none` | `0px` |
| `--radius-inner` | `6px` |
| `--radius-element` | `10px` |
| `--radius-container` | `12px` |
| `--radius-page` | `28px` |
| `--radius-full` | `9999px` |
| `--border-width` | `1px` |
| `--size-element-sm/md/lg` | `28px` / `32px` / `36px` |
| `--focus-outline-width` | `2px` |
| `--focus-outline-style` | `solid` |
| `--focus-outline-color` | `var(--color-accent)` |
| `--focus-outline-offset` | `3px` |
| Spacing | 0, 2, 4, 6, 8, 10, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48px (skala 4px) |

**Shadow Neutral (disederhanakan ke rgba agar kompatibel; nilai oklch hitam/putih dengan alpha yang sama):**

| Token | Light | Dark |
| --- | --- | --- |
| `--shadow-low` | `0 2px 4px rgba(0,0,0,.05), 0 4px 8px rgba(0,0,0,.10)` | `0 2px 4px rgba(0,0,0,.25), 0 4px 8px rgba(0,0,0,.40), inset 0 0 0 1px rgba(255,255,255,.08)` |
| `--shadow-med` | `0 2px 4px rgba(0,0,0,.05), 0 4px 12px rgba(0,0,0,.10)` | `0 2px 4px rgba(0,0,0,.35), 0 4px 12px rgba(0,0,0,.50), inset 0 0 0 1px rgba(255,255,255,.12)` |
| `--shadow-high` | `0 4px 6px rgba(0,0,0,.10), 0 12px 24px rgba(0,0,0,.15)` | `0 4px 6px rgba(0,0,0,.50), 0 12px 24px rgba(0,0,0,.70), inset 0 0 0 1px rgba(255,255,255,.15)` |

**Aturan elevasi:** card dan kontrol **flat** (tanpa shadow). `--shadow-low` hanya untuk surface yang memang menonjol; `--shadow-med` untuk popover; `--shadow-high` untuk modal. Jangan memakai shadow dekoratif.

### 4.5 Motion

| Token | Nilai |
| --- | --- |
| `--duration-fast-min` | `95ms` |
| `--duration-fast` | `125ms` |
| `--duration-fast-max` | `165ms` |
| `--duration-medium-min` | `225ms` |
| `--duration-medium` | `300ms` |
| `--duration-medium-max` | `400ms` |
| `--duration-slow-min` | `525ms` |
| `--duration-slow` | `700ms` |
| `--duration-slow-max` | `935ms` |
| `--duration-exit` | `125ms` |
| `--ease-standard` / `entrance` / `move` | `cubic-bezier(0.24, 1, 0.4, 1)` |
| `--ease-exit` | `cubic-bezier(0.3, 0, 0.6, 0.6)` |

**Aturan:** theme 2 tidak memakai hover translate/scale. Transisi hanya warna, background, border, opacity, dan shadow. `prefers-reduced-motion: reduce` menghapus travel dan memperpendek transisi.

### 4.6 Data visualization

| Token | Nilai |
| --- | --- |
| `--color-data-categorical-blue` | `#0171E3` |
| `--color-data-categorical-orange` | `#EB6E00` |
| `--color-data-categorical-purple` | `#6B1EFD` |
| `--color-data-categorical-green` | `#0B991F` |
| `--color-data-categorical-pink` | `#F351C0` |
| `--color-data-categorical-cyan` | `#0171A4` |
| `--color-data-categorical-red` | `#F5394F` |
| `--color-data-categorical-teal` | `#08A3A3` |
| `--color-data-categorical-brown` | `#965E03` |
| `--color-data-categorical-indigo` | `#6F8AFF` |
| `--color-data-neutral` | `#8494A3` / `#8C939B` |

**Aturan chart theme 2:** background surface, grid `--color-border`, teks sumbu `--color-text-secondary`, label nilai `--color-text-primary`, bar tanpa stroke hitam, sudut bar maksimal 2px, legend memakai dot warna + label 12px. Warna seri tetap sama di light/dark mengikuti Astryx; kontras harus diuji.

---

## 5. Pemetaan theme 1 → theme 2

### 5.1 Alias semantik utama

| Alias | Theme 1 (Neobrutalism) | Theme 2 light (Astryx) | Theme 2 dark (Astryx) |
| --- | --- | --- | --- |
| `--app-bg` | `#FDF6E3` | `#f1f1f1` | `#1b1b1b` |
| `--app-surface` | `#FFFDF5` | `#ffffff` | `#262626` |
| `--app-card` | `#FFFDF5` | `#ffffff` | `#1b1b1b` |
| `--app-muted` | `#F1E9D2` | `#f1f1f1` | `#1b1b1b` |
| `--app-text` | `#111111` | `#000000` | `#ffffff` |
| `--app-text-muted` | `#5C5545` | `#474747` | `#9e9e9e` |
| `--app-border` | `#111111` | `#00000014` | `#ffffff1a` |
| `--app-border-strong` | `#111111` | `#d4d4d4` | `#525252` |
| `--app-primary` | `#FFDB33` | `#1b1b1b` | `#f1f1f1` |
| `--app-primary-contrast` | `#111111` | `#ffffff` | `#111111` |
| `--app-primary-soft` | `rgba(255, 219, 51, 0.2)` | `#d4d4d4` | `#474747` |
| `--app-secondary` | `#90A8FF` | `#f1f1f1` | `#262626` |
| `--app-secondary-contrast` | `#111111` | `#000000` | `#ffffff` |
| `--app-info` | `#90A8FF` | `#0074e2` | `#6d9cfe` |
| `--app-info-surface` | `#90A8FF` | `#b9d7ff` | `#88bcff3d` |
| `--app-info-text` | `#111111` | `#003978` | `#a1caff` |
| `--app-success` | `#B8FF9F` | `#198100` | `#64af4c` |
| `--app-success-surface` | `#B8FF9F` | `#bce0bb` | `#90ca903d` |
| `--app-success-text` | `#111111` | `#00490b` | `#90ca90` |
| `--app-warning` | `#FFD166` | `#ffce2f` | `#ffce2f` |
| `--app-warning-surface` | `#FFD166` | `#fae19e` | `#e2b6233d` |
| `--app-warning-text` | `#111111` | `#836700` | `#eec448` |
| `--app-danger` | `#FF7A7A` | `#c9303a` | `#ff705d` |
| `--app-danger-surface` | `#FF7A7A` | `#ffc4be` | `#ff98903d` |
| `--app-danger-text` | `#111111` | `#c0262c` | `#ffaea7` |
| `--app-border-width` | `2px` | `1px` | `1px` |
| `--app-radius-control` | `4px` | `10px` | `10px` |
| `--app-radius-card` | `6px` | `12px` | `12px` |
| `--app-radius-page` | `8px` | `28px` | `28px` |
| `--app-card-shadow` | `4px 4px 0 #111111` | `none` | `none` |
| `--app-control-shadow` | `2px 2px 0 #111111` | `none` | `none` |
| `--app-font-body` | Space Grotesk Variable | Figtree | Figtree |
| `--app-font-label` | JetBrains Mono | Figtree | Figtree |
| `--app-font-code` | JetBrains Mono | system mono | system mono |
| `--app-label-transform` | `uppercase` | `none` | `none` |
| `--app-label-tracking` | `0.12em` | `0` | `0` |
| `--app-control-height` | `40px` | `36px` | `36px` |
| `--app-hover-shift` | `-2px` | `0` | `0` |
| `--app-body-image` | grid 28px | `none` | `none` |

**Pembaruan 2026-11-26:** theme Astryx tidak memakai aksi netral. `--app-primary` memakai biru Astryx (`#0074e2` light / `#6d9cfe` dark), `--app-secondary` memakai kuning Astryx (`#fae19e` / `#453a1c`), dan status tetap memakai token success/warning/danger. Permukaan tetap netral agar data mudah dibaca; warna dipakai untuk menandai aksi dan status.

### 5.2 Pemetaan komponen

| Komponen saat ini | Theme 1 | Theme 2 |
| --- | --- | --- |
| `.nb-card` | 2px hitam, shadow keras, radius 6px | 1px border, radius 12px, tanpa shadow, padding 16px |
| `.nb-panel` | 2px border, tanpa shadow | 1px border, radius 12px, surface |
| `.nb-input` / `.nb-select` / `.nb-textarea` | 40px, 2px hitam, mono 14px, shadow keras | 36px, 1px border, Figtree 14px, focus ring/inset |
| `.nb-label` | 10px mono uppercase bold | 12–14px Figtree medium, sentence case |
| `.nb-kicker` | 10px mono uppercase | 12px Figtree medium, secondary |
| `.nb-table` | 12px mono, header 2px, border hitam | 13–14px Figtree, header muted, 1px separator, tabular numbers |
| `.nb-sidebar-link` | border 2px transparan, hover/active kuning, shadow keras | radius 8px, hover overlay, active `--app-primary-soft`, tanpa shadow |
| `.nb-link` | bold underline, hover kuning | accent text, underline saat hover |
| Tombol | 2px hitam, shadow keras, mono uppercase, hover naik | 1px/no border, radius 10px, Figtree 14/500, accent, tanpa naik |
| Badge | 2px hitam, kotak, mono uppercase | pill, muted fill, status text, Figtree 12/500 |
| Modal | `.nb-card`, header biru | popover surface, radius 12px, shadow-high, header netral |
| Stat card | full warna cerah, shadow keras | varian card muted Astryx, radius 12px, tanpa shadow |
| Chart | palet neon, stroke hitam, mono, background putih | palet kategorikal Astryx, grid halus, Figtree, surface |
| Focus | 3px hitam, offset 2 | 2px accent, offset 3 |
| Body | krem + grid | flat `--app-bg` |
| Selection | kuning | accent + on-accent |
| Scrollbar | hitam tebal | netral tipis |
| Dialog backdrop | `rgb(17 17 17 / .72)` | `--color-overlay` |

### 5.3 Pemetaan tipografi

| Peran | Theme 1 | Theme 2 |
| --- | --- | --- |
| Judul halaman | 30–36px, 700, Space Grotesk | 24px, 600, Figtree |
| Judul seksi | 20–24px, 700 | 20px, 600 |
| Judul kartu | 14–16px mono bold uppercase | 17px/600 atau 16px/600 |
| Body | 14–16px Space Grotesk | 14px/20px Figtree |
| Label form | 10px mono uppercase 700 | 14px/500 Figtree (13px untuk form padat) |
| Metadata | 10px mono | 12px/400 Figtree secondary |
| Tabel | 12px JetBrains Mono | 13–14px Figtree, `font-variant-numeric: tabular-nums` |
| Tombol | 12px mono uppercase 700 | 14px/500 Figtree |
| Kode/ID | JetBrains Mono | system mono; JetBrains Mono boleh dipertahankan untuk ID teknis jika disetujui |
| Badge | 10px mono uppercase | 12px/500 Figtree |

**Aturan:** `font-mono` hanya untuk kode/ID/angka teknis di theme 2. Label, navigasi, tombol, judul, dan isi tabel memakai Figtree. Ini memerlukan sweep 141 kemunculan `font-mono`, bukan sekadar mengganti font family di Tailwind.

---

## 6. Rencana implementasi bertahap

### Fase 0 — Baseline, keputusan, dan guardrail

**Tujuan:** memastikan theme 1 tidak berubah dan keputusan terbuka ditutup.

**Pekerjaan:**

1. Ambil screenshot baseline theme 1 untuk route utama pada 1440px, 1024px, 768px, dan 390px; simpan di luar repo (mis. `/tmp/opencode/theme-baseline/`).
2. Catat baseline untuk login, dashboard, detail SPM, upload, submissions, master, pengajuan IKU, faktor, audit, admin, profil, panduan.
3. Setujui §12 (nama tema, font, mode default, dukungan browser).
4. Tetapkan token contract final (§3.2, §5.1).
5. Tambahkan guardrail pencarian hardcode (mis. `rg` manual atau script Node) sebelum sweep.

**Gate:** pemilik proyek menyetujui arah token-only dan daftar keputusan.

### Fase 1 — Fondasi token

**Tujuan:** theme 1 tetap identik, tetapi semua warna/ukuran sudah membaca variable.

**Pekerjaan:**

1. Tambah `frontend/src/lib/theme/tokens.css`:
   - alias `--app-*` untuk theme 1;
   - blok `[data-theme="astryx"][data-mode="light"]` dan `[data-mode="dark"]`;
   - token personality.
2. Tambah `frontend/src/lib/theme/UPSTREAM.md`:
   - versi Astryx, tanggal snapshot, file sumber, lisensi MIT, daftar nilai yang diubah (pre-resolve mode, rgba shadow).
3. Ubah `frontend/tailwind.config.js`:
   - semua warna menjadi `var(--app-*)`;
   - font family menjadi `var(--app-font-*)`;
   - shadow menjadi `var(--app-*)`;
   - tambah warna `info`, `info-surface`, `overlay`, `inverted`.
4. Tambah utility `border-app`, `border-b-app`, `border-t-app`, `border-l-app`, `border-r-app` dengan `--app-border-width`.
5. Update `app.css` untuk memakai token:
   - body background image, selection, focus, dialog backdrop, scrollbar.
6. Jangan mengubah tampilan theme 1; verifikasi screenshot baseline.

**Gate:** theme 1 visual parity; tidak ada warna Tailwind statis yang tersisa untuk surface/text/status.

### Fase 2 — Switch dan persistensi

**Tujuan:** switch tema/mode bekerja tanpa mengubah tema mana pun.

**Pekerjaan:**

1. Tambah `frontend/src/lib/theme/index.ts`:
   - tipe `ThemeId`, `ThemeMode`;
   - baca/tulis localStorage;
   - resolve `system`;
   - apply ke `<html>`, meta theme-color, `color-scheme`;
   - listener `matchMedia` dan `storage`.
2. Tambah `frontend/src/lib/components/layout/theme-switcher.svelte`:
   - trigger tombol ikon palet + label “Tema”;
   - pilihan “Neobrutalism”/“Astryx”;
   - segmented mode “Terang/Gelap/Ikuti perangkat” hanya untuk Astryx;
   - akses keyboard dan `aria-live`.
3. Tambah inline script di `frontend/src/app.html` sebelum `%sveltekit.head%`.
4. Pasang switch di:
   - header shell (`+layout.svelte`);
   - sidebar footer untuk mobile;
   - halaman login (pojok kanan atas);
   - halaman `/user-guide` (header publik).
5. Update `meta name="theme-color"` secara dinamis.
6. Sinkron antar-tab dan hormati `prefers-reduced-motion`.

**Gate:** tidak ada flash tema salah; preferensi bertahan setelah reload; theme 1 tetap default.

### Fase 3 — Komponen primitif dan shell

**Tujuan:** semua komponen dasar dan shell sudah theme-aware.

**Pekerjaan:**

1. Refactor `button/variants.ts`, `card.svelte`, `badge.svelte`, `status-badge.svelte`.
2. Refactor `input.svelte`, `select.svelte`, `textarea.svelte`, `label.svelte`, `password-input.svelte`.
3. Refactor `data-table.svelte`, `modal.svelte`, `page-header.svelte`, `empty-state.svelte`, `spinner.svelte`, `progress-steps.svelte`.
4. Refactor `+layout.svelte` header/footer, `sidebar.svelte`, `user-menu.svelte`.
5. Ganti `border-2 border-black` menjadi `border-app`; ganti `shadow-nb*` menjadi token; ganti `bg-white`/`bg-black`/`text-white` dengan token.
6. Tambah varian tone yang hilang: `info`, `info-surface`, `inverted`.
7. Pastikan theme 2 memakai `--app-radius-card`, `--app-control-height`, dan `--app-label-*`.

**Gate:** screenshot theme 1 tidak berubah; theme 2 pada shell + komponen dasar sudah koheren.

### Fase 4 — Sweep halaman

**Tujuan:** semua route utama theme-aware.

**Urutan:**

1. Login (publik, first impression).
2. Dashboard + detail SPM.
3. Upload + submissions list/detail.
4. Master (paling banyak hardcode: 44 pola).
5. Pengajuan IKU.
6. Faktor & TL.
7. Audit.
8. Admin.
9. Profil.
10. Panduan pengguna + screenshot.

**Pekerjaan per halaman:**

- Ganti `border-2 border-black` → `border-app`/`border-b-app`.
- Ganti `shadow-nb*` → token.
- Ganti label/kicker/mono uppercase → kelas semantik.
- Ganti `bg-secondary` yang bermakna informasi → `bg-info-surface`.
- Ganti `bg-white`/`bg-black`/`text-white`.
- Ganti opacity modifier (`border-black/40`, `text-foreground/70`, `bg-primary/20`) dengan token eksplisit.
- Pastikan empty state, error, warning, dan badge status memakai tone yang benar.

**Gate:** theme 2 tidak menyisakan kuning neon, border 2px, shadow keras, atau mono uppercase yang tidak disengaja; theme 1 tetap sama.

### Fase 5 — Chart dan data visualization

**Tujuan:** chart utama mengikuti tema.

**Pekerjaan:**

1. Ganti array warna hardcode di `multi-bar-chart.svelte` dengan `var(--app-data-1..10)`.
2. Ganti `stroke="#111"`, `fill="#111"`, `fill="#5c5545"`, `#F1E9D2` dengan token.
3. Ganti background SVG `bg-white` dengan surface/card.
4. Ganti font chart menjadi `var(--app-font-body)` atau `var(--app-font-code)` untuk angka.
5. Grid line memakai `--app-border`; baseline lebih tebal; label sumbu `--app-text-muted`.
6. Bar tanpa stroke hitam; radius 2px; legend dot + label.
7. Uji light/dark dan color contrast; chart tetap terbaca jika dicetak.

**Gate:** chart theme 2 sesuai palet Astryx dan tetap terbaca di kedua mode.

### Fase 6 — QA, dokumentasi, dan rollout

**Pekerjaan:**

1. Jalankan test matrix (§9).
2. Perbarui `docs/implementation.md` §8 (Reusable frontend) dengan arsitektur tema.
3. Tambah bullet theme switch di `README.md` B.10 setelah disetujui.
4. Perbarui `docs/rules.md` hanya jika ada aturan UI baru (mis. preferensi tema); jika tidak, tidak perlu.
5. Rekam ulang screenshot panduan dengan theme 2 light (keputusan §12).
6. Pastikan tidak ada Mermaid/ASCII flow baru.
7. `git diff --check`.
8. Jangan commit/push kecuali diminta.

**Gate:** semua acceptance criteria lulus; theme 2 boleh ditampilkan ke pengguna.

---

## 7. Inventaris file

### 7.1 File baru

| File | Isi |
| --- | --- |
| `frontend/src/lib/theme/tokens.css` | Alias `--app-*`, token theme 1, token theme 2 light/dark, personality |
| `frontend/src/lib/theme/UPSTREAM.md` | Provenance Astryx 0.7.17, lisensi, daftar perubahan |
| `frontend/src/lib/theme/index.ts` | Tipe, storage, resolve mode, apply, listener |
| `frontend/src/lib/components/layout/theme-switcher.svelte` | UI switch tema/mode |

### 7.2 File yang akan diubah

| File | Perubahan |
| --- | --- |
| `frontend/src/app.css` | Import token; body/selection/focus/scrollbar/dialog; kelas `.app-*` |
| `frontend/tailwind.config.js` | Warna/font/shadow dari variable; warna info/overlay |
| `frontend/src/app.html` | Inline script tema; meta theme-color awal |
| `frontend/package.json` | Font Figtree (jika disetujui) |
| `frontend/src/routes/+layout.svelte` | Header/footer/switch; kelas semantik |
| `frontend/src/lib/components/layout/sidebar.svelte` | Sidebar theme-aware; switch mobile |
| `frontend/src/lib/components/layout/user-menu.svelte` | Token warna/typography |
| `frontend/src/lib/components/ui/button/variants.ts` | Varian tombol theme-aware |
| `frontend/src/lib/components/ui/button/button.svelte` | Tidak berubah API; hanya kelas |
| `frontend/src/lib/components/ui/card/*.svelte` | Card/header/content/footer theme-aware |
| `frontend/src/lib/components/ui/badge.svelte` | Tone mapping theme 2 |
| `frontend/src/lib/components/ui/status-badge.svelte` | Ikon status dan tone |
| `frontend/src/lib/components/ui/input.svelte`, `select.svelte`, `textarea.svelte`, `label.svelte`, `password-input.svelte` | Kontrol form theme-aware |
| `frontend/src/lib/components/ui/data-table.svelte` | Tabel theme-aware |
| `frontend/src/lib/components/ui/modal.svelte` | Dialog surface/shadow/header/footer |
| `frontend/src/lib/components/ui/page-header.svelte` | Header halaman theme-aware |
| `frontend/src/lib/components/ui/empty-state.svelte` | Empty state theme-aware |
| `frontend/src/lib/components/ui/spinner.svelte`, `progress-steps.svelte` | Token warna/gerak |
| `frontend/src/lib/components/dashboard/stat-card.svelte` | Tone card Astryx |
| `frontend/src/lib/components/dashboard/multi-bar-chart.svelte` | Palet/token chart |
| `frontend/src/lib/components/upload/preview-row.svelte` | Token badge/row |
| `frontend/src/lib/components/user-guide/screenshot.svelte` | Bingkai screenshot theme-aware |
| `frontend/src/routes/login/+page.svelte` | Layout login theme 2 + switch |
| `frontend/src/routes/+page.svelte` | Dashboard theme-aware |
| `frontend/src/routes/dashboard/spm/[kode]/+page.svelte` | Detail SPM theme-aware |
| `frontend/src/routes/upload/+page.svelte` | Upload theme-aware |
| `frontend/src/routes/submissions/+page.svelte` dan `[id]/+page.svelte` | Submission theme-aware |
| `frontend/src/routes/master/+page.svelte` | Sweep terbesar |
| `frontend/src/routes/iku-requests/+page.svelte` | Theme-aware |
| `frontend/src/routes/factors/+page.svelte` | Theme-aware |
| `frontend/src/routes/audit/+page.svelte` | Theme-aware |
| `frontend/src/routes/admin/+page.svelte` | Theme-aware |
| `frontend/src/routes/profile/+page.svelte` | Theme-aware |
| `frontend/src/routes/user-guide/+page.svelte` | Theme-aware; screenshot |
| `docs/implementation.md` | Dokumentasi tema setelah implementasi |
| `README.md` | Bullet theme switch setelah disetujui |

### 7.3 Sweep yang harus diselesaikan

| Pola | Target |
| --- | --- |
| `border-2 border-black` | Menjadi `border-app`/varian sisi |
| `border-black`, `border-black/xx` | Menjadi `border-app`/token subtle |
| `shadow-nb`, `shadow-nbsm`, `shadow-nblg` | Menjadi token shadow |
| `bg-white`, `bg-black`, `text-white` | Menjadi surface/inverted |
| `bg-secondary` untuk informasi | Menjadi `bg-info-surface` |
| `font-mono` untuk label/tombol/tabel | Menjadi Figtree; mono hanya kode/ID |
| `uppercase` pada label | Menjadi sentence case theme 2 |
| `text-[10px]` metadata | Menjadi 12px supporting |
| Hex chart | Menjadi `var(--app-data-*)` |
| Opacity modifier | Menjadi token eksplisit |

---

## 8. Detail teknis

### 8.1 Urutan CSS

Rekomendasi struktur:

```css
/* app.css */
@import '@fontsource-variable/space-grotesk';
@import '@fontsource/jetbrains-mono/400.css';
@import '@fontsource/jetbrains-mono/600.css';
@import '@fontsource-variable/figtree'; /* jika disetujui */
@import './lib/theme/tokens.css';

@tailwind base;
@tailwind components;
@tailwind utilities;
```

- Token variable ditulis di luar layer (tidak berkonflik).
- Style body dan kelas `.app-*` masuk `@layer base`/`@layer components`.
- Utility Tailwind tetap menang di layer utilities.
- Jangan memakai `@scope` atau `light-dark()`.

### 8.2 Contoh selector tema

```css
:root,
[data-theme='neobrutalism'] {
  --app-bg: #fdf6e3;
  --app-border-width: 2px;
  /* ... token theme 1 ... */
}

[data-theme='astryx'][data-mode='light'] {
  --app-bg: #f1f1f1;
  --app-border-width: 1px;
  /* ... token Astryx light ... */
}

[data-theme='astryx'][data-mode='dark'] {
  --app-bg: #1b1b1b;
  --app-border-width: 1px;
  /* ... token Astryx dark ... */
}
```

### 8.3 Contoh mapping Tailwind

```js
colors: {
  background: 'var(--app-bg)',
  foreground: 'var(--app-text)',
  card: 'var(--app-card)',
  muted: { DEFAULT: 'var(--app-muted)', foreground: 'var(--app-text-muted)' },
  primary: { DEFAULT: 'var(--app-primary)', foreground: 'var(--app-primary-contrast)' },
  info: { DEFAULT: 'var(--app-info)', foreground: 'var(--app-info-text)' },
  success: { DEFAULT: 'var(--app-success)', foreground: 'var(--app-success-text)' },
  warning: { DEFAULT: 'var(--app-warning)', foreground: 'var(--app-warning-text)' },
  destructive: { DEFAULT: 'var(--app-danger)', foreground: 'var(--app-danger-text)' }
},
fontFamily: {
  sans: ['var(--app-font-body)'],
  mono: ['var(--app-font-code)']
},
boxShadow: {
  nb: 'var(--app-card-shadow)',
  nbsm: 'var(--app-control-shadow)',
  nblg: 'var(--app-raised-shadow)'
}
```

**Catatan:** jangan memakai opacity modifier pada warna token (`bg-primary/20`) karena Tailwind 3 tidak bisa menambahkan alpha ke `var()` polos. Ganti dengan token `--app-primary-soft`, `--app-border-subtle`, `--app-overlay-hover`, dll.

### 8.4 Utility border

```css
@layer components {
  .border-app {
    border: var(--app-border-width) solid var(--app-border);
  }
  .border-b-app {
    border-bottom: var(--app-border-width) solid var(--app-border);
  }
  .border-t-app {
    border-top: var(--app-border-width) solid var(--app-border);
  }
  .border-l-app {
    border-left: var(--app-border-width) solid var(--app-border);
  }
  .border-r-app {
    border-right: var(--app-border-width) solid var(--app-border);
  }
}
```

Theme 1 otomatis 2px hitam; theme 2 otomatis 1px subtle.

### 8.5 Snippet boot script

```html
<script>
  (function () {
    try {
      var t = localStorage.getItem('matasidik.theme.v1') || 'neobrutalism';
      var m = localStorage.getItem('matasidik.mode.v1') || 'system';
      var dark = window.matchMedia('(prefers-color-scheme: dark)').matches;
      var mode = m === 'system' ? (dark ? 'dark' : 'light') : m;
      if (t === 'neobrutalism') mode = 'light';
      document.documentElement.dataset.theme = t;
      document.documentElement.dataset.mode = mode;
      document.documentElement.style.colorScheme = mode;
    } catch (e) {
      document.documentElement.dataset.theme = 'neobrutalism';
      document.documentElement.dataset.mode = 'light';
    }
  })();
</script>
```

Letakkan sebelum `%sveltekit.head%` agar atribut sudah ada sebelum CSS pertama kali dilukis. Jika nanti ada CSP, tambahkan nonce/hash.

### 8.6 Store dan sinkronisasi

`frontend/src/lib/theme/index.ts` bertanggung jawab untuk:

- `type ThemeId = 'neobrutalism' | 'astryx'`;
- `type ThemeMode = 'light' | 'dark' | 'system'`;
- membaca nilai dari `<html>` (hasil boot script) dan localStorage;
- `applyTheme(theme, modePreference)`:
  - resolve `system`;
  - paksa `light` untuk neobrutalism;
  - set `data-theme`, `data-mode`, `style.colorScheme`;
  - update `meta[name="theme-color"]`;
- `matchMedia` listener hanya saat preferensi `system`;
- `storage` listener untuk sinkron antar-tab;
- fallback aman jika localStorage tidak tersedia (mode privat).

Tidak perlu menyimpan preferensi ke backend. Tidak ada PII.

### 8.7 UX switch

| Lokasi | Perilaku |
| --- | --- |
| Header shell | Tombol “Tema” di samping user menu; panel kecil dengan dua pilihan tema |
| Sidebar mobile | Tombol yang sama di footer sidebar |
| Login | Tombol mengambang pojok kanan atas; panel yang sama |
| `/user-guide` | Tombol di header publik |
| Keyboard | Enter/Space membuka, panah memilih, Escape menutup, focus kembali ke trigger |
| Screen reader | `aria-label="Pilih tema tampilan"`, `aria-checked`, pengumuman perubahan |
| Laba-laba | Tidak ada reload; teks tetap; hanya warna/typography yang berubah |

**Label UI yang diusulkan:**

| ID internal | Label UI | Deskripsi |
| --- | --- | --- |
| `neobrutalism` | **Neobrutalism** | Warna tegas, garis tebal, tampilan lama |
| `astryx` | **Astryx** | Aksi berwarna semantik, mendukung mode gelap |

Mode: **Terang**, **Gelap**, **Ikuti perangkat**. Jangan memakai istilah teknis lain di luar nama tema.

### 8.8 Dark mode

- Set `color-scheme: dark` agar select/date/scrollbar native ikut gelap.
- Surface hierarchy: body `#1b1b1b`, surface `#262626`, card `#1b1b1b`, border `#ffffff1a`.
- Card gelap dibedakan dengan border/gap, bukan shadow tebal.
- Modal memakai `--shadow-high` + border.
- Chart sumbu/label memakai `--app-text-muted`; background surface.
- Gambar/screenshot panduan tetap terang; beri bingkai `--app-border` agar tidak menyilaukan.
- Jangan memakai pure black `#000` sebagai background; gunakan `#1b1b1b`.
- Uji kontras teks sekunder `#9e9e9e` pada `#1b1b1b` (≈7:1) dan pada `#262626` (≈6:1).

### 8.9 Chart

- Palet seri: `--app-data-blue`, `--app-data-orange`, dst.
- Grid: `stroke: var(--app-border)`, baseline `stroke-width=1`.
- Label: `fill: var(--app-text-muted)`, font 12px Figtree.
- Bar: no stroke; `rx=2`; missing value `--app-muted`.
- Legend: dot 8px, label 12px; tidak memakai border kotak.
- Tooltip `<title>` tetap.
- Tidak menambah library chart.

### 8.10 Font

**Opsi font:**

| Opsi | Kelebihan | Kekurangan |
| --- | --- | --- |
| A. `@fontsource-variable/figtree` (rekomendasi) | Konsisten dengan font package yang sudah ada; lisensi OFL; mudah | Menambah dependency |
| B. Vendor woff2 dari paket Astryx | Tanpa dependency npm; lisensi OFL disertakan | Perlu mengelola file font dan @font-face manual |
| C. System fallback saja | Tanpa dependency | Tidak sesuai tampilan Astryx Neutral |

**Rekomendasi:** A, dengan subset Latin, `font-display: swap`/`fallback`, dan hanya diunduh saat theme 2 dipakai (browser tidak mengunduh font sampai ada teks yang memakainya). Theme 1 tetap memakai Space Grotesk/JetBrains Mono.

### 8.11 Guardrail hardcode

Tambahkan pemeriksaan manual/script sebelum selesai:

- `rg "border-black|shadow-nb|bg-white|bg-black|text-white" frontend/src` → 0 di luar file theme.
- `rg "#[0-9A-Fa-f]{3,8}" frontend/src` → hanya di `theme/tokens.css`, `app.html` (meta), dan aset yang disengaja.
- `rg "bg-secondary" frontend/src` → pastikan tidak ada yang bermakna informasi; sudah diganti `bg-info-surface`.
- `rg "font-mono" frontend/src` → hanya kode/ID/angka teknis.

Jika ingin otomatis, buat `scripts/check-theme-hardcodes.mjs` tanpa dependency dan tambahkan `npm run check:theme`. Ini opsional dan tidak menghalangi.

---

## 9. Rencana pengujian

### 9.1 Matriks tema/mode

| Skenario | Langkah | Hasil yang diharapkan |
| --- | --- | --- |
| First visit | Kosongkan localStorage, buka `/` | Tema Neobrutalism, mode terang, tidak ada flash |
| Pilih Astryx | Buka switch, pilih Astryx | `<html data-theme="astryx">`, mode mengikuti system, tanpa reload |
| Pilih Gelap | Pilih mode Gelap | Surface/teks/form/select/chart gelap, `color-scheme: dark` |
| Pilih Terang | Pilih mode Terang | Kembali terang |
| Ikuti perangkat | Ubah OS dark/light | Tema mengikuti tanpa reload |
| Reload | Refresh halaman | Pilihan tetap |
| Tab baru | Buka tab kedua | Pilihan tersinkron |
| Kembali Neobrutalism | Pilih Neobrutalism saat mode Gelap | Tampilan terang; preferensi mode Astryx tetap tersimpan |
| Login publik | Buka `/login`, ganti tema | Switch bekerja sebelum login |
| Panduan publik | Buka `/user-guide` | Switch bekerja; screenshot tetap terbaca |
| Acting as | Admin melihat sebagai user lain | Tema tidak berubah/reset |

### 9.2 Matriks halaman

| Peran | Route yang diuji |
| --- | --- |
| Publik | `/login`, `/user-guide` |
| `pkm_operator` | `/`, `/upload`, `/submissions`, `/submissions/[id]`, `/iku-requests`, `/profile` |
| `pkm_pj` | `/`, `/upload`, `/submissions`, `/submissions/[id]` |
| `pkm_approver` | `/`, `/submissions`, `/submissions/[id]`, `/iku-requests` |
| `dinas_verifier` | `/`, `/submissions`, `/submissions/[id]` |
| `kabid`, `sekretaris` | `/`, `/submissions`, `/master`, `/factors` |
| `pimpinan` | `/`, `/submissions`, `/factors`, `/audit` |
| `admin` | `/`, `/master`, `/admin`, `/audit`, `/iku-requests`, `/factors`, `/profile`, `/user-guide` |

### 9.3 Pemeriksaan visual

- 1440px, 1024px, 768px, 390px.
- Light dan dark untuk Astryx; light untuk Neobrutalism.
- Tidak ada teks terpotong, border hilang, shadow berlebihan, atau chart tidak terbaca.
- Tidak ada kuning neon, border 2px, atau hard shadow di Astryx kecuali elemen yang memang sengaja.
- Kontras teks minimal 4.5:1 untuk body, 3:1 untuk teks besar/ikon.
- Fokus keyboard terlihat di semua kontrol.
- `prefers-reduced-motion` tidak memicu translate/scale.

### 9.4 Perintah verifikasi

```bash
cd frontend
npm run check
npm run build

cd ..
git diff --check
```

Tidak ada perubahan backend, jadi `go test ./...` tidak wajib untuk theme-only. Jika implementasi menyentuh backend (tidak direncanakan), jalankan juga `go test ./...` dan `go build ./...`.

### 9.5 Verifikasi dokumen

- Tautan relatif di plan valid.
- Tidak ada Mermaid/Graphviz/ASCII flow baru.
- Tabel konsisten jumlah kolom.
- `docs/implementation.md` dan README diperbarui setelah implementasi, bukan sebelum.

---

## 10. Acceptance criteria

1. Theme switch tersedia di login, shell, sidebar mobile, dan panduan publik.
2. Pilihan tema/mode bertahan setelah reload dan tersinkron antar-tab.
3. Tidak ada flash tema salah pada hard reload.
4. Theme Neobrutalism tetap default dan tampilannya tidak berubah dari baseline.
5. Theme Astryx memakai token Astryx Neutral: surface, teks, border, radius, shadow, tipografi, motion, chart.
6. Theme Astryx mendukung Terang, Gelap, dan Ikuti perangkat.
7. Theme Neobrutalism tetap terang; mode Gelap tidak menghasilkan tampilan setengah jadi.
8. Semua route pada §9.2 lolos pemeriksaan visual di kedua tema.
9. Chart utama mengikuti palet Astryx dan terbaca di light/dark.
10. Fokus keyboard, kontras, dan `prefers-reduced-motion` terpenuhi.
11. Tidak ada perubahan backend/API/database.
12. Tidak ada dependency React/Astryx core; hanya font (jika disetujui).
13. `npm run check`, `npm run build`, dan `git diff --check` lulus.
14. Dokumentasi teknis diperbarui setelah implementasi.
15. Tidak ada commit/push kecuali diminta.

---

## 11. Risiko dan mitigasi

| Risiko | Dampak | Mitigasi |
| --- | --- | --- |
| Astryx masih Beta; token bisa berubah | Theme 2 drift | Pin versi 0.7.17 di `UPSTREAM.md`; update manual dengan diff + QA |
| 168 `border-black` + 106 `border-2` tersebar | Theme 2 terlihat setengah jadi | Fase 1 token + utility; sweep bertahap; guardrail pencarian |
| Tailwind 3 tidak mendukung alpha pada `var()` | `bg-primary/20` rusak | Ganti opacity modifier dengan token eksplisit |
| Theme 1 berubah tanpa sengaja | Regresi pengguna | Baseline screenshot; token theme 1 dipetakan persis; review per fase |
| Dark mode kontras rendah | Teks sulit dibaca | Uji kontras; gunakan text status spesifik; jangan memakai fill sebagai teks |
| `light-dark()` tidak didukung perangkat lama | Warna fallback salah | Pre-resolve `[data-mode]`; tanpa `light-dark()` |
| Font Figtree tidak dimuat | Tampilan jatuh ke system font | `font-display: swap/fallback`; fallback stack; uji offline |
| Chart hardcode tertinggal | Chart tetap neobrutalisme | Refactor khusus `multi-bar-chart`; guardrail hex |
| Screenshot panduan statis | Panduan terlihat beda tema | Rekam ulang theme 2 light; beri bingkai; keputusan §12 |
| User bingung tema vs mode | Salah pilih | Label “Tema tampilan” dan “Mode warna”; deskripsi singkat |
| Switch menyebabkan flash | Pengalaman buruk | Inline script sebelum head; uji hard reload |
| CSP memblokir inline script | Tema tidak diterapkan | Nonce/hash jika CSP ditambahkan |
| `localStorage` diblokir | Preferensi tidak tersimpan | Fallback in-memory; jangan crash |
| Sweep memperbesar scope | Pekerjaan melebar | Non-goals §1.3; review per fase; tidak mengubah logika |

---

## 12. Keputusan terbuka — wajib dikonfirmasi

> **Catatan implementasi 2026-11-26:** keputusan 1–5, 7–8, 11, dan 13–14 diambil sesuai rekomendasi saat implementasi; keputusan 6 (simpan di server) tetap tidak; keputusan 9 (rekam ulang screenshot) belum; keputusan 10 (theme 2 default) belum; keputusan 12 memakai alias `nb-*`/`app-*` bersama agar theme 1 aman.

| # | Pertanyaan | Opsi | Dampak | Rekomendasi |
| --- | --- | --- | --- | --- |
| 1 | Apakah theme 2 cukup sebagai **token/visual**, bukan komponen React Astryx? | A. Token-only; B. Install theme package; C. React components | A: aman untuk Svelte; B: menarik React/core; C: rewrite | **A** |
| 2 | Nama tampilan theme 2 | A. “Astryx”; B. “Astryx”; C. “Modern” | Aturan UI melarang tech stack; “Astryx” paling aman | **A** |
| 3 | Mode theme 2 | A. Terang+Gelap+Ikuti perangkat; B. Terang saja | A: sesuai Astryx; B: lebih sederhana | **A** |
| 4 | Dark mode untuk theme 1? | A. Tidak; B. Ya, desain baru | A: fokus; B: menambah scope besar | **A** |
| 5 | Font Figtree | A. `@fontsource-variable/figtree`; B. vendor woff2; C. system fallback | A: mudah, dependency; B: tanpa dependency, manual; C: kurang mirip | **A**, perlu persetujuan dependency |
| 6 | Preferensi tema disimpan di server? | A. Tidak, localStorage; B. Ya, kolom user | A: sederhana; B: migrasi/API baru | **A** |
| 7 | Label switch | A. “Neobrutalism”/“Astryx”; B. “Tema 1”/“Tema 2” | A: ramah pengguna; B: teknis | **A** |
| 8 | Apakah “Astryx” boleh muncul di UI/dokumen pengguna? | A. Hanya dokumen teknis; B. Di UI juga | Aturan label UI | **A** |
| 9 | Screenshot panduan | A. Rekam ulang theme 2 light; B. Pertahankan theme 1; C. Dua set | A: konsisten dengan tema baru; B: cepat; C: berat | **A** setelah theme 2 stabil |
| 10 | Theme 2 jadi default? | A. Tidak, opt-in; B. Ya, setelah QA | A: risiko rendah; B: perubahan pengalaman | **A** sampai ada keputusan lanjutan |
| 11 | Dukungan browser | A. Pre-resolve mode (lebih luas); B. `light-dark()` (modern) | A: lebih kompatibel; B: CSS lebih ringkas | **A** |
| 12 | Nama kelas | A. Rename `nb-*` → `app-*`; B. Pertahankan `nb-*` | A: netral; B: diff kecil | **A** dengan alias sementara |
| 13 | Apakah plan ini ditautkan di README sekarang? | A. Setelah disetujui; B. Sekarang | A: hindari scope dokumen; B: peta lengkap | **A** |
| 14 | Apakah theme 2 perlu tampil di PDF/ekspor? | A. Tidak; B. Ya | A: ekspor backend tidak terpengaruh; B: scope baru | **A** |

Jika salah satu keputusan di atas belum dijawab, pekerjaan yang bergantung padanya **berhenti**; jangan mengisi dengan asumsi.

---

## 13. Asumsi

| # | Asumsi | Dampak jika salah |
| --- | --- | --- |
| A1 | Pemilik proyek menerima theme-only, bukan React components | Pendekatan berubah total |
| A2 | Theme Neobrutalism tetap default selama masa transisi | Pengguna bisa terkejut jika default berubah |
| A3 | Perangkat Puskesmas mendukung CSS variable dan `color-scheme` (bukan browser sangat lama) | Perlu fallback CSS tambahan |
| A4 | Figtree boleh ditambahkan sebagai paket font | Theme 2 memakai fallback system; kurang mirip |
| A5 | Tidak ada kebutuhan sinkron tema antarperangkat | Perlu backend/migrasi baru |
| A6 | Data viz cukup memakai SVG yang ada | Perlu library baru (dilarang tanpa persetujuan) |
| A7 | Screenshot panduan boleh direkam ulang | Panduan menampilkan gaya lama |
| A8 | Tidak ada CSP yang memblokir inline script | Boot script perlu nonce/hash |

---

## 14. Definition of done

- [ ] Keputusan §12 ditutup atau pekerjaan yang bergantung padanya dihentikan.
- [ ] Token theme 1 dan theme 2 terpusat di `frontend/src/lib/theme/`.
- [ ] Switch tema/mode bekerja, persisten, dan tanpa flash.
- [ ] Theme 1 tidak berubah secara visual dari baseline.
- [ ] Theme 2 mencakup seluruh route pada §9.2.
- [ ] Tidak ada hardcode `border-black`, `shadow-nb`, `bg-white`, `bg-black`, `text-white` di luar file theme.
- [ ] Chart memakai token, bukan hex.
- [ ] Kontras, fokus, dan reduced motion lulus.
- [ ] `npm run check`, `npm run build`, `git diff --check` lulus.
- [ ] Dokumentasi teknis diperbarui setelah implementasi.
- [ ] Tidak ada Mermaid/ASCII flow baru.
- [ ] Tidak ada commit/push kecuali diminta.
- [ ] Laporan akhir menyebutkan perubahan, verifikasi, asumsi, dan pertanyaan terbuka.

---

## 15. Referensi

### 15.1 Dokumen proyek

- [`README.md`](../README.md)
- [`AGENTS.md`](../AGENTS.md)
- [`docs/rules.md`](rules.md)
- [`docs/01-gambaran-umum.md`](01-gambaran-umum.md)
- [`docs/02-daftar-indikator-kinerja.md`](02-daftar-indikator-kinerja.md)
- [`docs/03-contoh-data.md`](03-contoh-data.md)
- [`docs/04-arsitektur-iku.md`](04-arsitektur-iku.md)
- [`docs/05-rencana-bnba-wilayah.md`](05-rencana-bnba-wilayah.md)
- [`docs/06-rencana-final.md`](06-rencana-final.md)
- [`docs/final-plan-by-template.md`](final-plan-by-template.md)
- [`docs/schema.md`](schema.md)
- [`docs/implementation.md`](implementation.md)
- [`assets/diagrams/README.md`](../assets/diagrams/README.md)

### 15.2 Astryx

- Situs: <https://astryx.atmeta.com/>
- Repo: <https://github.com/meta/astryx>
- Getting Started: <https://astryx.atmeta.com/docs/getting-started>
- Theming: <https://astryx.atmeta.com/docs/theme>
- Tokens: <https://astryx.atmeta.com/docs/tokens>
- Color: <https://astryx.atmeta.com/docs/color>
- Typography: <https://astryx.atmeta.com/docs/typography>
- Shape: <https://astryx.atmeta.com/docs/shape>
- Elevation: <https://astryx.atmeta.com/docs/elevation>
- Motion: <https://astryx.atmeta.com/docs/motion>
- Browser support: <https://astryx.atmeta.com/docs/browser-support>
- Paket referensi: `@astryxdesign/theme-neutral@0.7.17` (`dist/theme.css`, `src/neutralTheme.ts`, `fonts.css`)
- Lisensi: MIT (Astryx), OFL-1.1 (Figtree)

### 15.3 File frontend yang dibaca

- `frontend/package.json`
- `frontend/tailwind.config.js`
- `frontend/postcss.config.js`
- `frontend/vite.config.ts`
- `frontend/svelte.config.js`
- `frontend/src/app.html`
- `frontend/src/app.css`
- `frontend/src/routes/+layout.ts`, `+layout.svelte`
- `frontend/src/routes/login/+page.svelte`
- `frontend/src/routes/+page.svelte`
- `frontend/src/routes/dashboard/spm/[kode]/+page.svelte`
- `frontend/src/routes/upload/+page.svelte`
- `frontend/src/routes/submissions/+page.svelte`, `[id]/+page.svelte`
- `frontend/src/routes/master/+page.svelte`
- `frontend/src/routes/iku-requests/+page.svelte`
- `frontend/src/routes/factors/+page.svelte`
- `frontend/src/routes/audit/+page.svelte`
- `frontend/src/routes/admin/+page.svelte`
- `frontend/src/routes/profile/+page.svelte`
- `frontend/src/routes/user-guide/+page.svelte`
- `frontend/src/lib/components/ui/*`
- `frontend/src/lib/components/layout/*`
- `frontend/src/lib/components/dashboard/*`
- `frontend/src/lib/components/upload/preview-row.svelte`
- `frontend/src/lib/components/user-guide/screenshot.svelte`
- `frontend/src/lib/constants/enums.ts`

---

## 16. Catatan penutup

Plan ini **tidak** mengubah kode, dependency, database, atau dokumen lain. Langkah berikutnya adalah menutup keputusan §12, lalu memulai Fase 0 (baseline) dan Fase 1 (token) tanpa mengubah tampilan theme 1.
