-- Tahap 5 (Sprint 2): tabel Gold Kasus 19 untuk SQLite. Dimuat setelah silver_sqlite.sql dan memakai
-- tabel dimensi seri, wilayah, dan berkas_raw dari file itu (PRAGMA foreign_keys = ON, lihat simpan_sql.py).
--
-- panel_provinsi = data/gold/panel_provinsi.parquet  grid 38 provinsi x periode x indikator (1.330 baris)
-- nasional       = data/gold/nasional.parquet        angka nasional seri utama + pembanding (47 baris)
-- rekonsiliasi   = data/gold/rekonsiliasi.parquet    pasangan seri x periode dan kategorinya (28 baris)
-- v_panel_dasar  = data/gold/panel_dasar.parquet     Silver + kode_prov + tingkat (view, tanpa data baru)
--
-- Satuan Gold: persen tetap, massa dalam ton. Nilai persen dan ton tidak berbagi kolom; sel grid yang
-- tidak punya observasi memiliki kedua nilai NULL dan lineage NULL.
CREATE TABLE panel_provinsi (
  kode_prov INTEGER NOT NULL,
  wilayah_kode INTEGER NOT NULL,
  nama_wilayah TEXT NOT NULL, -- huruf judul (tampilan Gold); nama baku ada di tabel wilayah
  periode TEXT NOT NULL CHECK (periode GLOB '[0-9][0-9][0-9][0-9]'),
  indikator TEXT NOT NULL, -- seri_kode, atau seri_kode_rincian bila ada rincian
  nama_indikator TEXT NOT NULL,
  rincian TEXT NOT NULL,
  tingkat TEXT NOT NULL CHECK (tingkat = 'provinsi'),
  sumber TEXT NOT NULL CHECK (sumber IN ('bps', 'wdi')),
  seri_kode TEXT NOT NULL,
  satuan TEXT NOT NULL CHECK (satuan IN ('persen', 'ton')),
  nilai_persen REAL CHECK (nilai_persen BETWEEN 0 AND 100),
  nilai_ton REAL CHECK (nilai_ton >= 0),
  nilai_log10_ton REAL,
  penanda_patahan TEXT NOT NULL CHECK (penanda_patahan IN ('', 'patahan_metodologi')),
  _berkas_raw TEXT, -- NULL pada sel tanpa observasi (tidak ada berkas asal)
  _sha256_raw TEXT,
  _baris_silver INTEGER,
  _kunci_silver TEXT,
  PRIMARY KEY (kode_prov, periode, indikator),
  CHECK (wilayah_kode = kode_prov * 100),
  CHECK (nilai_persen IS NULL OR satuan = 'persen'),
  CHECK (nilai_ton IS NULL OR satuan = 'ton'),
  CHECK (nilai_persen IS NULL OR nilai_ton IS NULL), -- tidak ada baris dengan dua nilai
  CHECK (nilai_log10_ton IS NULL OR nilai_ton > 0),
  -- sel kosong (kedua nilai NULL) <=> tidak punya asal di Silver
  CHECK (
    (nilai_persen IS NULL AND nilai_ton IS NULL) = (_berkas_raw IS NULL)
    AND (_berkas_raw IS NULL) = (_sha256_raw IS NULL)
    AND (_berkas_raw IS NULL) = (_baris_silver IS NULL)
    AND (_berkas_raw IS NULL) = (_kunci_silver IS NULL)
  ),
  FOREIGN KEY (seri_kode) REFERENCES seri (seri_kode),
  FOREIGN KEY (wilayah_kode) REFERENCES wilayah (wilayah_kode),
  FOREIGN KEY (_berkas_raw, _sha256_raw) REFERENCES berkas_raw (berkas, sha256)
) STRICT,
WITHOUT ROWID;

CREATE TABLE nasional (
  periode TEXT NOT NULL CHECK (periode GLOB '[0-9][0-9][0-9][0-9]'),
  indikator TEXT NOT NULL,
  nama_indikator TEXT NOT NULL,
  seri_kode TEXT NOT NULL,
  rincian TEXT NOT NULL,
  sumber TEXT NOT NULL CHECK (sumber IN ('bps', 'wdi')),
  peran TEXT NOT NULL CHECK (peran IN ('utama', 'pembanding')),
  -- asal angka nasional: baris Indonesia sumber, agregat provinsi, atau seri pembanding WDI
  asal TEXT NOT NULL CHECK (
    asal IN ('baris_indonesia', 'agregat_provinsi', 'pembanding_wdi')
  ),
  satuan TEXT NOT NULL CHECK (satuan IN ('persen', 'ton')),
  nilai_persen REAL CHECK (nilai_persen BETWEEN 0 AND 100),
  nilai_ton REAL CHECK (nilai_ton >= 0),
  satuan_asli TEXT NOT NULL CHECK (satuan_asli IN ('persen', 'ton', 'kilogram')),
  nilai_asli REAL NOT NULL,
  penanda_patahan TEXT NOT NULL CHECK (penanda_patahan IN ('', 'patahan_metodologi')),
  _berkas_raw TEXT NOT NULL,
  _sha256_raw TEXT NOT NULL,
  PRIMARY KEY (indikator, periode),
  CHECK ((nilai_persen IS NOT NULL) = (satuan = 'persen')),
  CHECK ((nilai_ton IS NOT NULL) = (satuan = 'ton')),
  CHECK ((asal = 'pembanding_wdi') = (peran = 'pembanding')),
  CHECK ((asal = 'pembanding_wdi') = (sumber = 'wdi')),
  FOREIGN KEY (seri_kode, satuan_asli) REFERENCES seri (seri_kode, satuan),
  FOREIGN KEY (_berkas_raw, _sha256_raw) REFERENCES berkas_raw (berkas, sha256)
) STRICT,
WITHOUT ROWID;

CREATE TABLE rekonsiliasi (
  pasangan TEXT NOT NULL,
  periode TEXT NOT NULL CHECK (periode GLOB '[0-9][0-9][0-9][0-9]'),
  nilai_utama REAL NOT NULL,
  satuan_utama TEXT NOT NULL CHECK (satuan_utama IN ('persen', 'ton', 'kilogram')),
  nilai_pembanding REAL, -- NULL bila pembanding tidak tersedia (mis. cakupan berbeda)
  satuan_pembanding TEXT NOT NULL CHECK (satuan_pembanding IN ('persen', 'ton', 'kilogram')),
  selisih REAL,
  persen_selisih REAL,
  kategori TEXT NOT NULL CHECK (
    kategori IN ('Definisi berbeda', 'Metode berbeda', 'Cakupan berbeda')
  ),
  penjelasan TEXT NOT NULL,
  PRIMARY KEY (pasangan, periode),
  CHECK (
    (nilai_pembanding IS NULL) = (selisih IS NULL)
    AND (selisih IS NULL) = (persen_selisih IS NULL)
  )
) STRICT,
WITHOUT ROWID;

CREATE VIEW v_panel_dasar AS
SELECT
  s.*,
  s.wilayah_kode / 100 AS kode_prov,
  w.tingkat
FROM
  silver s
  JOIN wilayah w USING (wilayah_kode);
