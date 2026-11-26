-- Metadata for the IKU/tahun group. The group stores the aggregation type and
-- unit so preview/report can display the right value without guessing.
ALTER TABLE submission_iku_group ADD COLUMN tipe_nilai TEXT;
ALTER TABLE submission_iku_group ADD COLUMN satuan TEXT;
