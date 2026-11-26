package service_test

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"os"
	"path/filepath"
	"testing"

	"github.com/xuri/excelize/v2"

	"matasidik/backend/internal/domain"
	"matasidik/backend/internal/service"
	"matasidik/backend/internal/worker"
)

func finalTemplateHeaders() []any {
	return []any{
		"NO", "INDIKATOR", "KATEGORI", "KODE_INDIKATOR", "TAHUN", "PERIODE",
		"KODE_WILAYAH", "PUSKESMAS", "KECAMATAN", "DESA", "TIPE_NILAI",
		"NUMERATOR", "DENOMINATOR", "NILAI", "SATUAN", "TARGET_TAHUNAN",
	}
}

func writeFinalTemplate(t *testing.T, version string) string {
	t.Helper()
	f := excelize.NewFile()
	defer f.Close()
	_ = f.SetSheetName("Sheet1", "DATA")
	_ = f.SetSheetRow("DATA", "A1", ptrRow(finalTemplateHeaders()))
	row := []any{
		1, "[IND-001] Ibu Hamil", "SPM", "IND-001", 2026, "06/2026",
		"5201.01.01", "PKM Taliwang", "Taliwang", "Dalam", "RASIO",
		45, 100, 45, "%", 100,
	}
	_ = f.SetSheetRow("DATA", "A2", &row)
	_, _ = f.NewSheet("_META")
	_ = f.SetSheetRow("_META", "A1", &[]any{"KEY", "VALUE"})
	_ = f.SetSheetRow("_META", "A2", &[]any{"TEMPLATE_VERSION", version})
	path := filepath.Join(t.TempDir(), "template-final.xlsx")
	if err := f.SaveAs(path); err != nil {
		t.Fatal(err)
	}
	return path
}

func ptrRow(values []any) *[]any { return &values }

func fileHash(t *testing.T, path string) string {
	t.Helper()
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	sum := sha256.Sum256(data)
	return hex.EncodeToString(sum[:])
}

func uploadFinalTemplate(t *testing.T, subs *service.SubmissionService, actor *domain.User, path, previewHash string) (*domain.Submission, *domain.Job, error) {
	t.Helper()
	file, err := os.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil {
		t.Fatal(err)
	}
	return subs.Upload(context.Background(), actor, service.UploadInput{
		File: file, Filename: filepath.Base(path), Size: info.Size(),
		PeriodeKode: "2026", FaskesID: *actor.FaskesID,
		PreviewHash: previewHash, IdempotencyKey: "test-final-template-" + previewHash[:8],
	})
}

func TestTemplateUploadRejectsPreviewMismatchAndUnknownVersion(t *testing.T) {
	ctx := context.Background()
	store := newTestStore(t)
	if _, err := store.SeedDemo(ctx); err != nil {
		t.Fatal(err)
	}
	subs := service.NewSubmissionService(store, store, service.NewAuditService(store), service.NewCalculationService(store, store), t.TempDir(), 15<<20)
	faskesID := "faskes-pkm-taliwang"
	actor := &domain.User{ID: "usr-siti", Role: domain.RolePKMOperator, FaskesID: &faskesID}

	path := writeFinalTemplate(t, "2026-11-26-final")
	_, _, err := uploadFinalTemplate(t, subs, actor, path, "deadbeef")
	var app *domain.AppError
	if !errors.As(err, &app) || app.Code != "PREVIEW_MISMATCH" {
		t.Fatalf("preview mismatch error = %v", err)
	}

	badVersion := writeFinalTemplate(t, "2099-01-01-palsu")
	_, _, err = uploadFinalTemplate(t, subs, actor, badVersion, fileHash(t, badVersion))
	if !errors.As(err, &app) || app.Code != "TEMPLATE_INVALID" {
		t.Fatalf("unknown version error = %v", err)
	}
}

func TestTemplateUploadEndToEndEntersApprovePKM(t *testing.T) {
	ctx := context.Background()
	store := newTestStore(t)
	if _, err := store.SeedDemo(ctx); err != nil {
		t.Fatal(err)
	}
	subs := service.NewSubmissionService(store, store, service.NewAuditService(store), service.NewCalculationService(store, store), t.TempDir(), 15<<20)
	faskesID := "faskes-pkm-taliwang"
	actor := &domain.User{ID: "usr-siti", Role: domain.RolePKMOperator, FaskesID: &faskesID}

	path := writeFinalTemplate(t, "2026-11-26-final")
	sub, job, err := uploadFinalTemplate(t, subs, actor, path, fileHash(t, path))
	if err != nil {
		t.Fatal(err)
	}
	if sub == nil || job == nil {
		t.Fatalf("submission/job kosong")
	}
	w := worker.New("test-worker", store, store, store)
	if _, err := w.ProcessOnce(ctx); err != nil {
		t.Fatal(err)
	}
	updated, err := store.GetSubmission(ctx, sub.ID)
	if err != nil {
		t.Fatal(err)
	}
	if updated.Status != domain.StatusDikirim || updated.Step != domain.StepApprovePKM {
		t.Fatalf("status = %s/%s", updated.Status, updated.Step)
	}
	groups, err := store.ListIKUGroups(ctx, sub.ID)
	if err != nil {
		t.Fatal(err)
	}
	if len(groups) != 1 || groups[0].Value == nil || *groups[0].Value != 45 {
		t.Fatalf("groups = %+v", groups)
	}
}

func TestTemplateUploadDashboardHiddenUntilFinal(t *testing.T) {
	ctx := context.Background()
	store := newTestStore(t)
	if _, err := store.SeedDemo(ctx); err != nil {
		t.Fatal(err)
	}
	audit := service.NewAuditService(store)
	calc := service.NewCalculationService(store, store)
	subs := service.NewSubmissionService(store, store, audit, calc, t.TempDir(), 15<<20)
	dash := service.NewDashboardService(store, store, store)
	faskesID := "faskes-pkm-taliwang"
	actor := &domain.User{ID: "usr-siti", Role: domain.RolePKMOperator, FaskesID: &faskesID}

	path := writeFinalTemplate(t, "2026-11-26-final")
	sub, job, err := uploadFinalTemplate(t, subs, actor, path, fileHash(t, path))
	if err != nil {
		t.Fatal(err)
	}
	if sub == nil || job == nil {
		t.Fatal("submission/job kosong")
	}
	w := worker.New("test-worker", store, store, store)
	if _, err := w.ProcessOnce(ctx); err != nil {
		t.Fatal(err)
	}

	checkHidden := func(stage string) {
		t.Helper()
		items, _, err := dash.SPM(ctx, domain.DashboardFilter{
			PeriodeID: "per-2026-06", ScopeType: "KABUPATEN", ScopeID: "wil-kab-swb",
		})
		if err != nil {
			t.Fatal(err)
		}
		for _, item := range items {
			if item.Kode == "01" && item.Value != nil {
				t.Fatalf("%s: dashboard sudah menampilkan nilai %.2f", stage, *item.Value)
			}
		}
	}
	checkHidden("setelah upload")

	approver, err := store.GetUser(ctx, "usr-kepala-pkm")
	if err != nil {
		t.Fatal(err)
	}
	verifier, err := store.GetUser(ctx, "usr-rina")
	if err != nil {
		t.Fatal(err)
	}
	kabid, err := store.GetUser(ctx, "usr-kabid")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := subs.Decision(ctx, approver, sub.ID, service.DecisionInput{Action: "approve", Notes: "ok"}); err != nil {
		t.Fatal(err)
	}
	checkHidden("setelah approval Puskesmas")
	if _, err := subs.Decision(ctx, verifier, sub.ID, service.DecisionInput{Action: "approve", Notes: "ok"}); err != nil {
		t.Fatal(err)
	}
	checkHidden("setelah verifikasi Dinas")
	if _, err := subs.Decision(ctx, kabid, sub.ID, service.DecisionInput{Action: "approve", Notes: "final"}); err != nil {
		t.Fatal(err)
	}

	items, _, err := dash.SPM(ctx, domain.DashboardFilter{
		PeriodeID: "per-2026-06", ScopeType: "KABUPATEN", ScopeID: "wil-kab-swb",
	})
	if err != nil {
		t.Fatal(err)
	}
	shown := false
	for _, item := range items {
		if item.Kode != "01" {
			continue
		}
		shown = item.Value != nil && *item.Value == 45
	}
	if !shown {
		t.Fatalf("dashboard belum menampilkan nilai 45 setelah final")
	}
	faskesValue, err := store.GetIKUValue(ctx, "lbl-iku-001-01", "per-2026-06", "FASKES", "faskes-pkm-taliwang")
	if err != nil || faskesValue == nil || faskesValue.Value == nil || *faskesValue.Value != 45 {
		t.Fatalf("nilai faskes = %+v err=%v", faskesValue, err)
	}
}

func TestTemplateUploadOwnerCanDeleteBeforeApproval(t *testing.T) {
	ctx := context.Background()
	store := newTestStore(t)
	if _, err := store.SeedDemo(ctx); err != nil {
		t.Fatal(err)
	}
	subs := service.NewSubmissionService(store, store, service.NewAuditService(store), service.NewCalculationService(store, store), t.TempDir(), 15<<20)
	faskesID := "faskes-pkm-taliwang"
	actor := &domain.User{ID: "usr-siti", Role: domain.RolePKMOperator, FaskesID: &faskesID}
	path := writeFinalTemplate(t, "2026-11-26-final")
	sub, job, err := uploadFinalTemplate(t, subs, actor, path, fileHash(t, path))
	if err != nil {
		t.Fatal(err)
	}
	w := worker.New("test-worker", store, store, store)
	if _, err := w.ProcessOnce(ctx); err != nil {
		t.Fatal(err)
	}
	if sub == nil || job == nil {
		t.Fatal("submission/job kosong")
	}
	if err := subs.Delete(ctx, actor, sub.ID, ""); err != nil {
		t.Fatal(err)
	}
	if _, err := store.GetSubmission(ctx, sub.ID); err == nil {
		t.Fatal("submission masih ada setelah dihapus")
	}
}
