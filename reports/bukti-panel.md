# Bukti hasil pipeline dan pengujian panel Gold

Dibangkitkan oleh `python bukti_panel.py` pada 2026-11-30.

## 1. Hasil `python pipeline.py`

Kode keluar: **0**

```text
data/raw: 22 berkas cocok dengan MANIFEST.csv
ekstraksi: 22 berkas, 5109 baris mentah, 2 format; wilayah_id dengan >1 ejaan: 0, ejaan dengan >1 kode: 0
ekstraksi  selesai dalam 0.4 s
Silver berhasil dibuat!
Lokasi: .\data\silver\silver.parquet
Jumlah baris: 1295
Jumlah kolom: 12
Seri: 6; rincian: 3
Baris dengan penanda patahan metodologi: 35
silver     selesai dalam 0.2 s
Panel Gold selesai: 1330 baris (1258 terisi, 72 kosong)
Panel lebar: 394 baris x 11 kolom
Baris Silver tidak terpilih ke panel provinsi: 37 baris
Gold panel unit-safe: 1,330 baris, 5 seri, 7 indikator, 72 sel kosong, 38 baris berpatahan
Lokasi: .\data\gold
nasional: var2753 tidak punya baris Indonesia di Silver; 10 baris dipulihkan dari mentah
Rekonsiliasi: 43 baris (28 berpasangan, 15 tanpa pasangan), kategori {'Metode berbeda': 14, 'Belum terjelaskan': 10, 'Definisi berbeda': 4}
nasional: var2753 tidak punya baris Indonesia di Silver; 10 baris dipulihkan dari mentah
Gold nasional: 47 baris, 8 indikator, asal {'baris_indonesia': 35, 'pembanding_wdi': 12}
gold       selesai dalam 1.4 s
SQLite Silver: 1,295 baris, 6 seri, 39 wilayah, 22 berkas mentah
SQLite Gold: panel_provinsi SQL  1330 Parquet  1330 sama
SQLite Gold: nasional       SQL    47 Parquet    47 sama
SQLite Gold: rekonsiliasi   SQL    43 Parquet    43 sama
SQLite Gold: v_panel_dasar  SQL  1295 Parquet  1295 sama
Lokasi: .\data\silver\silver.sqlite
sql        selesai dalam 0.3 s
Validasi: 1295 baris Silver, 1330 baris panel Gold, 5 seri, 7 indikator
Laporan: .\reports\validasi.md
validasi   selesai dalam 0.9 s
Periksa skema minimal: python -m src.common.skema data/silver/silver.parquet
```

## 2. Hasil `python -m unittest tests/test_gold.py tests/test_sql.py tests/test_sql_gold.py`

Kode keluar: **0**

```text
.................C:\Users\MyBook Hype AMD\AppData\Local\Programs\Python\Python313\Lib\site-packages\pandas\core\internals\blocks.py:1925: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x0000027598D31210>
  @cache_readonly
ResourceWarning: Enable tracemalloc to get the object allocation traceback
C:\Users\MyBook Hype AMD\AppData\Local\Programs\Python\Python313\Lib\site-packages\pandas\core\internals\blocks.py:1925: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x00000275FBF4E2F0>
  @cache_readonly
ResourceWarning: Enable tracemalloc to get the object allocation traceback
C:\Users\MyBook Hype AMD\AppData\Local\Programs\Python\Python313\Lib\site-packages\pandas\core\internals\blocks.py:1925: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x0000027598D316C0>
  @cache_readonly
ResourceWarning: Enable tracemalloc to get the object allocation traceback
C:\Users\MyBook Hype AMD\AppData\Local\Programs\Python\Python313\Lib\site-packages\pandas\core\internals\blocks.py:1925: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x0000027598D31300>
  @cache_readonly
ResourceWarning: Enable tracemalloc to get the object allocation traceback
C:\Users\MyBook Hype AMD\AppData\Local\Programs\Python\Python313\Lib\site-packages\pandas\core\internals\blocks.py:1925: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x0000027598D315D0>
  @cache_readonly
ResourceWarning: Enable tracemalloc to get the object allocation traceback
.....
----------------------------------------------------------------------
Ran 22 tests in 1.126s

OK
```

## 3. Bukti kunci panel unik

| Berkas | Kunci | Baris | Baris kunci kembar |
|---|---|---:|---:|
| `panel_var1241.parquet` | `kode_prov + periode + indikator` | 418 | 0 |
| `panel_var2012.parquet` | `kode_prov + periode + indikator` | 76 | 0 |
| `panel_var2013.parquet` | `kode_prov + periode + indikator` | 76 | 0 |
| `panel_var2753.parquet` | `kode_prov + periode + indikator` | 380 | 0 |
| `panel_var2754.parquet` | `kode_prov + periode + indikator` | 380 | 0 |
| `panel_provinsi.parquet` | `kode_prov + periode + indikator` | 1,330 | 0 |
| `panel.parquet` | `indikator + wilayah_kode + periode` | 1,330 | 0 |
| `panel_lebar.parquet` | `wilayah_kode + periode` | 394 | 0 |

Tidak ada baris kunci kembar pada seluruh tabel panel di atas.

## 4. Bukti lineage sel Gold ke Silver

- Sel terisi di `panel_provinsi.parquet`: **1,258** dari 1,330 baris grid.
- `_baris_silver` dan `_kunci_silver` terisi pada seluruh sel terisi: **1,258** baris.
- Sel kosong: **72**; memiliki `_baris_silver`: **0**; memiliki `_kunci_silver`: **0**.
- `_kunci_silver` yang tidak sama dengan kunci baris Silver acuan: **0**.
- Nilai Gold yang tidak sama dengan nilai Silver setelah konversi satuan (var2754 kg -> ton): **0**.

| Kolom yang dicocokkan dengan baris Silver | Jumlah ketidakcocokan |
|---|---:|
| `seri_kode` | 0 |
| `wilayah_kode` | 0 |
| `periode` | 0 |
| `rincian` | 0 |
| `_berkas_raw` | 0 |
| `_sha256_raw` | 0 |

Contoh lima sel terisi beserta baris Silver asalnya:

| kode_prov | periode | indikator | _baris_silver | nilai Gold | nilai Silver | satuan Gold |
|---:|---|---|---:|---:|---:|---|
| 11 | 2015 | `var1241` | 0 | 88.96 | 88.96 | persen |
| 11 | 2016 | `var1241` | 1 | 90.91 | 90.91 | persen |
| 11 | 2017 | `var1241` | 2 | 92.01 | 92.01 | persen |
| 11 | 2017 | `var2012` | 393 | 52.7 | 52.7 | persen |
| 11 | 2017 | `var2013` | 463 | 2.02 | 2.02 | persen |

Kunci lineage lengkap tiga baris pertama:

```text
bps|var1241|1100|2015|Tidak ada|bps/2026-10-20/sdg11_11_1_1_a_v1241.csv
bps|var1241|1100|2016|Tidak ada|bps/2026-10-20/sdg11_11_1_1_a_v1241.csv
bps|var1241|1100|2017|Tidak ada|bps/2026-10-20/sdg11_11_1_1_a_v1241.csv
```

## 5. Kategori tabel rekonsiliasi

- Baris rekonsiliasi: **43**; berpasangan: **28**; tanpa pasangan: **15**.
- Baris berpasangan tanpa kategori: **0**.

| Kategori | Baris |
|---|---:|
| Metode berbeda | 14 |
| Belum terjelaskan | 10 |
| Definisi berbeda | 4 |

## 6. Basis data SQLite

- Berkas: `data/silver/silver.sqlite`.
- Tabel: `silver` 1,295 baris, `seri` 6, `wilayah` 39, `berkas_raw` 22.
- `PRAGMA integrity_check`: **ok**; `PRAGMA foreign_key_check`: **0 pelanggaran**.
- Pandangan: `v_provinsi` 1,258 baris, `v_nasional` 37 baris.
- Baca-balik SQL sama persis dengan `silver.parquet`: **True**.

Tabel Gold di SQLite dibanding Parquet:

| Tabel | Baris SQL | Baris Parquet |
|---|---:|---:|
| `panel_provinsi` | 1,330 | 1,330 |
| `nasional` | 47 | 47 |
| `rekonsiliasi` | 43 | 43 |
| `v_panel_dasar` | 1,295 | 1,295 |

Jumlah baris setiap tabel Gold di SQLite sama dengan Parquet-nya.
