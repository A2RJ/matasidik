package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"os"
	"strings"
	"time"

	"github.com/jmoiron/sqlx"

	"matasidik/backend/internal/repository/sqlite"
)

// importmaster mengimpor katalog indikator dari draft ke database pilot.
// Ini adalah alat staging: data ditandai sebagai inferred, bukan publikasi
// master produksi. Jalankan setelah database dan master release tersedia.
type draftIndicator struct {
	Code        string   `json:"code"`
	Name        string   `json:"name"`
	Unit        string   `json:"unit"`
	Type        string   `json:"type"`
	Labels      []string `json:"labels"`
	Primary     string   `json:"primaryLabel"`
	Method      string   `json:"method"`
	Frequency   string   `json:"frequency"`
	Dimensions  []string `json:"dimensions"`
	Target      *float64 `json:"target"`
	PJ          string   `json:"pjBidang"`
	PJTimker    string   `json:"pjTimker"`
	Row         int      `json:"row"`
	TargetUnit  string   `json:"targetUnit"`
	Description string   `json:"definition"`
}

var categoryByLabel = map[string]string{
	"IKU":          "IKU",
	"SASARAN":      "IKU",
	"IKK":          "IKK",
	"SPM":          "SPM",
	"RIBK":         "RIBK",
	"PROGRAM":      "PROGRAM",
	"KEGIATAN":     "KEGIATAN",
	"SUBKEGIATAN":  "SUB_KEGIATAN",
	"SUB_KEGIATAN": "SUB_KEGIATAN",
	"BIDANG":       "BIDANG_TIMKER",
}

var categoryID = map[string]string{
	"IKU":           "cat-iku",
	"IKK":           "cat-ikk",
	"SPM":           "cat-spm",
	"RIBK":          "cat-ribk",
	"PROGRAM":       "cat-program",
	"KEGIATAN":      "cat-kegiatan",
	"SUB_KEGIATAN":  "cat-sub-kegiatan",
	"BIDANG_TIMKER": "cat-bidang-timker",
}

func main() {
	draftPath := flag.String("draft", "../draft-laporan-dinamis/src/lib/data/indicators.json", "path ke indicators.json draft")
	dbPath := flag.String("db", "data/matasidik.db", "path database SQLite")
	dataDir := flag.String("data", "data", "direktori file")
	flag.Parse()

	if _, err := os.Stat(*draftPath); err != nil {
		log.Fatalf("draft tidak ditemukan: %s: %v", *draftPath, err)
	}
	raw, err := os.ReadFile(*draftPath)
	if err != nil {
		log.Fatal(err)
	}
	var draft []draftIndicator
	if err := json.Unmarshal(raw, &draft); err != nil {
		log.Fatalf("baca draft: %v", err)
	}
	if len(draft) == 0 {
		log.Fatal("draft kosong")
	}

	store, err := sqlite.New(*dbPath, *dataDir)
	if err != nil {
		log.Fatalf("buka database: %v", err)
	}
	defer store.Close()

	ctx := context.Background()
	if err := ensureRelease(ctx, store.DB()); err != nil {
		log.Fatal(err)
	}
	if err := ensurePeriods(ctx, store.DB()); err != nil {
		log.Fatal(err)
	}
	if err := ensureTemplateVersion(ctx, store.DB()); err != nil {
		log.Fatal(err)
	}
	imported, aliases, err := importIndicators(ctx, store.DB(), draft)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("import selesai: %d indikator kanonik, %d alias, %d baris draft\n", imported, aliases, len(draft))
}

func ensureRelease(ctx context.Context, db *sqlx.DB) error {
	var count int
	if err := db.GetContext(ctx, &count, `SELECT COUNT(1) FROM master_release WHERE id = 'mr-2026'`); err != nil {
		return err
	}
	if count == 0 {
		return fmt.Errorf("master_release mr-2026 tidak ditemukan; jalankan migrasi/seed terlebih dahulu")
	}
	return nil
}

func ensurePeriods(ctx context.Context, db *sqlx.DB) error {
	for month := 1; month <= 12; month++ {
		kode := fmt.Sprintf("2026-%02d", month)
		id := fmt.Sprintf("per-2026-%02d", month)
		if _, err := db.ExecContext(ctx, `INSERT OR IGNORE INTO periode
			(id, tahun, bulan, kode, status, is_late_allowed) VALUES (?, 2026, ?, ?, 'open', 0)`,
			id, month, kode); err != nil {
			return err
		}
	}
	_, err := db.ExecContext(ctx, `INSERT OR IGNORE INTO periode
		(id, tahun, bulan, kode, status, is_late_allowed) VALUES ('per-2026-annual', 2026, 0, '2026', 'open', 0)`)
	return err
}

func ensureTemplateVersion(ctx context.Context, db *sqlx.DB) error {
	now := time.Now().UTC().Format(time.RFC3339)
	_, err := db.ExecContext(ctx, `INSERT INTO template_version
		(id, kode, checksum, schema_json, master_release_id, aktif, created_at)
		VALUES ('tv-2026-final', '2026-11-26-final', NULL, NULL, 'mr-2026', 1, ?)
		ON CONFLICT(id) DO UPDATE SET kode = excluded.kode, aktif = 1`, now)
	return err
}

func importIndicators(ctx context.Context, db *sqlx.DB, draft []draftIndicator) (int, int, error) {
	tx, err := db.BeginTxx(ctx, nil)
	if err != nil {
		return 0, 0, err
	}
	defer tx.Rollback()
	now := time.Now().UTC().Format(time.RFC3339)
	imported := 0
	aliases := 0
	seen := map[string]bool{}
	targets := map[string]draftIndicator{}
	for _, item := range draft {
		canonical := canonicalCode(item.Code)
		if canonical == "" {
			continue
		}
		if !seen[canonical] {
			if err := upsertIndicator(ctx, tx, item, canonical, now); err != nil {
				return 0, 0, fmt.Errorf("%s: %w", item.Code, err)
			}
			seen[canonical] = true
			targets[canonical] = item
			imported++
		}
		indicatorID := indicatorID(canonical)
		aliasRows := []string{item.Code}
		if item.Row > 0 {
			aliasRows = append(aliasRows, fmt.Sprintf("SRC-%03d", item.Row))
		}
		for _, alias := range aliasRows {
			if _, err := tx.ExecContext(ctx, `INSERT INTO indikator_alias
				(alias, indikator_id, sumber, aktif, created_at)
				VALUES (?, ?, ?, 1, ?)
				ON CONFLICT(alias) DO UPDATE SET indikator_id = excluded.indikator_id, aktif = 1`,
				alias, indicatorID, "sheet-2-draft", now); err != nil {
				return 0, 0, err
			}
			aliases++
		}
	}
	if err := importTargets(ctx, tx, targets); err != nil {
		return 0, 0, err
	}
	if err := tx.Commit(); err != nil {
		return 0, 0, err
	}
	return imported, aliases, nil
}

func importTargets(ctx context.Context, tx *sqlx.Tx, targets map[string]draftIndicator) error {
	for code, item := range targets {
		if item.Target == nil {
			continue
		}
		target := *item.Target
		capaian := target
		var layanan *float64
		if strings.EqualFold(item.TargetUnit, "layanan") || strings.EqualFold(item.Code, "IND-0017") {
			capaian = 100
			v := target
			layanan = &v
		}
		for month := 0; month <= 12; month++ {
			periodID := "per-2026-annual"
			targetBulanan := capaian
			if month > 0 {
				periodID = fmt.Sprintf("per-2026-%02d", month)
				targetBulanan = capaian / 12
				if strings.EqualFold(item.Type, "percentage") {
					targetBulanan = capaian
				}
			}
			var layananBulanan *float64
			if layanan != nil {
				v := *layanan
				if month > 0 {
					v = v / 12
				}
				layananBulanan = &v
			}
			id := fmt.Sprintf("tgt-%s-annual", strings.ToLower(strings.TrimPrefix(code, "IND-")))
			if month > 0 {
				id = fmt.Sprintf("tgt-%s-%02d", strings.ToLower(strings.TrimPrefix(code, "IND-")), month)
			}
			if _, err := tx.ExecContext(ctx, `INSERT OR IGNORE INTO target
				(id, label_id, indikator_id, periode_id, scope_type, scope_id,
				 target_tahunan, target_bulanan, target_layanan_tahunan, target_layanan_bulanan)
				VALUES (?, ?, NULL, ?, 'KABUPATEN', 'wil-kab-swb', ?, ?, ?, ?)`,
				id, labelID(code), periodID, capaian, targetBulanan, layanan, layananBulanan); err != nil {
				return err
			}
		}
	}
	return nil
}

func upsertIndicator(ctx context.Context, tx *sqlx.Tx, item draftIndicator, canonical, now string) error {
	category := categoryByLabel[strings.ToUpper(item.Primary)]
	if category == "" {
		category = "IKU"
	}
	catID := categoryID[category]
	if catID == "" {
		return fmt.Errorf("kategori tidak dikenal: %s", category)
	}
	tipe := mapType(item.Type)
	satuan := item.Unit
	if satuan == "" {
		satuan = "-"
	}
	sifat := "puskesmas"
	frekuensi := "bulanan"
	if strings.EqualFold(item.Code, "IND-0005") || strings.EqualFold(item.Frequency, "annual") {
		sifat = "kabupaten"
		frekuensi = "tahunan"
	}
	definisi := item.Description
	if definisi == "" {
		definisi = "Data staging dari sheet 2; definisi operasional belum ditetapkan Dinas."
	}
	if _, err := tx.ExecContext(ctx, `INSERT INTO indikator
		(id, kode, nama, satuan, tipe_nilai, definisi, numerator_label, denominator_label,
		 sifat_input, frekuensi, pj_bidang_id, pj_timker, aktif)
		VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?, NULL, NULL, 1)
		ON CONFLICT(kode) DO UPDATE SET
			nama = excluded.nama, satuan = excluded.satuan, tipe_nilai = excluded.tipe_nilai,
			definisi = excluded.definisi, sifat_input = excluded.sifat_input,
			frekuensi = excluded.frekuensi, aktif = 1`,
		indicatorID(canonical), canonical, item.Name, satuan, tipe, definisi, sifat, frekuensi); err != nil {
		return err
	}
	labelID := labelID(canonical)
	agg := "RATIO_OF_SUMS"
	if tipe == "COUNT" || tipe == "SCALAR" {
		agg = "SUM"
	}
	if _, err := tx.ExecContext(ctx, `INSERT INTO label
		(id, kode, nama, tipe, category_id, parent_id, master_release_id, aggregation_method,
		 allow_direct_input, is_rollup_only, pj_bidang_id, level, path, aktif, berlaku_dari)
		VALUES (?, ?, ?, ?, ?, NULL, 'mr-2026', ?, 1, 0, NULL, 1, ?, 1, '2026-01-01')
		ON CONFLICT(kode, master_release_id) DO UPDATE SET
			nama = excluded.nama, tipe = excluded.tipe, category_id = excluded.category_id,
			aggregation_method = excluded.aggregation_method, aktif = 1`,
		labelID, canonical, item.Name, category, catID, agg, canonical); err != nil {
		return err
	}
	if _, err := tx.ExecContext(ctx, `INSERT OR IGNORE INTO indikator_label
		(indikator_id, label_id, bobot, is_primary) VALUES (?, ?, 1, 1)`,
		indicatorID(canonical), labelID); err != nil {
		return err
	}
	return nil
}

func canonicalCode(code string) string {
	code = strings.ToUpper(strings.TrimSpace(code))
	switch code {
	case "IND-0018", "IND-0019":
		return "IND-0017"
	case "IND-0024":
		return "IND-0014"
	default:
		return code
	}
}

func indicatorID(code string) string {
	return "ind-" + strings.ToLower(strings.TrimPrefix(code, "IND-"))
}

func labelID(code string) string {
	return "lbl-" + strings.ToLower(strings.TrimPrefix(code, "IND-"))
}

func mapType(t string) string {
	switch strings.ToLower(strings.TrimSpace(t)) {
	case "percentage", "ratio":
		return "RATIO"
	case "count":
		return "COUNT"
	case "score", "number":
		return "SCALAR"
	default:
		return "RATIO"
	}
}
