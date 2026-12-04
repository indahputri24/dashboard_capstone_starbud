import pandas as pd
import pytest

import cleaning
import db
from conftest import buat_csv


def proses(df_mentah, periode, eng=None):
    ref = db.ambil_referensi(eng) if eng is not None else None
    return cleaning.bersihkan(df_mentah, periode, ref)


# ------------------------------------------------------------ cleaning
def test_struktur_kolom_wajib_hilang():
    with pytest.raises(cleaning.DataError, match="Kolom wajib"):
        cleaning.bersihkan(buat_csv(2026, 1).drop(columns=["Subtotal_Rp", "Tanggal"]), "2026-01")


def test_kolom_dengan_penulisan_berbeda_dikenali():
    df = buat_csv(2026, 1).rename(columns={"Nama_Produk": "nama produk", "Harga_Satuan_Rp": "HARGA-SATUAN-RP"})
    bersih, lap = cleaning.bersihkan(df, "2026-01")
    assert lap.valid and "Nama_Produk" in bersih.columns


def test_cleaning_data_kotor():
    raw = buat_csv(2026, 1, kotor=True)
    bersih, lap = cleaning.bersihkan(raw, "2026-01")
    assert lap.n_awal == len(raw)
    assert lap.n_awal == lap.n_akhir + lap.n_duplikat + lap.n_ditolak          # tidak ada baris hilang tanpa jejak
    assert lap.n_duplikat == 2
    assert lap.n_ditolak == 5
    assert set(lap.alasan_tolak) >= {"Jumlah bukan bilangan bulat positif", "Jumlah bukan angka", "ID transaksi kosong",
                                      "Tanggal kosong atau format tidak dikenali", "Tanggal di luar periode 2026-01"}
    assert lap.n_diperbaiki >= 4
    assert (bersih["Nama_Produk"] == "Kopi Susu").sum() >= 1 and "kopi susu" not in set(bersih["Nama_Produk"].str.lower()) - {"kopi susu"}
    assert set(bersih["Metode_Pembayaran"]) <= {"Tunai", "QRIS", "Debit"}
    assert (bersih["Subtotal_Rp"] > 0).all() and (bersih["Jumlah"] > 0).all()
    assert len(lap.ditolak) == lap.n_ditolak and "Alasan" in lap.ditolak.columns


def test_periode_salah_ditolak_seluruhnya():
    _, lap = cleaning.bersihkan(buat_csv(2026, 3), "2026-01")
    assert not lap.valid and lap.galat


def test_kunci_ganda_nilai_berbeda_dipakai_yang_terakhir():
    raw = buat_csv(2026, 1)
    ganda = raw.iloc[[0]].copy()
    ganda["Jumlah"] = "9"
    ganda["Subtotal_Rp"] = "999999"
    bersih, lap = cleaning.bersihkan(pd.concat([raw, ganda], ignore_index=True), "2026-01")
    assert lap.n_ditolak == 1
    kunci = raw.iloc[0][["ID_Transaksi", "Nama_Produk"]]
    baris = bersih[(bersih["ID_Transaksi"] == kunci["ID_Transaksi"]) & (bersih["Nama_Produk"] == kunci["Nama_Produk"])]
    assert len(baris) == 1 and baris.iloc[0]["Jumlah"] == 9


# ------------------------------------------------------------ database
def test_upload_berulang_dan_riwayat_terakumulasi(engine):
    jan, feb, mar = buat_csv(2026, 1, seed=1), buat_csv(2026, 2, seed=2), buat_csv(2026, 3, seed=3)
    total = 0
    for periode, raw in (("2026-01", jan), ("2026-02", feb), ("2026-03", mar)):
        bersih, lap = proses(raw, periode, engine)
        hasil = db.simpan(engine, bersih, lap, f"{periode}.csv", "tambah", "admin@starbud.id")
        assert hasil["ditambahkan"] == len(bersih)
        total += len(bersih)
        assert len(db.muat_transaksi(engine)) == total                           # data lama tidak hilang
    df = db.muat_transaksi(engine)
    assert df["Tanggal"].dt.month.nunique() == 3


def test_csv_sama_diunggah_ulang_tidak_menggandakan(engine):
    raw = buat_csv(2026, 1)
    bersih, lap = proses(raw, "2026-01", engine)
    db.simpan(engine, bersih, lap, "jan.csv", "tambah", "admin@starbud.id")
    n = len(db.muat_transaksi(engine))
    pr = db.pratinjau(engine, bersih)
    assert pr == {"baru": 0, "sama": len(bersih), "berbeda": 0}
    bersih2, lap2 = proses(raw, "2026-01", engine)
    hasil = db.simpan(engine, bersih2, lap2, "jan.csv", "tambah", "admin@starbud.id")
    assert hasil["ditambahkan"] == 0 and hasil["duplikat"] == len(bersih2)
    assert len(db.muat_transaksi(engine)) == n
    riw = db.riwayat_upload(engine)
    assert list(riw["Ditambahkan"]) == [0, n] and set(riw["Status"]) == {"berhasil"}


def test_upload_sebagian_tumpang_tindih(engine):
    raw = buat_csv(2026, 1, n_trx=40)
    sebagian = raw[raw["ID_Transaksi"] <= "TRX-202601-0020"]
    b1, l1 = proses(sebagian, "2026-01", engine)
    db.simpan(engine, b1, l1, "a.csv", "tambah", "a@b.c")
    b2, l2 = proses(raw, "2026-01", engine)
    hasil = db.simpan(engine, b2, l2, "b.csv", "tambah", "a@b.c")
    assert hasil["ditambahkan"] == len(b2) - len(b1) and len(db.muat_transaksi(engine)) == len(b2)


def test_koreksi_periode_sebelumnya(engine):
    raw = buat_csv(2026, 1)
    b, l = proses(raw, "2026-01", engine)
    db.simpan(engine, b, l, "jan.csv", "tambah", "a@b.c")
    koreksi = raw.copy()
    koreksi.loc[0, "Jumlah"] = "5"
    koreksi.loc[0, "Subtotal_Rp"] = str(5 * int(koreksi.loc[0, "Harga_Satuan_Rp"]))
    kb, kl = proses(koreksi, "2026-01", engine)
    assert db.pratinjau(engine, kb)["berbeda"] == 1
    # mode tambah: data lama tidak berubah
    r1 = db.simpan(engine, kb, kl, "jan_koreksi.csv", "tambah", "a@b.c")
    assert r1["ditambahkan"] == 0 and r1["diperbarui"] == 0
    with engine.connect() as con:
        sebelum = con.exec_driver_sql("select jumlah from transaksi where id_transaksi=%s and nama_produk=%s",
                                      (koreksi.loc[0, "ID_Transaksi"], koreksi.loc[0, "Nama_Produk"])).scalar()
    assert sebelum == int(raw.loc[0, "Jumlah"]) != 5                             # mode tambah tidak mengubah data lama
    # mode koreksi: diperbarui + jejak audit
    r2 = db.simpan(engine, kb, kl, "jan_koreksi.csv", "koreksi", "a@b.c")
    assert r2["diperbarui"] == 1 and r2["ditambahkan"] == 0
    with engine.connect() as con:
        n_log = con.exec_driver_sql("select count(*) from koreksi_transaksi").scalar()
        akhir = con.exec_driver_sql("select jumlah from transaksi where id_transaksi=%s and nama_produk=%s",
                                    (koreksi.loc[0, "ID_Transaksi"], koreksi.loc[0, "Nama_Produk"])).scalar()
    assert n_log == 1 and akhir == 5
    assert len(db.muat_transaksi(engine)) == len(b)                              # tidak ada baris bertambah/hilang


def test_kegagalan_di_tengah_proses_tidak_menyimpan_sebagian(engine, monkeypatch):
    raw = buat_csv(2026, 1, n_trx=30)
    b, l = proses(raw, "2026-01", engine)
    rusak = b.copy()
    rusak.loc[len(rusak) - 1, "Harga_Satuan_Rp"] = -1.0       # melanggar CHECK di database, di chunk terakhir
    monkeypatch.setattr(db, "UKURAN_CHUNK", 5)
    with pytest.raises(Exception):
        db.simpan(engine, rusak, l, "rusak.csv", "tambah", "a@b.c")
    assert len(db.muat_transaksi(engine)) == 0                                   # rollback total
    riw = db.riwayat_upload(engine)
    assert list(riw["Status"]) == ["gagal"] and "check" in riw.iloc[0]["Catatan"].lower()


def test_simpan_menolak_tanpa_identitas_atau_data_tidak_valid(engine):
    b, l = proses(buat_csv(2026, 1), "2026-01", engine)
    with pytest.raises(PermissionError):
        db.simpan(engine, b, l, "x.csv", "tambah", "")
    _, lap_salah = cleaning.bersihkan(buat_csv(2026, 3), "2026-01")
    with pytest.raises(ValueError):
        db.simpan(engine, b, lap_salah, "x.csv", "tambah", "a@b.c")
    assert len(db.muat_transaksi(engine)) == 0


def test_ejaan_baru_diseragamkan_dengan_data_lama(engine):
    b, l = proses(buat_csv(2026, 1), "2026-01", engine)
    db.simpan(engine, b, l, "jan.csv", "tambah", "a@b.c")
    feb = buat_csv(2026, 2, seed=5)
    feb["Metode_Pembayaran"] = feb["Metode_Pembayaran"].str.upper().replace({"TUNAI": "tunai"})
    feb["Nama_Produk"] = feb["Nama_Produk"].str.lower()
    b2, l2 = proses(feb, "2026-02", engine)
    assert set(b2["Metode_Pembayaran"]) <= {"Tunai", "QRIS", "Debit"} and set(b2["Nama_Produk"]) <= {p[0] for p in __import__("conftest").PRODUK}


def test_bulanan_tidak_mencampur_tahun(engine):
    import metrics as mt
    from data_loader import siapkan_penjualan
    for (y, mth), seed in (((2026, 1), 1), ((2027, 1), 2)):
        b, l = proses(buat_csv(y, mth, seed=seed), f"{y}-{mth:02d}", engine)
        db.simpan(engine, b, l, f"{y}.csv", "tambah", "a@b.c")
    bln = mt.bulanan_kelompok(siapkan_penjualan(db.muat_transaksi(engine)))
    assert list(bln["Bulan"]) == ["Jan 2026", "Jan 2027"]
