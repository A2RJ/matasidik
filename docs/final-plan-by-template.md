# BRD Final — MATA SIDIK

**Business Requirements Document (BRD) untuk aplikasi MATA SIDIK berbasis `template-upload-contoh.xlsx`.**

## 0. Informasi Dokumen

| Field | Nilai |
| --- | --- |
| **ID Dokumen** | `BRD-MSD-001` |
| **Nama Dokumen** | Business Requirements Document MATA SIDIK |
| **Versi** | 1.0 |
| **Status** | **FINAL.** Implementasi inti berjalan sejak 2026-11-26; keputusan O1–O7 yang belum ditutup wajib diselesaikan sebelum produksi. |
| **Tanggal** | 2026-11-25 |
| **Pemilik Dokumen** | Pemilik Proyek MATA SIDIK |
| **Business Owner** | Dinas Kesehatan Kabupaten Sumbawa Barat |
| **Penyusun** | Tim teknis MATA SIDIK |
| **Approver** | Kepala Dinas, Kepala Bidang/Sekretaris, Admin MATA SIDIK, Tech Lead |
| **Mengacu pada** | `docs/rules.md`, `README.md`, `docs/01`–`docs/06`, `docs/schema.md`, `docs/implementation.md`, `assets/diagrams/README.md` |
| **Sumber data utama** | `Proses Bisnis Mata Sidik.xlsx`, `template-upload-contoh.xlsx`, `draft-laporan-dinamis/`, kode `backend/` dan `frontend/` |
| **Lokasi** | `docs/final-plan-by-template.md` (sesuai `docs/rules.md` §3) |
| **Sifat** | Dokumen ini adalah acuan requirement. Aturan teknis yang mengikat tetap `docs/rules.md`; jika terjadi konflik, berhenti dan minta keputusan manusia. |

### 0.1 Cara membaca dokumen

| Istilah | Arti |
| --- | --- |
| **Wajib (P0)** | Harus ada sebelum go-live; tanpa ini produk tidak memenuhi tujuan bisnis. |
| **Penting (P1)** | Harus ada untuk produksi stabil; dapat menyusul setelah alur inti terbukti. |
| **Opsional (P2)** | Peningkatan; tidak menghambat go-live. |
| **Fakta** | Terverifikasi dari file/kode/data; sumber dicantumkan. |
| **Asumsi** | Belum terverifikasi; wajib dikonfirmasi. |
| **Rekomendasi** | Usulan, bukan keputusan. |
| **Belum diketahui** | Tidak ada sumber; masuk §17.2. |

## 1. Ringkasan Eksekutif

### 1.1 Ringkasan rencana

MATA SIDIK akan menjadi **satu aplikasi inti** untuk pengelolaan data kesehatan Dinas Kesehatan Kabupaten Sumbawa Barat. `draft-laporan-dinamis` tidak dijalankan sebagai aplikasi kedua; fitur laporan, detail, dan visualisasinya diangkat ke aplikasi inti. `template-upload-contoh.xlsx` menjadi kontrak template upload final, dengan penyesuaian teknis ke template upload final.

| Aspek | Ringkasan |
| --- | --- |
| **Masalah** | Rekap manual, data tersebar, template belum sesuai parser, master indikator belum lengkap, dan draft laporan masih FE-only. |
| **Solusi** | Satu aplikasi inti: master data, upload/preview, approval berjenjang, kalkulasi IKU, dashboard/laporan/visualisasi, audit, dan produksi terkelola. |
| **Unit data** | Satu file = satu tahun = satu submission; file boleh memuat banyak bulan dan banyak desa; beberapa file per tahun diperbolehkan, masing-masing punya approval. |
| **Preview** | Preview di browser, belum menyimpan data. Saat Simpan, backend validasi ulang; valid → simpan dan langsung antrean approval; invalid → error per baris. |
| **Agregasi** | Grup data induk per IKU per tahun; detail bulan/kecamatan/desa; total tahunan = gabungan semua submission final; filter bulan/triwulan/tahun. |
| **Data quality** | Overlap IKU + bulan + desa/kecamatan ditolak; IKU berbeda pada bulan/desa yang sama diperbolehkan. |
| **Produksi** | PostgreSQL 16, Docker Compose, MFA/CSRF, audit hash chain, backup/restore, observability, CI. |

### 1.2 Ringkasan keputusan bisnis yang sudah dikunci

| # | Keputusan | Dampak utama |
| --- | --- | --- |
| D1 | `kode_iku` = `kode_indikator`; IKU induk tetap label | Tidak ada kolom `KODE_IKU`; parser menurunkan label dari master |
| D2 | Template upload bulanan `MM/YYYY`; tahunan lewat form; TW/S dihapus | Template upload final; `_REF_PERIODE` 12 bulan |
| D3 | Satu file = satu tahun = satu submission; banyak file per tahun | Setiap file punya approval sendiri |
| D4 | Nama indikator sama digabung; 57 → 54; detail desa/kecamatan | Alias `SRC-*`; indikator utama sheet 2 |
| D5 | Kategori kosong memakai inferensi draft | Ditandai `inferred`; review Admin |
| D6 | Upload hanya desa/kecamatan; PKM/KAB ditolak | Data kabupaten lewat form |
| D7 | Grup data induk per IKU/tahun; detail bulan/desa | `SUBMISSION_IKU_GROUP`; filter bulan/triwulan/tahun |
| D8 | Total tahunan = gabungan semua final; overlap ditolak | Kunci IKU+bulan+desa/kecamatan; IKU berbeda boleh |
| D9 | Preview browser-only ExcelJS; belum menyimpan | Tidak ada DB write; commit mengirim file |
| D10 | Simpan revalidasi BE; valid → simpan + `APPROVE_PKM`; invalid → error | All-or-nothing; langsung antrean approval |
| D11 | Status 3-state configurable; default 100/80 | Threshold per indikator/label |
| D12 | Input tahunan Dinas/Admin | Form UHH/kabupaten |
| D13 | Visualisasi memakai shadcn-svelte Chart (LayerChart) | Pembaruan 2026-11-26; menggantikan keputusan SVG core |
| D14 | Approval per file/submission; tidak ada batch approval | Banyak submission per tahun |
| D15 | Parser preview ExcelJS; server Go otoritatif | Parity test wajib |

### 1.3 Status kesiapan

| Area | Status (2026-11-26) | Keterangan |
| --- | --- | --- |
| Kontrak template | **Siap** | Template upload final 16 kolom, `MM/YYYY`, scope desa/kecamatan, versi `2026-11-26-final`; generator `assets/templates/bnba/gen_upload_final.py` |
| Parser/upload | **Siap** | Parser `internal/ingest`, preview browser ExcelJS, hash pratinjau, commit all-or-nothing, grup IKU/tahun, overlap check; golden/parity test masih perlu diperluas |
| Master data | **Siap staging** | 54 indikator kanonik + 114 alias `SRC-*` via `make import-master`; publikasi master produksi dan kelengkapan PJ/frekuensi masih terbuka |
| Workflow | **Siap inti** | Upload valid langsung `APPROVE_PKM`; approval per file dan final lock sudah ada |
| Kalkulasi | **Siap sebagian** | Rasio/count/scalar, grup IKU/tahun, total tahunan gabungan, overlay capaian tahunan; polaritas/basis target lanjutan masih perlu UAT |
| Laporan/visualisasi | **Siap dasar** | `/laporan` (matriks + ekspor) dan `/visualisasi` (shadcn-svelte Chart/LayerChart) memakai API final |
| Produksi | **Belum siap** | PostgreSQL, MFA/CSRF, backup, observability, CI, Docker belum ada |

## 2. Latar Belakang dan Masalah Bisnis

### 2.1 Kondisi saat ini

| Area | Kondisi | Dampak |
| --- | --- | --- |
| Pengumpulan data | Puskesmas mengirim data melalui file Excel/BNBA dan rekap manual | Rawan salah rekap, duplikasi, dan keterlambatan |
| Template | `template-upload-contoh.xlsx` 16 kolom, 8 sheet, 57 baris referensi | Parser inti belum membaca format ini |
| Master indikator | Core baru memiliki 12 indikator; template memiliki 57 baris/54 nama unik | Sebagian besar baris akan `UNKNOWN_INDICATOR` |
| Wilayah | `_REF_WILAYAH` hanya 4 baris; master core hanya 2 kecamatan/2 desa contoh | Drill-down desa/kecamatan belum bisa |
| Laporan | Draft laporan dinamis sudah kuat secara UX, tetapi FE-only dan in-memory | Tidak bisa menjadi sumber kebenaran |
| Approval | Workflow inti sudah ada, tetapi belum menerima upload tahunan multi-bulan | Alur data final belum lengkap |
| Produksi | Pilot SQLite, auth belum MFA/CSRF, audit belum hash chain, belum ada backup/observability/CI | Belum memenuhi standar produksi |

### 2.2 Masalah yang harus diselesaikan

| # | Masalah | Dampak bisnis | Arah solusi |
| --- | --- | --- | --- |
| M1 | Template final belum menjadi kontrak aplikasi | Upload gagal; data tidak masuk | Template upload final + parser/classifier baru |
| M2 | Data tersebar dan tidak seragam | Rekap manual; angka berbeda antar unit | Satu master, satu template, satu alur |
| M3 | Tidak ada preview sebelum simpan | Data salah langsung masuk DB | Preview browser + validasi ulang saat Simpan |
| M4 | Approval tidak per file/tahun | Data tidak jelas statusnya | Satu submission per file; approval per submission |
| M5 | Agregasi IKU tidak konsisten | Rata-rata persentase menyesatkan | `RATIO_OF_SUMS`; grup IKU/tahun; detail bulan/desa |
| M6 | Overlap data antar file | Double counting | Tolak overlap IKU+bulan+desa/kecamatan |
| M7 | Laporan/visualisasi belum ada di core | Pimpinan tidak mendapat informasi cepat | Angkat fitur draft ke core |
| M8 | Belum siap produksi | Risiko keamanan, kehilangan data, downtime | PostgreSQL, MFA, audit, backup, observability, CI |

## 3. Tujuan dan Sasaran

### 3.1 Tujuan bisnis

| # | Tujuan | Ukuran keberhasilan |
| --- | --- | --- |
| T1 | Menyediakan satu sumber data kesehatan yang terstandar | Semua submission final dapat ditelusuri ke file dan baris |
| T2 | Mempercepat pelaporan dan mengurangi rekap manual | Laporan/dashboard terbentuk dari data final, bukan input ulang |
| T3 | Memastikan data diperiksa dan disetujui | Tidak ada data final tanpa approval; return wajib catatan |
| T4 | Menyajikan capaian IKU/SPM yang benar | Rasio memakai `Σnum/Σden`; count memakai `Σnilai`; tidak ada rata-rata persentase untuk IKU induk |
| T5 | Menjaga kualitas data lintas file | Overlap ditolak; baris invalid masuk karantina |
| T6 | Menyediakan audit dan keamanan | Setiap transisi tercatat; akses sesuai role/scope |
| T7 | Menyiapkan produksi | PostgreSQL, backup/restore, observability, CI, MFA/CSRF lulus |

### 3.2 Sasaran fungsional

1. Operator dapat mengunggah template, melihat preview lengkap, lalu menyimpan.
2. Sistem memvalidasi ulang dan menyimpan submission tahunan; submission langsung masuk antrean approval.
3. Approver dapat menyetujui/mengembalikan per submission dengan catatan.
4. Data final dapat difilter per bulan/triwulan/tahun, per IKU, per desa/kecamatan.
5. Pimpinan dapat melihat dashboard, laporan, dan visualisasi yang dapat ditelusuri.
6. Admin dapat mengelola master, user, faskes, kategori, target, dan konfigurasi status.
7. Auditor/pimpinan dapat melihat jejak audit.

## 4. Ruang Lingkup

### 4.1 In scope

| # | Area | Cakupan |
| --- | --- | --- |
| S1 | Master data | Indikator, IKU/label, kategori, target, wilayah, faskes, desa, periode, mapping desa–faskes |
| S2 | Template | Template upload final, referensi, versi/checksum, generator server |
| S3 | Upload/preview | Preview browser, validasi, grup IKU/tahun, simpan all-or-nothing |
| S4 | Workflow | Approval Puskesmas, verifikasi Dinas, validasi Kabid/Sekretaris, final lock, return, special change |
| S5 | Kalkulasi | Rasio/count/scalar, target, polaritas, status 3-state configurable, rollup IKU, provenance |
| S6 | Laporan | Laporan periode/tahunan, matriks, detail, export CSV/XLSX/PDF |
| S7 | Visualisasi | Multi-bar, perbandingan wilayah/indikator, chart shadcn-svelte/LayerChart |
| S8 | Input tahunan | Form UHH/indikator kabupaten oleh Dinas/Admin |
| S9 | Audit & admin | Audit hash chain, user/faskes/role, profil, akses |
| S10 | Produksi | PostgreSQL 16, Docker Compose, backup/restore, observability, CI |

### 4.2 Out of scope

| # | Di luar cakupan | Alasan |
| --- | --- | --- |
| O1 | Upload TW/S dan tahunan lewat template | TW/S dihapus; tahunan lewat form |
| O2 | Upload scope puskesmas/kabupaten | Upload hanya desa/kecamatan; kabupaten lewat form |
| O3 | Data individu/PII di BNBA | Kebijakan PII belum diputuskan |
| O4 | Integrasi SIKN/eksternal | Belum ada spesifikasi |
| O5 | Peta choropleth | Prioritas lanjut; butuh GeoJSON |
| O6 | Redis, object storage, APM | Dilarang `docs/rules.md` |
| O7 | Aplikasi mobile native | Web responsive cukup |
| O8 | Kategori dashboard ke-9 | Belum diputuskan Dinas |
| O9 | SLA/retensi final | Belum diputuskan Dinas |

### 4.3 Batas integrasi dengan `draft-laporan-dinamis`

- Draft adalah sumber **fitur/visualisasi**, bukan sumber kebenaran data.
- Komponen laporan/visualisasi/detail diangkat ke aplikasi inti.
- State in-memory, parser client-only, dan target edit sesi tidak diangkat sebagai otoritas.
- Preview browser tetap diizinkan; commit dan kalkulasi resmi dilakukan server.

## 5. Stakeholder, Peran, dan Tanggung Jawab

### 5.1 Stakeholder

| Stakeholder | Kepentingan | Peran dalam BRD |
| --- | --- | --- |
| Kepala Dinas/Pimpinan | Informasi strategis, arahan, tindak lanjut | Approver BRD, pengguna dashboard |
| Kabid/Sekretaris | Validasi final, faktor, TL | Approver BRD, validator data |
| Verifikator Dinas | Pemeriksaan kelengkapan | Verifikator data |
| Puskesmas Approver | Persetujuan tingkat Puskesmas | Approver data |
| Operator/PJ Puskesmas | Input dan pengajuan data | Pengguna utama upload |
| Admin MATA SIDIK | Master, user, konfigurasi | Pengelola sistem |
| Tim teknis | Implementasi, operasi, keamanan | Pelaksana |
| Dinas/Unit terkait | Pemilik indikator dan target | Sumber keputusan bisnis |

### 5.2 Peran sistem

| Role | Nama tampilan | Scope | Tanggung jawab utama |
| --- | --- | --- | --- |
| `pkm_operator` | Operator Puskesmas | Faskes sendiri | Upload, preview, simpan, pengajuan IKU |
| `pkm_pj` | PJ Program | Faskes sendiri | Upload sesuai PJ indikator |
| `pkm_approver` | Puskesmas Approver | Faskes sendiri | Approve/return submission dan pengajuan IKU |
| `dinas_verifier` | Verifikator Dinas | Bidang | Verifikasi/return |
| `kabid` | Kepala Bidang | Bidang | Validasi final/return, faktor |
| `sekretaris` | Sekretaris Dinas | Dinas | Validasi final/return, faktor |
| `pimpinan` | Pimpinan | Semua | Dashboard, arahan, TL, audit |
| `admin` | Admin | Semua | Master, user, konfigurasi, bantuan |

### 5.3 RACI ringkas

| Aktivitas | Operator/PJ | Puskesmas Approver | Verifikator Dinas | Kabid/Sekretaris | Pimpinan | Admin |
| --- | --- | --- | --- | --- | --- | --- |
| Upload/preview/simpan | R | I | I | I | I | C |
| Approval Puskesmas | I | A/R | I | I | I | C |
| Verifikasi Dinas | I | I | A/R | I | I | C |
| Validasi final | I | I | C | A/R | I | C |
| Faktor & TL | I | I | C | R | A | C |
| Dashboard/laporan | R | R | R | R | A | R |
| Master data | I | I | C | C | I | A/R |
| Audit | I | I | I | I | R | A |

## 6. Definisi dan Glosarium

| Istilah | Definisi |
| --- | --- |
| **IKU** | Indikator Kinerja Utama; label dan node perhitungan. |
| **IKU leaf** | IKU paling bawah/direct-input yang boleh menerima upload. |
| **IKU induk** | IKU rollup yang dihitung dari komponen eksplisit; tidak menerima upload. |
| **IKK** | Indikator Kinerja Kunci. |
| **SPM** | Standar Pelayanan Minimal. |
| **RIBK** | Rencana Induk Bidang Kesehatan. |
| **BNBA** | Berkas data yang diunggah Puskesmas untuk input agregat. |
| **Submission** | Satu file upload yang menjadi satu pengajuan dan satu alur approval. |
| **Preview** | Tampilan hasil baca/validasi/agregasi di browser; belum disimpan. |
| **Commit/Simpan** | Proses kirim file ke server, validasi ulang, dan simpan ke database. |
| **Grup data induk** | Total per IKU per tahun untuk satu submission; detail bulan/desa tetap ada. |
| **Overlap** | IKU + bulan + desa/kecamatan yang sudah final di submission lain. |
| **RATIO_OF_SUMS** | `Σ numerator / Σ denominator`; bukan rata-rata persentase. |
| **PARTIAL** | Sebagian komponen belum lengkap; bukan nol. |
| **NO_DATA** | Belum ada data; bukan nol. |
| **STALE** | Data berubah, kalkulasi belum selesai. |
| **Special change** | Perubahan pasca-final dengan alasan + dual approval + audit. |

## 7. Business Requirements

| ID | Requirement | Prioritas | Ukuran keberhasilan | Sumber |
| --- | --- | --- | --- | --- |
| BR-01 | MATA SIDIK menjadi satu sumber data kesehatan yang terstandar dan dapat ditelusuri | Wajib | Setiap angka dashboard dapat ditelusuri sampai file/baris | `docs/rules.md` §1, §8 |
| BR-02 | Puskesmas dapat mengunggah data dengan template final dan sistem mengklasifikasikan secara deterministik | Wajib | Tidak ada baris masuk tanpa status; baris ragu masuk karantina | `docs/rules.md` §5 |
| BR-03 | Pengguna dapat melihat preview lengkap sebelum data disimpan | Wajib | Preview browser menampilkan semua baris, grup, error, dan chart | Keputusan D9–D10 |
| BR-04 | Setiap file/submission menjalani approval berjenjang; final terkunci | Wajib | Tidak ada auto-approve; return wajib catatan; final tidak bisa diubah langsung | `docs/rules.md` §6 |
| BR-05 | Nilai IKU dihitung benar berdasarkan tipe nilai dan target resmi | Wajib | Rasio `Σnum/Σden`; count `Σnilai`; tidak ada rata-rata persentase | `docs/rules.md` §7 |
| BR-06 | Pimpinan dan Dinas dapat memfilter laporan/visualisasi per bulan, triwulan, tahun, IKU, desa/kecamatan | Wajib | Filter tersedia dan hasil konsisten dengan data final | Keputusan D7–D8 |
| BR-07 | Data lintas file tidak boleh double count | Wajib | Overlap IKU+bulan+desa/kecamatan ditolak | Keputusan D8 |
| BR-08 | Master data indikator/label/kategori/PJ/target dikelola dan berversi | Wajib | 54 indikator terkurasi; tidak ada hard delete | `docs/rules.md` §9 |
| BR-09 | Akses, audit, dan keamanan data sesuai peran | Wajib | RBAC/scope; audit hash chain; MFA approver/admin | `docs/rules.md` §10 |
| BR-10 | Aplikasi siap produksi | Wajib | PostgreSQL, backup/restore, observability, CI, UAT lulus | `docs/rules.md` §4, §13 |

## 8. Functional Requirements

### 8.1 Master Data

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-MST-01 | Sistem menyimpan 54 indikator kanonik hasil konsolidasi 57 baris sumber | Wajib | 57 baris terpetakan; 54 indikator aktif; alias `SRC-*` tersimpan |
| FR-MST-02 | Kode master existing `IND-001`–`IND-012` dipertahankan | Wajib | Tidak ada renumber; alias dipetakan |
| FR-MST-03 | Setiap indikator memiliki kategori/label, frekuensi, dimensi, polaritas, PJ bidang/timker | Wajib | Tidak ada indikator publish tanpa field wajib |
| FR-MST-04 | Target capaian dan target layanan disimpan terpisah | Wajib | `target_tahunan` dan `target_layanan_tahunan` dapat diisi terpisah |
| FR-MST-05 | Master wilayah berisi desa/kecamatan/kabupaten dan mapping desa→puskesmas | Wajib | Drill-down desa/kecamatan berfungsi |
| FR-MST-06 | Master periode mendukung bulanan dan tahunan | Wajib | Kode internal `YYYY-MM`/`YYYY`; template upload bulanan |
| FR-MST-07 | Perubahan master memakai versi/soft delete dan audit | Wajib | Tidak ada hard delete; histori tetap |

### 8.2 Template

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-TPL-01 | Template upload final memakai 16 kolom `DATA` | Wajib | Header sesuai kontrak; kolom tambahan ditolak |
| FR-TPL-02 | `PERIODE` upload memakai `MM/YYYY`; tahunan lewat form | Wajib | `10/2026` diterima; TW/S dan baris tahunan ditolak |
| FR-TPL-03 | `_REF_IKU`, `_REF_WILAYAH`, `_REF_KATEGORI`, `_REF_SATUAN`, `_REF_PERIODE` lengkap | Wajib | Dropdown valid; tidak ada referensi kosong |
| FR-TPL-04 | Template memiliki versi/checksum | Wajib | Upload memvalidasi versi; versi salah ditolak |
| FR-TPL-05 | Template dapat digenerate server per role/faskes/tahun | Penting | File yang diunduh hanya memuat indikator/scope yang berhak |
| FR-TPL-06 | Template dilindungi dari perubahan header/formula | Penting | Proteksi sheet; server tetap validasi ulang |

### 8.3 Upload, Preview, dan Commit

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-UPL-01 | Preview dijalankan di browser tanpa menulis DB | Wajib | Tidak ada `SUBMISSION`/`SUBMISSION_ROW` saat preview |
| FR-UPL-02 | Preview menampilkan seluruh baris, error/warning, grup, dan chart | Wajib | Semua baris dapat dilihat; bukan hanya 12 baris |
| FR-UPL-03 | Preview mengelompokkan per IKU/tahun dan detail bulan/kecamatan/desa | Wajib | Grup dan detail dapat dibuka |
| FR-UPL-04 | Preview dapat difilter per bulan/triwulan/tahun | Wajib | Filter mengubah tampilan, bukan data |
| FR-UPL-05 | Simpan mengirim file + `preview_hash` | Wajib | Hash berbeda → `409 PREVIEW_MISMATCH` |
| FR-UPL-06 | Backend memvalidasi ulang seluruh file; all-or-nothing | Wajib | Invalid → `422`; tidak ada partial save |
| FR-UPL-07 | Error per baris/periode ditampilkan di FE | Wajib | User dapat mengoreksi dan mencoba lagi |
| FR-UPL-08 | Satu file = satu submission tahunan; banyak file per tahun | Wajib | Setiap file punya approval sendiri |
| FR-UPL-09 | Valid → simpan dan langsung masuk `APPROVE_PKM` | Wajib | Tidak ada draf; tidak ada auto-approve |
| FR-UPL-10 | Approval nonaktif sampai worker selesai | Wajib | Antrean menampilkan “sedang diproses” |
| FR-UPL-11 | Overlap IKU+bulan+desa/kecamatan ditolak | Wajib | `409 CONFLICT`; IKU berbeda boleh |
| FR-UPL-12 | File wajib satu tahun aktif | Wajib | Baris beda tahun ditolak |

### 8.4 Approval Workflow

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-WKF-01 | Alur upload: `APPROVE_PKM → VERIFY_DINAS → VALIDATE_KABID → FINAL`; `DRAFT_PKM` tetap untuk input manual/revisi | Wajib | Setiap tahap punya aktor dan status |
| FR-WKF-02 | Return wajib catatan; final wajib catatan penerimaan | Wajib | Tidak bisa return/final tanpa catatan |
| FR-WKF-03 | Tidak ada self-approval | Wajib | Uploader tidak bisa menyetujui submission sendiri |
| FR-WKF-04 | Final mengunci data dan memicu kalkulasi | Wajib | Perubahan final hanya lewat special change |
| FR-WKF-05 | Special change wajib alasan + dual approval + audit | Wajib | Tidak ada perubahan final langsung |
| FR-WKF-06 | Setiap transisi menulis audit | Wajib | Aktor, waktu, aksi, catatan, diff, versi |
| FR-WKF-07 | Approval per submission/file, bukan batch | Wajib | Dua file dalam satu tahun bisa berbeda status |
| FR-WKF-08 | Workflow version di-pin per submission | Penting | Perubahan workflow tidak mengubah in-flight |

### 8.5 Kalkulasi dan Provenance

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-CAL-01 | Rasio memakai `Σnum/Σden`; count `Σnilai`; scalar sesuai master | Wajib | Contoh 90/95/100/92,39 lulus |
| FR-CAL-02 | Target bulanan/tahunan dan target layanan dipisah | Wajib | Cakupan persen tidak memakai target 1/12 |
| FR-CAL-03 | Polaritas higher/lower didukung | Wajib | Target 0 lower-better benar |
| FR-CAL-04 | Status 3-state configurable; default 100/80 | Wajib | Threshold dapat diubah dan konsisten di tabel/chart |
| FR-CAL-05 | IKU induk memakai `RATIO_OF_SUMS`/`SUM` dari komponen eksplisit | Wajib | Bukan rata-rata persentase |
| FR-CAL-06 | Status `COMPLETE/PARTIAL/NO_DATA/STALE` | Wajib | Komponen hilang = PARTIAL, bukan nol |
| FR-CAL-07 | Total tahunan = gabungan semua submission final | Wajib | Filter bulan/triwulan/tahun konsisten |
| FR-CAL-08 | Setiap nilai menyimpan provenance | Wajib | `calculation_run_id`, `source_hash`, `data_version` |
| FR-CAL-09 | Grup IKU/tahun adalah materialisasi; kalkulasi memakai baris sekali | Wajib | Tidak ada double counting |

### 8.6 Dashboard dan Laporan

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-RPT-01 | Dashboard SPM/IKU menampilkan Target, Capaian, Status, Tren | Wajib | Setiap kartu/baris punya status dan sumber |
| FR-RPT-02 | Filter: periode, kategori, IKU/label, faskes, wilayah, status | Wajib | Filter bekerja sesuai scope role |
| FR-RPT-03 | Laporan periode dan tahunan | Wajib | Dapat difilter bulan/triwulan/tahun |
| FR-RPT-04 | Matriks 12 bulan + triwulan | Wajib | Bulan kosong tampil `—`, bukan 0 |
| FR-RPT-05 | Detail/drill-down sampai file/baris | Wajib | Trace lengkap |
| FR-RPT-06 | Export CSV/XLSX/PDF | Penting | File sesuai filter; status/satuan ikut |
| FR-RPT-07 | Tidak menampilkan angka tanpa provenance | Wajib | `NO_DATA`/`PARTIAL`/`STALE` terlihat |

### 8.7 Visualisasi

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-VIS-01 | Multi-bar perbandingan wilayah/indikator | Wajib | Chart tampil dan dapat dibaca |
| FR-VIS-02 | Dimensi puskesmas/kecamatan/desa | Wajib | Pilihan dimensi mengubah series |
| FR-VIS-03 | Mode semua indikator dan satu indikator | Wajib | Ringkasan/trend sesuai mode |
| FR-VIS-04 | Tabel perbandingan indikator × wilayah | Wajib | Sel kosong `—`, bukan 0 |
| FR-VIS-05 | Rata-rata lintas indikator hanya indikatif | Wajib | Tidak dipakai untuk IKU induk |
| FR-VIS-06 | Chart memakai shadcn-svelte Chart/LayerChart | Wajib | Semua chart memakai Chart.Container + LayerChart |
| FR-VIS-07 | Aksesibilitas: label, legend, tooltip, kontras | Penting | Tidak hanya mengandalkan warna |

### 8.8 Input Tahunan

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-ANN-01 | Form input tahunan untuk UHH/indikator kabupaten | Wajib | Hanya Dinas/Admin |
| FR-ANN-02 | Input tahunan masuk workflow/audit | Wajib | Tidak disimpan hanya di UI |
| FR-ANN-03 | Satu nilai per indikator/tahun | Wajib | Duplikat ditolak/diganti dengan audit |
| FR-ANN-04 | Tidak masuk template upload desa/kecamatan | Wajib | Template upload menolak baris tahunan |

### 8.9 Audit, Admin, dan Akses

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| FR-AUD-01 | Audit mencatat aktor, waktu, aksi, catatan, diff, versi | Wajib | Setiap transisi punya audit |
| FR-AUD-02 | Audit append-only + hash chain di produksi | Wajib | Tidak ada update/delete audit |
| FR-AUD-03 | Admin mengelola user, faskes, jabatan, role/scope | Wajib | Perubahan tercatat |
| FR-AUD-04 | Pengguna dapat ubah nama/password sendiri | Penting | Password lama diverifikasi; sesi dicabut |
| FR-AUD-05 | Satu sumber aturan akses untuk sidebar/route/aksi | Wajib | UI dan API konsisten |
| FR-AUD-06 | Label UI bersih dari istilah teknis | Wajib | Tidak ada istilah terlarang `docs/rules.md` §10.4 |

## 9. Business Rules

| ID | Aturan | Konsekuensi |
| --- | --- | --- |
| BR-RULE-01 | `kode_iku` = `kode_indikator` untuk upload; label IKU dari master | Tidak ada kolom kode IKU terpisah; IKU induk tetap label |
| BR-RULE-02 | Template upload bulanan `MM/YYYY`; tahunan lewat form | TW/S/tahunan di template ditolak |
| BR-RULE-03 | Satu file = satu tahun = satu submission; banyak file per tahun boleh | Setiap file punya approval sendiri |
| BR-RULE-04 | Upload hanya desa/kecamatan; PKM/KAB ditolak | Data kabupaten lewat form Dinas/Admin |
| BR-RULE-05 | Grup data induk per IKU/tahun; detail bulan/kecamatan/desa | Total grup + detail dapat ditelusuri |
| BR-RULE-06 | Rasio `Σnum/Σden`; count `Σnilai`; scalar sesuai master | Tidak ada rata-rata persentase untuk IKU |
| BR-RULE-07 | Total tahunan = gabungan semua submission final | Bukan total satu submission |
| BR-RULE-08 | Overlap IKU+bulan+desa/kecamatan final ditolak; IKU berbeda boleh | Mencegah double counting |
| BR-RULE-09 | Satu IKU/bulan hanya satu grain (desa atau kecamatan) | Mencegah campuran level |
| BR-RULE-10 | Target resmi dari master, bukan file | File hanya warning `TARGET_MISMATCH` |
| BR-RULE-11 | Blank ≠ 0; `NO_DATA` bukan nol | Status dan angka tidak menyesatkan |
| BR-RULE-12 | Status 3-state configurable; default 100/80 | Dapat diubah Admin dengan audit |
| BR-RULE-13 | Final terkunci; perubahan lewat special change | Alasan + dual approval + audit |
| BR-RULE-14 | Tidak ada auto-approve | SLA lewat tetap hanya reminder |
| BR-RULE-15 | Kategori kosong memakai inferensi draft, ditandai `inferred` | Admin dapat mengoreksi |
| BR-RULE-16 | 57 baris sumber → 54 indikator; alias `SRC-*` | Tidak ada renumber `IND-001`–`IND-012` |
| BR-RULE-17 | Preview tidak menulis DB; commit all-or-nothing | Tidak ada data setengah jadi |
| BR-RULE-18 | File hanya diakses lewat API dengan auth/scope | Tidak ada static file |

## 10. Data Requirements

### 10.1 Kontrak template upload final

| Kolom | Header | Otoritas | Aturan |
| --- | --- | --- | --- |
| A | `NO` | File | Abaikan |
| B | `INDIKATOR` | File | Kode dalam `[...]`; fallback nama unik |
| C | `KATEGORI` | Master | Hint; kategori resmi dari label |
| D | `KODE_INDIKATOR` | File/master | Cocokkan alias; konflik `MISMATCH` |
| E | `TAHUN` | File | Harus sama dengan tahun aktif |
| F | `PERIODE` | File | `MM/YYYY`; TW/S/tahunan ditolak |
| G | `KODE_WILAYAH` | Master | `DESA`/`KECAMATAN`; PKM/KAB ditolak |
| H | `PUSKESMAS` | Master | Verifikasi, bukan kunci |
| I | `KECAMATAN` | Master | Verifikasi, bukan kunci |
| J | `DESA` | Master | Verifikasi, bukan kunci |
| K | `TIPE_NILAI` | Master | File hanya hint; master menang |
| L | `NUMERATOR` | File | Wajib `RATIO`; ≥0 |
| M | `DENOMINATOR` | File | Wajib >0 `RATIO`; ≥0 |
| N | `NILAI` | File | Wajib `COUNT`/`SCALAR`; `RATIO` dihitung ulang |
| O | `SATUAN` | Master | Normalisasi alias; beda warning |
| P | `TARGET_TAHUNAN` | Master | File hanya warning; target resmi master |

### 10.2 Master data

| Data | Target | Catatan |
| --- | --- | --- |
| Indikator | 54 kanonik | 57 baris sumber; duplikat digabung |
| Kode existing | `IND-001`–`IND-012` | Dipertahankan; jangan renumber |
| Alias | `SRC-005`–`SRC-061` | Untuk kompatibilitas template |
| Kategori | 8 kategori | IKU, IKK, SPM, RIBK, Program, Kegiatan, Sub Kegiatan, Bidang/Timker |
| Label | Many-to-many | Satu indikator bisa banyak label; nilai tetap satu |
| Target | Capaian + layanan | Terpisah; target contoh tidak dipakai |
| Wilayah | Desa/kecamatan/kabupaten | Lengkap; mapping desa→faskes |
| Faskes | Puskesmas/UPTD | Untuk scope dan pengunggah |
| Periode | Bulanan + tahunan | Internal `YYYY-MM`/`YYYY` |

**Normalisasi label draft:** `SASARAN` → `IKU`, `SUBKEGIATAN` → `SUB_KEGIATAN`, `BIDANG` → `BIDANG_TIMKER` (OWNER). `PROGRAM` dan `KEGIATAN` tetap. Kategori `BIDANG_TIMKER` adalah dimensi owner, bukan label taksonomi.

### 10.3 Model data target (usulan, perlu persetujuan)

| Tabel | Perubahan | Fungsi |
| --- | --- | --- |
| `template_version` | baru | Versi/checksum template |
| `submission` | `periode_id` tahunan, `template_version_id`, `preview_hash` | Satu file = satu submission tahunan |
| `submission_iku_group` | baru | Total per IKU/tahun; detail bulan/desa di baris |
| `submission_row` | `iku_group_id`, `periode_id` bulanan, provenance sel | Detail baris bulan/desa |
| `indicator_value` | `iku_group_id`, `periode_id` bulanan, `faskes_domisili_id` | Nilai dasar per baris/bulan |
| `iku_value` | `period_type` (bulanan/triwulan/tahunan) | Nilai materialized untuk filter |
| `indikator_alias` | baru | `SRC-*` → `IND-*` |
| `indikator` | `basis_target`, `polaritas`, `agregasi`, `metode_input`, `level_wilayah`, threshold | Metadata kalkulasi/status |
| `target` | `basis_target`, `satuan_target`, `target_mode`, target layanan | Target capaian vs layanan |
| `audit_log` | `prev_hash`, `hash`, `actor_role`, `ip`, `user_agent` | Audit hash chain |
| `report_run` | baru | Snapshot export |

### 10.4 Traceability

`SUBMISSION_IKU_GROUP → SUBMISSION_ROW (bulan/desa) → INDICATOR_VALUE → SUBMISSION_REVISION → SUBMISSION → FILE_OBJECT`.

Setiap baris dashboard/laporan membawa `iku_value_id`, `indicator_value_id`, `source_hash`, `data_version`, dan `calculation_run_id`.

### 10.5 Data quality rules

| Aturan | Aksi |
| --- | --- |
| Blank vs `0` | Blank = belum ada data; `0` = nol dilaporkan |
| Duplikat dalam file | Tolak (`DUPLICATE`) |
| Overlap antar submission | Tolak (`CONFLICT`) |
| Scope di luar kewenangan | Tolak (`SCOPE_DENIED`) |
| Tahun tidak sesuai | Tolak seluruh file |
| Target/tipe/satuan beda master | Warning; master menang |
| Baris total/subtotal | Tolak |
| PII | Tolak/karantina sampai keputusan Dinas |

## 11. Matriks Hak Akses

| Aksi | Operator/PJ | Puskesmas Approver | Verifikator Dinas | Kabid/Sekretaris | Pimpinan | Admin |
| --- | --- | --- | --- | --- | --- | --- |
| Upload/preview/simpan | ✅ faskes sendiri | ❌ | ❌ | ❌ | ❌ | ✅ bantuan |
| Approve/return Puskesmas | ❌ | ✅ faskes sendiri | ❌ | ❌ | ❌ | ❌ |
| Verifikasi/return Dinas | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ bantuan |
| Validasi final/return | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ bantuan |
| Ubah final (special change) | ❌ | ❌ | ❌ | ✅ terbatas | ❌ | ✅ dual approval |
| Input tahunan | ❌ | ❌ | ✅ | ✅ | ❌ | ✅ |
| Lihat dashboard | faskes sendiri | faskes sendiri | bidang | bidang | semua | semua |
| Faktor & TL | ❌ | ❌ | ❌ | ✅ | ✅ arahan | ✅ |
| Master data | ❌ | ❌ | lihat | lihat + target | ❌ | ✅ |
| Ajukan IKU | ✅ operator | ❌ | ❌ | ❌ | ❌ | ❌ |
| Approve IKU Puskesmas | ❌ | ✅ faskes sendiri | ❌ | ❌ | ❌ | ❌ |
| Publikasi IKU | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| Audit | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |

## 12. Non-Functional Requirements

| ID | Requirement | Prioritas | Acceptance |
| --- | --- | --- | --- |
| NFR-01 | Preview 10.000 baris selesai dalam waktu wajar di browser | Penting | Uji performa; target awal < 10 detik; perlu validasi |
| NFR-02 | Dashboard p95 responsif | Penting | Uji beban; target awal < 3 detik; perlu validasi |
| NFR-03 | Auth PASETO + refresh rotasi + MFA approver/admin | Wajib | Uji keamanan lulus |
| NFR-04 | CSRF, rate limit, lockout, revoke sesi | Wajib | Uji keamanan lulus |
| NFR-05 | Audit append-only + hash chain | Wajib | Uji tamper |
| NFR-06 | Backup harian DB+file; restore diuji | Wajib | Restore drill lulus |
| NFR-07 | Observability: JSON log, request ID, metrics, health/ready | Wajib | Dashboard metrik |
| NFR-08 | Docker Compose api/worker/postgres/reverse proxy | Wajib | Deploy bersih |
| NFR-09 | PostgreSQL 16; migrasi dari SQLite diuji | Wajib | Migrasi dan rollback lulus |
| NFR-10 | UI responsif, aksesibel, label Indonesia | Penting | Uji mobile/desktop; tidak ada istilah teknis |
| NFR-11 | Kode mengikuti repository pattern; tes memadai | Penting | `go test`, `npm check`, e2e |
| NFR-12 | PII/retensi mengikuti keputusan Dinas | Wajib | Sign-off sebelum go-live |

## 13. Use Case Utama

### UC-01 — Operator upload, preview, dan simpan

| Elemen | Deskripsi |
| --- | --- |
| Aktor | Operator/PJ Puskesmas |
| Prakondisi | Login; tahun aktif; master/template tersedia |
| Alur utama | 1. Pilih file template dan faskes. 2. Browser membaca `DATA`/`_REF_*`. 3. Validasi dan kelompokkan per IKU/tahun. 4. Tampilkan preview lengkap. 5. Operator koreksi. 6. Klik Simpan. 7. Backend validasi ulang. 8. Valid → simpan + `APPROVE_PKM`. |
| Alur alternatif | Validasi gagal → error per baris; tidak ada DB write; operator koreksi. |
| Pascakondisi | Submission tahunan tersimpan; masuk antrean approval. |

### UC-02 — Approver menyetujui/mengembalikan

| Elemen | Deskripsi |
| --- | --- |
| Aktor | Puskesmas Approver / Verifikator / Kabid |
| Prakondisi | Submission sudah diproses worker; status di step yang sesuai |
| Alur utama | 1. Buka antrean. 2. Periksa baris/grup/trace. 3. Setujui atau kembalikan dengan catatan. 4. Sistem mencatat audit dan status. |
| Pascakondisi | Lanjut ke step berikutnya atau kembali ke pengirim. |

### UC-03 — Multi-file dalam satu tahun

| Elemen | Deskripsi |
| --- | --- |
| Aktor | Operator |
| Alur utama | Upload file A (Jan–Mar), file B (Apr–Jun), dst. Setiap file menjadi submission dan approval sendiri. |
| Aturan | Total tahunan = gabungan semua final; overlap IKU+bulan+desa/kecamatan ditolak; IKU berbeda boleh. |

### UC-04 — Input tahunan UHH

| Elemen | Deskripsi |
| --- | --- |
| Aktor | Dinas/Admin |
| Alur utama | Buka form, pilih indikator/tahun, isi nilai, simpan, workflow/audit. |
| Aturan | Satu nilai per indikator/tahun; tidak lewat template upload. |

### UC-05 — Pimpinan melihat laporan/visualisasi

| Elemen | Deskripsi |
| --- | --- |
| Aktor | Pimpinan/Kabid/Verifikator |
| Alur utama | Pilih tahun/periode/IKU/wilayah; lihat dashboard, laporan, chart; buka detail/trace. |
| Aturan | Angka dari data final; `NO_DATA`/`PARTIAL` terlihat. |

### UC-06 — Admin mengelola master

| Elemen | Deskripsi |
| --- | --- |
| Aktor | Admin |
| Alur utama | Import 57 baris → 54 indikator; isi kategori/PJ/frekuensi/target; review; publish release; generate template. |
| Aturan | Soft delete; audit; template version/checksum. |

## 14. Acceptance Criteria

| ID | Kriteria | Trace |
| --- | --- | --- |
| AC-01 | Template upload final 16 kolom dapat diunggah; baris tahunan diarahkan ke form | FR-TPL-01/02 |
| AC-02 | Preview browser tidak menulis DB; refresh menghilangkan preview | FR-UPL-01 |
| AC-03 | Preview menampilkan semua baris, grup IKU/tahun, error, chart | FR-UPL-02/03/04 |
| AC-04 | Simpan mengirim file + `preview_hash`; hash beda → 409 | FR-UPL-05 |
| AC-05 | Backend validasi ulang; invalid → 422 tanpa DB write; valid → simpan | FR-UPL-06/07 |
| AC-06 | Submission valid langsung `APPROVE_PKM`; approval nonaktif sampai worker selesai | FR-UPL-09/10 |
| AC-07 | Satu file = satu submission tahunan; beberapa file per tahun punya approval sendiri | FR-UPL-08 |
| AC-08 | Overlap IKU+bulan+desa/kecamatan ditolak; IKU berbeda boleh | FR-UPL-11 |
| AC-09 | Grup IKU/tahun; detail bulan/desa; filter bulan/triwulan/tahun | FR-CAL-07/FR-RPT-03 |
| AC-10 | Total tahunan gabungan semua final; tidak double count | FR-CAL-07/08 |
| AC-11 | Rasio `Σnum/Σden`, count `Σnilai`, scalar; contoh 90/95/100/92,39 lulus | FR-CAL-01/05 |
| AC-12 | Status 3-state configurable default 100/80 konsisten | FR-CAL-04 |
| AC-13 | Workflow berjenjang, return wajib catatan, final lock, no auto-approve | FR-WKF-01..06 |
| AC-14 | Setiap angka dapat ditelusuri sampai file/baris | FR-RPT-05/FR-CAL-08 |
| AC-15 | RBAC/scope UI dan API konsisten | FR-AUD-05 |
| AC-16 | Audit hash chain, backup/restore, metrics/log, Docker Compose lulus | NFR-05..09 |
| AC-17 | `go test ./...`, `go vet ./...`, `go build ./...`, `npm run check`, `npm run build`, `git diff --check` lulus | NFR-11 |

## 15. Asumsi, Batasan, dan Dependensi

### 15.1 Asumsi

| # | Asumsi | Dampak jika salah |
| --- | --- | --- |
| A1 | `template-upload-contoh.xlsx` root adalah kontrak final | Template/parser harus diubah |
| A2 | 57 baris sheet 2 adalah cakupan master | Master kurang/lebih |
| A3 | Satu file = satu tahun; banyak bulan | Model submission berubah |
| A4 | Kategori draft dapat dipakai sebagai inferensi awal | Perlu kurasi ulang |
| A5 | ExcelJS dapat membaca template upload final di browser | Ganti library |
| A6 | Satu tim kecil mengerjakan roadmap | Estimasi berubah |

### 15.2 Batasan

| Batasan | Konsekuensi |
| --- | --- |
| PostgreSQL 16 untuk produksi | SQLite hanya pilot |
| Tanpa Redis/object storage/APM | Job queue di DB; file volume lokal |
| Go Gin + Svelte | Tidak menambah framework tanpa persetujuan |
| Satu origin | SPA disajikan API |
| Final terkunci | Perubahan lewat special change |
| Tanpa PII tanpa keputusan | Data individu tidak disimpan |

### 15.3 Dependensi

| Dependensi | Pihak |
| --- | --- |
| Keputusan kategori/PJ/target/definisi 54 indikator | Dinas |
| Master wilayah lengkap | Dinas/Admin |
| PII/retensi/SLA | Dinas |
| Template upload final + generator | Tim teknis |
| PostgreSQL/backup/observability | Tim teknis/ops |
| UAT dan pelatihan | Dinas/Puskesmas |

## 16. Risiko

| Risiko | Dampak | Mitigasi | Pemilik |
| --- | --- | --- | --- |
| Template berubah lagi | Parser rusak | Version/checksum/adapter | Pemilik proyek |
| Master tidak lengkap | Dashboard/approval gagal | Import draft; publish setelah verifikasi | Dinas/Admin |
| Overlap tidak terdeteksi | Double counting | Kunci unik + uji | Backend |
| Preview vs server beda | Data ditolak setelah preview | Parity test; aturan sama | Frontend/Backend |
| PII bocor | Pelanggaran UU PDP | Agregasi/masking/akses | Dinas/Backend |
| Job gagal setelah commit | Submission menggantung | Status proses; retry; alert | Backend |
| Migrasi SQLite→Postgres | Data hilang | Backup; dual-run; rollback | Backend |
| Chart rata-rata | Salah tafsir | Label indikatif; larangan IKU induk | Frontend |
| Dependency baru | Scope creep | Persetujuan | Tech lead |
| Dokumentasi drift | Implementasi salah | Satu kontrak; link check | Semua |

## 17. Keputusan

### 17.1 Keputusan yang sudah dikunci (2026-11-25)

| # | Keputusan | Konsekuensi |
| --- | --- | --- |
| D1 | `kode_iku` = `kode_indikator`; IKU induk tetap label | Tidak ada kolom `KODE_IKU`; parser menurunkan label dari master |
| D2 | Template upload bulanan `MM/YYYY`; tahunan lewat form; TW/S dihapus | Template upload final; `_REF_PERIODE` 12 bulan |
| D3 | Satu file = satu tahun = satu submission; banyak file per tahun | Setiap file punya approval sendiri |
| D4 | Nama indikator sama digabung; 57 → 54; detail desa/kecamatan | Alias `SRC-*`; indikator utama sheet 2 |
| D5 | Kategori kosong memakai inferensi draft | Ditandai `inferred`; review Admin |
| D6 | Upload hanya desa/kecamatan; PKM/KAB ditolak | Data kabupaten lewat form |
| D7 | Grup data induk per IKU/tahun; detail bulan/desa | `SUBMISSION_IKU_GROUP`; filter bulan/triwulan/tahun |
| D8 | Total tahunan = gabungan semua final; overlap ditolak | Kunci IKU+bulan+desa/kecamatan; IKU berbeda boleh |
| D9 | Preview browser-only ExcelJS; belum menyimpan | Tidak ada DB write; commit mengirim file |
| D10 | Simpan revalidasi BE; valid → simpan + `APPROVE_PKM`; invalid → error | All-or-nothing; langsung antrean approval |
| D11 | Status 3-state configurable; default 100/80 | Threshold per indikator/label |
| D12 | Input tahunan Dinas/Admin | Form UHH/kabupaten |
| D13 | Visualisasi memakai shadcn-svelte Chart (LayerChart) | Pembaruan 2026-11-26; menggantikan keputusan SVG core |
| D14 | Approval per file/submission; tidak ada batch approval | Banyak submission per tahun |
| D15 | Parser preview ExcelJS; server Go otoritatif | Parity test wajib |

### 17.2 Keputusan yang masih terbuka

| # | Pertanyaan | Opsi | Dampak | Rekomendasi |
| --- | --- | --- | --- | --- |
| O1 | Template produksi? | A. Generate server per role/faskes/tahun; B. Statis root; C. Dua-duanya | A: aman; B: mudah; C: membingungkan | **A**, root sebagai contoh |
| O2 | PII dan retensi file? | A. Agregat tanpa identitas; B. Pseudonim; C. Data individu | A: risiko rendah; B: menengah; C: tinggi | **A**; keputusan Dinas |
| O3 | SLA input/verifikasi/validasi? | A. Tetapkan hari kerja; B. Tanpa SLA; C. Bertahap | A: perlu reminder; B: risiko terlambat | **A**, tanpa auto-approve |
| O4 | Kategori dashboard ke-9? | A. Definisikan; B. Hapus; C. Tunda | A/B: perlu Dinas; C: status quo | **C** sampai Dinas memutuskan |
| O5 | Target per wilayah/faskes? | A. Target kabupaten saja; B. Target per faskes; C. Target per desa | A: sederhana; B/C: butuh data resmi | **A**; `NO_TARGET` jika tidak ada |
| O6 | Default ambang 3-state? | A. 100/80; B. 90/75; C. Dinas menetapkan | A: mengikuti draft; B/C: perlu verifikasi | **A** sebagai default yang dapat diubah |
| O7 | Grain 12 indikator SPM: desa/kecamatan atau puskesmas? | A. Desa/kecamatan; B. Puskesmas; C. Keduanya dengan anti-double-count | A: konsisten; B: ubah keputusan scope; C: kompleks | **A**; perlu konfirmasi karena `_REF_IKU` v1 menandai `puskesmas` |

## 18. Roadmap dan Delivery Gates

| Fase | Fokus | Deliverable | Gate | Ukuran |
| --- | --- | --- | --- | --- |
| 0 | Keputusan & freeze | O1–O7; kontrak template upload final; update `docs/rules.md`/README | Sign-off pemilik + Dinas | S |
| 1 | Master data | 57→54 indikator, alias, kategori, PJ, target, wilayah, template version | 54 terpetakan; 0 unknown; publish release | M |
| 2 | Ingestion | Preview browser + parser template final + commit revalidate + submission tahunan + grup IKU + audit | Golden/parity/e2e preview-save | L |
| 3 | Workflow & annual | Approval per submission, final lock, input tahunan, special change, audit hash | Semua role e2e | M |
| 4 | Kalkulasi | Polaritas, basis target, periode, grup IKU, PARTIAL, provenance | Tes hitung + rekonsiliasi | M |
| 5 | Report & visualisasi | `/laporan`, `/visualisasi`, chart shadcn/LayerChart, export, RBAC | UAT Dinas | L |
| 6 | Produksi | PostgreSQL, Docker, backup, observability, MFA/CSRF, CI | Checklist produksi | L |

**Critical path:** 0 → 1 → 2 → 3/4 → 5 → 6.

## 19. Definition of Done

- [ ] Semua requirement P0 terpenuhi dan dapat ditelusuri.
- [ ] Template upload final dapat diunggah; preview browser dan commit server berjalan.
- [ ] 54 indikator terpetakan; tidak ada unknown untuk baris valid.
- [ ] Grup IKU/tahun dan detail bulan/desa benar.
- [ ] Total tahunan gabungan semua final; overlap ditolak.
- [ ] Workflow, final lock, special change, audit lulus.
- [ ] Kalkulasi contoh 90/95/100/92,39 dan edge case lulus.
- [ ] Dashboard/laporan/visualisasi sesuai requirement.
- [ ] RBAC/scope UI dan API konsisten.
- [ ] PostgreSQL, backup/restore, metrics/log, Docker Compose lulus.
- [ ] Dokumentasi dan diagram diperbarui; tautan valid; tidak ada Mermaid/ASCII flow.
- [ ] `go test ./...`, `go vet ./...`, `go build ./...`, `npm run check`, `npm run build`, `git diff --check` lulus.
- [ ] UAT dan pelatihan selesai.

## 20. Lampiran

### Lampiran A — Audit template `template-upload-contoh.xlsx`

| Sheet | State | Isi | Catatan |
| --- | --- | --- | --- |
| `PETUNJUK` | visible | Kolom wajib, tiga pola nilai, satuan, kategori, periode | 8 bagian |
| `DATA` | visible | 16 kolom, 10 baris contoh, baris 2–501 | Freeze/autofilter; tidak diproteksi |
| `_REF_IKU` | hidden | 57 baris, 18 kolom metadata | 54 nama unik |
| `_REF_SATUAN` | hidden | 8 satuan + `orang` legacy | Mapping tipe nilai |
| `_REF_KATEGORI` | hidden | 8 kategori | 7 `LABEL`, 1 `OWNER` |
| `_REF_PERIODE` | hidden | Bulanan/TW/S/tahunan | template upload final hanya bulanan |
| `_REF_WILAYAH` | hidden | 1 kabupaten + 3 puskesmas | Tidak ada desa/kecamatan |
| `_META` | hidden | Versi/metadata | `2026-11-22-contoh-wajib` |

**Temuan kualitas data:**

| Temuan | Jumlah | Dampak |
| --- | ---: | --- |
| Baris sumber | 57 | Cakupan master |
| Nama unik | 54 | Duplikat digabung |
| `KATEGORI` kosong | 40 | Diisi inferensi |
| `FREKUENSI` kosong | 44 | Perlu dilengkapi |
| `POLARITAS` kosong | 45 | Status lower-better |
| `PJ_BIDANG`/`PJ_TIMKER` kosong | 42/42 | Routing approval |
| `METODE_INPUT` kosong | 45 | Upload vs form |
| `TARGET_TAHUNAN` terisi | 21 | Sebagian target contoh |
| `_REF_WILAYAH` | 4 baris | Tidak ada desa/kecamatan |

### Lampiran B — Gap aplikasi inti

| # | Gap | Status 2026-11-26 | Bukti |
| --- | --- | --- | --- |
| 1 | Parser header lama | **Selesai untuk template final** | `backend/internal/ingest/template.go`; CSV lama tetap ada |
| 2 | Classifier wajib `kode_iku` | **Selesai** | `backend/internal/ingest/classifier.go`; IKU dari label primer indikator |
| 3 | Submission satu periode | **Selesai** | Submission tahunan + baris bulanan; `012_annual_upload.sql` |
| 4 | Master 12 indikator | **Selesai staging** | `make import-master`: 54 kanonik, 114 alias |
| 5 | Kode `IND-*` vs `SRC-*` | **Selesai** | `indikator_alias`; `SRC-*` → `IND-*` |
| 6 | Wilayah/mapping minim | **Sebagian** | Master wilayah seed masih contoh; data resmi desa/kecamatan menunggu Dinas |
| 7 | Preview/klien parser belum ada | **Selesai** | `/upload` + ExcelJS; hash + commit server |
| 8 | Grup IKU/tahun belum ada | **Selesai** | `submission_iku_group`, `IKUGroupInput`, tabel pratinjau |
| 9 | Report/visualisasi belum ada | **Selesai dasar** | `/laporan`, `/visualisasi` |
| 10 | Input tahunan belum ada | **Selesai** | `/input-tahunan`; Dinas/Admin; audit |
| 11 | Template version/checksum belum ada | **Selesai versi**; checksum belum | `template_version`, `014_template_version_final.sql` |
| 12 | Audit hash chain, MFA/CSRF, backup, CI, Docker belum ada | **Belum** | Prioritas produksi |

### Lampiran C — Pemetaan fitur draft → core

| Fitur draft | Target core | Catatan |
| --- | --- | --- |
| `ReportPreview` | `/laporan` | Data dari API, bukan in-memory |
| `Visualization` | `/visualisasi` | Chart shadcn-svelte/LayerChart |
| `DetailDrawer` | Detail laporan/visualisasi | Tambah trace/faktor/TL |
| `AnnualInput` | `/input-tahunan` | Dinas/Admin; audit |
| `UploadPanel` | `/upload` | Preview browser; commit server |
| `template.ts` | Generator server | Versi/checksum |
| `upload.ts` | Parser TS preview + Go validator | Parity test |
| `indicators.json` | Master import staging | Bukan master final |

### Lampiran D — Contoh perhitungan

| Komponen | Perhitungan | Hasil |
| --- | --- | --- |
| `.01` Ibu Hamil | `450 / 500` | **90,00%** |
| `.02` Ibu Bersalin | `380 / 400` | **95,00%** |
| `.03` Bayi Baru Lahir | `20 / 20` | **100,00%** |
| Induk | `(450+380+20)/(500+400+20) = 850/920` | **92,39%** |
| Target | 100% | gap **-7,61 pp** |

**Uji tambahan:** count 45 = 45 (bukan 4500%); rasio 4/2 = 2 (bukan 200%); scalar UHH 73,5/target 75 = 98,00%; lower-better target 0/realisasi 0 = 100%; denominator 0 = `NO_DATA`.

### Lampiran E — Referensi

- [`README.md`](../README.md)
- [`AGENTS.md`](../AGENTS.md)
- [`docs/rules.md`](rules.md)
- [`docs/01-gambaran-umum.md`](01-gambaran-umum.md)
- [`docs/02-daftar-indikator-kinerja.md`](02-daftar-indikator-kinerja.md)
- [`docs/03-contoh-data.md`](03-contoh-data.md)
- [`docs/04-arsitektur-iku.md`](04-arsitektur-iku.md)
- [`docs/05-rencana-bnba-wilayah.md`](05-rencana-bnba-wilayah.md)
- [`docs/06-rencana-final.md`](06-rencana-final.md)
- [`docs/schema.md`](schema.md)
- [`docs/implementation.md`](implementation.md)
- [`assets/diagrams/README.md`](../assets/diagrams/README.md)
- `template-upload-contoh.xlsx` — sheet `PETUNJUK`, `DATA`, `_REF_IKU`, `_REF_SATUAN`, `_REF_KATEGORI`, `_REF_PERIODE`, `_REF_WILAYAH`, `_META`
- `draft-laporan-dinamis/` — `README.md`, `plan.md`, `src/lib/utils/metrics.ts`, `upload.ts`, `template.ts`, `visualization.ts`

### Lampiran F — Catatan verifikasi

**Sudah diverifikasi:**
- Struktur/header/formula/data validation/conditional formatting/defined name/protection template.
- Jumlah dan kualitas `_REF_IKU`, `_REF_WILAYAH`, `_REF_KATEGORI`, `_REF_SATUAN`, `_REF_PERIODE`, `_META`.
- Perbedaan root template vs `assets/templates/bnba/template-bnba-dinamis.xlsx` dan dokumentasi.
- Kode parser/classifier/submission inti dan struktur frontend.
- Fitur/ukuran/dependency draft.
- Keputusan pemilik proyek 2026-11-25.

**Verifikasi implementasi 2026-11-26:**
- `go test ./...`, `go vet ./...`, `go build ./...`, `npm run check`, `npm run build` lulus.
- Parser final membaca 9 baris contoh; preview ExcelJS menghasilkan 9 baris/9 grup yang sama; `preview_hash` cocok.
- Commit server menolak hash salah (409), versi tak dikenal (422), baris invalid (422), dan overlap (409) tanpa menulis submission.
- Submission valid langsung menjadi `APPROVE_PKM` setelah worker selesai.
- Input tahunan UHH 74,5 tampil pada dashboard periode tahunan 2026.

**Belum diverifikasi / masih terbuka:**
- Kebenaran bisnis 54 indikator, target, kategori, PJ (menunggu Dinas).
- Format BNBA asli Puskesmas (belum ada sampel).
- Kinerja parser 10.000 baris di browser dan server.
- UAT Dinas, pelatihan, dan hardening produksi (PostgreSQL, MFA/CSRF, audit hash chain, backup, CI, Docker).

**Status akhir:** dokumen ini adalah BRD final untuk persetujuan; fase inti sudah diimplementasikan dan siap UAT. Keputusan O1–O7 yang belum ditutup tetap harus diselesaikan sebelum produksi.
