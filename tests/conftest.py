"""Fixture pengujian. Data di sini sintetis dan HANYA dipakai oleh tes, tidak pernah oleh aplikasi."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PRODUK = [("Kopi Susu", "Kopi", 18000), ("Americano", "Kopi", 15000), ("Teh Tarik", "Teh", 12000),
          ("Milo Dingin", "Milo", 14000), ("Jeruk Peras", "Jeruk", 13000), ("Roti Bakar", "Makanan", 16000),
          ("Pisang Goreng", "Makanan", 10000)]


def buat_csv(tahun, bulan, n_trx=60, seed=1, kotor=False) -> pd.DataFrame:
    """CSV mentah (semua teks) berisi transaksi satu bulan."""
    rng = np.random.default_rng(seed)
    baris = []
    for i in range(1, n_trx + 1):
        tgl = f"{tahun}-{bulan:02d}-{rng.integers(1, 28):02d}"
        jam = int(rng.integers(7, 21))
        metode = rng.choice(["Tunai", "QRIS", "Debit"])
        tipe = rng.choice(["Dine-in", "Takeaway"])
        for j in rng.permutation(len(PRODUK))[:int(rng.integers(1, 4))]:
            nama, kat, harga = PRODUK[int(j)]
            jml = int(rng.integers(1, 4))
            promo = bool(rng.random() < 0.1)
            sub = jml * harga * (0.9 if promo else 1)
            baris.append({"ID_Transaksi": f"TRX-{tahun}{bulan:02d}-{i:04d}", "Tanggal": tgl, "Waktu": f"{jam:02d}:15",
                          "Jam": str(jam), "Nama_Produk": nama, "Kategori": kat, "Varian": "", "Jumlah": str(jml),
                          "Harga_Satuan_Rp": str(harga), "Subtotal_Rp": str(int(sub)), "Is_Promo": str(promo),
                          "Metode_Pembayaran": metode, "Tipe_Pesanan": tipe, "Segmen_Pelanggan": "Umum"})
    df = pd.DataFrame(baris)
    if kotor:
        df = df.copy()
        df.loc[0, "Nama_Produk"] = "  kopi   SUSU "            # penulisan tidak konsisten
        df.loc[1, "Metode_Pembayaran"] = "qris"
        df.loc[2, "Tanggal"] = f"05/{bulan:02d}/{tahun}"       # format Indonesia
        df.loc[3, "Harga_Satuan_Rp"] = "Rp 15.000"             # format angka
        df.loc[4, "Subtotal_Rp"] = ""                          # subtotal kosong -> dihitung
        df.loc[5, "Jumlah"] = "-2"                             # tidak valid -> ditolak
        df.loc[6, "Jumlah"] = "abc"                            # bukan angka -> ditolak
        df.loc[7, "ID_Transaksi"] = ""                         # ID kosong -> ditolak
        df.loc[8, "Tanggal"] = "tidak-valid"                   # tanggal rusak -> ditolak
        df.loc[9, "Tanggal"] = f"{tahun + 1}-{bulan:02d}-10"   # di luar periode -> ditolak
        df = pd.concat([df, df.iloc[[20, 21]]], ignore_index=True)   # 2 duplikat persis
    return df


@pytest.fixture(scope="session")
def pg_url(tmp_path_factory):
    pgserver = pytest.importorskip("pgserver")
    srv = pgserver.get_server(tmp_path_factory.mktemp("pg"))
    return srv.get_uri()


@pytest.fixture()
def engine(pg_url):
    import db
    eng = db._buat_engine(pg_url)
    with eng.begin() as con:
        con.exec_driver_sql("drop table if exists koreksi_transaksi, transaksi, riwayat_upload cascade")
        # Tiruan minimal tabel auth.users milik Supabase (kolom yang dipakai db.cek_admin)
        con.exec_driver_sql("create schema if not exists auth")
        con.exec_driver_sql("create table if not exists auth.users (id uuid primary key, email text, "
                            "raw_app_meta_data jsonb, banned_until timestamptz, deleted_at timestamptz)")
        con.exec_driver_sql("truncate auth.users")
    db.init_schema(eng)
    return eng


RAHASIA = "r" * 48


def buat_user(eng, role="admin", email=None):
    import json, uuid
    uid = str(uuid.uuid4())
    with eng.begin() as con:
        con.exec_driver_sql("insert into auth.users (id, email, raw_app_meta_data) values (%s, %s, %s::jsonb)",
                            (uid, email or f"{uid[:6]}@starbud.id", json.dumps({"role": role} if role else {})))
    return uid


def buat_tiket(sub, role="admin", ttl=60, rahasia=RAHASIA, aud="starbud-dashboard", iss="starbud-website", jti=None, hapus=()):
    import time, uuid, jwt
    now = int(time.time())
    p = {"sub": sub, "role": role, "aud": aud, "iss": iss, "iat": now, "exp": now + ttl, "jti": jti or str(uuid.uuid4())}
    for k in hapus:
        p.pop(k, None)
    return jwt.encode(p, rahasia, algorithm="HS256")
