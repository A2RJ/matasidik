package ingest

import (
	"context"
	"testing"

	"matasidik/backend/internal/domain"
)

type fakeTemplateMaster struct {
	indicators map[string]domain.Indikator
	aliases    map[string]string
	labels     map[string]domain.Label
	links      map[string][]domain.IndikatorLabel
	wilayah    []domain.Wilayah
	periods    map[string]domain.Periode
}

func (f *fakeTemplateMaster) GetIndicatorByKode(_ context.Context, kode string) (*domain.Indikator, error) {
	if v, ok := f.indicators[kode]; ok {
		return &v, nil
	}
	return nil, domain.NotFound("indikator")
}

func (f *fakeTemplateMaster) GetIndicatorByAlias(_ context.Context, alias string) (*domain.Indikator, error) {
	if code, ok := f.aliases[alias]; ok {
		if v, ok := f.indicators[code]; ok {
			return &v, nil
		}
	}
	return nil, domain.NotFound("indikator")
}

func (f *fakeTemplateMaster) ListIndicatorLabels(_ context.Context, indikatorID string) ([]domain.IndikatorLabel, error) {
	return f.links[indikatorID], nil
}

func (f *fakeTemplateMaster) GetLabelByID(_ context.Context, id string) (*domain.Label, error) {
	if v, ok := f.labels[id]; ok {
		return &v, nil
	}
	return nil, domain.NotFound("label")
}

func (f *fakeTemplateMaster) ListWilayah(_ context.Context) ([]domain.Wilayah, error) {
	return f.wilayah, nil
}

func (f *fakeTemplateMaster) GetPeriodByKode(_ context.Context, kode string) (*domain.Periode, error) {
	for _, p := range f.periods {
		if p.Kode == kode {
			return &p, nil
		}
	}
	return nil, domain.NotFound("periode")
}

func (f *fakeTemplateMaster) GetPeriodByID(_ context.Context, id string) (*domain.Periode, error) {
	if v, ok := f.periods[id]; ok {
		return &v, nil
	}
	return nil, domain.NotFound("periode")
}

func newFakeTemplateMaster() *fakeTemplateMaster {
	return &fakeTemplateMaster{
		indicators: map[string]domain.Indikator{
			"IND-0017": {ID: "ind-0017", Kode: "IND-0017", Nama: "Ibu Hamil", Satuan: "%", TipeNilai: "RATIO", Aktif: true},
			"IND-0006": {ID: "ind-0006", Kode: "IND-0006", Nama: "Kematian Ibu", Satuan: "Kasus", TipeNilai: "COUNT", Aktif: true},
		},
		aliases: map[string]string{"SRC-017": "IND-0017", "SRC-006": "IND-0006"},
		labels: map[string]domain.Label{
			"lbl-0017": {ID: "lbl-0017", Kode: "IND-0017", Nama: "Ibu Hamil", AllowDirectInput: true, Aktif: true},
			"lbl-0006": {ID: "lbl-0006", Kode: "IND-0006", Nama: "Kematian Ibu", AllowDirectInput: true, Aktif: true},
		},
		links: map[string][]domain.IndikatorLabel{
			"ind-0017": {{IndikatorID: "ind-0017", LabelID: "lbl-0017", IsPrimary: true}},
			"ind-0006": {{IndikatorID: "ind-0006", LabelID: "lbl-0006", IsPrimary: true}},
		},
		wilayah: []domain.Wilayah{
			{ID: "desa-1", Kode: "5201.01.01", Nama: "Dalam", Level: "desa"},
			{ID: "kec-1", Kode: "5201.01", Nama: "Taliwang", Level: "kecamatan"},
			{ID: "faskes-1", Kode: "PKM-TALIWANG", Nama: "PKM Taliwang", Level: "puskesmas"},
		},
		periods: map[string]domain.Periode{
			"per-annual":  {ID: "per-annual", Tahun: 2026, Bulan: 0, Kode: "2026"},
			"per-2026-10": {ID: "per-2026-10", Tahun: 2026, Bulan: 10, Kode: "2026-10"},
			"per-2026-11": {ID: "per-2026-11", Tahun: 2026, Bulan: 11, Kode: "2026-11"},
		},
	}
}

func TestClassifyTemplateGroupsPerIKU(t *testing.T) {
	master := newFakeTemplateMaster()
	classifier := NewTemplateClassifier(master)
	sub := &domain.Submission{ID: "sub-1", FaskesID: "faskes-1", PeriodeID: "per-annual"}
	raw := []UploadRow{
		{RowNo: 1, KodeIndikatorRaw: "SRC-017", PeriodeKode: "2026-10", KodeWilayahRaw: "5201.01.01", Numerator: floatPtr(45), Denominator: floatPtr(100)},
		{RowNo: 2, KodeIndikatorRaw: "SRC-017", PeriodeKode: "2026-11", KodeWilayahRaw: "5201.01.01", Numerator: floatPtr(50), Denominator: floatPtr(100)},
		{RowNo: 3, KodeIndikatorRaw: "SRC-006", PeriodeKode: "2026-10", KodeWilayahRaw: "5201.01", Nilai: floatPtr(2)},
	}
	got, err := classifier.Classify(context.Background(), sub, raw)
	if err != nil {
		t.Fatalf("Classify: %v", err)
	}
	if len(got.Rows) != 3 {
		t.Fatalf("rows = %d", len(got.Rows))
	}
	if got.Rows[0].Classification != domain.ClassMatched || got.Rows[0].ScopeType != "DESA" {
		t.Fatalf("first row = %+v", got.Rows[0])
	}
	if len(got.Groups) != 2 {
		t.Fatalf("groups = %d", len(got.Groups))
	}
	var ratio, count *domain.IKUGroupInput
	for i := range got.Groups {
		switch got.Groups[i].TipeNilai {
		case "RATIO":
			ratio = &got.Groups[i]
		case "COUNT":
			count = &got.Groups[i]
		}
	}
	if ratio == nil || ratio.Value == nil || *ratio.Value != 47.5 {
		t.Fatalf("ratio group = %+v", ratio)
	}
	if count == nil || count.Value == nil || *count.Value != 2 {
		t.Fatalf("count group = %+v", count)
	}
	if got.Values[0].PeriodeID != "per-2026-10" {
		t.Fatalf("value period = %s", got.Values[0].PeriodeID)
	}
}

func TestClassifyTemplateDuplicateAndScope(t *testing.T) {
	master := newFakeTemplateMaster()
	classifier := NewTemplateClassifier(master)
	sub := &domain.Submission{ID: "sub-1", FaskesID: "faskes-1", PeriodeID: "per-annual"}
	raw := []UploadRow{
		{RowNo: 1, KodeIndikatorRaw: "SRC-017", PeriodeKode: "2026-10", KodeWilayahRaw: "5201.01.01", Numerator: floatPtr(45), Denominator: floatPtr(100)},
		{RowNo: 2, KodeIndikatorRaw: "SRC-017", PeriodeKode: "2026-10", KodeWilayahRaw: "5201.01.01", Numerator: floatPtr(45), Denominator: floatPtr(100)},
		{RowNo: 3, KodeIndikatorRaw: "SRC-017", PeriodeKode: "2026-10", KodeWilayahRaw: "PKM-TALIWANG", Numerator: floatPtr(45), Denominator: floatPtr(100)},
	}
	got, err := classifier.Classify(context.Background(), sub, raw)
	if err != nil {
		t.Fatalf("Classify: %v", err)
	}
	if got.Rows[1].Classification != domain.ClassDuplicate {
		t.Fatalf("duplicate status = %s", got.Rows[1].Classification)
	}
	if got.Rows[2].Classification != domain.ClassScopeDenied {
		t.Fatalf("scope status = %s", got.Rows[2].Classification)
	}
}
