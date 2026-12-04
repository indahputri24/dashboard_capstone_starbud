"""Validasi dan pembersihan CSV penjualan bulanan Starbud.

Prinsip: perbaiki bila nilai yang benar dapat dipastikan, tolak (dengan alasan tercatat) bila tidak.
Tidak ada baris yang hilang tanpa jejak: n_awal = n_akhir + n_duplikat + n_ditolak.
"""
from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

KOLOM_WAJIB = ["ID_Transaksi", "Tanggal", "Jam", "Nama_Produk", "Kategori", "Jumlah",
               "Harga_Satuan_Rp", "Subtotal_Rp", "Metode_Pembayaran", "Tipe_Pesanan"]
KOLOM_OPSIONAL = ["Waktu", "Varian", "Is_Promo", "Segmen_Pelanggan"]
KOLOM_KUNCI = ["ID_Transaksi", "Nama_Produk", "Varian"]
KOLOM_FINAL = ["ID_Transaksi", "Tanggal", "Jam", "Waktu", "Nama_Produk", "Kategori", "Varian", "Jumlah",
               "Harga_Satuan_Rp", "Subtotal_Rp", "Is_Promo", "Metode_Pembayaran", "Tipe_Pesanan", "Segmen_Pelanggan"]
PROMO_DISKON = 0.10          # sama dengan catatan promo 10% pada dashboard
TIDAK_DIKETAHUI = "Tidak Diketahui"
MAKS_BARIS_DITOLAK_TAMPIL = 500


class DataError(ValueError):
    """Struktur file tidak memenuhi syarat; data tidak boleh diproses."""


@dataclass
class LaporanCleaning:
    periode: str = ""                        # rentang periode otomatis, mis. '2026-01 s.d. 2026-03' atau '2026-01'
    n_awal: int = 0
    n_akhir: int = 0
    n_duplikat: int = 0                      # baris identik dalam file
    n_ditolak: int = 0                       # baris unik yang dibuang karena tidak valid
    n_diperbaiki: int = 0                    # baris yang mengalami >= 1 perbaikan (dan tetap dipakai)
    perbaikan: dict = field(default_factory=dict)     # jenis perbaikan -> jumlah baris
    alasan_tolak: dict = field(default_factory=dict)  # alasan -> jumlah baris
    peringatan: list = field(default_factory=list)
    galat: list = field(default_factory=list)         # galat fatal: data tidak boleh disimpan
    ditolak: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def valid(self) -> bool:
        return not self.galat and self.n_akhir > 0


# ------------------------------------------------------------------ Membaca file
def checksum(isi: bytes) -> str:
    return hashlib.sha256(isi).hexdigest()


def baca_csv(sumber) -> pd.DataFrame:
    """Baca CSV apa adanya sebagai teks. sumber: path atau bytes."""
    if isinstance(sumber, (bytes, bytearray)):
        isi = bytes(sumber)
    else:
        with open(sumber, "rb") as f:
            isi = f.read()
    if not isi.strip():
        raise DataError("File kosong.")
    for enc in ("utf-8-sig", "latin-1"):
        try:
            teks = isi.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        df = pd.read_csv(io.StringIO(teks), sep=None, engine="python", dtype=str, keep_default_na=False)
    except Exception as e:  # noqa: BLE001 - pesan ramah untuk pengguna
        raise DataError(f"File tidak dapat dibaca sebagai CSV ({type(e).__name__}).") from e
    if df.empty:
        raise DataError("File tidak berisi baris data.")
    return df


def _kanonik_kolom(df: pd.DataFrame) -> pd.DataFrame:
    peta = {re.sub(r"[\s\-]+", "_", c.lower()): c for c in KOLOM_WAJIB + KOLOM_OPSIONAL}
    df = df.rename(columns=lambda c: peta.get(re.sub(r"[\s\-]+", "_", str(c).strip().lower()), str(c).strip()))
    hilang = [c for c in KOLOM_WAJIB if c not in df.columns]
    if hilang:
        raise DataError("Kolom wajib tidak ditemukan: " + ", ".join(hilang) +
                        ". Kolom yang ada di file: " + ", ".join(map(str, df.columns)) + ".")
    return df


# ------------------------------------------------------------------ Parser
def _teks(s: pd.Series) -> pd.Series:
    """Rapikan spasi; string kosong menjadi NaN."""
    t = s.astype("object").map(lambda v: re.sub(r"\s+", " ", str(v)).strip() if pd.notna(v) else np.nan)
    return t.where(t.notna() & (t != ""), np.nan)


def parse_tanggal(s: pd.Series) -> pd.Series:
    """ISO dulu, lalu format Indonesia (hari di depan). Gagal -> NaT."""
    s = s.astype("object").map(lambda v: str(v).strip() if pd.notna(v) else np.nan)
    s = s.map(lambda v: v[:10] if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}[T ]", v) else v)
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d", "%d/%m/%y"):
        m = out.isna() & s.notna()
        if not m.any():
            break
        out[m] = pd.to_datetime(s[m], format=fmt, errors="coerce")
    return out


def _angka_satu(v):
    if pd.isna(v):
        return np.nan
    t = re.sub(r"(?i)rp\.?|\s", "", str(v))
    if t == "":
        return np.nan
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t):        # 1.250.000 atau 1.250,50
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", t):      # 1,250,000
        t = t.replace(",", "")
    elif "," in t and "." not in t:                            # 12,5
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return np.nan


def parse_angka(s: pd.Series) -> pd.Series:
    return s.map(_angka_satu).astype(float)


def _jam_satu(v):
    if pd.isna(v):
        return np.nan
    m = re.match(r"^\s*(\d{1,2})(?:[:.]\d{1,2})?(?:[:.]\d{1,2})?\s*$", str(v))
    if m:
        return float(m.group(1))
    try:
        return float(v)
    except ValueError:
        return np.nan


def _bool(s: pd.Series) -> pd.Series:
    return s.astype("object").map(lambda v: str(v).strip().lower() in {"true", "1", "ya", "y", "yes", "promo"} if pd.notna(v) else False)


def _kanonik_teks(seri: pd.Series, acuan: list[str] | None) -> pd.Series:
    """Seragamkan penulisan: tidak peduli huruf besar/kecil dan spasi ganda.
    Pakai ejaan yang sudah ada di database; jika baru, pakai ejaan paling sering muncul di file."""
    kunci = seri.map(lambda v: str(v).casefold() if pd.notna(v) else np.nan)
    peta = {str(a).casefold(): a for a in (acuan or [])}
    for k, grup in seri.groupby(kunci):
        if k in peta:
            continue
        modal = grup.value_counts().index[0]
        peta[k] = modal.title() if modal.islower() else modal
    return kunci.map(peta).where(seri.notna(), np.nan)


# ------------------------------------------------------------------ Proses utama
def bersihkan(df_mentah: pd.DataFrame, referensi: dict | None = None) -> tuple[pd.DataFrame, LaporanCleaning]:
    """referensi: ejaan & kategori produk yang sudah ada di database (opsional).
    Periode transaksi dideteksi otomatis dari kolom Tanggal."""
    ref = referensi or {}
    df = _kanonik_kolom(df_mentah.copy()).reset_index(drop=True)
    df["_baris"] = df.index + 2                                   # nomor baris pada file (baris 1 = header)
    lap = LaporanCleaning(n_awal=len(df))
    orig = df.copy()
    diperbaiki = pd.Series(False, index=df.index)
    alasan: dict[str, pd.Series] = {}
    perbaikan: dict[str, int] = {}

    def catat_perbaikan(nama, mask):
        mask = mask.fillna(False).astype(bool)
        if mask.any():
            perbaikan[nama] = perbaikan.get(nama, 0) + int(mask.sum())
            diperbaiki.loc[mask] = True

    def tolak(nama, mask):
        mask = mask.fillna(False).astype(bool)
        if mask.any():
            alasan[nama] = mask

    for c in KOLOM_OPSIONAL:
        if c not in df.columns:
            df[c] = np.nan
    for c in KOLOM_WAJIB + KOLOM_OPSIONAL:
        df[c] = _teks(df[c])

    # --- Teks: penulisan nama produk, kategori, pembayaran, tipe pesanan
    for c in ("Nama_Produk", "Kategori", "Metode_Pembayaran", "Tipe_Pesanan"):
        sebelum = df[c].copy()
        df[c] = _kanonik_teks(df[c], ref.get(c))
        catat_perbaikan(f"Penulisan {c.replace('_', ' ').lower()} diseragamkan", df[c].notna() & (df[c] != sebelum))

    # --- Kategori konsisten per produk (acuan database, jika tidak ada pakai yang paling sering di file)
    pk = dict(ref.get("produk_kategori", {}))
    ada = df.dropna(subset=["Nama_Produk", "Kategori"])
    if not ada.empty:
        modal = ada.groupby("Nama_Produk")["Kategori"].agg(lambda x: x.value_counts().index[0])
        for nama, kat in modal.items():
            pk.setdefault(nama, kat)
    kat_benar = df["Nama_Produk"].map(pk)
    catat_perbaikan("Kategori diisi/disamakan dengan kategori produk yang sama",
                    kat_benar.notna() & (df["Kategori"] != kat_benar))
    df["Kategori"] = kat_benar.where(kat_benar.notna(), df["Kategori"])

    # --- Tanggal (deteksi periode otomatis, tanpa membatasi 1 bulan)
    tgl = parse_tanggal(df["Tanggal"])
    iso = df["Tanggal"].astype("object").map(lambda v: bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v))) if pd.notna(v) else False)
    catat_perbaikan("Format tanggal diubah ke YYYY-MM-DD", tgl.notna() & ~iso)
    tolak("Tanggal kosong atau format tidak dikenali", tgl.isna())
    df["Tanggal"] = tgl

    # --- Jumlah, harga, subtotal
    num = {}
    for c in ("Jumlah", "Harga_Satuan_Rp", "Subtotal_Rp"):
        asli = pd.to_numeric(df[c], errors="coerce")
        parsed = parse_angka(df[c])
        catat_perbaikan(f"Format angka {c.replace('_', ' ')} dirapikan (Rp, pemisah ribuan)", asli.isna() & parsed.notna())
        tolak(f"{c.replace('_', ' ')} bukan angka", df[c].notna() & parsed.isna())
        num[c] = parsed
    jml, harga, sub = num["Jumlah"], num["Harga_Satuan_Rp"], num["Subtotal_Rp"]
    tolak("Jumlah kosong", jml.isna() & df["Jumlah"].isna())
    tolak("Jumlah bukan bilangan bulat positif", jml.notna() & ((jml <= 0) | (jml != jml.round())))
    tolak("Harga satuan kosong", harga.isna() & df["Harga_Satuan_Rp"].isna())
    tolak("Harga satuan nol atau negatif", harga.notna() & (harga <= 0))
    tolak("Subtotal negatif", sub.notna() & (sub < 0))
    promo = _bool(df["Is_Promo"])
    sub_hilang = df["Subtotal_Rp"].isna() & jml.notna() & harga.notna() & (jml > 0) & (harga > 0)
    sub = sub.where(~sub_hilang, jml * harga * np.where(promo, 1 - PROMO_DISKON, 1.0))
    catat_perbaikan("Subtotal kosong dihitung dari jumlah x harga (diskon promo 10% bila berpromo)", sub_hilang)
    tolak("Subtotal kosong dan tidak dapat dihitung", sub.isna())
    lebih = sub.notna() & jml.notna() & harga.notna() & (sub > jml * harga * 1.0001)
    if lebih.any():
        lap.peringatan.append(f"{int(lebih.sum())} baris memiliki subtotal lebih besar dari jumlah x harga satuan. Data tidak diubah; mohon periksa.")
    df["Jumlah"], df["Harga_Satuan_Rp"], df["Subtotal_Rp"] = jml, harga, sub

    # --- Jam (boleh kosong; dashboard sudah menangani transaksi tanpa jam)
    jam = df["Jam"].map(_jam_satu)
    dari_waktu = jam.isna() & df["Waktu"].notna()
    jam = jam.where(~dari_waktu, df["Waktu"].map(_jam_satu))
    catat_perbaikan("Jam diisi dari kolom Waktu", dari_waktu & jam.notna())
    tak_valid = jam.notna() & ((jam < 0) | (jam > 23) | (jam != jam.round()))
    catat_perbaikan("Jam di luar 0-23 dikosongkan", tak_valid)
    df["Jam"] = jam.where(~tak_valid, np.nan)
    if df["Jam"].isna().any():
        lap.peringatan.append(f"{int(df['Jam'].isna().sum())} baris tanpa jam valid. Baris tetap dipakai, tetapi tidak masuk analisis pola jam.")

    # --- Kolom lain
    tolak("ID transaksi kosong", df["ID_Transaksi"].isna())
    tolak("Nama produk kosong", df["Nama_Produk"].isna())
    tolak("Kategori kosong dan produk belum dikenal", df["Kategori"].isna())
    for c in ("Metode_Pembayaran", "Tipe_Pesanan"):
        kosong = df[c].isna()
        catat_perbaikan(f"{c.replace('_', ' ')} kosong diisi '{TIDAK_DIKETAHUI}'", kosong)
        df[c] = df[c].fillna(TIDAK_DIKETAHUI)
    df["Segmen_Pelanggan"] = df["Segmen_Pelanggan"].fillna(TIDAK_DIKETAHUI)
    df["Varian"] = df["Varian"].fillna("")
    df["Is_Promo"] = promo

    # --- Tolak baris bermasalah (alasan dicatat per baris)
    alasan_baris = pd.Series("", index=df.index)
    for nama, mask in alasan.items():
        alasan_baris = alasan_baris.where(~mask, alasan_baris + np.where(alasan_baris.eq(""), "", "; ") + nama)
        lap.alasan_tolak[nama] = int(mask.sum())
    buang = alasan_baris != ""
    lap.ditolak = (orig.loc[buang].assign(Alasan=alasan_baris[buang])
                   .rename(columns={"_baris": "Baris_File"}))
    lap.ditolak = lap.ditolak[["Baris_File", "Alasan"] + [c for c in lap.ditolak.columns if c not in ("Baris_File", "Alasan")]]
    lap.n_ditolak = int(buang.sum())
    ok = df.loc[~buang].copy()
    diperbaiki = diperbaiki.loc[ok.index]

    # --- Duplikat identik dalam file
    nilai = [c for c in KOLOM_FINAL if c in ok.columns]
    dup = ok.duplicated(subset=nilai, keep="first")
    lap.n_duplikat = int(dup.sum())
    ok, diperbaiki = ok.loc[~dup], diperbaiki.loc[~dup]

    # --- Kunci sama tetapi nilai berbeda: pakai baris terakhir, catat sebagai ditolak
    konflik = ok.duplicated(subset=KOLOM_KUNCI, keep="last")
    if konflik.any():
        extra = (orig.loc[ok.index[konflik]].assign(Alasan="Kunci (ID transaksi, produk, varian) sama dengan baris lain tetapi nilainya berbeda; baris terakhir dipakai")
                 .rename(columns={"_baris": "Baris_File"}))
        lap.ditolak = pd.concat([lap.ditolak, extra[lap.ditolak.columns]], ignore_index=True)
        lap.alasan_tolak["Kunci ganda dengan nilai berbeda (baris terakhir dipakai)"] = int(konflik.sum())
        lap.n_ditolak += int(konflik.sum())
        lap.peringatan.append(f"{int(konflik.sum())} baris memiliki kunci yang sama dengan nilai berbeda. Hanya baris terakhir yang dipakai.")
        ok, diperbaiki = ok.loc[~konflik], diperbaiki.loc[~konflik]

    lap.perbaikan = dict(sorted(perbaikan.items(), key=lambda kv: -kv[1]))
    lap.n_diperbaiki = int(diperbaiki.sum())
    lap.n_akhir = len(ok)

    # --- Tentukan rentang periode otomatis dari baris valid
    if len(ok) > 0:
        p_min = ok["Tanggal"].min().strftime("%Y-%m")
        p_max = ok["Tanggal"].max().strftime("%Y-%m")
        lap.periode = p_min if p_min == p_max else f"{p_min} s.d. {p_max}"
        daftar_periode = sorted(ok["Tanggal"].dt.strftime("%Y-%m").unique())
        if len(daftar_periode) > 1:
            lap.peringatan.append(f"Terdeteksi {len(daftar_periode)} bulan transaksi dalam satu file: {', '.join(daftar_periode)}.")
    else:
        lap.periode = "-"

    # --- Galat fatal
    if lap.n_akhir == 0:
        lap.galat.append("Tidak ada baris yang valid setelah pembersihan. Data tidak disimpan.")
    elif lap.n_ditolak > 0.5 * lap.n_awal:
        lap.galat.append("Lebih dari separuh baris ditolak. File kemungkinan salah atau formatnya berbeda dari yang diharapkan.")

    bersih = ok[KOLOM_FINAL].copy()
    bersih["Jumlah"] = bersih["Jumlah"].astype(int)
    bersih["Tanggal"] = bersih["Tanggal"].dt.date
    bersih["Jam"] = bersih["Jam"].astype("Int64")
    bersih["Is_Promo"] = bersih["Is_Promo"].astype(bool)
    return bersih.reset_index(drop=True), lap