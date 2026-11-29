Tugas ini sebenarnya sudah dikerjakan dan sudah ada di main. Isinya begini, dalam urutan kejadiannya.

1. Apa yang diminta. Sprint 1 sudah menghasilkan angka nasional (baris Indonesia) di Silver. Tahap 6 menaikkannya menjadi tabel Gold. Tabelnya punya satu baris per periode × seri. Isinya lima seri utama BPS (var1241, var2012, var2013, var2753, var2754) ditambah satu seri pembanding WDI, EN.POP.SLUM.UR.ZS. Tiap baris harus tetap membawa _berkas_raw, supaya asal angkanya bisa ditelusuri ke berkas mentah.

2. Apa yang dibuat. Kodenya ada di src/gold/nasional.py dan hasilnya disimpan di data/gold/nasional.parquet. Tabel itu berisi 47 baris dan 16 kolom. Isinya 35 baris Indonesia dari seri utama BPS dan 12 baris pembanding WDI. Kolom lineage _berkas_raw dan _sha256_raw ikut terbawa.

3. Asal tiap angka. Syarat kedua tugas ini dipenuhi oleh satu kolom bernama asal. Nilainya hanya boleh salah satu dari tiga:

baris_indonesia: BPS menerbitkan baris Indonesia sendiri.
agregat_provinsi: angka nasional dihitung dari provinsi, dengan bobot dan alasan yang ditulis di tempat yang sama.
pembanding_wdi: angka dari WDI.

Kode memeriksa kolom ini. Kalau ada nilai asal di luar tiga itu, proses berhenti dengan galat.

4. Seri tanpa baris Indonesia. Kasus ini adalah var2753 (bongkar muat kapal), yang barisnya di Silver dibuang oleh keputusan K-002. Karena itu seri ini tidak punya angka nasional. Aturannya: bila dipakai agregat provinsi, bobot dan alasannya harus ditulis. Bila tidak, seri itu dinyatakan "tanpa padanan nasional" dan dicetak sebagai peringatan oleh nasional.py. Menjumlahkan ton antar provinsi bisa dipertanggungjawabkan, tetapi pelabuhan yang tercatat di dua provinsi bisa terhitung ganda. Untuk persen seperti var1241, pembobotan perlu populasi.

5. Penjagaan mutu. Saat tabel dibangun, kodenya berhenti bila ada kunci kembar, lineage kosong atau tidak cocok dengan MANIFEST, atau satuan yang tercampur (persen dan ton). Kolom penanda_patahan menandai var1241 tahun 2019, yaitu patahan metode (K-010).

6. Disambungkan ke pipeline.py. Syarat pertama ("dibuat oleh pipeline.py") dipenuhi lewat src/gold/__init__.py. Tabel nasional dibangun sebelum rekonsiliasi, karena rekonsiliasi memakainya.

7. Dipakai lanjutan. Tabel nasional ini menjadi dasar rekonsiliasi.parquet, yang membandingkan seri utama dengan WDI dan membandingkan agregat provinsi dengan nasional. Itulah yang ditulis ulang di PR #30 dan dicatat sebagai K-031. Dua metrik Tahap 6 juga berasal dari sini: pasangan_rekonsiliasi dan periode_beririsan.

Yang perlu kamu siapkan sendiri:

Jalankan python pipeline.py, lalu tunjukkan kolom asal dengan python -c "import pandas as pd; print(pd.read_parquet('data/gold/nasional.parquet').groupby(['seri_kode','asal']).size())". Ini jadi bukti untuk reviewer.
Pastikan kamu bisa menjelaskan keputusan untuk var2753 dengan kata-katamu sendiri (agregat atau tanpa padanan, dan alasannya). Penilaiannya menyangkut pemahaman, bukan sekadar tabelnya ada. Teks keputusannya ada di docstring nasional.py dan di log-keputusan.csv.

Kalau kamu mau, saya bisa ringkas bagian 4 jadi paragraf siap tempel untuk reports/tim.md.