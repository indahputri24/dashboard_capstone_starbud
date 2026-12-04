"""Menyiapkan kolom turunan (hari, bulan, slot jam) dengan aturan yang sama seperti di notebook.

Sumber data dashboard adalah database (lihat db.py). Pemuatan dari file CSV (muat_penjualan) hanya
dipakai oleh skrip import_awal.py dan pengujian.
"""
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).parent
PATH_PENJUALAN = ["data/all_data.csv", "data/penjualan_bersih.csv", "data_bersih/penjualan_bersih.csv"]

HARI_ID = {0: "Senin", 1: "Selasa", 2: "Rabu", 3: "Kamis", 4: "Jumat", 5: "Sabtu", 6: "Minggu"}
NAMA_BULAN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
              7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"}
URUT_HARI = list(HARI_ID.values())
URUT_SLOT = ["Pagi (06-10)", "Siang (11-14)", "Sore (15-17)", "Malam (18-21)"]

KOLOM_WAJIB_PENJUALAN = ["ID_Transaksi", "Tanggal", "Jam", "Nama_Produk", "Kategori", "Jumlah",
                         "Harga_Satuan_Rp", "Subtotal_Rp", "Metode_Pembayaran", "Tipe_Pesanan"]

def cari_file(kandidat):
    for p in kandidat:
        f = BASE / p
        if f.exists():
            return f
    return None


def _cek_kolom(df, wajib, nama):
    hilang = [c for c in wajib if c not in df.columns]
    if hilang:
        raise ValueError(f"File {nama} tidak memiliki kolom: {', '.join(hilang)}")


def _slot_jam(jam):
    if pd.isna(jam):
        return np.nan
    jam = int(jam)
    if 6 <= jam <= 10: return URUT_SLOT[0]
    if 11 <= jam <= 14: return URUT_SLOT[1]
    if 15 <= jam <= 17: return URUT_SLOT[2]
    if 18 <= jam <= 21: return URUT_SLOT[3]
    return np.nan


def siapkan_penjualan(df: pd.DataFrame) -> pd.DataFrame:
    _cek_kolom(df, KOLOM_WAJIB_PENJUALAN, "penjualan")
    df = df.copy()
    df["Tanggal"] = pd.to_datetime(df["Tanggal"])
    df["Jam"] = pd.to_numeric(df["Jam"], errors="coerce")
    if "Is_Promo" in df.columns:
        df["Is_Promo"] = df["Is_Promo"].astype(str).str.lower().isin(["true", "1"])
    else:
        df["Is_Promo"] = False
    if "Segmen_Pelanggan" not in df.columns:
        df["Segmen_Pelanggan"] = "Tidak Diketahui"
    dow = df["Tanggal"].dt.dayofweek
    df["Bulan_Ke"] = df["Tanggal"].dt.month
    df["Tahun"] = df["Tanggal"].dt.year
    df["Bulan"] = df["Bulan_Ke"].map(NAMA_BULAN)
    df["Periode"] = df["Tanggal"].dt.strftime("%Y-%m")          # kunci bulan yang membedakan tahun
    df["Label_Bulan"] = df["Bulan"] + " " + df["Tahun"].astype(str)
    df["Hari"] = dow.map(HARI_ID)
    df["Tipe_Hari"] = np.where(dow >= 5, "Akhir Pekan", "Hari Kerja")
    df["Slot_Waktu"] = df["Jam"].map(_slot_jam)
    df["Kelompok"] = np.where(df["Kategori"] == "Makanan", "Makanan", "Minuman")
    return df


def muat_penjualan(sumber=None) -> pd.DataFrame:
    """sumber: path/file-like. Jika None, cari di lokasi default."""
    if sumber is None:
        sumber = cari_file(PATH_PENJUALAN)
        if sumber is None:
            raise FileNotFoundError("penjualan")
    return siapkan_penjualan(pd.read_csv(sumber))
