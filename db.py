"""Akses Supabase PostgreSQL: skema, klasifikasi baris, penyimpanan atomik, dan pemuatan data."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from cleaning import KOLOM_FINAL, KOLOM_KUNCI, LaporanCleaning

SKEMA = Path(__file__).with_name("supabase_schema.sql")
UKURAN_CHUNK = 1000

# kolom DataFrame (format dashboard) -> kolom tabel
PETA = {"ID_Transaksi": "id_transaksi", "Tanggal": "tanggal", "Jam": "jam", "Waktu": "waktu",
        "Nama_Produk": "nama_produk", "Kategori": "kategori", "Varian": "varian", "Jumlah": "jumlah",
        "Harga_Satuan_Rp": "harga_satuan_rp", "Subtotal_Rp": "subtotal_rp", "Is_Promo": "is_promo",
        "Metode_Pembayaran": "metode_pembayaran", "Tipe_Pesanan": "tipe_pesanan", "Segmen_Pelanggan": "segmen_pelanggan"}
KOLOM_NILAI = [c for c in KOLOM_FINAL if c not in KOLOM_KUNCI]     # kolom yang dibandingkan saat koreksi


class KonfigurasiError(RuntimeError):
    pass


def secret(nama: str, default: str | None = None) -> str | None:
    """Ambil dari st.secrets (Streamlit) lalu variabel lingkungan.
    Mode sandbox (STARBUD_LOKAL=1, hanya dipasang oleh dev_lokal.py) mendahulukan variabel lingkungan
    supaya database uji tidak pernah tertukar dengan database di secrets.toml."""
    if os.environ.get("STARBUD_LOKAL") == "1" and nama in os.environ:
        return os.environ[nama]
    try:
        import streamlit as st
        if nama in st.secrets:
            val = str(st.secrets[nama]).strip()
            return val or default
    except Exception:  # noqa: BLE001
        pass
    val = os.environ.get(nama)
    return val.strip() if val and val.strip() else default

@lru_cache(maxsize=4)
def _buat_engine(url: str):
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2, pool_recycle=300)


def diagnosa_url(url: str | None) -> list[str]:
    """Kesalahan umum pada SUPABASE_DB_URL, dijelaskan dalam bahasa sederhana (tanpa membuka kata sandi)."""
    from urllib.parse import urlsplit
    if not url:
        return ["SUPABASE_DB_URL kosong."]
    h = []
    if "YOUR-PASSWORD" in url or "[" in url or "]" in url:
        h.append("Masih ada placeholder [YOUR-PASSWORD] atau tanda [ ]. Ganti dengan kata sandi database yang asli, tanpa tanda kurung siku.")
    if url.count("@") > 1:
        h.append("Kata sandi mengandung '@'. Karakter khusus harus di-URL-encode (@ menjadi %40, # menjadi %23, / menjadi %2F, : menjadi %3A, ? menjadi %3F).")
    try:
        p = urlsplit(url)
        host, user = p.hostname or "", p.username or ""
    except ValueError:
        return h + ["Format URL tidak dapat dibaca. Bentuknya: postgresql://USER:PASSWORD@HOST:PORT/postgres"]
    if "pooler.supabase.com" in host and "." not in user:
        h.append(f"Host adalah pooler, jadi username harus 'postgres.KODE_PROJECT' (bukan '{user}'). Salin ulang dari Supabase: Connect -> Transaction pooler.")
    if host.startswith("db.") and host.endswith(".supabase.co"):
        h.append("Ini direct connection (IPv6) dan sering gagal. Pakai Transaction pooler (host ...pooler.supabase.com, port 6543).")
    return h


def get_engine(url: str | None = None):
    url = url or secret("SUPABASE_DB_URL")
    if not url:
        raise KonfigurasiError("SUPABASE_DB_URL belum diatur. Isi pada .streamlit/secrets.toml atau variabel lingkungan.")
    return _buat_engine(url)


def cek_admin(engine, sub: str, role: str = "admin", sumber: str = "app_metadata") -> str | None:
    """Email pengguna bila akunnya aktif dan role-nya sama dengan `role`; selain itu None.
    sumber='app_metadata': auth.users.raw_app_meta_data->>'role' (tidak dapat diubah pengguna sendiri).
    sumber='profiles'    : public.profiles.role (kolom id = auth.users.id)."""
    import uuid
    try:
        uid = str(uuid.UUID(str(sub)))
    except ValueError:
        return None
    if sumber == "profiles":
        q = ("select u.email, p.role from auth.users u join public.profiles p on p.id = u.id where u.id = cast(:s as uuid) "
             "and u.deleted_at is null and (u.banned_until is null or u.banned_until < now())")
    elif sumber == "app_metadata":
        q = ("select u.email, u.raw_app_meta_data->>'role' from auth.users u where u.id = cast(:s as uuid) "
             "and u.deleted_at is null and (u.banned_until is null or u.banned_until < now())")
    else:
        raise KonfigurasiError("ADMIN_ROLE_SOURCE harus 'app_metadata' atau 'profiles'.")
    with engine.connect() as con:
        r = con.execute(text(q), {"s": uid}).first()
    return r[0] if r and r[1] == role else None


def init_schema(engine) -> None:
    with engine.begin() as con:
        con.exec_driver_sql(SKEMA.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ Membaca
def muat_transaksi(engine) -> pd.DataFrame:
    """Seluruh riwayat transaksi dalam format kolom dashboard."""
    q = """
        SELECT
            id_transaksi AS "ID_Transaksi",
            tanggal AS "Tanggal",
            jam AS "Jam",
            waktu AS "Waktu",
            nama_produk AS "Nama_Produk",
            kategori AS "Kategori",
            varian AS "Varian",
            jumlah AS "Jumlah",
            harga_satuan_rp::float8 AS "Harga_Satuan_Rp",
            subtotal_rp::float8 AS "Subtotal_Rp",
            is_promo AS "Is_Promo",
            metode_pembayaran AS "Metode_Pembayaran",
            tipe_pesanan AS "Tipe_Pesanan",
            segmen_pelanggan AS "Segmen_Pelanggan"
        FROM public.sb_transaksi
        ORDER BY tanggal, id_transaksi, id
    """

    with engine.connect() as con:
        df = pd.read_sql(text(q), con)

    df["Tanggal"] = pd.to_datetime(df["Tanggal"])
    return df


def ambil_referensi(engine) -> dict:
    """Ejaan dan kategori yang sudah ada, dipakai agar penulisan di upload baru seragam dengan data lama."""
    with engine.connect() as con:
        pk = con.execute(text("select nama_produk, kategori from (select nama_produk, kategori, count(*) n, "
                              "row_number() over (partition by nama_produk order by count(*) desc) rn "
                              "from sb_transaksi group by 1, 2) t where rn = 1")).all()
        ref = {"produk_kategori": {n: k for n, k in pk}}
        for kol, key in (("nama_produk", "Nama_Produk"), ("kategori", "Kategori"),
                         ("metode_pembayaran", "Metode_Pembayaran"), ("tipe_pesanan", "Tipe_Pesanan")):
            ref[key] = [r[0] for r in con.execute(text(f"select distinct {kol} from sb_transaksi"))]
    return ref


def riwayat_upload(engine, limit: int = 100) -> pd.DataFrame:
    q = """select id as "ID", nama_file as "Nama File", periode as "Periode", mode as "Mode", waktu_upload as "Waktu Upload",
                  diunggah_oleh as "Diunggah Oleh", jumlah_baris_awal as "Baris File", jumlah_ditambahkan as "Ditambahkan",
                  jumlah_diperbarui as "Diperbarui", jumlah_duplikat as "Duplikat", jumlah_ditolak as "Ditolak",
                  status as "Status", catatan as "Catatan"
           from sb_riwayat_upload order by id desc limit :n"""
    with engine.connect() as con:
        return pd.read_sql(text(q), con, params={"n": limit})


def cari_checksum(engine, cs: str) -> pd.DataFrame:
    with engine.connect() as con:
        return pd.read_sql(text("select waktu_upload, periode, mode from sb_riwayat_upload "
                                "where checksum = :c and status = 'berhasil' order by id desc"), con, params={"c": cs})


# ------------------------------------------------------------------ Klasifikasi baris terhadap database
def _siapkan_baris(df: pd.DataFrame) -> list[dict]:
    d = df.rename(columns=PETA).copy()
    d["waktu"] = pd.Series(
        [None if pd.isna(v) else str(v) for v in d["waktu"]],
        index=d.index,
        dtype=object,
    )
    tgl_dt = pd.to_datetime(d["tanggal"])
    d["tanggal"] = tgl_dt.dt.date
    d["periode"] = tgl_dt.dt.strftime("%Y-%m")
    d["jumlah"] = d["jumlah"].astype(int)
    d["is_promo"] = d["is_promo"].astype(bool)

    def _safe_jam(v):
        if v is None or pd.isna(v):
            return None
        iv = int(v)
        return iv if 0 <= iv <= 23 else None

    # Wajib dtype=object agar pandas tidak mengubah [int, None] menjadi float64 [6.0, nan]
    d["jam"] = pd.Series(
        [_safe_jam(v) for v in d["jam"]],
        index=d.index,
        dtype=object,
    )
    for c in ("harga_satuan_rp", "subtotal_rp"):
        d[c] = d[c].astype(float)
    return d.to_dict("records")


def _beda(lama: dict, baru: dict) -> list[str]:
    hasil = []
    for k in ("tanggal", "jam", "waktu", "kategori", "jumlah", "is_promo", "metode_pembayaran", "tipe_pesanan", "segmen_pelanggan"):
        a, b = lama[k], baru[k]
        if (a is None or (isinstance(a, float) and np.isnan(a))) and (b is None or (isinstance(b, float) and np.isnan(b))):
            continue
        if a != b:
            hasil.append(k)
    for k in ("harga_satuan_rp", "subtotal_rp"):
        if not np.isclose(float(lama[k]), float(baru[k]), atol=0.005):
            hasil.append(k)
    return hasil


def klasifikasi(con, df: pd.DataFrame) -> dict:
    """Bandingkan baris bersih dengan isi database.
    Hasil: {'baru': [...], 'sama': n, 'berbeda': [(id_db, lama, baru, kolom_beda)]}"""
    baris = _siapkan_baris(df)
    ids = sorted({b["id_transaksi"] for b in baris})
    ada: dict[tuple, dict] = {}
    for i in range(0, len(ids), UKURAN_CHUNK):
        for r in con.execute(text("select * from sb_transaksi where id_transaksi = any(:ids)"), {"ids": ids[i:i + UKURAN_CHUNK]}).mappings():
            ada[(r["id_transaksi"], r["nama_produk"], r["varian"])] = dict(r)
    baru, sama, berbeda = [], 0, []
    for b in baris:
        lama = ada.get((b["id_transaksi"], b["nama_produk"], b["varian"]))
        if lama is None:
            baru.append(b)
            continue
        kolom = _beda(lama, b)
        if kolom:
            berbeda.append((lama["id"], lama, b, kolom))
        else:
            sama += 1
    return {"baru": baru, "sama": sama, "berbeda": berbeda}


def pratinjau(engine, df: pd.DataFrame) -> dict:
    with engine.connect() as con:
        k = klasifikasi(con, df)
    return {"baru": len(k["baru"]), "sama": k["sama"], "berbeda": len(k["berbeda"])}


# ------------------------------------------------------------------ Menyimpan (atomik)
def _json_aman(d: dict) -> str:
    return json.dumps({k: (v.isoformat() if hasattr(v, "isoformat") else (float(v) if hasattr(v, "as_tuple") else v))
                       for k, v in d.items() if k not in ("id", "upload_id", "dibuat_pada", "diperbarui_pada")}, default=str)


def simpan(engine, df: pd.DataFrame, lap: LaporanCleaning, nama_file: str, mode: str, oleh: str, cs: str | None = None) -> dict:
    """Satu transaksi database: bila ada kegagalan di tengah, tidak ada data yang tersimpan.
    mode 'tambah': baris baru ditambahkan, baris yang sudah ada dilewati.
    mode 'koreksi': baris baru ditambahkan, baris yang sudah ada dan nilainya berbeda diperbarui (nilai lama dicatat)."""
    if mode not in ("tambah", "koreksi"):
        raise ValueError("Mode tidak dikenal.")
    if not oleh:
        raise PermissionError("Penyimpan tidak teridentifikasi.")
    if not lap.valid:
        raise ValueError("Data tidak valid; tidak disimpan.")
    t = _tabel_transaksi()
    try:
        with engine.begin() as con:
            # Kunci semua periode bulan yang terlibat dalam file ini
            for p_bln in sorted({b["periode"] for b in _siapkan_baris(df)}):
                con.execute(text("select pg_advisory_xact_lock(hashtext(:p))"), {"p": p_bln})

            k = klasifikasi(con, df)
            dup_db = k["sama"] + (len(k["berbeda"]) if mode == "tambah" else 0)
            uid = con.execute(text(
                "insert into sb_riwayat_upload (nama_file, periode, mode, diunggah_oleh, checksum, jumlah_baris_awal, jumlah_baris_bersih, "
                "jumlah_duplikat, jumlah_ditolak, status) values (:f, :p, :m, :o, :c, :a, :b, :d, :t, 'berhasil') returning id"),
                {"f": nama_file, "p": lap.periode, "m": mode, "o": oleh, "c": cs, "a": lap.n_awal, "b": lap.n_akhir,
                 "d": lap.n_duplikat + dup_db, "t": lap.n_ditolak}).scalar_one()
            n_baru = 0
            for i in range(0, len(k["baru"]), UKURAN_CHUNK):
                # b sudah memiliki key "periode" (YYYY-MM) dari _siapkan_baris
                chunk = [{**b, "upload_id": uid} for b in k["baru"][i:i + UKURAN_CHUNK]]
                res = con.execute(pg_insert(t).values(chunk).on_conflict_do_nothing(constraint="sb_transaksi_kunci").returning(t.c.id))
                n_baru += len(res.fetchall())
            n_upd = 0
            if mode == "koreksi" and k["berbeda"]:
                for id_db, lama, baru, _ in k["berbeda"]:
                    con.execute(text("insert into sb_koreksi_transaksi (transaksi_id, upload_id, nilai_lama, nilai_baru) "
                                     "values (:t, :u, cast(:l as jsonb), cast(:b as jsonb))"),
                                {"t": id_db, "u": uid, "l": _json_aman(lama), "b": _json_aman(baru)})
                kol_upd = ("tanggal", "periode", "jam", "waktu", "kategori", "jumlah", "harga_satuan_rp", "subtotal_rp",
                           "is_promo", "metode_pembayaran", "tipe_pesanan", "segmen_pelanggan")
                upd = (t.update().where(t.c.id == bindparam("b_id"))
                       .values({**{c: bindparam(c) for c in kol_upd}, "upload_id": bindparam("b_up"),
                                "diperbarui_pada": text("now()")}))
                con.execute(upd, [{**baru, "b_id": id_db, "b_up": uid} for id_db, _, baru, _ in k["berbeda"]])
                n_upd = len(k["berbeda"])
            n_race = len(k["baru"]) - n_baru                     # disisipkan proses lain di antara klasifikasi dan insert
            con.execute(text("update sb_riwayat_upload set jumlah_ditambahkan = :a, jumlah_diperbarui = :u, "
                             "jumlah_duplikat = jumlah_duplikat + :r where id = :i"),
                        {"a": n_baru, "u": n_upd, "r": n_race, "i": uid})
        return {"upload_id": uid, "ditambahkan": n_baru, "diperbarui": n_upd, "duplikat": lap.n_duplikat + dup_db + n_race,
                "ditolak": lap.n_ditolak}
    except Exception as e:
        _catat_gagal(engine, nama_file, mode, oleh, cs, lap, f"{type(e).__name__}: {e}")
        raise


def _catat_gagal(engine, nama_file, mode, oleh, cs, lap, catatan):
    """Catat kegagalan di transaksi terpisah (transaksi utama sudah di-rollback)."""
    try:
        with engine.begin() as con:
            con.execute(text("insert into sb_riwayat_upload (nama_file, periode, mode, diunggah_oleh, checksum, jumlah_baris_awal, status, catatan) "
                             "values (:f, :p, :m, :o, :c, :a, 'gagal', :n)"),
                        {"f": nama_file, "p": lap.periode, "m": mode, "o": oleh, "c": cs, "a": lap.n_awal, "n": catatan[:500]})
    except Exception:  # noqa: BLE001 - pencatatan gagal tidak boleh menutupi galat asli
        pass


@lru_cache(maxsize=1)
def _tabel_transaksi():
    from sqlalchemy import BigInteger, Boolean, Column, Date, DateTime, Integer, MetaData, Numeric, SmallInteger, Table, Text
    return Table("sb_transaksi", MetaData(),
                 Column("id", BigInteger, primary_key=True), Column("id_transaksi", Text), Column("tanggal", Date),
                 Column("jam", SmallInteger), Column("waktu", Text), Column("nama_produk", Text), Column("kategori", Text),
                 Column("varian", Text), Column("jumlah", Integer), Column("harga_satuan_rp", Numeric(14, 2)),
                 Column("subtotal_rp", Numeric(14, 2)), Column("is_promo", Boolean), Column("metode_pembayaran", Text),
                 Column("tipe_pesanan", Text), Column("segmen_pelanggan", Text), Column("periode", Text),
                 Column("upload_id", BigInteger), Column("diperbarui_pada", DateTime(timezone=True)))