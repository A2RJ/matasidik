package service

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"mime/multipart"
	"net/http"
	"os"
	"path/filepath"
	"strconv"
	"strings"

	"github.com/google/uuid"
	"github.com/xuri/excelize/v2"

	"matasidik/backend/internal/domain"
	"matasidik/backend/internal/ingest"
	"matasidik/backend/internal/repository"
)

type SubmissionService struct {
	subs    repository.SubmissionRepository
	master  repository.MasterRepository
	audit   *AuditService
	calc    *CalculationService
	dataDir string
	maxSize int64
}

func NewSubmissionService(subs repository.SubmissionRepository, master repository.MasterRepository, audit *AuditService, calc *CalculationService, dataDir string, maxSize int64) *SubmissionService {
	return &SubmissionService{subs: subs, master: master, audit: audit, calc: calc, dataDir: dataDir, maxSize: maxSize}
}

type UploadInput struct {
	File           multipart.File
	Filename       string
	Size           int64
	PeriodeKode    string
	FaskesID       string
	PreviewHash    string
	IdempotencyKey string
	RequestID      string
}

func (s *SubmissionService) Upload(ctx context.Context, actor *domain.User, in UploadInput) (*domain.Submission, *domain.Job, error) {
	if actor.Role != domain.RolePKMOperator && actor.Role != domain.RolePKMPJ && actor.Role != domain.RoleAdmin {
		return nil, nil, domain.Forbidden("hanya Puskesmas/PJ atau admin yang boleh upload")
	}
	if in.Size > s.maxSize {
		return nil, nil, domain.NewError(http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "ukuran file melebihi batas")
	}
	faskesID := strings.TrimSpace(in.FaskesID)
	if faskesID == "" && actor.FaskesID != nil {
		faskesID = *actor.FaskesID
	}
	if faskesID == "" {
		return nil, nil, domain.Validation("faskes wajib dipilih", nil)
	}
	if actor.Role != domain.RoleAdmin && (actor.FaskesID == nil || *actor.FaskesID != faskesID) {
		return nil, nil, domain.Forbidden("upload hanya untuk faskes sendiri")
	}
	if _, err := s.master.GetFaskes(ctx, faskesID); err != nil {
		return nil, nil, err
	}
	data, err := io.ReadAll(io.LimitReader(in.File, s.maxSize+1))
	if err != nil {
		return nil, nil, err
	}
	if int64(len(data)) > s.maxSize {
		return nil, nil, domain.NewError(http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "ukuran file melebihi batas")
	}
	ext := strings.ToLower(filepath.Ext(in.Filename))
	if ext != ".csv" && ext != ".xlsx" {
		return nil, nil, domain.Validation("format file harus .csv atau .xlsx", nil)
	}
	periodKode := strings.TrimSpace(in.PeriodeKode)
	isFinalTemplate := false
	if ext == ".xlsx" {
		if tahun, ok := finalTemplateYear(data); ok {
			periodKode = strconv.Itoa(tahun)
			isFinalTemplate = true
		}
	}
	period, err := s.master.GetPeriodByKode(ctx, periodKode)
	if err != nil {
		return nil, nil, err
	}
	if period.Status != "open" {
		return nil, nil, domain.Conflict("periode sudah terkunci")
	}
	if key := strings.TrimSpace(in.IdempotencyKey); key != "" {
		if existing, err := s.subs.FindIdempotentSubmission(ctx, key); err == nil && existing != nil {
			return existing, nil, nil
		}
	}
	if in.PreviewHash != "" {
		sum := sha256.Sum256(data)
		if !strings.EqualFold(strings.TrimSpace(in.PreviewHash), hex.EncodeToString(sum[:])) {
			return nil, nil, domain.NewError(http.StatusConflict, "PREVIEW_MISMATCH", "berkas berubah sejak pratinjau; ulangi pratinjau sebelum menyimpan")
		}
	}
	if isFinalTemplate {
		if err := s.validateTemplate(ctx, data, faskesID, period); err != nil {
			return nil, nil, err
		}
	}
	release, err := s.master.GetPublishedRelease(ctx, period.Tahun)
	if err != nil {
		return nil, nil, err
	}
	wf, err := s.master.GetWorkflowVersion(ctx, "wf-default-v2")
	if err != nil {
		return nil, nil, err
	}
	sum := sha256.Sum256(data)
	hash := hex.EncodeToString(sum[:])
	relPath := filepath.Join(fmt.Sprintf("%04d", period.Tahun), fmt.Sprintf("%02d", period.Bulan), hash+ext)
	absPath := filepath.Join(s.dataDir, relPath)
	if err := os.MkdirAll(filepath.Dir(absPath), 0o755); err != nil {
		return nil, nil, err
	}
	if err := os.WriteFile(absPath, data, 0o644); err != nil {
		return nil, nil, err
	}
	mimeType := http.DetectContentType(data)
	if ext == ".csv" {
		mimeType = "text/csv"
	}
	sub, job, err := s.subs.CreateUpload(ctx, domain.CreateUploadParams{
		SubmissionID: uuid.NewString(), PeriodKode: period.Kode, UploaderID: actor.ID,
		FaskesID: faskesID, PeriodeID: period.ID, MasterReleaseID: release.ID,
		WorkflowVersionID: wf.ID, IdempotencyKey: in.IdempotencyKey,
		PreviewHash: in.PreviewHash, Now: now(),
		File: domain.FileObject{
			ID: uuid.NewString(), OriginalName: filepath.Base(in.Filename), SHA256: hash,
			Path: absPath, Mime: &mimeType, Size: int64(len(data)), UploadedBy: &actor.ID,
			ScanStatus: "clean", CreatedAt: now(),
		},
	})
	if err != nil {
		return nil, nil, err
	}
	_ = s.audit.Write(ctx, &actor.ID, "submission.created", "submission", sub.ID, nil, sub, "upload BNBA", in.RequestID)
	return sub, job, nil
}

func (s *SubmissionService) validateTemplate(ctx context.Context, data []byte, faskesID string, period *domain.Periode) error {
	if period.Bulan != 0 {
		return domain.NewError(http.StatusBadRequest, "TEMPLATE_INVALID", "template upload final membutuhkan periode tahunan")
	}
	template, err := ingest.ParseUploadBytes(data)
	if err != nil {
		return domain.NewErrorWithDetails(http.StatusUnprocessableEntity, "TEMPLATE_INVALID", "template tidak dapat dibaca", map[string]any{"cause": err.Error()})
	}
	if strings.TrimSpace(template.Version) == "" {
		return domain.NewError(http.StatusUnprocessableEntity, "TEMPLATE_INVALID", "versi template tidak ditemukan pada sheet _META")
	}
	if _, err := s.master.GetTemplateVersionByKode(ctx, strings.TrimSpace(template.Version)); err != nil {
		return domain.NewErrorWithDetails(http.StatusUnprocessableEntity, "TEMPLATE_INVALID", "versi template tidak dikenal", map[string]any{"version": template.Version})
	}
	temp := &domain.Submission{ID: uuid.NewString(), FaskesID: faskesID, PeriodeID: period.ID}
	classified, err := ingest.NewTemplateClassifier(s.master).Classify(ctx, temp, template.Rows)
	if err != nil {
		return domain.Internal(err)
	}
	invalid := make([]map[string]any, 0)
	for _, row := range classified.Rows {
		if row.Classification == domain.ClassMatched {
			continue
		}
		invalid = append(invalid, map[string]any{
			"row_no": row.RowNo, "kode_indikator": row.KodeIndikatorRaw,
			"periode_id": row.PeriodeID, "scope_type": row.ScopeType, "scope_code": row.ScopeCode,
			"classification": row.Classification, "message": row.ErrorMessage,
		})
	}
	if len(invalid) > 0 {
		return domain.NewErrorWithDetails(http.StatusUnprocessableEntity, "TEMPLATE_INVALID", "template memiliki baris yang perlu diperbaiki", map[string]any{
			"total": len(classified.Rows), "invalid": len(invalid), "rows": invalid,
		})
	}
	for _, row := range classified.Rows {
		exists, err := s.subs.HasTemplateOverlap(ctx, row.MatchedLabelID, row.PeriodeID, row.ScopeType, row.ScopeCode, "")
		if err != nil {
			return domain.Internal(err)
		}
		if exists {
			return domain.NewErrorWithDetails(http.StatusConflict, "CONFLICT", "data untuk IKU, bulan, dan wilayah tersebut sudah ada", map[string]any{
				"row_no": row.RowNo, "label_id": row.MatchedLabelID, "periode_id": row.PeriodeID,
				"scope_type": row.ScopeType, "scope_code": row.ScopeCode,
			})
		}
	}
	return nil
}

type SubmissionDetail struct {
	Submission *domain.Submission          `json:"submission"`
	Rows       []domain.SubmissionRow      `json:"rows"`
	Reviews    []domain.SubmissionReview   `json:"reviews"`
	Revisions  []domain.SubmissionRevision `json:"revisions"`
	AllowedIKU map[string][]domain.Label   `json:"allowed_iku"`
	Groups     []domain.IKUGroupInput      `json:"groups"`
	Blockers   int                         `json:"blockers"`
}

func (s *SubmissionService) Detail(ctx context.Context, id string) (*SubmissionDetail, error) {
	sub, err := s.subs.GetSubmission(ctx, id)
	if err != nil {
		return nil, err
	}
	rows, err := s.subs.GetRows(ctx, id)
	if err != nil {
		return nil, err
	}
	reviews, err := s.subs.ListReviews(ctx, id)
	if err != nil {
		return nil, err
	}
	revisions, err := s.subs.ListRevisions(ctx, id)
	if err != nil {
		return nil, err
	}
	allowed := map[string][]domain.Label{}
	for _, row := range rows {
		if row.MatchedIndikatorID == nil {
			continue
		}
		labels, _ := s.allowedIKUs(ctx, *row.MatchedIndikatorID, sub.MasterReleaseID)
		allowed[row.ID] = labels
	}
	blockers, _ := s.subs.CountBlockingRows(ctx, id)
	groups, _ := s.subs.ListIKUGroups(ctx, id)
	return &SubmissionDetail{Submission: sub, Rows: rows, Reviews: reviews, Revisions: revisions, AllowedIKU: allowed, Groups: groups, Blockers: blockers}, nil
}

func (s *SubmissionService) allowedIKUs(ctx context.Context, indikatorID string, releaseID *string) ([]domain.Label, error) {
	links, err := s.master.ListIndicatorLabels(ctx, indikatorID)
	if err != nil {
		return nil, err
	}
	labels, err := s.master.ListLabels(ctx)
	if err != nil {
		return nil, err
	}
	byID := map[string]domain.Label{}
	for _, l := range labels {
		byID[l.ID] = l
	}
	var out []domain.Label
	for _, link := range links {
		l, ok := byID[link.LabelID]
		if !ok || !l.AllowDirectInput || l.IsRollupOnly || !l.Aktif {
			continue
		}
		if releaseID != nil && l.MasterReleaseID != *releaseID {
			continue
		}
		out = append(out, l)
	}
	return out, nil
}

type UpdateRowInput struct {
	IKUKode  string   `json:"iku_kode"`
	IKUKodes []string `json:"iku_kodes"`
	Reason   string   `json:"reason"`
}

func (s *SubmissionService) UpdateRow(ctx context.Context, actor *domain.User, submissionID, rowID string, in UpdateRowInput, requestID string) (*domain.SubmissionRow, error) {
	sub, err := s.subs.GetSubmission(ctx, submissionID)
	if err != nil {
		return nil, err
	}
	if sub.Status != domain.StatusDraf && sub.Status != domain.StatusDikembalikanPetugas && sub.Status != domain.StatusDikembalikanVerifikator {
		return nil, domain.Conflict("perubahan IKU hanya boleh sebelum submit")
	}
	if actor.Role != domain.RoleAdmin && actor.ID != sub.UploaderID {
		return nil, domain.Forbidden("hanya uploader yang boleh mengubah baris ini")
	}
	row, err := s.subs.GetRow(ctx, rowID)
	if err != nil {
		return nil, err
	}
	if row.SubmissionID != submissionID || row.MatchedIndikatorID == nil {
		return nil, domain.Validation("baris tidak valid", nil)
	}
	codes := in.IKUKodes
	if len(codes) == 0 {
		codes = strings.Split(in.IKUKode, ";")
	}
	labels := make([]domain.Label, 0, len(codes))
	seen := map[string]bool{}
	for _, code := range codes {
		code = strings.TrimSpace(code)
		if code == "" || seen[code] {
			continue
		}
		seen[code] = true
		label, err := s.master.GetLabelByKode(ctx, code, deref(sub.MasterReleaseID))
		if err != nil {
			return nil, err
		}
		if !label.AllowDirectInput || label.IsRollupOnly {
			return nil, domain.Validation("IKU induk/rollup tidak boleh menerima input langsung", map[string]any{"iku_kode": code})
		}
		labels = append(labels, *label)
	}
	if len(labels) == 0 {
		return nil, domain.Validation("minimal satu kode IKU wajib diisi", nil)
	}
	links, err := s.master.ListIndicatorLabels(ctx, *row.MatchedIndikatorID)
	if err != nil {
		return nil, err
	}
	for _, label := range labels {
		ok := false
		for _, link := range links {
			if link.LabelID == label.ID {
				ok = true
				break
			}
		}
		if !ok {
			return nil, domain.Validation("IKU tidak terhubung ke indikator baris ini", map[string]any{"iku_kode": label.Kode})
		}
	}
	before := row
	if err := s.subs.UpdateRowClassification(ctx, rowID, labels[0].ID, domain.ClassMatched, ""); err != nil {
		return nil, err
	}
	after, _ := s.subs.GetRow(ctx, rowID)
	if after != nil {
		if err := s.subs.UpsertIndicatorValueForRow(ctx, after, sub); err != nil {
			return nil, err
		}
	}
	_ = s.audit.Write(ctx, &actor.ID, "submission.row_reclassified", "submission_row", rowID, before, after, in.Reason, requestID)
	return after, nil
}

func (s *SubmissionService) Submit(ctx context.Context, actor *domain.User, id, requestID string) (*domain.Submission, error) {
	sub, err := s.subs.GetSubmission(ctx, id)
	if err != nil {
		return nil, err
	}
	if actor.Role != domain.RoleAdmin && actor.ID != sub.UploaderID {
		return nil, domain.Forbidden("hanya uploader yang boleh mengirim submission")
	}
	if sub.Status != domain.StatusDraf && sub.Status != domain.StatusDikembalikanPetugas && sub.Status != domain.StatusDikembalikanVerifikator {
		return nil, domain.Conflict("submission tidak dalam status draf/dikembalikan")
	}
	blockers, err := s.subs.CountBlockingRows(ctx, id)
	if err != nil {
		return nil, err
	}
	if blockers > 0 {
		return nil, domain.Validation("masih ada baris yang perlu dikoreksi", map[string]any{"blockers": blockers})
	}
	if err := s.subs.UpdateSubmissionStatus(ctx, id, domain.StatusDikirim, domain.StepApprovePKM); err != nil {
		return nil, err
	}
	_ = s.subs.CreateReview(ctx, &domain.SubmissionReview{
		SubmissionID: id, Step: string(domain.StepDraftPKM), ReviewerID: &actor.ID,
		Action: "submit", Notes: strPtr("Dikirim ke approval Puskesmas"), CreatedAt: now(),
	})
	updated, _ := s.subs.GetSubmission(ctx, id)
	_ = s.audit.Write(ctx, &actor.ID, "submission.submitted", "submission", id, sub, updated, "", requestID)
	return updated, nil
}

type DecisionInput struct {
	Action     string `json:"action"`
	Notes      string `json:"notes"`
	ReasonCode string `json:"reason_code"`
	RequestID  string `json:"-"`
}

func (s *SubmissionService) Decision(ctx context.Context, actor *domain.User, id string, in DecisionInput) (*domain.Submission, error) {
	sub, err := s.subs.GetSubmission(ctx, id)
	if err != nil {
		return nil, err
	}
	action := strings.ToLower(strings.TrimSpace(in.Action))
	if action != "approve" && action != "return" {
		return nil, domain.Validation("action harus approve atau return", nil)
	}
	notes := strings.TrimSpace(in.Notes)
	if action == "return" && notes == "" {
		return nil, domain.Validation("catatan wajib diisi saat return", nil)
	}
	var nextStatus domain.SubmissionStatus
	var nextStep domain.WorkflowStep
	var step string
	switch sub.Status {
	case domain.StatusDikirim:
		if sub.Step == domain.StepApprovePKM {
			if actor.Role != domain.RolePKMApprover {
				return nil, domain.Forbidden("hanya approver Puskesmas yang boleh memutuskan tahap ini")
			}
			if actor.FaskesID == nil || *actor.FaskesID != sub.FaskesID {
				return nil, domain.Forbidden("submission di luar faskes approver")
			}
			if actor.ID == sub.UploaderID {
				return nil, domain.Forbidden("tidak boleh menyetujui submission sendiri")
			}
			step = string(domain.StepApprovePKM)
			if action == "approve" {
				nextStatus, nextStep = domain.StatusDikirim, domain.StepVerifyDinas
			} else {
				nextStatus, nextStep = domain.StatusDikembalikanPetugas, domain.StepDraftPKM
			}
			break
		}
		if sub.Step != domain.StepVerifyDinas {
			return nil, domain.Conflict("submission tidak berada pada tahap verifikasi Dinas")
		}
		if actor.Role != domain.RoleVerifier && actor.Role != domain.RoleAdmin {
			return nil, domain.Forbidden("hanya verifikator Dinas yang boleh memutuskan tahap ini")
		}
		step = string(domain.StepVerifyDinas)
		if action == "approve" {
			nextStatus, nextStep = domain.StatusDiverifikasi, domain.StepValidateKabid
		} else {
			nextStatus, nextStep = domain.StatusDikembalikanPetugas, domain.StepDraftPKM
		}
	case domain.StatusDiverifikasi:
		if actor.Role != domain.RoleKabid && actor.Role != domain.RoleSekretaris && actor.Role != domain.RoleAdmin {
			return nil, domain.Forbidden("hanya Kabid/Sekretaris yang boleh memutuskan tahap ini")
		}
		step = string(domain.StepValidateKabid)
		if action == "approve" {
			if notes == "" {
				return nil, domain.Validation("catatan penerimaan wajib diisi saat final", nil)
			}
			nextStatus, nextStep = domain.StatusFinal, domain.StepFinal
		} else {
			nextStatus, nextStep = domain.StatusDikembalikanVerifikator, domain.StepVerifyDinas
		}
	default:
		return nil, domain.Conflict("submission tidak berada pada tahap approval")
	}
	if err := s.subs.UpdateSubmissionStatus(ctx, id, nextStatus, nextStep); err != nil {
		return nil, err
	}
	if nextStatus == domain.StatusFinal {
		if _, err := s.calc.CalculatePeriod(ctx, sub.PeriodeID, "submission.final"); err != nil {
			// Jangan biarkan submission final tanpa nilai dashboard. Kembalikan
			// ke tahap validasi agar approver dapat mencoba lagi.
			_ = s.subs.UpdateSubmissionStatus(ctx, id, domain.StatusDiverifikasi, domain.StepValidateKabid)
			return nil, domain.Internal(fmt.Errorf("kalkulasi final gagal: %w", err))
		}
	}
	_ = s.subs.CreateReview(ctx, &domain.SubmissionReview{
		SubmissionID: id, Step: step, ReviewerID: &actor.ID, Action: action,
		Notes: strPtr(notes), DetailsJSON: strPtr(in.ReasonCode), CreatedAt: now(),
	})
	updated, _ := s.subs.GetSubmission(ctx, id)
	_ = s.audit.Write(ctx, &actor.ID, "submission."+action, "submission", id, sub, updated, notes, in.RequestID)
	return updated, nil
}

func (s *SubmissionService) Delete(ctx context.Context, actor *domain.User, id, requestID string) error {
	sub, err := s.subs.GetSubmission(ctx, id)
	if err != nil {
		return err
	}
	if actor.Role != domain.RoleAdmin && actor.ID != sub.UploaderID {
		return domain.Forbidden("hanya pengunggah yang boleh menghapus submission ini")
	}
	canDelete := sub.Status == domain.StatusDraf ||
		sub.Status == domain.StatusDikembalikanPetugas ||
		sub.Status == domain.StatusDikembalikanVerifikator ||
		(sub.Status == domain.StatusDikirim && sub.Step == domain.StepApprovePKM)
	if !canDelete {
		return domain.Conflict("submission yang sudah diproses approval tidak dapat dihapus")
	}
	if err := s.subs.DeleteSubmission(ctx, id); err != nil {
		return err
	}
	_ = s.audit.Write(ctx, &actor.ID, "submission.deleted", "submission", id, sub, nil, "Hapus pengajuan oleh pengunggah", requestID)
	return nil
}

func (s *SubmissionService) List(ctx context.Context, f domain.SubmissionFilter) ([]domain.Submission, error) {
	if f.Limit <= 0 || f.Limit > 200 {
		f.Limit = 100
	}
	return s.subs.ListSubmissions(ctx, f)
}

func (s *SubmissionService) Revisions(ctx context.Context, id string) ([]domain.SubmissionRevision, error) {
	return s.subs.ListRevisions(ctx, id)
}

func (s *SubmissionService) Reviews(ctx context.Context, id string) ([]domain.SubmissionReview, error) {
	return s.subs.ListReviews(ctx, id)
}

func deref(p *string) string {
	if p == nil {
		return ""
	}
	return *p
}

// finalTemplateYear mendeteksi template upload final dari header sheet DATA.
// Jika terdeteksi, submission memakai periode tahunan sesuai kolom TAHUN.
func finalTemplateYear(data []byte) (int, bool) {
	f, err := excelize.OpenReader(bytes.NewReader(data))
	if err != nil {
		return 0, false
	}
	defer f.Close()
	rows, err := f.GetRows("DATA")
	if err != nil || len(rows) < 2 {
		return 0, false
	}
	headers := map[string]int{}
	for i, h := range rows[0] {
		headers[strings.ToUpper(strings.TrimSpace(h))] = i
	}
	for _, key := range []string{"INDIKATOR", "KODE_INDIKATOR", "TAHUN", "PERIODE", "KODE_WILAYAH", "TIPE_NILAI"} {
		if _, ok := headers[key]; !ok {
			return 0, false
		}
	}
	if _, legacy := headers["KODE_IKU"]; legacy {
		return 0, false
	}
	year, err := strconv.Atoi(strings.TrimSpace(rows[1][headers["TAHUN"]]))
	if err != nil || year < 2000 || year > 2100 {
		return 0, false
	}
	return year, true
}
