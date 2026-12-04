"""Perhitungan metrik. Rumus mengikuti notebook (omzet = Subtotal_Rp setelah promo)."""
import numpy as np
import pandas as pd
from data_loader import URUT_HARI, URUT_SLOT


def rp(x) -> str:
    if pd.isna(x):
        return "-"
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def rp_singkat(x) -> str:
    if pd.isna(x):
        return "-"
    if abs(x) >= 1e6:
        return f"Rp{x/1e6:,.2f} Jt".replace(",", "X").replace(".", ",").replace("X", ".")
    return rp(x)


def angka(x, d=0) -> str:
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- Penjualan
def kpi_penjualan(df):
    n_trx = df["ID_Transaksi"].nunique()
    omzet = df["Subtotal_Rp"].sum()
    hari = df["Tanggal"].nunique()
    unit = int(df["Jumlah"].sum())
    return dict(omzet=omzet, transaksi=n_trx, unit=unit, hari=hari,
                avg_trx=omzet / n_trx if n_trx else np.nan,
                avg_hari=omzet / hari if hari else np.nan,
                item_per_trx=unit / n_trx if n_trx else np.nan)


def harian(df):
    h = df.groupby(["Tanggal", "Hari", "Tipe_Hari"], as_index=False).agg(
        Omzet=("Subtotal_Rp", "sum"), Transaksi=("ID_Transaksi", "nunique"), Unit=("Jumlah", "sum"))
    h["MA7"] = h["Omzet"].rolling(7, center=True, min_periods=1).mean()
    return h


def bulanan_kelompok(df):
    """Omzet per bulan kalender (Periode = YYYY-MM), sehingga Januari tahun berbeda tidak tercampur."""
    p = df.pivot_table(index=["Periode", "Label_Bulan"], columns="Kelompok", values="Subtotal_Rp",
                       aggfunc="sum", fill_value=0).reset_index()
    for k in ("Minuman", "Makanan"):
        if k not in p:
            p[k] = 0
    p["Total"] = p["Minuman"] + p["Makanan"]
    p["Persen_Minuman"] = p["Minuman"] / p["Total"] * 100
    hari = df.groupby("Periode")["Tanggal"].nunique().rename("Hari_Aktif")
    p = p.merge(hari, on="Periode")
    p["Omzet_per_Hari"] = p["Total"] / p["Hari_Aktif"]
    p["Bulan"] = p["Label_Bulan"]                                   # dipakai sumbu-x grafik
    return p.sort_values("Periode").reset_index(drop=True)


def omzet_menu(df):
    m = (df.groupby("Nama_Produk").agg(Kategori=("Kategori", "first"), Unit=("Jumlah", "sum"),
                                       Omzet=("Subtotal_Rp", "sum"))
           .sort_values("Omzet", ascending=False).reset_index())
    m["Persen"] = m["Omzet"] / m["Omzet"].sum() * 100
    m["Kumulatif"] = m["Persen"].cumsum()
    m["Rank"] = np.arange(1, len(m) + 1)
    return m


def omzet_kategori(df):
    k = df.groupby("Kategori", as_index=False).agg(Unit=("Jumlah", "sum"), Omzet=("Subtotal_Rp", "sum"))
    k["Persen"] = k["Omzet"] / k["Omzet"].sum() * 100
    return k.sort_values("Omzet", ascending=False)


def hari_rata(df):
    h = harian(df)
    r = h.groupby("Hari")["Omzet"].mean().reindex(URUT_HARI).dropna()
    return h, r


def selisih_akhir_pekan(h):
    wk = h.loc[h["Tipe_Hari"] == "Akhir Pekan", "Omzet"]
    wd = h.loc[h["Tipe_Hari"] == "Hari Kerja", "Omzet"]
    if wk.empty or wd.empty:
        return None
    return dict(wk=wk.mean(), wd=wd.mean(), selisih=wk.mean() - wd.mean(),
                persen=(wk.mean() - wd.mean()) / wd.mean() * 100)


def slot_jam(df):
    """Rata-rata transaksi per hari menurut slot dan tipe hari (transaksi dengan jam valid)."""
    t = df.dropna(subset=["Slot_Waktu"]).drop_duplicates("ID_Transaksi")
    n_hari = df.groupby("Tipe_Hari")["Tanggal"].nunique()
    c = t.groupby(["Slot_Waktu", "Tipe_Hari"])["ID_Transaksi"].nunique().unstack(fill_value=0)
    c = c.reindex(URUT_SLOT).fillna(0)
    rata = c.div(n_hari.reindex(c.columns), axis=1)
    return c, rata, int(t["ID_Transaksi"].nunique()), int(df["ID_Transaksi"].nunique() - t["ID_Transaksi"].nunique())


def heatmap_hari_jam(df):
    t = df.dropna(subset=["Jam"]).drop_duplicates("ID_Transaksi").copy()
    t["Jam"] = t["Jam"].astype(int)
    n_per_hari = df.groupby("Hari")["Tanggal"].nunique()
    m = t.groupby(["Hari", "Jam"]).size().unstack(fill_value=0).reindex(URUT_HARI).dropna(how="all")
    return m.div(n_per_hari.reindex(m.index), axis=0)


def statistik_menu(df):
    """Rata-rata, simpangan baku, CV unit/hari per menu; hari tanpa penjualan dihitung 0 (seperti notebook)."""
    tgl = pd.date_range(df["Tanggal"].min(), df["Tanggal"].max(), freq="D")
    u = (df.groupby(["Tanggal", "Nama_Produk"])["Jumlah"].sum().unstack("Nama_Produk")
           .reindex(tgl).fillna(0))
    s = pd.DataFrame({"Kategori": df.groupby("Nama_Produk")["Kategori"].first(),
                      "Rata2_Unit": u.mean(), "StdDev_Unit": u.std(), "Maks_Unit": u.max(),
                      "Hari_Tanpa_Jual_%": (u == 0).mean() * 100})
    s["CV"] = s["StdDev_Unit"] / s["Rata2_Unit"]
    s["Rata2_plus_1Std"] = s["Rata2_Unit"] + s["StdDev_Unit"]
    return s.sort_values("Rata2_Unit", ascending=False).reset_index().rename(columns={"index": "Nama_Produk"})


def abc_xyz(df):
    """Segmentasi ABC (omzet kumulatif <50 / <80 / sisanya) dan XYZ (tersil CV) seperti notebook."""
    s = statistik_menu(df).set_index("Nama_Produk")
    om = df.groupby("Nama_Produk")["Subtotal_Rp"].sum()
    s["Omzet"] = om
    s = s.sort_values("Omzet", ascending=False)
    s["Omzet_%"] = s["Omzet"] / s["Omzet"].sum() * 100
    awal = s["Omzet_%"].cumsum() - s["Omzet_%"]
    s["ABC"] = np.where(awal < 50, "A", np.where(awal < 80, "B", "C"))
    if len(s) >= 3:
        s["XYZ"] = pd.qcut(s["CV"].rank(method="first"), 3, labels=["X", "Y", "Z"]).astype(str)
    else:
        s["XYZ"] = "X"
    s["Kelas"] = s["ABC"] + s["XYZ"]
    return s.reset_index()


def komposisi(df, kolom):
    t = df.drop_duplicates("ID_Transaksi")[["ID_Transaksi", kolom]].merge(
        df.groupby("ID_Transaksi", as_index=False)["Subtotal_Rp"].sum(), on="ID_Transaksi")
    k = t.groupby(kolom).agg(Transaksi=("ID_Transaksi", "nunique"), Omzet=("Subtotal_Rp", "sum")).reset_index()
    k["Persen"] = k["Omzet"] / k["Omzet"].sum() * 100
    return k.sort_values("Omzet", ascending=False)


# ---------------------------------------------------------------- Format tampilan
def persen(x, d=1) -> str:
    return f"{x:.{d}f}".replace(".", ",") + "%"


# ---------------------------------------------------------------- Analisis Produk
def ringkasan_produk(df, katalog=None):
    """Satu baris per produk: Unit, Omzet (Subtotal_Rp), Kontribusi omzet (%), dan peringkat.
    Memakai omzet_menu() agar rumus sama dengan analisis yang sudah ada.
    katalog (opsional, kolom Nama_Produk & Kategori): produk yang ikut dihitung walau tidak terjual
    pada filter aktif (Unit = 0), agar produk dengan penjualan terendah tidak terlewat."""
    t = (omzet_menu(df).rename(columns={"Persen": "Kontribusi", "Rank": "Peringkat_Omzet"})
         .drop(columns="Kumulatif"))
    if katalog is not None:
        t = katalog.merge(t.drop(columns="Kategori"), on="Nama_Produk", how="left")
        t[["Unit", "Omzet", "Kontribusi"]] = t[["Unit", "Omzet", "Kontribusi"]].fillna(0)
        t["Unit"] = t["Unit"].astype(int)
        t = t.sort_values(["Omzet", "Unit"], ascending=False).reset_index(drop=True)
        t["Peringkat_Omzet"] = np.arange(1, len(t) + 1)
    t["Peringkat_Unit"] = t["Unit"].rank(method="min", ascending=False).astype(int)
    return t


def kinerja_kategori(p):
    """Ringkasan per kategori dari ringkasan_produk()."""
    k = p.groupby("Kategori").agg(Jumlah_Produk=("Nama_Produk", "count"), Unit=("Unit", "sum"),
                                  Omzet=("Omzet", "sum")).reset_index()
    k["Kontribusi"] = k["Omzet"] / k["Omzet"].sum() * 100
    k["Omzet_per_Produk"] = k["Omzet"] / k["Jumlah_Produk"]
    k["Unit_per_Produk"] = k["Unit"] / k["Jumlah_Produk"]
    return k.sort_values("Omzet", ascending=False).reset_index(drop=True)


FREQ = {"Harian": "D", "Mingguan": "W", "Bulanan": "M"}


def tren_produk(df, produk, granularitas="Mingguan", metrik="Unit"):
    """Penjualan per periode untuk beberapa produk; periode tanpa penjualan dihitung 0."""
    freq = FREQ[granularitas]
    kol = "Jumlah" if metrik == "Unit" else "Subtotal_Rp"
    d = df[df["Nama_Produk"].isin(produk)].copy()
    d["Periode"] = d["Tanggal"].dt.to_period(freq).dt.start_time
    w = d.pivot_table(index="Periode", columns="Nama_Produk", values=kol, aggfunc="sum", fill_value=0)
    penuh = pd.period_range(df["Tanggal"].min(), df["Tanggal"].max(), freq=freq).start_time
    return w.reindex(index=penuh, columns=list(produk), fill_value=0).rename_axis("Periode")
