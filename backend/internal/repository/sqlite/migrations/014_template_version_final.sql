-- Versi template upload final yang diterima server.
-- Baris lama 2026-11-25-final diganti agar unggahan template final tidak
-- ditolak sebagai versi tak dikenal.
INSERT INTO template_version
  (id, kode, checksum, schema_json, master_release_id, aktif, created_at)
VALUES
  ('tv-2026-final', '2026-11-26-final', NULL, NULL, 'mr-2026', 1, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
ON CONFLICT(id) DO UPDATE SET
  kode = excluded.kode,
  aktif = 1;
