"""Modul Tahap 6 — Integrasi dan Rekonsiliasi Data.

Komponen: Profil dan Pembersihan / Analis Utama (NIM 124450022); disesuaikan ke tabel nasional Gold.

Pasangan yang dibandingkan (semua angka nasional diambil dari data/gold/nasional.parquet dan angka
provinsi dari data/gold/panel_provinsi.parquet, dalam satuan Gold):
  a. var1241 (baris Indonesia BPS) vs WDI EN.POP.SLUM.UR.ZS: konsep berlawanan arah dan populasi
     berbeda, kategori *Definisi berbeda*; yang dilaporkan adalah arah perubahan antar periode
     berpasangan (kolom `arah_perubahan`), bukan selisih langsung.
  b. var2753 (kapal) dan var2754 (pesawat), Bongkar dan Muat: jumlah provinsi vs baris Indonesia.
  c. var2012 dan var2013: rerata provinsi vs baris Indonesia.

Aturan kategori untuk jumlah provinsi vs nasional (b):
  - Angka nasional BPS umumnya diterbitkan dengan tiga angka signifikan. Bila selisih berada dalam
    setengah satuan digit ketiga (batas pembulatan), kategorinya *Metode berbeda* (pembulatan).
  - Bila angka nasional tidak dibulatkan (mis. 2023) dan sama dengan jumlah provinsi, selisih 0.
  - Selisih yang melewati batas pembulatan ditulis *Belum terjelaskan* dengan dugaan dan bukti.
Pasangan rerata provinsi vs nasional (c) tidak dapat diuji karena bobot populasi tidak ada di paket
data, jadi ditulis *Belum terjelaskan* dengan dugaan rerata tak berbobot.
*Vintage berbeda* hanya dipakai bila dua versi (snapshot) berkas yang sama berisi nilai berbeda;
pada Kasus 19 snapshot 17 dan 20 Oktober bersha sama sehingga tidak ada baris vintage.

Periode tanpa pasangan tetap tampil (kolom `status_pasangan`); selisih tidak dihapus dan tidak
dipaksa sama.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

from src.common.manifest import baca as baca_manifest

ROOT = Path(__file__).resolve().parents[2]
GOLD_DIR = ROOT / "data" / "gold"
REPORTS_DIR = ROOT / "reports"

KATEGORI_SAH = (
    "Definisi berbeda", "Metode berbeda", "Vintage berbeda", "Cakupan berbeda", "Belum terjelaskan",
)
STATUS_SAH = ("berpasangan", "tanpa_pembanding", "tanpa_utama")
PATAHAN = "patahan_metodologi"
KOLOM = [
    "pasangan", "periode", "nilai_utama", "satuan_utama", "nilai_pembanding", "satuan_pembanding",
    "selisih", "persen_selisih", "kategori", "penjelasan",
    "status_pasangan", "arah_perubahan", "dugaan", "bukti",
]


def _koma(x, desimal=2, tanda=False):
    teks = f"{x:+,.{desimal}f}" if tanda else f"{x:,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


def _dibulatkan_3(x):
    """True bila x sama dengan pembulatannya ke tiga angka signifikan (ciri angka nasional BPS)."""
    return x != 0 and math.isclose(x, float(f"{x:.3g}"), rel_tol=1e-12)


def _batas_pembulatan(x):
    """Setengah satuan digit signifikan ketiga."""
    return 0.5 * 10 ** (math.floor(math.log10(abs(x))) - 2)


def _bukti_snapshot(berkas):
    """Kalimat bukti dari MANIFEST.csv: apakah berkas yang sama di snapshot lain berisi sha256 yang sama."""
    manifest = baca_manifest()
    nama = Path(berkas).name
    lain = {b: s for b, s in manifest.items() if b != berkas and Path(b).name == nama}
    if not lain:
        return "tidak ada snapshot lain untuk dibandingkan"
    sama = all(s == manifest[berkas] for s in lain.values())
    tanggal = sorted([Path(berkas).parts[1], *[Path(b).parts[1] for b in lain]])
    sebut = " dan ".join(tanggal)
    return (f"snapshot {sebut} bersha256 sama (tidak ada perbedaan vintage)" if sama
            else f"snapshot {sebut} bersha256 berbeda (kemungkinan vintage berbeda)")


def _status(utama, pembanding):
    ada_u, ada_p = pd.notna(utama), pd.notna(pembanding)
    return "berpasangan" if ada_u and ada_p else ("tanpa_pembanding" if ada_u else "tanpa_utama")


def _rangka(pasangan, periode, utama, pembanding, satuan_u, satuan_p):
    """Baris dasar: nilai, selisih (hanya bila berpasangan), dan status."""
    d = pd.DataFrame({"periode": periode, "nilai_utama": utama, "nilai_pembanding": pembanding})
    d["pasangan"] = pasangan
    d["satuan_utama"], d["satuan_pembanding"] = satuan_u, satuan_p
    d["status_pasangan"] = [_status(u, p) for u, p in zip(d["nilai_utama"], d["nilai_pembanding"])]
    pas = d["status_pasangan"].eq("berpasangan")
    d["selisih"] = np.where(pas, d["nilai_utama"] - d["nilai_pembanding"], np.nan)
    d["persen_selisih"] = np.where(pas, 100 * d["selisih"] / d["nilai_pembanding"], np.nan)
    for kol in ("kategori", "penjelasan", "arah_perubahan", "dugaan", "bukti"):
        d[kol] = pd.NA
    return d


def _var1241_vs_wdi(nas):
    pasangan = "var1241 (BPS Nasional) vs WDI EN.POP.SLUM.UR.ZS"
    u = nas[nas["indikator"] == "var1241"].set_index("periode")
    p = nas[nas["indikator"] == "EN.POP.SLUM.UR.ZS"].set_index("periode")
    periode = sorted(set(u.index) | set(p.index))
    d = _rangka(pasangan, periode, u["nilai_persen"].reindex(periode).to_numpy(),
                p["nilai_persen"].reindex(periode).to_numpy(), "persen", "persen")
    mulai = u.index.min()

    for i, r in d.iterrows():
        if r["status_pasangan"] == "berpasangan":
            d.at[i, "kategori"] = "Definisi berbeda"
            d.at[i, "penjelasan"] = (
                "BPS mengukur persentase rumah tangga dengan hunian layak, WDI mengukur persentase "
                "penduduk perkotaan di permukiman kumuh: konsepnya berlawanan arah dan populasinya "
                "berbeda. Selisih nilai disimpan tetapi tidak ditafsirkan; yang dilaporkan adalah "
                "arah perubahan antar periode berpasangan."
            )
        elif r["status_pasangan"] == "tanpa_pembanding":
            d.at[i, "penjelasan"] = "WDI tidak memuat nilai pada periode ini (WDI hanya memuat tahun genap)."
        else:
            d.at[i, "penjelasan"] = f"BPS var1241 baru tersedia mulai {mulai}."

    patahan = set(u.index[u["penanda_patahan"] == PATAHAN])
    pas = d[d["status_pasangan"] == "berpasangan"].reset_index()
    for k in range(1, len(pas)):
        t0, t1 = pas.at[k - 1, "periode"], pas.at[k, "periode"]
        du = pas.at[k, "nilai_utama"] - pas.at[k - 1, "nilai_utama"]
        dp = pas.at[k, "nilai_pembanding"] - pas.at[k - 1, "nilai_pembanding"]
        arah_u, arah_p = ("naik" if du > 0 else "turun"), ("naik" if dp > 0 else "turun")
        pref = f"{t0} ke {t1}: BPS {arah_u} ({_koma(du, tanda=True)} pp), "
        if any(t0 < q <= t1 for q in patahan):
            teks = (pref + f"WDI {arah_p if dp else 'tidak berubah'} ({_koma(dp, tanda=True)} pp). Tidak dapat "
                    "dinilai: interval BPS melintasi patahan metodologi (K-010), jadi perubahan BPS "
                    "bukan perubahan kondisi sebenarnya.")
        elif dp == 0:
            teks = (pref + "WDI tidak berubah (nilai kedua tahun sama, kemungkinan nilai yang diteruskan). "
                    "Arah belum dapat dinilai.")
        elif (du > 0) != (dp > 0):
            teks = (pref + f"WDI {arah_p} ({_koma(dp, tanda=True)} pp): berlawanan arah, sesuai konsep "
                    "(hunian layak naik, permukiman kumuh turun).")
        else:
            teks = (pref + f"WDI {arah_p} ({_koma(dp, tanda=True)} pp): searah, tidak sesuai dugaan "
                    "konsep berlawanan.")
        d.loc[d["periode"] == t1, "arah_perubahan"] = teks
    return d


def _agregat_vs_nasional(nas, prov, seri, rincian, nama):
    """Jumlah provinsi (utama) vs baris Indonesia (pembanding) untuk seri massa (ton)."""
    ind = f"{seri}_{rincian}"
    n = nas[nas["indikator"] == ind].set_index("periode")
    p = prov[(prov["indikator"] == ind) & prov["nilai_ton"].notna()]
    jumlah = p.groupby("periode")["nilai_ton"].sum()
    banyak = p.groupby("periode")["kode_prov"].nunique()
    periode = sorted(set(n.index) | set(jumlah.index))
    d = _rangka(f"{nama} {rincian} (Jumlah Provinsi vs Nasional)", periode,
                jumlah.reindex(periode).to_numpy(), n["nilai_ton"].reindex(periode).to_numpy(), "ton", "ton")
    bukti_snap = _bukti_snapshot(n["_berkas_raw"].iloc[0])
    persis = [per for per in n.index if not _dibulatkan_3(n.at[per, "nilai_ton"])
              and per in jumlah.index and abs(jumlah[per] - n.at[per, "nilai_ton"]) < 1e-6 * n.at[per, "nilai_ton"]]
    bukti_persis = (f"angka nasional {', '.join(persis)} tidak dibulatkan dan sama dengan jumlah provinsi"
                    if persis else "")

    for i, r in d.iterrows():
        per, st = r["periode"], r["status_pasangan"]
        if st != "berpasangan":
            d.at[i, "penjelasan"] = ("Tidak ada angka nasional pada periode ini." if st == "tanpa_pembanding"
                                     else "Tidak ada jumlah provinsi pada periode ini.")
            continue
        nasional_ton, sel = r["nilai_pembanding"], r["selisih"]
        provinsi = int(banyak[per])
        if not _dibulatkan_3(nasional_ton):
            if abs(sel) < 1e-6 * nasional_ton:
                d.at[i, "kategori"] = "Metode berbeda"
                d.at[i, "penjelasan"] = (f"Jumlah {provinsi} provinsi sama dengan angka nasional "
                                         "(diterbitkan tanpa pembulatan): selisih 0.")
                continue
            batas = 0.0
        else:
            batas = _batas_pembulatan(nasional_ton)
            if abs(sel) <= batas:
                d.at[i, "kategori"] = "Metode berbeda"
                d.at[i, "penjelasan"] = (
                    f"Angka nasional dibulatkan ke tiga angka signifikan; selisih {_koma(sel, 0, True)} ton "
                    f"berada dalam batas pembulatan (±{_koma(batas, 0)} ton). Jumlah dihitung dari {provinsi} provinsi.")
                continue
        d.at[i, "kategori"] = "Belum terjelaskan"
        d.at[i, "penjelasan"] = (f"Selisih {_koma(sel, 0, True)} ton ({_koma(r['persen_selisih'], 3, True)}%) "
                                 "melewati batas pembulatan angka nasional.")
        if provinsi < 38 and sel > 0:
            dugaan = (f"Hanya {provinsi} dari 38 provinsi yang memiliki data. Provinsi yang tidak ada hanya dapat "
                      "membuat jumlah lebih kecil dari nasional, jadi tidak menjelaskan jumlah yang lebih besar; "
                      "diduga pembulatan angka provinsi atau revisi yang tidak sama waktunya.")
        elif provinsi < 38:
            dugaan = (f"Hanya {provinsi} dari 38 provinsi yang memiliki data; provinsi yang tidak ada (mis. DI "
                      "Yogyakarta, Papua Pegunungan) dapat membuat jumlah lebih kecil dari nasional. Belum diuji.")
        else:
            dugaan = ("Angka nasional dibulatkan lebih kasar dari tiga angka signifikan, atau direvisi terpisah "
                      "dari tabel provinsi.")
        d.at[i, "dugaan"] = dugaan
        d.at[i, "bukti"] = "; ".join(x for x in (
            f"batas pembulatan ±{_koma(batas, 0)} ton terlampaui", bukti_snap, bukti_persis,
            f"{provinsi} provinsi memiliki data") if x)
    return d


def _rerata_vs_nasional(nas, prov, seri, nama):
    """Rerata provinsi (utama) vs baris Indonesia (pembanding) untuk seri persen."""
    n = nas[nas["indikator"] == seri].set_index("periode")
    p = prov[(prov["indikator"] == seri) & prov["nilai_persen"].notna()]
    rerata = p.groupby("periode")["nilai_persen"].mean()
    banyak = p.groupby("periode")["kode_prov"].nunique()
    periode = sorted(set(n.index) | set(rerata.index))
    d = _rangka(f"{nama} (Rerata Provinsi vs Nasional)", periode, rerata.reindex(periode).to_numpy(),
                n["nilai_persen"].reindex(periode).to_numpy(), "persen", "persen")
    selisih_semua = ", ".join(f"{r['periode']}: {_koma(r['selisih'], 2, True)} pp"
                              for _, r in d[d["status_pasangan"] == "berpasangan"].iterrows())
    for i, r in d.iterrows():
        per, st = r["periode"], r["status_pasangan"]
        if st != "berpasangan":
            d.at[i, "penjelasan"] = ("Tidak ada angka nasional pada periode ini." if st == "tanpa_pembanding"
                                     else "Tidak ada rerata provinsi pada periode ini.")
            continue
        d.at[i, "kategori"] = "Belum terjelaskan"
        d.at[i, "penjelasan"] = (f"Rerata {int(banyak[per])} provinsi berbeda {_koma(r['selisih'], 2, True)} poin "
                                 "persentase dari angka nasional.")
        d.at[i, "dugaan"] = ("Rerata provinsi dihitung tanpa bobot, sedangkan angka nasional kemungkinan dibobot "
                             "menurut populasi atau rumah tangga.")
        d.at[i, "bukti"] = (f"selisih {selisih_semua}; bobot populasi tidak ada di paket data sehingga dugaan "
                            f"belum dapat diuji; {int(banyak[per])} provinsi memiliki data")
    return d


def bangun_tabel_rekonsiliasi(nasional, provinsi):
    """Bangun tabel rekonsiliasi dari tabel nasional Gold dan panel provinsi Gold."""
    bagian = [
        _var1241_vs_wdi(nasional),
        *[_agregat_vs_nasional(nasional, provinsi, seri, rincian, seri)
          for seri in ("var2753", "var2754") for rincian in ("Bongkar", "Muat")],
        _rerata_vs_nasional(nasional, provinsi, "var2012", "var2012 Moda Transportasi"),
        _rerata_vs_nasional(nasional, provinsi, "var2013", "var2013 Kemacetan/Angkutan"),
    ]
    tabel = pd.concat(bagian, ignore_index=True)[KOLOM]
    for kol in ("kategori", "penjelasan", "arah_perubahan", "dugaan", "bukti", "pasangan", "periode"):
        tabel[kol] = tabel[kol].astype("string")
    if tabel.duplicated(["pasangan", "periode"]).any():
        raise ValueError("rekonsiliasi: kunci (pasangan, periode) kembar")
    if not set(tabel["kategori"].dropna()) <= set(KATEGORI_SAH):
        raise ValueError("rekonsiliasi: kategori tidak sah")
    tak_beres = tabel[(tabel["status_pasangan"] == "berpasangan") & tabel["kategori"].isna()]
    if len(tak_beres):
        raise ValueError("rekonsiliasi: ada baris berpasangan tanpa kategori")
    tanpa_bukti = tabel[(tabel["kategori"] == "Belum terjelaskan") & (tabel["dugaan"].isna() | tabel["bukti"].isna())]
    if len(tanpa_bukti):
        raise ValueError("rekonsiliasi: 'Belum terjelaskan' harus disertai dugaan dan bukti")
    return tabel


def jalankan(silver, gold_panel=None, nasional=None, provinsi=None):
    """Bangun dan simpan tabel rekonsiliasi (data/gold/rekonsiliasi.parquet dan reports/tabel_rekonsiliasi.csv).

    `nasional` dan `provinsi` adalah tabel nasional Gold dan panel_provinsi; bila tidak diberikan,
    dibangun/dibaca dari Silver dan data/gold/.
    """
    if nasional is None:
        from src.gold import nasional as modul_nasional
        nasional = modul_nasional.bangun_tabel_nasional(silver)
    if provinsi is None:
        provinsi = pd.read_parquet(GOLD_DIR / "panel_provinsi.parquet")

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    tabel = bangun_tabel_rekonsiliasi(nasional, provinsi)
    tabel.to_parquet(GOLD_DIR / "rekonsiliasi.parquet", index=False)
    tabel.to_csv(REPORTS_DIR / "tabel_rekonsiliasi.csv", index=False, encoding="utf-8")

    pas = tabel[tabel["status_pasangan"] == "berpasangan"]
    print(f"Rekonsiliasi: {len(tabel)} baris ({len(pas)} berpasangan, {len(tabel) - len(pas)} tanpa pasangan), "
          f"kategori {pas['kategori'].value_counts().to_dict()}")
    return tabel


if __name__ == "__main__":
    jalankan(pd.read_parquet(ROOT / "data" / "silver" / "silver.parquet"))
