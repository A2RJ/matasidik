package ingest

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"strings"

	"github.com/google/uuid"

	"matasidik/backend/internal/domain"
)

// TemplateMaster is the narrow master-data surface needed by the final
// template classifier. It is satisfied by repository.MasterRepository.
type TemplateMaster interface {
	GetIndicatorByKode(ctx context.Context, kode string) (*domain.Indikator, error)
	GetIndicatorByAlias(ctx context.Context, alias string) (*domain.Indikator, error)
	ListIndicatorLabels(ctx context.Context, indikatorID string) ([]domain.IndikatorLabel, error)
	GetLabelByID(ctx context.Context, id string) (*domain.Label, error)
	ListWilayah(ctx context.Context) ([]domain.Wilayah, error)
	GetPeriodByKode(ctx context.Context, kode string) (*domain.Periode, error)
	GetPeriodByID(ctx context.Context, id string) (*domain.Periode, error)
}

type TemplateClassifier struct {
	master TemplateMaster
}

func NewTemplateClassifier(master TemplateMaster) *TemplateClassifier {
	return &TemplateClassifier{master: master}
}

type TemplateClassified struct {
	Rows   []domain.SubmissionRowInput
	Values []domain.IndicatorValueInput
	Groups []domain.IKUGroupInput
}

func (c *TemplateClassifier) Classify(ctx context.Context, sub *domain.Submission, raw []UploadRow) (*TemplateClassified, error) {
	wilayahList, err := c.master.ListWilayah(ctx)
	if err != nil {
		return nil, err
	}
	wilayahByCode := map[string]domain.Wilayah{}
	for _, w := range wilayahList {
		wilayahByCode[strings.ToUpper(w.Kode)] = w
	}
	annual, err := c.master.GetPeriodByID(ctx, sub.PeriodeID)
	if err != nil {
		return nil, fmt.Errorf("periode submission: %w", err)
	}
	out := &TemplateClassified{}
	seen := map[string]bool{}
	groups := map[string]*domain.IKUGroupInput{}
	for _, rr := range raw {
		row := domain.SubmissionRowInput{
			ID:               uuid.NewString(),
			RowNo:            rr.RowNo,
			KodeIKURaw:       "",
			KodeIndikatorRaw: strings.TrimSpace(rr.KodeIndikatorRaw),
			PeriodeID:        "",
			ScopeCode:        strings.TrimSpace(rr.KodeWilayahRaw),
			Classification:   domain.ClassInvalidValue,
		}
		if row.KodeIndikatorRaw == "" {
			row.ErrorMessage = "kode indikator wajib diisi"
			out.Rows = append(out.Rows, row)
			continue
		}
		period, err := c.master.GetPeriodByKode(ctx, rr.PeriodeKode)
		if err != nil || period.Bulan == 0 {
			row.ErrorMessage = "periode baris harus bulanan MM/YYYY"
			out.Rows = append(out.Rows, row)
			continue
		}
		if annual.Bulan != 0 || period.Tahun != annual.Tahun {
			row.ErrorMessage = "periode baris harus berada pada tahun submission"
			out.Rows = append(out.Rows, row)
			continue
		}
		row.PeriodeID = period.ID
		scope, ok := wilayahByCode[strings.ToUpper(row.ScopeCode)]
		if !ok || (scope.Level != "desa" && scope.Level != "kecamatan") {
			row.Classification = domain.ClassScopeDenied
			row.ErrorMessage = "KODE_WILAYAH harus desa/kecamatan yang dikenal"
			out.Rows = append(out.Rows, row)
			continue
		}
		row.ScopeType = strings.ToUpper(scope.Level)
		row.ScopeCode = scope.Kode

		ind, err := c.resolveIndicator(ctx, row.KodeIndikatorRaw)
		if err != nil {
			row.Classification = domain.ClassUnknownInd
			row.ErrorMessage = "kode indikator tidak dikenal"
			out.Rows = append(out.Rows, row)
			continue
		}
		row.MatchedIndikatorID = ind.ID
		tipe := domain.TipeNilai(strings.ToUpper(strings.TrimSpace(ind.TipeNilai)))
		if tipe == "" {
			tipe = domain.TipeRatio
		}
		switch tipe {
		case domain.TipeRatio:
			if rr.Numerator == nil || rr.Denominator == nil || *rr.Denominator <= 0 || *rr.Numerator < 0 {
				row.ErrorMessage = "numerator/denominator tidak valid untuk rasio"
				out.Rows = append(out.Rows, row)
				continue
			}
			row.Numerator, row.Denominator = *rr.Numerator, *rr.Denominator
			multiplier := 100.0
			if strings.HasPrefix(strings.ToLower(strings.TrimSpace(ind.Satuan)), "rasio") {
				multiplier = 1
			}
			row.Value = row.Numerator / row.Denominator * multiplier
		case domain.TipeCount, domain.TipeScalar:
			if rr.Nilai == nil || *rr.Nilai < 0 {
				row.ErrorMessage = "nilai tidak valid untuk count/scalar"
				out.Rows = append(out.Rows, row)
				continue
			}
			row.Value = *rr.Nilai
			row.Numerator, row.Denominator = 0, 0
		default:
			row.ErrorMessage = "tipe nilai indikator tidak dikenal"
			out.Rows = append(out.Rows, row)
			continue
		}

		label, err := c.primaryLabel(ctx, ind.ID)
		if err != nil {
			row.Classification = domain.ClassRollupOnly
			row.ErrorMessage = err.Error()
			out.Rows = append(out.Rows, row)
			continue
		}
		row.MatchedLabelID = label.ID
		row.KodeIKURaw = label.Kode
		key := fmt.Sprintf("%s|%s|%s", label.ID, period.ID, row.ScopeCode)
		if seen[key] {
			row.Classification = domain.ClassDuplicate
			row.ErrorMessage = "baris duplikat untuk IKU, bulan, dan wilayah yang sama"
			out.Rows = append(out.Rows, row)
			continue
		}
		seen[key] = true
		row.Classification = domain.ClassMatched
		out.Rows = append(out.Rows, row)

		group := groups[label.ID]
		if group == nil {
			group = &domain.IKUGroupInput{
				ID:           uuid.NewString(),
				SubmissionID: sub.ID,
				LabelID:      label.ID,
				IndikatorID:  ind.ID,
				PeriodeID:    sub.PeriodeID,
				TipeNilai:    string(tipe),
				Satuan:       ind.Satuan,
				Status:       "COMPLETE",
			}
			groups[label.ID] = group
		}
		group.RowCount++
		switch tipe {
		case domain.TipeRatio:
			group.Numerator += row.Numerator
			group.Denominator += row.Denominator
		case domain.TipeCount:
			group.Numerator += row.Value
		case domain.TipeScalar:
			group.Value = floatPtr(row.Value)
		}
		out.Values = append(out.Values, domain.IndicatorValueInput{
			SubmissionRowID: row.ID, IndikatorID: ind.ID, PeriodeID: period.ID,
			FaskesID: sub.FaskesID, ScopeType: row.ScopeType, ScopeID: scope.ID,
			IKUGroupID: group.ID, Numerator: row.Numerator, Denominator: row.Denominator,
			Value: row.Value, Status: "COMPLETE",
		})
	}
	for _, group := range groups {
		switch domain.TipeNilai(group.TipeNilai) {
		case domain.TipeRatio:
			if group.Denominator > 0 {
				multiplier := 100.0
				if strings.HasPrefix(strings.ToLower(strings.TrimSpace(group.Satuan)), "rasio") {
					multiplier = 1
				}
				group.Value = floatPtr(group.Numerator / group.Denominator * multiplier)
			} else {
				group.Status = "NO_DATA"
			}
		case domain.TipeCount:
			group.Value = floatPtr(group.Numerator)
		}
		group.GroupHash = groupHash(group)
		out.Groups = append(out.Groups, *group)
	}
	return out, nil
}

func (c *TemplateClassifier) resolveIndicator(ctx context.Context, kode string) (*domain.Indikator, error) {
	ind, err := c.master.GetIndicatorByKode(ctx, kode)
	if err == nil {
		return ind, nil
	}
	return c.master.GetIndicatorByAlias(ctx, kode)
}

func (c *TemplateClassifier) primaryLabel(ctx context.Context, indikatorID string) (*domain.Label, error) {
	links, err := c.master.ListIndicatorLabels(ctx, indikatorID)
	if err != nil {
		return nil, err
	}
	if len(links) == 0 {
		return nil, fmt.Errorf("indikator belum memiliki label/IKU")
	}
	chosen := links[0]
	for _, link := range links {
		if link.IsPrimary {
			chosen = link
			break
		}
	}
	label, err := c.master.GetLabelByID(ctx, chosen.LabelID)
	if err != nil {
		return nil, fmt.Errorf("label indikator tidak ditemukan")
	}
	if !label.AllowDirectInput || label.IsRollupOnly {
		return nil, fmt.Errorf("IKU induk/rollup tidak boleh menerima input langsung")
	}
	return label, nil
}

func groupHash(group *domain.IKUGroupInput) string {
	payload := fmt.Sprintf("%s|%s|%d|%.10f|%.10f|%v", group.LabelID, group.PeriodeID, group.RowCount, group.Numerator, group.Denominator, group.Value)
	sum := sha256.Sum256([]byte(payload))
	return hex.EncodeToString(sum[:])
}

func floatPtr(v float64) *float64 { return &v }
