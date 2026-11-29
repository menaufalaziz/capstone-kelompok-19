"""Pengujian pemuatan Gold ke SQLite (Tahap 5, Sprint 2).

    python -m unittest tests/test_sql_gold.py

Membutuhkan `data/silver/silver.parquet` dan Parquet Gold (jalankan `python pipeline.py` lebih dulu).
Basis data uji dibuat di direktori sementara, bukan di `data/`.
"""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.gold.simpan_sql import GOLD, PANDANGAN_GOLD, TABEL_GOLD, muat, sambung

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data" / "silver" / "silver.parquet"


class TestSimpanSqlGold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for p in (SILVER, *(GOLD / b for b in [*TABEL_GOLD.values(), *PANDANGAN_GOLD.values()])):
            if not p.exists():
                raise FileNotFoundError(f"{p} belum ada. Jalankan `python pipeline.py`.")
        cls.folder = Path(tempfile.mkdtemp(prefix="sql-gold-"))
        cls.path = cls.folder / "kasus19.sqlite"
        cls.hasil = muat(pd.read_parquet(SILVER), cls.path)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_jumlah_baris_sama_dengan_parquet(self):
        semua = {**TABEL_GOLD, **PANDANGAN_GOLD}
        self.assertEqual(set(self.hasil["gold"]), set(semua))
        for tabel, berkas in semua.items():
            with self.subTest(tabel=tabel):
                sql, parquet = self.hasil["gold"][tabel]
                self.assertEqual(sql, len(pd.read_parquet(GOLD / berkas)))
                self.assertEqual(sql, parquet)

    def test_integritas_dan_kunci_asing(self):
        with sambung(self.path) as con:
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_nilai_nasional_sama_dengan_parquet(self):
        asli = pd.read_parquet(GOLD / "nasional.parquet")
        with sambung(self.path) as con:
            db = pd.read_sql_query("SELECT * FROM nasional", con)
        kolom = ["indikator", "periode", "asal", "satuan", "nilai_asli", "_berkas_raw", "_sha256_raw"]
        a = asli[kolom].sort_values(["indikator", "periode"]).reset_index(drop=True)
        b = db[kolom].sort_values(["indikator", "periode"]).reset_index(drop=True)
        pd.testing.assert_frame_equal(a.astype(object), b.astype(object))

    def test_sel_kosong_panel_tanpa_lineage(self):
        with sambung(self.path) as con:
            kosong, tanpa_asal = con.execute(
                "SELECT SUM(nilai_persen IS NULL AND nilai_ton IS NULL), SUM(_berkas_raw IS NULL) "
                "FROM panel_provinsi"
            ).fetchone()
        self.assertEqual(kosong, tanpa_asal)

    def test_menolak_pelanggaran(self):
        def salin(tabel):
            return pd.read_sql_query(f"SELECT * FROM {tabel} LIMIT 1", con).iloc[0].astype(object)

        with sambung(self.path) as con:
            def masuk(tabel, baris):
                kolom = list(baris.index)
                con.execute(
                    f"INSERT INTO {tabel} ({', '.join(kolom)}) VALUES ({', '.join('?' for _ in kolom)})",
                    [None if pd.isna(v) else v for v in baris],
                )

            def ganti(baris, **perubahan):
                return pd.Series({**baris.to_dict(), **perubahan})

            nas = salin("nasional")
            pan = salin("panel_provinsi")
            rek = pd.read_sql_query(
                "SELECT * FROM rekonsiliasi WHERE status_pasangan = 'berpasangan' LIMIT 1", con
            ).iloc[0].astype(object)
            kasus = [
                ("nasional: kunci ganda", "nasional", nas),
                ("nasional: asal tidak sah", "nasional", ganti(nas, indikator="baru", asal="tebakan")),
                ("nasional: sha256 tidak cocok", "nasional", ganti(nas, indikator="baru", _sha256_raw="0" * 64)),
                ("panel: dua nilai sekaligus", "panel_provinsi", ganti(pan, periode="1999", nilai_persen=10.0, nilai_ton=5.0)),
                ("panel: persen di luar 0-100", "panel_provinsi", ganti(pan, periode="1999", nilai_persen=120.0, nilai_ton=None)),
                ("rekonsiliasi: kunci ganda", "rekonsiliasi", rek),
                ("rekonsiliasi: kategori liar", "rekonsiliasi", ganti(rek, periode="1999", kategori="tebakan")),
                                ("rekonsiliasi: berpasangan tanpa kategori", "rekonsiliasi", ganti(rek, periode="1999", kategori=None)),
                ("rekonsiliasi: belum terjelaskan tanpa dugaan", "rekonsiliasi",
                 ganti(rek, periode="1999", kategori="Belum terjelaskan", dugaan=None, bukti=None)),
                ("rekonsiliasi: berpasangan tanpa nilai pembanding", "rekonsiliasi",
                 ganti(rek, periode="1999", nilai_pembanding=None, selisih=None, persen_selisih=None)),
            ]

            for nama, tabel, baris in kasus:
                with self.subTest(kasus=nama):
                    con.execute("SAVEPOINT uji")
                    with self.assertRaises(sqlite3.IntegrityError):
                        masuk(tabel, baris)
                    con.execute("ROLLBACK TO uji")
                    con.execute("RELEASE uji")


if __name__ == "__main__":
    unittest.main()
