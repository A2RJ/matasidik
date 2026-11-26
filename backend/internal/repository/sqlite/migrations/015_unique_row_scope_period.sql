-- Satu IKU + bulan + desa/kecamatan hanya boleh muncul pada satu submission.
-- Indeks parsial menjaga anti-double-count di level database bila dua worker
-- memproses file yang overlap hampir bersamaan.
CREATE UNIQUE INDEX IF NOT EXISTS ux_submission_row_month_scope
  ON submission_row (
    matched_label_id,
    periode_id,
    scope_type,
    COALESCE(scope_code, '')
  )
  WHERE classification_status = 'MATCHED' AND periode_id IS NOT NULL;
