package sqlite

import (
	"context"
	"database/sql"
	"fmt"

	"github.com/google/uuid"

	"matasidik/backend/internal/domain"
)

func (s *Store) ListWilayah(ctx context.Context) ([]domain.Wilayah, error) {
	var out []domain.Wilayah
	err := s.db.SelectContext(ctx, &out, `SELECT id, kode, nama, level, parent_id FROM wilayah ORDER BY level, nama`)
	return out, err
}

func (s *Store) ListFaskes(ctx context.Context) ([]domain.Faskes, error) {
	var out []domain.Faskes
	err := s.db.SelectContext(ctx, &out, `SELECT id, kode, nama, wilayah_id, jenis, aktif FROM faskes WHERE aktif = 1 ORDER BY nama`)
	return out, err
}

func (s *Store) GetFaskes(ctx context.Context, id string) (*domain.Faskes, error) {
	var out domain.Faskes
	err := s.db.GetContext(ctx, &out, `SELECT id, kode, nama, wilayah_id, jenis, aktif FROM faskes WHERE id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("faskes")
	}
	return &out, err
}

func (s *Store) ListBidang(ctx context.Context) ([]domain.Bidang, error) {
	var out []domain.Bidang
	err := s.db.SelectContext(ctx, &out, `SELECT id, kode, nama, jenis, parent_id, aktif
		FROM bidang ORDER BY jenis, nama`)
	return out, err
}

func (s *Store) GetBidang(ctx context.Context, id string) (*domain.Bidang, error) {
	var out domain.Bidang
	err := s.db.GetContext(ctx, &out, `SELECT id, kode, nama, jenis, parent_id, aktif
		FROM bidang WHERE id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("bidang")
	}
	return &out, err
}

func (s *Store) CreateBidang(ctx context.Context, b *domain.Bidang) error {
	if b.ID == "" {
		b.ID = uuid.NewString()
	}
	if b.Jenis == "" {
		b.Jenis = "bidang"
	}
	if !b.Aktif {
		b.Aktif = true
	}
	_, err := s.db.ExecContext(ctx, `INSERT INTO bidang (id, kode, nama, jenis, parent_id, aktif)
		VALUES (?, ?, ?, ?, ?, ?)`,
		b.ID, b.Kode, b.Nama, b.Jenis, nullString(b.ParentID), b.Aktif)
	return err
}

func (s *Store) UpdateBidang(ctx context.Context, b *domain.Bidang) error {
	_, err := s.db.ExecContext(ctx, `UPDATE bidang SET kode = ?, nama = ?, jenis = ?,
		parent_id = ?, aktif = ? WHERE id = ?`,
		b.Kode, b.Nama, b.Jenis, nullString(b.ParentID), b.Aktif, b.ID)
	return err
}

func (s *Store) ListDashboardCategories(ctx context.Context) ([]domain.DashboardCategory, error) {
	var out []domain.DashboardCategory
	err := s.db.SelectContext(ctx, &out, `SELECT id, kode, nama, jenis, urutan, aktif, is_system,
		config_json, created_at, updated_at FROM dashboard_category ORDER BY urutan, kode`)
	return out, err
}

func (s *Store) GetDashboardCategoryByKode(ctx context.Context, kode string) (*domain.DashboardCategory, error) {
	var out domain.DashboardCategory
	err := s.db.GetContext(ctx, &out, `SELECT id, kode, nama, jenis, urutan, aktif, is_system,
		config_json, created_at, updated_at FROM dashboard_category WHERE kode = ?`, kode)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("kategori dashboard")
	}
	return &out, err
}

func (s *Store) GetDashboardCategoryByID(ctx context.Context, id string) (*domain.DashboardCategory, error) {
	var out domain.DashboardCategory
	err := s.db.GetContext(ctx, &out, `SELECT id, kode, nama, jenis, urutan, aktif, is_system,
		config_json, created_at, updated_at FROM dashboard_category WHERE id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("kategori dashboard")
	}
	return &out, err
}

func (s *Store) CreateDashboardCategory(ctx context.Context, c *domain.DashboardCategory) error {
	if c.ID == "" {
		c.ID = uuid.NewString()
	}
	if c.Jenis == "" {
		c.Jenis = "LABEL"
	}
	_, err := s.db.ExecContext(ctx, `INSERT INTO dashboard_category
		(id, kode, nama, jenis, urutan, aktif, is_system, config_json, created_at, updated_at)
		VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
		c.ID, c.Kode, c.Nama, c.Jenis, c.Urutan, c.Aktif, c.IsSystem,
		nullString(c.ConfigJSON), c.CreatedAt, c.UpdatedAt)
	return err
}

func (s *Store) UpdateDashboardCategory(ctx context.Context, c *domain.DashboardCategory) error {
	_, err := s.db.ExecContext(ctx, `UPDATE dashboard_category SET nama = ?, jenis = ?, urutan = ?,
		aktif = ?, config_json = ?, updated_at = ? WHERE id = ?`,
		c.Nama, c.Jenis, c.Urutan, c.Aktif, nullString(c.ConfigJSON), c.UpdatedAt, c.ID)
	return err
}

func (s *Store) ListPeriods(ctx context.Context) ([]domain.Periode, error) {
	var out []domain.Periode
	err := s.db.SelectContext(ctx, &out, `SELECT id, tahun, bulan, kode, status, is_late_allowed FROM periode ORDER BY tahun DESC, bulan DESC`)
	return out, err
}

func (s *Store) GetPeriodByKode(ctx context.Context, kode string) (*domain.Periode, error) {
	var out domain.Periode
	err := s.db.GetContext(ctx, &out, `SELECT id, tahun, bulan, kode, status, is_late_allowed FROM periode WHERE kode = ?`, kode)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("periode")
	}
	return &out, err
}

func (s *Store) GetPeriodByID(ctx context.Context, id string) (*domain.Periode, error) {
	var out domain.Periode
	err := s.db.GetContext(ctx, &out, `SELECT id, tahun, bulan, kode, status, is_late_allowed FROM periode WHERE id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("periode")
	}
	return &out, err
}

func (s *Store) DefaultPeriodID(ctx context.Context) (string, error) {
	var id string
	err := s.db.GetContext(ctx, &id, `SELECT periode_id FROM submission
		WHERE status = 'final' ORDER BY updated_at DESC LIMIT 1`)
	if err == nil {
		return id, nil
	}
	if err != sql.ErrNoRows {
		return "", err
	}
	err = s.db.GetContext(ctx, &id, `SELECT id FROM periode ORDER BY tahun DESC, bulan DESC LIMIT 1`)
	if err == sql.ErrNoRows {
		return "", nil
	}
	return id, err
}

func (s *Store) GetPublishedRelease(ctx context.Context, tahun int) (*domain.MasterRelease, error) {
	var out domain.MasterRelease
	err := s.db.GetContext(ctx, &out, `SELECT id, tahun, status, published_at, published_by
		FROM master_release WHERE tahun = ? AND status = 'published' ORDER BY published_at DESC LIMIT 1`, tahun)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("master release")
	}
	return &out, err
}

func (s *Store) GetMasterRelease(ctx context.Context, id string) (*domain.MasterRelease, error) {
	var out domain.MasterRelease
	err := s.db.GetContext(ctx, &out, `SELECT id, tahun, status, published_at, published_by FROM master_release WHERE id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("master release")
	}
	return &out, err
}

func (s *Store) GetWorkflowVersion(ctx context.Context, id string) (*domain.WorkflowVersion, error) {
	var out domain.WorkflowVersion
	err := s.db.GetContext(ctx, &out, `SELECT id, kode, version_no, steps_json, status, published_at FROM workflow_version WHERE id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("workflow version")
	}
	return &out, err
}

func (s *Store) ListLabels(ctx context.Context) ([]domain.Label, error) {
	var out []domain.Label
	err := s.db.SelectContext(ctx, &out, `SELECT l.id, l.kode, l.nama, l.tipe, l.category_id,
		l.parent_id, l.master_release_id, l.aggregation_method, l.allow_direct_input,
		l.is_rollup_only, l.pj_bidang_id, l.level, l.path, l.aktif,
		l.berlaku_dari, l.berlaku_sampai, c.kode AS category_kode, c.nama AS category_nama
		FROM label l LEFT JOIN dashboard_category c ON c.id = l.category_id
		WHERE l.aktif = 1 ORDER BY l.level, l.kode`)
	return out, err
}

func (s *Store) GetLabelByID(ctx context.Context, id string) (*domain.Label, error) {
	var out domain.Label
	err := s.db.GetContext(ctx, &out, `SELECT l.id, l.kode, l.nama, l.tipe, l.category_id,
		l.parent_id, l.master_release_id, l.aggregation_method, l.allow_direct_input,
		l.is_rollup_only, l.pj_bidang_id, l.level, l.path, l.aktif,
		l.berlaku_dari, l.berlaku_sampai, c.kode AS category_kode, c.nama AS category_nama
		FROM label l LEFT JOIN dashboard_category c ON c.id = l.category_id
		WHERE l.id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("label")
	}
	return &out, err
}

func (s *Store) GetLabelByKode(ctx context.Context, kode, releaseID string) (*domain.Label, error) {
	var out domain.Label
	err := s.db.GetContext(ctx, &out, `SELECT l.id, l.kode, l.nama, l.tipe, l.category_id,
		l.parent_id, l.master_release_id, l.aggregation_method, l.allow_direct_input,
		l.is_rollup_only, l.pj_bidang_id, l.level, l.path, l.aktif,
		l.berlaku_dari, l.berlaku_sampai, c.kode AS category_kode, c.nama AS category_nama
		FROM label l LEFT JOIN dashboard_category c ON c.id = l.category_id
		WHERE l.kode = ? AND l.master_release_id = ? AND l.aktif = 1`, kode, releaseID)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("label")
	}
	return &out, err
}

func (s *Store) ListIndicators(ctx context.Context) ([]domain.Indikator, error) {
	var out []domain.Indikator
	err := s.db.SelectContext(ctx, &out, `SELECT i.id, i.kode, i.nama, i.satuan, i.tipe_nilai, i.definisi,
		i.numerator_label, i.denominator_label, i.sifat_input, i.frekuensi, i.pj_bidang_id,
		i.pj_timker_id, COALESCE(t.nama, i.pj_timker) AS pj_timker, i.aktif
		FROM indikator i LEFT JOIN bidang t ON t.id = i.pj_timker_id
		WHERE i.aktif = 1 ORDER BY i.kode`)
	return out, err
}

func (s *Store) GetIndicatorByID(ctx context.Context, id string) (*domain.Indikator, error) {
	var out domain.Indikator
	err := s.db.GetContext(ctx, &out, `SELECT i.id, i.kode, i.nama, i.satuan, i.tipe_nilai, i.definisi,
		i.numerator_label, i.denominator_label, i.sifat_input, i.frekuensi, i.pj_bidang_id,
		i.pj_timker_id, COALESCE(t.nama, i.pj_timker) AS pj_timker, i.aktif
		FROM indikator i LEFT JOIN bidang t ON t.id = i.pj_timker_id
		WHERE i.id = ?`, id)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("indikator")
	}
	return &out, err
}

func (s *Store) GetIndicatorByKode(ctx context.Context, kode string) (*domain.Indikator, error) {
	var out domain.Indikator
	err := s.db.GetContext(ctx, &out, `SELECT i.id, i.kode, i.nama, i.satuan, i.tipe_nilai, i.definisi,
		i.numerator_label, i.denominator_label, i.sifat_input, i.frekuensi, i.pj_bidang_id,
		i.pj_timker_id, COALESCE(t.nama, i.pj_timker) AS pj_timker, i.aktif
		FROM indikator i LEFT JOIN bidang t ON t.id = i.pj_timker_id
		WHERE i.kode = ? AND i.aktif = 1`, kode)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("indikator")
	}
	return &out, err
}

func (s *Store) GetTemplateVersionByKode(ctx context.Context, kode string) (*domain.TemplateVersion, error) {
	var out domain.TemplateVersion
	err := s.db.GetContext(ctx, &out, `SELECT id, kode, checksum, schema_json, master_release_id, aktif, created_at
		FROM template_version WHERE kode = ? AND aktif = 1`, kode)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("versi template")
	}
	return &out, err
}

func (s *Store) GetIndicatorByAlias(ctx context.Context, alias string) (*domain.Indikator, error) {
	var out domain.Indikator
	err := s.db.GetContext(ctx, &out, `SELECT i.id, i.kode, i.nama, i.satuan, i.tipe_nilai, i.definisi,
		i.numerator_label, i.denominator_label, i.sifat_input, i.frekuensi, i.pj_bidang_id,
		i.pj_timker_id, COALESCE(t.nama, i.pj_timker) AS pj_timker, i.aktif
		FROM indikator i
		JOIN indikator_alias a ON a.indikator_id = i.id
		LEFT JOIN bidang t ON t.id = i.pj_timker_id
		WHERE a.alias = ? AND a.aktif = 1 AND i.aktif = 1`, alias)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("indikator")
	}
	return &out, err
}

func (s *Store) ListIndicatorLabels(ctx context.Context, indikatorID string) ([]domain.IndikatorLabel, error) {
	var out []domain.IndikatorLabel
	err := s.db.SelectContext(ctx, &out, `SELECT indikator_id, label_id, bobot, is_primary
		FROM indikator_label WHERE indikator_id = ?`, indikatorID)
	return out, err
}

func (s *Store) ListIndicatorAliases(ctx context.Context) ([]domain.IndikatorAlias, error) {
	var out []domain.IndikatorAlias
	err := s.db.SelectContext(ctx, &out, `SELECT alias, indikator_id
		FROM indikator_alias WHERE aktif = 1 ORDER BY alias`)
	return out, err
}

func (s *Store) ListAllIndicatorLabels(ctx context.Context) ([]domain.IndikatorLabel, error) {
	var out []domain.IndikatorLabel
	err := s.db.SelectContext(ctx, &out, `SELECT indikator_id, label_id, bobot, is_primary
		FROM indikator_label ORDER BY indikator_id, is_primary DESC, label_id`)
	return out, err
}

func (s *Store) ListIndicatorLabelsForLabel(ctx context.Context, labelID string) ([]domain.IndikatorLabel, error) {
	var out []domain.IndikatorLabel
	err := s.db.SelectContext(ctx, &out, `SELECT indikator_id, label_id, bobot, is_primary
		FROM indikator_label WHERE label_id = ?`, labelID)
	return out, err
}

func (s *Store) ListIKUComponents(ctx context.Context, parentLabelID string) ([]domain.IKUComponent, error) {
	var out []domain.IKUComponent
	err := s.db.SelectContext(ctx, &out, `SELECT id, parent_label_id, tipe_komponen, komponen_id, bobot, sort
		FROM iku_komponen WHERE parent_label_id = ? ORDER BY sort`, parentLabelID)
	return out, err
}

func (s *Store) ListTargets(ctx context.Context, periodeID string) ([]domain.Target, error) {
	var out []domain.Target
	q := `SELECT id, label_id, indikator_id, periode_id, scope_type,
		scope_id, target_tahunan, target_bulanan, target_layanan_tahunan,
		target_layanan_bulanan FROM target`
	args := []any{}
	if periodeID != "" {
		q += ` WHERE periode_id = ?`
		args = append(args, periodeID)
	}
	q += ` ORDER BY id`
	err := s.db.SelectContext(ctx, &out, q, args...)
	return out, err
}

func (s *Store) ListDashboardRows(ctx context.Context) ([]domain.DashboardRow, error) {
	var out []domain.DashboardRow
	err := s.db.SelectContext(ctx, &out, `SELECT id, kode, label_id, indikator_id, urutan, target,
		baseline_json, format_json FROM dashboard_row ORDER BY urutan`)
	return out, err
}

func (s *Store) GetDashboardRowByKode(ctx context.Context, kode string) (*domain.DashboardRow, error) {
	var out domain.DashboardRow
	err := s.db.GetContext(ctx, &out, `SELECT id, kode, label_id, indikator_id, urutan, target,
		baseline_json, format_json FROM dashboard_row WHERE kode = ?`, kode)
	if err == sql.ErrNoRows {
		return nil, domain.NotFound("baris dashboard")
	}
	return &out, err
}

func (s *Store) CreateIndicator(ctx context.Context, indikator *domain.Indikator, labelIDs []string, primaryLabelID string) error {
	if indikator.ID == "" {
		indikator.ID = uuid.NewString()
	}
	if primaryLabelID == "" && len(labelIDs) > 0 {
		primaryLabelID = labelIDs[0]
	}
	tx, err := s.db.BeginTxx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	if _, err := tx.ExecContext(ctx, `INSERT INTO indikator
		(id, kode, nama, satuan, tipe_nilai, definisi, numerator_label, denominator_label, sifat_input, frekuensi,
		 pj_bidang_id, pj_timker_id, pj_timker, aktif)
		VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
		indikator.ID, indikator.Kode, indikator.Nama, indikator.Satuan, indikator.TipeNilai, indikator.Definisi,
		indikator.NumeratorLabel, indikator.DenominatorLabel, indikator.SifatInput, indikator.Frekuensi,
		indikator.PJBidangID, indikator.PJTimkerID, indikator.PJTimker, indikator.Aktif); err != nil {
		return fmt.Errorf("simpan indikator: %w", err)
	}
	for _, labelID := range labelIDs {
		isPrimary := 0
		if labelID == primaryLabelID {
			isPrimary = 1
		}
		if _, err := tx.ExecContext(ctx, `INSERT INTO indikator_label(indikator_id, label_id, bobot, is_primary)
			VALUES (?, ?, 1, ?)`, indikator.ID, labelID, isPrimary); err != nil {
			return fmt.Errorf("hubungkan label: %w", err)
		}
	}
	return tx.Commit()
}

func (s *Store) CreateLabel(ctx context.Context, label *domain.Label) error {
	if label.ID == "" {
		label.ID = uuid.NewString()
	}
	_, err := s.db.ExecContext(ctx, `INSERT INTO label
		(id, kode, nama, tipe, category_id, parent_id, master_release_id, aggregation_method,
		 allow_direct_input, is_rollup_only, pj_bidang_id, level, path, aktif,
		 berlaku_dari, berlaku_sampai)
		VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
		label.ID, label.Kode, label.Nama, label.Tipe, nullString(label.CategoryID), label.ParentID,
		label.MasterReleaseID, label.AggregationMethod, label.AllowDirectInput, label.IsRollupOnly,
		label.PJBidangID, label.Level, label.Path, label.Aktif,
		label.BerlakuDari, label.BerlakuSampai)
	return err
}

func (s *Store) UpdateLabel(ctx context.Context, label *domain.Label) error {
	_, err := s.db.ExecContext(ctx, `UPDATE label SET nama = ?, tipe = ?, category_id = ?,
		parent_id = ?, aggregation_method = ?, allow_direct_input = ?, is_rollup_only = ?,
		pj_bidang_id = ?, aktif = ?, berlaku_dari = ?, berlaku_sampai = ?
		WHERE id = ?`,
		label.Nama, label.Tipe, nullString(label.CategoryID), label.ParentID,
		label.AggregationMethod, label.AllowDirectInput, label.IsRollupOnly,
		label.PJBidangID, label.Aktif, label.BerlakuDari,
		label.BerlakuSampai, label.ID)
	return err
}

func (s *Store) UpsertTarget(ctx context.Context, target *domain.Target) error {
	var existingID string
	err := s.db.GetContext(ctx, &existingID, `SELECT id FROM target
		WHERE COALESCE(label_id,'') = COALESCE(?,'')
		  AND COALESCE(indikator_id,'') = COALESCE(?,'')
		  AND periode_id = ? AND scope_type = ? AND COALESCE(scope_id,'') = COALESCE(?,'')`,
		target.LabelID, target.IndikatorID, target.PeriodeID, target.ScopeType, target.ScopeID)
	if err != nil && err != sql.ErrNoRows {
		return err
	}
	if existingID != "" {
		target.ID = existingID
		_, err = s.db.ExecContext(ctx, `UPDATE target SET target_tahunan = ?, target_bulanan = ?,
			target_layanan_tahunan = ?, target_layanan_bulanan = ? WHERE id = ?`,
			target.TargetTahunan, target.TargetBulanan, nullFloat(target.TargetLayananTahunan),
			nullFloat(target.TargetLayananBulanan), target.ID)
		return err
	}
	if target.ID == "" {
		target.ID = uuid.NewString()
	}
	_, err = s.db.ExecContext(ctx, `INSERT INTO target
		(id, label_id, indikator_id, periode_id, scope_type, scope_id, target_tahunan, target_bulanan,
		 target_layanan_tahunan, target_layanan_bulanan)
		VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
		target.ID, target.LabelID, target.IndikatorID, target.PeriodeID, target.ScopeType,
		target.ScopeID, target.TargetTahunan, target.TargetBulanan,
		nullFloat(target.TargetLayananTahunan), nullFloat(target.TargetLayananBulanan))
	return err
}
