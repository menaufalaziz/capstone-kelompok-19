# Laporan tim — Kelompok 19, kasus 19 Hunian layak, transportasi, dan logistik

Satu dokumen bersama, enam bagian. Angka harus dapat ditarik ulang dari `data/silver`, `data/gold`,
dan `log-keputusan.csv` yang sudah di-*commit*.

## Ringkasan
Kasus 19 menggabungkan lima seri BPS tingkat provinsi (`var1241` hunian layak, SDG 11.1.1; `var2012` dan `var2013`
akses dan penggunaan transportasi umum, SDG 11.2.1; `var2753` bongkar muat kapal dan `var2754` bongkar muat pesawat
terbang, SDG 9.1.2) dengan satu seri pembanding WDI (`EN.POP.SLUM.UR.ZS`, SDG 11.1.1) menjadi Silver (1.295 baris)
dan Gold (panel provinsi 1.330 baris, tabel nasional 47 baris, rekonsiliasi 43 baris).
Temuan utama tentang kualitas data: seri yang tampak paling lengkap, `var1241`, patah pada 2019 (seluruh 34 provinsi
turun serentak, rata-rata 93,90 menjadi 54,14 persen) akibat perubahan metodologi, sehingga tren lintas 2019 tidak
boleh dibaca sebagai penurunan kondisi; selain itu 72 dari 1.330 sel panel kosong, dan dari 20 pasangan jumlah provinsi
versus angka nasional, 14 selisihnya masuk batas pembulatan sedangkan 6 belum terjelaskan.

## Data dan lineage
**Sumber dan format.** Data mentah berjumlah 22 berkas di `data/raw/MANIFEST.csv`: 18 berkas BPS (8 CSV, 8 JSON seri,
dan 2 `manifest_asal.json`) dan 4 berkas WDI (JSON). BPS memiliki dua snapshot (17 dan 20 Oktober 2026); seri yang ada di
keduanya (`var1241`, `var2753`, `var2754`) bersha256 sama, sedangkan `var2012` dan `var2013` hanya ada pada snapshot
20 Oktober. Berkas WDI diunduh 20 Oktober dengan penanda `lastupdated` 8 Oktober 2026. Tarik ulang API tidak dilakukan;
analisis memakai snapshot yang disediakan paket data, jadi tidak ada perubahan sejak 17 hingga 20 Oktober yang dapat
dilaporkan selain kesamaan sha256 tersebut.

**Dari mentah ke Silver.** Pembaca di `src/ekstraksi/` mengubah 22 berkas menjadi 5.109 baris mentah tanpa membersihkan
(BPS 4.892, yaitu 2.446 CSV dan 2.446 JSON; `manifest_asal` 78; WDI 139 setelah disaring menurut `indicator.id`).
Silver dibentuk dari CSV snapshot 20 Oktober:

| Tahap | Baris | Keterangan |
|---|---:|---|
| Observasi BPS mentah | 4.892 | CSV dan JSON isinya identik; dua snapshot untuk tiga seri |
| Observasi BPS unik | 1.293 | 3.599 baris adalah duplikat format dan snapshot |
| Silver BPS | 1.283 | dikurangi 10 baris `INDONESIA` `var2753` (K-002) |
| Silver WDI | 12 | 54 dari 66 observasi WDI bernilai kosong dan tidak dimasukkan (K-017) |
| **Silver** | **1.295** | enam seri, 39 kode wilayah (38 provinsi dan 9999), 6 berkas sumber |

Baris per seri di Silver: `var1241` 393, `var2012` 70, `var2013` 70, `var2753` 360, `var2754` 390,
`EN.POP.SLUM.UR.ZS` 12.

**Lineage.** Setiap baris membawa `_berkas_raw` (jalur relatif `data/raw/`) dan `_sha256_raw`, yang diambil dari
`MANIFEST.csv` lewat `src.common.manifest.sha256_raw`, bukan ditulis tangan. `pipeline.py` memeriksa sha256 sebelum
membaca dan berhenti bila ada berkas yang tidak cocok. Lineage diteruskan ke panel Gold dan tabel nasional; sel panel
tanpa observasi memiliki lineage kosong dan kedua nilainya kosong.

### Penyimpanan: dokumen untuk data mentah, SQLite untuk Silver dan Gold
Basis data yang dipilih adalah SQLite (`data/silver/silver.sqlite`, dibangkitkan oleh `python pipeline.py`, tidak
di-commit; DDL di `sql/silver_sqlite.sql` dan `sql/gold_sqlite.sql`). Pilihannya berbeda menurut lapis:

| Lapis | Bentuk | Alasan |
|---|---|---|
| Mentah | Berkas CSV dan JSON apa adanya, diverifikasi sha256 | Respons API bersarang (BPS: `vervar`, `turvar`, `tahun`, `datacontent`; WDI: daftar dua elemen) dan bentuknya milik sumber. Ia berfungsi sebagai bukti asal, bukan untuk dikueri, jadi cocok disimpan sebagai dokumen tanpa skema. |
| Silver | Tabel relasional (6 seri, 39 wilayah, 22 berkas, 1.295 baris) | Bentuk panjang seragam dengan kunci `(seri, wilayah, periode, rincian, berkas, sumber)`. Basis data sendiri menegakkan kunci unik, tipe (`STRICT`), rentang (persen 0–100) dan kunci asing gabungan: satuan harus sesuai seri, nama sesuai kode wilayah, sha256 sesuai berkas. Penyimpanan dokumen tidak menegakkan satu pun dari itu. |
| Gold | Tabel relasional: `panel_provinsi` (1.330), `nasional` (47), `rekonsiliasi` (43), view `v_panel_dasar` (1.295) | Tabel analitik kecil yang digabung lewat kunci. Sel grid tanpa observasi disimpan sebagai NULL dan `CHECK` mengikatnya ke lineage yang kosong; nilai persen dan ton dipisah kolom; kategori dan asal dibatasi daftar nilai. |

Perbandingan singkat dengan menyimpan respons JSON mentah sebagai dokumen untuk semua lapis: dokumen mudah menerima
bentuk apa pun, tetapi menggabungkan seri, membandingkan satuan, atau memastikan satu kunci tidak kembar harus
dikerjakan di kode aplikasi, sehingga kesalahannya baru terlihat saat dibaca. Pada lapis mentah kelenturan itu
justru berguna; pada Silver dan Gold ia menghilangkan jaminan yang dibutuhkan pembersihan dan rekonsiliasi.

SQLite dipilih dibanding PostgreSQL dan DuckDB karena tidak perlu server, ikut pustaka standar Python, dan cukup untuk
data di bawah dua ribu baris per tabel; hasilnya bisa dibangkitkan ulang dari pipeline (K-028, K-030). Batasnya:
satu penulis pada satu waktu, dan versi SQLite minimal 3.37 untuk tabel `STRICT`. Setelah memuat, jumlah baris tiap
tabel dibandingkan dengan jumlah baris Parquet-nya, dan pipeline berhenti bila tidak sama.

## Masalah data dan penanganannya
Keputusan penanganan beserta alternatif yang ditolak tercatat di `log-keputusan.csv`.

| Masalah | Baris/sel terdampak | Keputusan | Alternatif yang ditolak | ID log |
|---|---:|---|---|---|
| Missing (cakupan panel) | 72 dari 1.330 sel panel: `var1241` 36/418, `var2012` 8/76, `var2013` 8/76, `var2753` 20/380, `var2754` 0/380; status 52 `belum_ada`, 16 `tidak_diterbitkan`, 4 `batas_lama` | Sel kosong dipertahankan sebagai NaN dengan status eksplisit, tanpa imputasi atau nol. Provinsi pemekaran dan DI Yogyakarta serta Papua Pegunungan (`var2753`) tidak punya observasi | Mengisi dengan nol atau nilai estimasi | K-005, K-006, K-023 |
| Missing (WDI) | 54 dari 66 observasi WDI bernilai kosong | Tidak dimasukkan ke Silver (12 masuk); tidak diisi | Mengisi nilai WDI yang kosong | K-017 |
| Outlier (calon anomali IQR) | 85 baris: 48 `var2754`, 33 `var2753`, 4 `var2013` | Seluruhnya dicocokkan dengan berkas sumber, tidak ada bukti kesalahan input; dipertahankan sebagai "outlier asli" dan ditandai di Gold | Mengoreksi nilai ekstrem tanpa bukti | K-009, K-021 |
| Patahan seri `var1241` | 35 baris Silver (34 provinsi dan nasional, tahun 2019); 38 baris panel | Penurunan serentak 2018 ke 2019 ditandai `patahan_metodologi`; nilai asli tidak diubah (bukti di bawah) | Menganggap penurunan sebagai galat input lalu mengoreksi | K-010, K-021 |
| Duplikat | 3.599 baris mentah (4.892 menjadi 1.293 observasi unik); 0 kunci kembar di Silver | Silver memakai CSV snapshot terbaru (20 Oktober); kedua snapshot dan format tetap disimpan di data mentah; snapshot dibandingkan lewat sha256 | Menghapus salah satu snapshot dari data mentah | K-008, K-018 |
| Baris `INDONESIA` (9999) | 10 baris `var2753` dihapus dari Silver; seri lain mempertahankannya | Dipisahkan dari panel provinsi agar tidak dihitung ganda; angka nasional `var2753` dipulihkan di tabel nasional Gold dari berkas mentah | Menyertakan 9999 di panel provinsi; agregat provinsi sebagai angka nasional | K-002, K-004, K-029 |
| Wilayah | 1.295 baris dipetakan ke 39 kode (38 provinsi dan 9999); 0 kode dengan lebih dari satu ejaan | Kunci `kode_prov = wilayah_id // 100`; nama baku huruf kapital di Silver, huruf judul di Gold (tampilan); gabung berdasarkan kode, bukan nama | Menggabung berdasarkan ejaan nama | K-001, K-004 |
| Format periode dan tipe nilai | Semua 1.295 baris berjenis tahun; 0 nilai berubah akibat konversi tipe | Periode disimpan apa adanya (`YYYY`), tidak ada agregasi semester atau bulan; nilai `var2753` diseragamkan ke integer; JSON bersarang BPS dan JSON WDI diurai ke bentuk panjang tanpa pembersihan | Merata-ratakan periode ke tahunan; membiarkan `nilai` bertipe teks | K-003, K-016, K-020 |
| Satuan | `var2012` dan `var2013` 140; `var2753` 360; `var2754` 390; WDI 12; konversi Gold `var2754` 390 | `var2012`, `var2013`, WDI diberi satuan persen (katalog awal "tidak ada"); `var2753` ton (nilai tidak dikonversi; label KG mentah dikoreksi); `var2754` tetap kilogram dan namanya dikoreksi menjadi pesawat terbang; di Gold massa diseragamkan ke ton (dibagi 1.000) dengan nilai asli disimpan | Mengarang satuan tanpa bukti; mempertahankan placeholder; menganggap `var2753` dan `var2754` sama-sama kapal | K-007, K-011 sampai K-015, K-025 |

**Bukti patahan `var1241`.** Dari 34 provinsi yang memiliki data pada 2018 dan 2019, seluruhnya turun. Rata-rata
sederhana turun dari 93,90 persen menjadi 54,14 persen (39,77 poin). Metadata BPS menyatakan bahwa sejak 2019 hunian
layak diukur dengan empat kriteria (luas tempat tinggal, air minum layak, sanitasi layak, ketahanan bangunan).
Perbandingan per provinsi ada di `reports/perbandingan_var1241_2018_2019.csv`.

## Integrasi dan rekonsiliasi
Tabel nasional Gold (`data/gold/nasional.parquet`, 47 baris) memuat angka nasional lima seri utama dan seri pembanding
WDI, dengan kolom `asal` yang menyatakan sumber tiap angka: `baris_indonesia` (35), `pembanding_wdi` (12), atau
`agregat_provinsi` (tidak dipakai pada kasus ini). Baris Indonesia `var2753` dipulihkan dari berkas mentah karena BPS
menerbitkannya tetapi dihapus dari Silver (K-002, K-029). Tabel rekonsiliasi (`data/gold/rekonsiliasi.parquet` dan
`reports/tabel_rekonsiliasi.csv`) dibangun dari tabel nasional dan panel provinsi (K-031): 43 baris, 28 berpasangan
dan 15 periode tanpa pasangan yang tetap tampil. Selisih tidak dihapus dan tidak dipaksa sama.

| Pasangan | Baris (berpasangan) | Kategori (baris berpasangan) | Selisih terbesar |
|---|---:|---|---:|
| `var1241` vs WDI `EN.POP.SLUM.UR.ZS` | 19 (4) | Definisi berbeda 4 | tidak ditafsirkan; arah perubahan dilaporkan |
| `var2753` Bongkar, jumlah provinsi vs nasional | 5 (5) | Metode berbeda 5 | 0,098% |
| `var2753` Muat | 5 (5) | Metode berbeda 2, Belum terjelaskan 3 | 0,227% |
| `var2754` Bongkar | 5 (5) | Metode berbeda 3, Belum terjelaskan 2 | 0,133% |
| `var2754` Muat | 5 (5) | Metode berbeda 4, Belum terjelaskan 1 | 0,087% |
| `var2012`, rerata provinsi vs nasional | 2 (2) | Belum terjelaskan 2 | 6,05% |
| `var2013`, rerata provinsi vs nasional | 2 (2) | Belum terjelaskan 2 | 17,55% |

Hasil seluruhnya: Definisi berbeda 4, Metode berbeda 14, Belum terjelaskan 10; Cakupan berbeda dan Vintage berbeda
nol baris. Median |persen selisih| pada 24 baris berpasangan di luar Definisi berbeda adalah 0,0844 persen.

**Definisi berbeda (`var1241` vs WDI).** Konsepnya berlawanan arah (rumah tangga dengan hunian layak vs penduduk
perkotaan di permukiman kumuh) dan populasinya berbeda, jadi selisih nilai disimpan tetapi tidak ditafsirkan. Arah
perubahan antar periode berpasangan: 2016 ke 2018 BPS naik 1,70 poin dan WDI turun 1,65 poin (berlawanan arah, sesuai
konsep); 2018 ke 2020 tidak dapat dinilai karena interval BPS melintasi patahan metodologi (K-010); 2020 ke 2022 WDI
tidak berubah (nilai kedua tahun sama, kemungkinan nilai yang diteruskan), sehingga arah belum dapat dinilai.

**Metode berbeda (pembulatan).** Angka nasional BPS diterbitkan dengan tiga angka signifikan (kecuali 2023, yang sama
persis dengan jumlah provinsi untuk `var2754` dan tidak dibulatkan). Selisih yang berada dalam setengah satuan digit
ketiga dikategorikan Metode berbeda: 14 dari 20 pasangan jumlah provinsi vs nasional. Asumsi pembulatan tiga angka
signifikan ini disimpulkan dari pola angka sumber, belum dicocokkan dengan dokumentasi metode BPS.

**Belum terjelaskan (10 baris).**

| Pasangan | Periode | Selisih | Dugaan dan bukti yang sudah dicari |
|---|---|---:|---|
| `var2753` Muat | 2021 | +784.258 ton (+0,204%) | Jumlah provinsi lebih besar dari nasional, sehingga dua provinsi yang tidak ada (DI Yogyakarta, Papua Pegunungan) tidak menjelaskannya; diduga pembulatan angka provinsi atau revisi yang tidak sama waktunya. Snapshot 17 dan 20 Oktober bersha256 sama (bukan vintage antar snapshot) |
| `var2753` Muat | 2022 | −904.797 ton (−0,227%) | Jumlah lebih kecil dari nasional, konsisten dengan dua provinsi yang tidak ada; belum diuji |
| `var2753` Muat | 2025 | +550.340 ton (+0,108%) | Sama dengan 2021 |
| `var2754` Bongkar | 2021, 2022 | +546,8 dan +765,6 ton (+0,088% dan +0,133%) | Seluruh 38 provinsi ada; diduga pembulatan lebih kasar dari tiga angka signifikan atau revisi terpisah |
| `var2754` Muat | 2022 | −560,8 ton (−0,087%) | Sama dengan di atas |
| `var2012` | 2017, 2020 | +3,31 dan +3,23 poin | Rerata provinsi tak berbobot vs nasional yang kemungkinan berbobot; tidak dapat diuji karena bobot populasi tidak ada di paket data |
| `var2013` | 2017, 2020 | −0,85 dan −0,69 poin | Sama dengan `var2012` |

**Vintage.** Kategori Vintage berbeda tidak dipakai karena dua snapshot BPS yang tersedia bersha256 sama; perbedaan
tanggal pengambilan (BPS 20 Oktober, WDI `lastupdated` 8 Oktober) tidak membuktikan adanya revisi nilai.

**Keterlacakan.** Rujukan keputusan: K-002, K-006, K-009, K-010, K-013 sampai K-015, K-019, K-024 (versi awal 28 baris,
digantikan oleh K-031), K-029, dan K-031.

## Validasi dan reproduksibilitas
**Aturan validasi** (`src/validasi/`, hasil di `reports/validasi.md`, seluruhnya LOLOS): skema minimal Silver dan
lineage terhadap `MANIFEST.csv`; keunikan kunci Silver; rentang persen dan berat; konsistensi satuan; penanda patahan;
panel Gold provinsi dan lineage; panel panjang dan lebar; kategori pasangan rekonsiliasi (setiap baris berpasangan
wajib berkategori, dan Belum terjelaskan wajib dengan dugaan dan bukti). Pemeriksa skema:
`python -m src.common.skema data/silver/silver.parquet` menghasilkan
`LOLOS  1,295 baris, 6 seri, 39 wilayah, 6 berkas sumber`. Pemuatan SQL berhenti bila jumlah baris tabel tidak sama
dengan Parquet-nya (Silver 1.295, `panel_provinsi` 1.330, `nasional` 47, `rekonsiliasi` 43, `v_panel_dasar` 1.295).
Ada 22 tes (`python -m unittest discover -s tests`), termasuk uji bahwa basis data menolak kunci ganda, kategori liar,
dan sel setengah terisi.

**Waktu dari nol** (klon baru, lingkungan virtual baru; Linux x86_64, Python 3.12.3, pandas 3.1.2, SQLite 3.45.1):

| Langkah | Waktu |
|---|---:|
| `git clone` | 0,8 s |
| `python -m venv` | 3,5 s |
| `pip install -r requirements.txt` | 24,6 s |
| `python unduh_data.py --kasus 19` | 0,5 s |
| `python pipeline.py` | 1,4 s (ekstraksi 0,1; Silver 0,1; Gold 0,4; SQL 0,2; validasi 0,2) |
| `python -m src.common.skema ...` | 0,4 s |
| **Total** | **≈ 31 s** |

**Perintah reproduksi** (sama dengan README):

```bash
git clone https://github.com/menaufalaziza/capstone-kelompok-19.git && cd capstone-kelompok-19
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python unduh_data.py --kasus 19
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
```

**Keterbatasan yang tersisa.**
- Perbandingan pandas vs DuckDB/Dask dan arsip WDI 142 rilis (`src/skala/`, tahap 7) tidak dikerjakan.
- Tidak ada tarik ulang API; hanya dua snapshot BPS dan satu berkas WDI.
- Batas pembulatan tiga angka signifikan belum dicocokkan dengan dokumentasi metode BPS; 10 pasangan belum terjelaskan,
  dan dugaan rerata tak berbobot (`var2012`, `var2013`) tidak dapat diuji tanpa bobot populasi.
- `var2753` hanya memiliki 36 dari 38 provinsi.
- Waktu pipeline utuh diukur hanya di Linux; `results/*/metrics.json` anggota mencatat Windows dan Linux.
- `pytest` tidak ada di `requirements.txt`, jadi tes dijalankan lewat `unittest`.
- Berkas `data/silver/silver.sqlite` kini juga memuat tabel Gold; namanya dipertahankan agar jalur dan tes tidak rusak.

## Pembagian kerja
| Anggota | NIM | Komponen | Tugas sampingan | Bagian laporan yang ditulis |
|---|---|---|---|---|
| Naufal Aziz Ferdian | 124450116 | Integrasi, penyimpanan, skala | Koordinator | Data dan lineage, Ringkasan, Validasi dan reproduksibilitas, pembaruan Integrasi |
| Afdal (Lutfi) | 124450047 | Transformasi dan panel | Integrator | [isi bila menulis bagian] |
| Riska Erlis Dayu Tiara | 124450022 | Profil dan pembersihan | Analis utama | Masalah data dan penanganannya, draf awal Integrasi |
| Saskia Nova Magdalena | 124450074 | Ekstraksi dan lineage | Reproduksi dan demo | [isi bila menulis bagian] |
| Hani Qurrota Aini | 124450020 | Validasi dan transformasi | Penjaga data dan evaluasi | [isi bila menulis bagian] |
