package ingest

import (
	"bytes"
	"fmt"
	"regexp"
	"strconv"
	"strings"

	"github.com/xuri/excelize/v2"
)

// Upload is the parsed representation of the final upload template
// (`template-upload-contoh.xlsx`, 16 columns). It is intentionally separate
// from the legacy RawRow/ParseFile flow so the old CSV/sheet contract keeps
// working while the template upload flow is wired in.
type Upload struct {
	Version string
	Rows    []UploadRow
}

// UploadRow is one row from the DATA sheet. Values that the server must
// validate against master data are kept as raw strings so the classifier can
// return per-row errors instead of failing the whole file.
type UploadRow struct {
	RowNo            int
	TahunRaw         string
	PeriodeRaw       string
	PeriodeKode      string
	KodeIndikatorRaw string
	NamaIndikator    string
	KategoriRaw      string
	KodeWilayahRaw   string
	Puskesmas        string
	Kecamatan        string
	Desa             string
	TipeNilaiRaw     string
	SatuanRaw        string
	Numerator        *float64
	Denominator      *float64
	Nilai            *float64
	TargetTahunan    *float64
	SourceSheet      string
	SourceRow        int
}

var templateUploadPeriodePattern = regexp.MustCompile(`^(0[1-9]|1[0-2])/([0-9]{4})$`)

var templateUploadRequiredHeaders = []string{
	"INDIKATOR",
	"KATEGORI",
	"KODE_INDIKATOR",
	"TAHUN",
	"PERIODE",
	"KODE_WILAYAH",
	"PUSKESMAS",
	"KECAMATAN",
	"DESA",
	"TIPE_NILAI",
	"NUMERATOR",
	"DENOMINATOR",
	"NILAI",
	"SATUAN",
	"TARGET_TAHUNAN",
}

// ParseUpload reads the DATA sheet of the final template. It does not
// resolve master data; it only converts cells to typed/raw values.
func ParseUpload(path string) (*Upload, error) {
	f, err := excelize.OpenFile(path)
	if err != nil {
		return nil, fmt.Errorf("buka template upload final: %w", err)
	}
	defer f.Close()
	return parseUploadWorkbook(f)
}

// ParseUploadBytes parses the final template from memory. The commit flow
// uses it to revalidate the exact bytes the browser previewed.
func ParseUploadBytes(data []byte) (*Upload, error) {
	f, err := excelize.OpenReader(bytes.NewReader(data))
	if err != nil {
		return nil, fmt.Errorf("buka template upload final: %w", err)
	}
	defer f.Close()
	return parseUploadWorkbook(f)
}

func parseUploadWorkbook(f *excelize.File) (*Upload, error) {
	rows, err := f.GetRows("DATA")
	if err != nil {
		return nil, fmt.Errorf("baca sheet DATA: %w", err)
	}
	if len(rows) == 0 {
		return nil, fmt.Errorf("sheet DATA kosong")
	}

	headers, err := templateUploadHeaderMap(rows[0])
	if err != nil {
		return nil, err
	}
	out := &Upload{Version: templateUploadVersion(f), Rows: make([]UploadRow, 0, len(rows)-1)}
	for i := 1; i < len(rows); i++ {
		rec := rows[i]
		if templateUploadDataRowEmpty(rec, headers) {
			continue
		}
		row := UploadRow{
			RowNo:            len(out.Rows) + 1,
			TahunRaw:         templateUploadCell(rec, headers, "TAHUN"),
			PeriodeRaw:       templateUploadCell(rec, headers, "PERIODE"),
			KodeIndikatorRaw: templateUploadCell(rec, headers, "KODE_INDIKATOR"),
			NamaIndikator:    templateUploadCell(rec, headers, "INDIKATOR"),
			KategoriRaw:      templateUploadCell(rec, headers, "KATEGORI"),
			KodeWilayahRaw:   templateUploadCell(rec, headers, "KODE_WILAYAH"),
			Puskesmas:        templateUploadCell(rec, headers, "PUSKESMAS"),
			Kecamatan:        templateUploadCell(rec, headers, "KECAMATAN"),
			Desa:             templateUploadCell(rec, headers, "DESA"),
			TipeNilaiRaw:     strings.ToUpper(templateUploadCell(rec, headers, "TIPE_NILAI")),
			SatuanRaw:        templateUploadCell(rec, headers, "SATUAN"),
			SourceSheet:      "DATA",
			SourceRow:        i + 1,
		}
		if row.KodeIndikatorRaw == "" {
			row.KodeIndikatorRaw = templateUploadBracketCode(row.NamaIndikator)
		}
		row.PeriodeKode = templateUploadPeriodeKode(row.PeriodeRaw, row.TahunRaw)
		row.Numerator = templateUploadNumber(rec, headers, "NUMERATOR")
		row.Denominator = templateUploadNumber(rec, headers, "DENOMINATOR")
		row.Nilai = templateUploadNumber(rec, headers, "NILAI")
		row.TargetTahunan = templateUploadNumber(rec, headers, "TARGET_TAHUNAN")
		out.Rows = append(out.Rows, row)
	}
	if len(out.Rows) == 0 {
		return nil, fmt.Errorf("sheet DATA tidak memiliki baris data")
	}
	return out, nil
}

func templateUploadHeaderMap(header []string) (map[string]int, error) {
	out := make(map[string]int, len(header))
	for i, h := range header {
		key := strings.ToUpper(strings.TrimSpace(h))
		key = strings.ReplaceAll(key, " ", "_")
		if key == "" {
			continue
		}
		if _, exists := out[key]; exists {
			return nil, fmt.Errorf("header duplikat: %s", key)
		}
		out[key] = i
	}
	for _, required := range templateUploadRequiredHeaders {
		if _, ok := out[required]; !ok {
			return nil, fmt.Errorf("header wajib tidak ditemukan: %s", required)
		}
	}
	return out, nil
}

func templateUploadCell(rec []string, headers map[string]int, key string) string {
	idx, ok := headers[key]
	if !ok || idx >= len(rec) {
		return ""
	}
	return strings.TrimSpace(rec[idx])
}

func templateUploadNumber(rec []string, headers map[string]int, key string) *float64 {
	v := templateUploadCell(rec, headers, key)
	if v == "" {
		return nil
	}
	f, err := parseUploadNumber(v)
	if err != nil {
		return nil
	}
	return &f
}

func templateUploadBracketCode(text string) string {
	start := strings.Index(text, "[")
	end := strings.Index(text, "]")
	if start < 0 || end <= start+1 {
		return ""
	}
	return strings.TrimSpace(text[start+1 : end])
}

func templateUploadPeriodeKode(raw, tahun string) string {
	raw = strings.TrimSpace(raw)
	m := templateUploadPeriodePattern.FindStringSubmatch(raw)
	if len(m) == 3 {
		return m[2] + "-" + m[1]
	}
	// Kompatibilitas file lama: PERIODE berisi "05" dan TAHUN berisi 2026.
	if len(raw) == 2 && raw[0] >= '0' && raw[0] <= '1' && raw[1] >= '0' && raw[1] <= '9' {
		month, _ := strconv.Atoi(raw)
		year, err := strconv.Atoi(strings.TrimSpace(tahun))
		if err == nil && month >= 1 && month <= 12 && year >= 2000 && year <= 2100 {
			return strconv.Itoa(year) + "-" + raw
		}
	}
	return ""
}

func templateUploadVersion(f *excelize.File) string {
	rows, err := f.GetRows("_META")
	if err != nil {
		return ""
	}
	for _, row := range rows {
		if len(row) >= 2 && strings.EqualFold(strings.TrimSpace(row[0]), "TEMPLATE_VERSION") {
			return strings.TrimSpace(row[1])
		}
	}
	return ""
}

// UploadYear returns the parsed year from TAHUN, or 0 when invalid.
func (r UploadRow) UploadYear() int {
	v, err := strconv.Atoi(strings.TrimSpace(r.TahunRaw))
	if err != nil {
		return 0
	}
	return v
}

func parseUploadNumber(raw string) (float64, error) {
	v := strings.TrimSpace(raw)
	v = strings.ReplaceAll(v, "%", "")
	v = strings.ReplaceAll(v, " ", "")
	if strings.Contains(v, ",") && strings.Contains(v, ".") {
		v = strings.ReplaceAll(v, ",", "")
	} else if strings.Contains(v, ",") {
		v = strings.ReplaceAll(v, ",", ".")
	}
	return strconv.ParseFloat(v, 64)
}

func templateUploadDataRowEmpty(rec []string, headers map[string]int) bool {
	for _, key := range []string{"INDIKATOR", "KODE_INDIKATOR", "PERIODE", "KODE_WILAYAH", "NUMERATOR", "DENOMINATOR", "NILAI"} {
		if templateUploadCell(rec, headers, key) != "" {
			return false
		}
	}
	return true
}
