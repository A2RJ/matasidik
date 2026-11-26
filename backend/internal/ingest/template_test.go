package ingest

import (
	"path/filepath"
	"testing"

	"github.com/xuri/excelize/v2"
)

func writeUploadFixture(t *testing.T, headers []string, rows [][]any) string {
	t.Helper()
	f := excelize.NewFile()
	defer f.Close()
	if _, err := f.NewSheet("DATA"); err != nil {
		t.Fatal(err)
	}
	if err := f.SetSheetRow("DATA", "A1", &headers); err != nil {
		t.Fatal(err)
	}
	for i, row := range rows {
		cell := "A" + itoa(i+2)
		if err := f.SetSheetRow("DATA", cell, &row); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := f.NewSheet("_META"); err != nil {
		t.Fatal(err)
	}
	if err := f.SetSheetRow("_META", "A1", &[]string{"KEY", "VALUE"}); err != nil {
		t.Fatal(err)
	}
	if err := f.SetSheetRow("_META", "A2", &[]string{"TEMPLATE_VERSION", "2026-11-25-final"}); err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(t.TempDir(), "template-upload.xlsx")
	if err := f.SaveAs(path); err != nil {
		t.Fatal(err)
	}
	return path
}

func itoa(n int) string {
	if n == 0 {
		return "0"
	}
	var buf [20]byte
	i := len(buf)
	for n > 0 {
		i--
		buf[i] = byte('0' + n%10)
		n /= 10
	}
	return string(buf[i:])
}

func templateUploadHeaders() []string {
	return []string{
		"NO", "INDIKATOR", "KATEGORI", "KODE_INDIKATOR", "TAHUN", "PERIODE",
		"KODE_WILAYAH", "PUSKESMAS", "KECAMATAN", "DESA", "TIPE_NILAI",
		"NUMERATOR", "DENOMINATOR", "NILAI", "SATUAN", "TARGET_TAHUNAN",
	}
}

func TestParseUpload(t *testing.T) {
	headers := templateUploadHeaders()
	rows := [][]any{
		{1, "[SRC-017] Ibu Hamil — %", "SPM", "SRC-017", 2026, "10/2026", "5201.01.01", "PKM Taliwang", "Taliwang", "Dalam", "RASIO", 45, 100, 45, "%", 100},
		{2, "[SRC-018] Ibu Hamil — %", "SPM", "", 2026, "11/2026", "5201.01.01", "PKM Taliwang", "Taliwang", "Dalam", "RASIO", 60, 100, 60, "%", 100},
	}
	path := writeUploadFixture(t, headers, rows)

	got, err := ParseUpload(path)
	if err != nil {
		t.Fatalf("ParseUpload: %v", err)
	}
	if got.Version != "2026-11-25-final" {
		t.Fatalf("version = %q", got.Version)
	}
	if len(got.Rows) != 2 {
		t.Fatalf("rows = %d, want 2", len(got.Rows))
	}
	first := got.Rows[0]
	if first.KodeIndikatorRaw != "SRC-017" || first.PeriodeKode != "2026-10" {
		t.Fatalf("first row = %+v", first)
	}
	if first.Numerator == nil || *first.Numerator != 45 || first.Denominator == nil || *first.Denominator != 100 {
		t.Fatalf("numeric values = %+v", first)
	}
	if first.UploadYear() != 2026 {
		t.Fatalf("year = %d", first.UploadYear())
	}
	if got.Rows[1].KodeIndikatorRaw != "SRC-018" {
		t.Fatalf("fallback code = %q", got.Rows[1].KodeIndikatorRaw)
	}
}

func TestParseUploadRejectsMissingHeader(t *testing.T) {
	headers := templateUploadHeaders()
	headers[6] = "WILAYAH" // remove KODE_WILAYAH
	path := writeUploadFixture(t, headers, [][]any{
		{1, "[SRC-017] Ibu Hamil", "SPM", "SRC-017", 2026, "10/2026", "5201.01.01", "PKM Taliwang", "Taliwang", "Dalam", "RASIO", 45, 100, 45, "%", 100},
	})
	if _, err := ParseUpload(path); err == nil {
		t.Fatal("expected missing header error")
	}
}

func TestParseUploadRejectsDuplicateHeader(t *testing.T) {
	headers := templateUploadHeaders()
	headers[15] = "SATUAN"
	path := writeUploadFixture(t, headers, [][]any{
		{1, "[SRC-017] Ibu Hamil", "SPM", "SRC-017", 2026, "10/2026", "5201.01.01", "PKM Taliwang", "Taliwang", "Dalam", "RASIO", 45, 100, 45, "%", 100},
	})
	if _, err := ParseUpload(path); err == nil {
		t.Fatal("expected duplicate header error")
	}
}

func TestParseUploadNonMonthlyPeriodIsKeptRaw(t *testing.T) {
	path := writeUploadFixture(t, templateUploadHeaders(), [][]any{
		{1, "[SRC-017] Ibu Hamil", "SPM", "SRC-017", 2026, "TW1", "5201.01.01", "PKM Taliwang", "Taliwang", "Dalam", "RASIO", 45, 100, 45, "%", 100},
	})
	got, err := ParseUpload(path)
	if err != nil {
		t.Fatalf("ParseUpload: %v", err)
	}
	if got.Rows[0].PeriodeKode != "" {
		t.Fatalf("TW1 should not produce a valid monthly period: %q", got.Rows[0].PeriodeKode)
	}
}

func TestParseUploadSkipsRowsWithOnlyNumberFormula(t *testing.T) {
	path := writeUploadFixture(t, templateUploadHeaders(), [][]any{
		{1, "[SRC-017] Ibu Hamil", "SPM", "SRC-017", 2026, "10/2026", "5201.01.01", "PKM Taliwang", "Taliwang", "Dalam", "RASIO", 45, 100, 45, "%", 100},
		{2, "", "", "", 2026, "", "", "", "", "", "", "", "", "", "", ""},
	})
	got, err := ParseUpload(path)
	if err != nil {
		t.Fatalf("ParseUpload: %v", err)
	}
	if len(got.Rows) != 1 {
		t.Fatalf("rows = %d, want 1", len(got.Rows))
	}
}
