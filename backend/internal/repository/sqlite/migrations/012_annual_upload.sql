-- Template upload final / annual submission foundation.
-- Satu file = satu submission tahunan; detail baris menyimpan bulan.
-- Perubahan ini aditif agar alur pilot lama tetap berjalan.

ALTER TABLE submission ADD COLUMN preview_hash TEXT;
ALTER TABLE submission ADD COLUMN tahun INTEGER;

ALTER TABLE submission_row ADD COLUMN periode_id TEXT REFERENCES periode(id);
ALTER TABLE submission_row ADD COLUMN iku_group_id TEXT;
ALTER TABLE submission_row ADD COLUMN kode_wilayah_raw TEXT;
ALTER TABLE submission_row ADD COLUMN tipe_nilai_raw TEXT;
ALTER TABLE submission_row ADD COLUMN satuan_raw TEXT;
ALTER TABLE submission_row ADD COLUMN target_raw REAL;
ALTER TABLE submission_row ADD COLUMN kategori_raw TEXT;
ALTER TABLE submission_row ADD COLUMN source_sheet TEXT;
ALTER TABLE submission_row ADD COLUMN source_row INTEGER;
ALTER TABLE submission_row ADD COLUMN source_col INTEGER;

ALTER TABLE indicator_value ADD COLUMN iku_group_id TEXT;

CREATE TABLE IF NOT EXISTS submission_iku_group (
  id TEXT PRIMARY KEY,
  submission_id TEXT NOT NULL REFERENCES submission(id),
  label_id TEXT NOT NULL REFERENCES label(id),
  indikator_id TEXT REFERENCES indikator(id),
  periode_id TEXT NOT NULL REFERENCES periode(id),
  row_count INTEGER NOT NULL DEFAULT 0,
  numerator REAL NOT NULL DEFAULT 0,
  denominator REAL NOT NULL DEFAULT 0,
  value REAL,
  status TEXT NOT NULL DEFAULT 'COMPLETE',
  group_hash TEXT,
  created_at TEXT NOT NULL,
  UNIQUE (submission_id, label_id)
);

CREATE INDEX IF NOT EXISTS ix_submission_iku_group_submission
  ON submission_iku_group(submission_id);
CREATE INDEX IF NOT EXISTS ix_submission_iku_group_label
  ON submission_iku_group(label_id, periode_id);

CREATE TABLE IF NOT EXISTS indikator_alias (
  alias TEXT PRIMARY KEY,
  indikator_id TEXT NOT NULL REFERENCES indikator(id),
  sumber TEXT,
  aktif INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_indikator_alias_indikator
  ON indikator_alias(indikator_id);

CREATE TABLE IF NOT EXISTS template_version (
  id TEXT PRIMARY KEY,
  kode TEXT NOT NULL UNIQUE,
  checksum TEXT,
  schema_json TEXT,
  master_release_id TEXT REFERENCES master_release(id),
  aktif INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);
