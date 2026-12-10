"""Dashboard Analitik Starbud (Streamlit): Warm Coffee Editorial.
Jalankan: python -m streamlit run app.py

Alur: admin login di website -> tiket akses -> dashboard. Admin mengunggah CSV
(satu bulan atau gabungan beberapa bulan: validasi & cleaning -> konfirmasi -> simpan ke Supabase PostgreSQL);
dashboard membaca seluruh riwayat dari database.
Lima bagian dalam satu dashboard: Analisis Penjualan, Analisis Produk, Rekomendasi AI, Detail Data, Unggah Data. Tanpa sidebar.
"""
import base64
import html
from datetime import date

import pandas as pd
import streamlit as st
import time
from google import genai
from google.genai.errors import ServerError, ClientError

import akses
import charts as ch
import cleaning
import db
import metrics as mt
from data_loader import BASE, NAMA_BULAN, siapkan_penjualan
from theme import apply_theme, chip, header_html, insight, insight_card, kpi_card, langkah, section

_ICON = BASE / "assets" / "icon.svg"
_LOGO = BASE / "assets" / "logo.svg"
st.set_page_config(
    page_title="Dashboard Analitik | Starbud",
    page_icon=str(_ICON) if _ICON.exists() else "☕",
    layout="wide",
    initial_sidebar_state="collapsed",
)
apply_theme()
_card_n = 0  # penomoran kartu; direset setiap rerun karena skrip dieksekusi ulang

PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
NAMA_BULAN_PANJANG = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]
JUDUL = "Dashboard Analitik"
DESKRIPSI = ""
HALAMAN = [
    ("Analisis Produk", ":material/local_cafe:"),
    ("Analisis Penjualan", ":material/monitoring:"),
    ("Rekomendasi AI", ":material/auto_awesome:"),
    ("Detail Data", ":material/table_rows:"),
    ("Unggah Data", ":material/upload_file:"),
]
NAMA_HAL = [h[0] for h in HALAMAN]
LANGKAH = ["Pilih file", "Periksa", "Konfirmasi", "Hasil"]

st.markdown(
    """
    <style>
    /* Sembunyikan footer & badge "Built with Streamlit" */
    footer,
    [data-testid="stStatusWidget"],
    .stDeployButton,
    a[href*="streamlit.io"] {
        display: none !important;
    }

    /* Sembunyikan tombol Fullscreen pada toolbar / pojok bawah */
    button[title="View fullscreen"],
    button[aria-label="View fullscreen"],
    [data-testid="stElementToolbarButton"][title*="fullscreen" i],
    [data-testid="StyledFullScreenButton"] {
        display: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

def tgl_id(ts) -> str:
    return f"{ts.day} {NAMA_BULAN[ts.month]} {ts.year}"


# Gerbang akses: tanpa tiket admin yang sah dari website, skrip berhenti di sini dan tidak ada data yang dibaca.
ADMIN = akses.pastikan_admin()


# ------------------------------------------------------------------ Data (dari database)
@st.cache_data(ttl=300, show_spinner="Memuat data...")
def _muat():
    raw = db.muat_transaksi(db.get_engine())
    return raw if raw.empty else siapkan_penjualan(raw)


def _logo_uri():
    if not _LOGO.exists():
        return None
    return "data:image/svg+xml;base64," + base64.b64encode(_LOGO.read_bytes()).decode()


def render_header(status=None):
    """Header: identitas, judul, dan status."""
    meta = [chip(status, "alert")] if status else []
    with st.container(key="header"):
        st.markdown(header_html(JUDUL, DESKRIPSI, meta, _logo_uri()), unsafe_allow_html=True)


def get_data():
    try:
        return _muat()
    except db.KonfigurasiError as e:
        render_header(status="Database belum dikonfigurasi")
        st.error(str(e))
        st.stop()
    except Exception as e:  # noqa: BLE001
        render_header(status="Database tidak terhubung")
        st.error(f"Gagal memuat data ({type(e).__name__}). Periksa SUPABASE_DB_URL dan jaringan.")
        for t in db.diagnosa_url(db.secret("SUPABASE_DB_URL")):
            st.warning(t)
        st.stop()


# ------------------------------------------------------------------ Unggah Data dan Riwayat
def _ringkasan_cleaning(prev):
    lap, kls, mode = prev["lap"], prev["kls"], prev["mode"]
    st.markdown("##### Hasil pemrosesan")
    c = st.columns(5)
    c[0].metric("Baris awal", mt.angka(lap.n_awal))
    c[1].metric("Baris bersih", mt.angka(lap.n_akhir))
    c[2].metric("Duplikat file", mt.angka(lap.n_duplikat))
    c[3].metric("Diperbaiki", mt.angka(lap.n_diperbaiki))
    c[4].metric("Ditolak", mt.angka(lap.n_ditolak))
    for g in lap.galat:
        st.error(g)
    for w in lap.peringatan:
        st.warning(w)
    if lap.perbaikan:
        with st.expander("Perbaikan otomatis", expanded=True):
            st.dataframe(
                pd.DataFrame({"Jenis perbaikan": list(lap.perbaikan), "Jumlah baris": list(lap.perbaikan.values())}),
                hide_index=True,
                width="stretch",
            )
    if lap.alasan_tolak:
        with st.expander("Baris ditolak", expanded=True):
            st.dataframe(
                pd.DataFrame({"Alasan": list(lap.alasan_tolak), "Jumlah baris": list(lap.alasan_tolak.values())}),
                hide_index=True,
                width="stretch",
            )
            if len(lap.ditolak):
                st.caption(f"Contoh baris ditolak (maks. {cleaning.MAKS_BARIS_DITOLAK_TAMPIL})")
                st.dataframe(
                    lap.ditolak.head(cleaning.MAKS_BARIS_DITOLAK_TAMPIL),
                    hide_index=True,
                    width="stretch",
                    height=260,
                )
                st.download_button(
                    "Unduh baris ditolak (CSV)",
                    lap.ditolak.to_csv(index=False).encode("utf-8"),
                    file_name=f"ditolak_{str(prev['periode']).replace(' ', '_')}.csv",
                    mime="text/csv",
                    key="d_tolak",
                )
    if kls:
        st.markdown("##### Perbandingan data tersimpan")
        c = st.columns(3)
        c[0].metric("Baris baru", mt.angka(kls["baru"]))
        c[1].metric("Identik", mt.angka(kls["sama"]))
        c[2].metric("Nilai berbeda", mt.angka(kls["berbeda"]))
        if kls["berbeda"] and mode == "tambah":
            st.warning(f"{kls['berbeda']} baris berbeda nilai dilewati pada mode Tambah data baru.")
        if kls["berbeda"] and mode == "koreksi":
            st.info(f"{kls['berbeda']} baris akan diperbarui pada mode Koreksi data sebelumnya.")
        if not kls["baru"] and not (mode == "koreksi" and kls["berbeda"]):
            st.info("Tidak ada baris baru.")
    if lap.valid:
        with st.expander("Pratinjau data bersih (20 baris)"):
            st.dataframe(prev["bersih"].head(20), hide_index=True, width="stretch")


def _simpan(prev):
    """Tulis ke database. Otorisasi diperiksa ulang di server tepat sebelum menulis."""
    admin = akses.wajib_admin()
    return db.simpan(
        db.get_engine(),
        prev["bersih"],
        prev["lap"],
        prev["nama"],
        prev["mode"],
        admin["email"],
        prev["cs"],
    )


def _tampil_hasil(h):
    """Langkah 4: hasil unggah (berhasil atau gagal)."""
    st.markdown(langkah(4, LANGKAH), unsafe_allow_html=True)
    if h["ok"]:
        st.markdown(
            f'<div class="hasil ok"><div class="hasil-t">Periode {h["periode"]} tersimpan</div>'
            f'<div class="hasil-d">{html.escape(h["nama"])}</div></div>',
            unsafe_allow_html=True,
        )
        c = st.columns(5)
        c[0].metric("Diproses", mt.angka(h["awal"]))
        c[1].metric("Ditambahkan", mt.angka(h["ditambahkan"]))
        c[2].metric("Diperbarui", mt.angka(h["diperbarui"]))
        c[3].metric("Duplikat", mt.angka(h["duplikat"]))
        c[4].metric("Ditolak", mt.angka(h["ditolak"]))
        a, b = st.columns(2)
        if a.button("Lihat dashboard", type="primary", icon=":material/check:", width="stretch", key="b_selesai"):
            st.session_state.pop("hasil_unggah", None)
            st.session_state["hal"] = "Analisis Penjualan"
            st.rerun()
        if b.button("Unggah file lain", icon=":material/upload_file:", width="stretch", key="b_lagi"):
            st.session_state.pop("hasil_unggah", None)
            st.session_state["u_ver"] = st.session_state.get("u_ver", 0) + 1
            st.rerun()
    else:
        st.markdown(
            f'<div class="hasil gagal"><div class="hasil-t">Penyimpanan gagal</div>'
            f'<div class="hasil-d">{html.escape(h["pesan"])}</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Kembali", icon=":material/arrow_back:", key="b_kembali"):
            st.session_state.pop("hasil_unggah", None)
            st.rerun()


def _form_unggah():
    eng = db.get_engine()
    ss = st.session_state
    ver = ss.setdefault("u_ver", 0)
    if ss.get("hasil_unggah"):
        _tampil_hasil(ss["hasil_unggah"])
        return
    slot_langkah = st.empty()
    c1, c2, c3 = st.columns([1, 1.2, 2])
    tahun = c1.selectbox(
        "Tahun",
        list(range(date.today().year + 1, date.today().year - 8, -1)),
        index=None,
        placeholder="Semua / otomatis",
        key="u_tahun",
    )
    bulan = c2.selectbox("Bulan", NAMA_BULAN_PANJANG, index=None, placeholder="Semua / otomatis", key="u_bulan")
    mode_label = c3.radio("Mode", ["Tambah data baru", "Koreksi data sebelumnya"], horizontal=True, key="u_mode")
    mode = "tambah" if mode_label.startswith("Tambah") else "koreksi"
    f = st.file_uploader(
        "Pilih atau seret file CSV.",
        type="csv",
        key=f"u_file_{ver}",
        help=(
            "CSV bisa satu bulan atau gabungan beberapa bulan. "
            "Tambah data baru: hanya baris baru yang disimpan. "
            "Koreksi data sebelumnya: baris berbeda diperbarui."
        ),
    )
    periode = f"{tahun}-{NAMA_BULAN_PANJANG.index(bulan) + 1:02d}" if tahun and bulan else None
    sig, raw = None, None
    if f is not None:
        isi = f.getvalue()
        cs = cleaning.checksum(isi)
        sig = (f.name, cs, periode, mode)
        cache = ss.get("_raw")
        if cache and cache[0] == cs:
            raw = cache[1]
        else:
            try:
                raw = cleaning.baca_csv(isi)
                ss["_raw"] = (cs, raw)
            except cleaning.DataError as e:
                st.error(str(e))
    prev = ss.get("prev")
    if prev and prev["sig"] != sig:
        ss.pop("prev")
        prev = None
    slot_langkah.markdown(langkah(3 if prev else (2 if f is not None else 1), LANGKAH), unsafe_allow_html=True)

    if raw is not None:
        with st.expander(f"Pratinjau: {f.name} ({mt.angka(len(raw))} baris, {len(raw.columns)} kolom)", expanded=prev is None):
            st.dataframe(raw.head(8), hide_index=True, width="stretch")
    if st.button(
        "Periksa file",
        type="primary",
        icon=":material/fact_check:",
        disabled=raw is None,
        key="b_periksa",
    ):
        try:
            with st.spinner("Memeriksa data..."):
                bersih, lap = cleaning.bersihkan(raw, db.ambil_referensi(eng))
                kls = db.pratinjau(eng, bersih) if lap.valid else None
            p_aktif = periode or getattr(lap, "periode", None) or ""
            prev = ss["prev"] = dict(
                sig=sig, bersih=bersih, lap=lap, kls=kls, nama=f.name, cs=cs, periode=p_aktif, mode=mode
            )
            slot_langkah.markdown(langkah(3, LANGKAH), unsafe_allow_html=True)
        except cleaning.DataError as e:
            ss.pop("prev", None)
            st.error(str(e))
            prev = None
    if not prev:
        return
    if prev["periode"]:
        st.info(f"Periode: **{prev['periode']}**")
    pernah = db.cari_checksum(eng, prev["cs"])
    if len(pernah):
        st.warning(
            f"File sama pernah diunggah ({len(pernah)}x, terakhir {pernah.iloc[0]['waktu_upload']:%d/%m/%Y %H:%M})."
        )
    _ringkasan_cleaning(prev)
    kls, lap = prev["kls"], prev["lap"]
    ada_isi = bool(kls) and (kls["baru"] > 0 or (mode == "koreksi" and kls["berbeda"] > 0))
    if st.button(
        "Simpan ke database",
        type="primary",
        icon=":material/database:",
        disabled=not (lap.valid and ada_isi),
        key="b_simpan",
    ):
        try:
            with st.spinner("Menyimpan data..."):
                hasil = _simpan(prev)
        except PermissionError as e:
            ss["hasil_unggah"] = dict(ok=False, pesan=str(e))
        except Exception as e:  # noqa: BLE001
            ss["hasil_unggah"] = dict(
                ok=False,
                pesan=f"Penyimpanan dibatalkan ({type(e).__name__}).",
            )
        else:
            st.cache_data.clear()
            ss["hasil_unggah"] = dict(
                ok=True,
                periode=prev["periode"],
                nama=prev["nama"],
                awal=lap.n_awal,
                **{k: hasil[k] for k in ("ditambahkan", "diperbarui", "duplikat", "ditolak")},
            )
            ss.pop("prev", None)
            ss["u_ver"] = ver + 1
        st.rerun()


def halaman_unggah():
    """Seluruh pengguna yang sampai di sini sudah lolos gerbang akses admin. Otorisasi tulis tetap diperiksa ulang di _simpan."""
    with card():
        t1, t2 = st.tabs(["Unggah data", "Riwayat unggahan"])
        with t1:
            _form_unggah()
        with t2:
            st.dataframe(db.riwayat_upload(db.get_engine()), hide_index=True, width="stretch")


# ------------------------------------------------------------------ Komponen layout
def card():
    global _card_n
    _card_n += 1
    return st.container(key=f"card_{_card_n}")


def plot(fig):
    with card():
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)


def rapi(d):
    """Tampilkan nama kolom tanpa garis bawah (Nama_Produk -> Nama Produk); data tidak berubah."""
    return d.rename(columns=lambda c: str(c).replace("_", " "))


def tbl(data, rupiah=(), **kw):
    """Tabel dalam kartu. rupiah: nama kolom (setelah dirapikan) yang ditampilkan sebagai Rupiah; nilai asli tetap numerik untuk sorting."""
    d = rapi(data)
    obj = d.style.format(precision=2).format(mt.rp, subset=list(rupiah)) if rupiah else d
    with card():
        st.dataframe(obj, hide_index=True, width="stretch", **kw)


def pilih_n(label, total, default, maks, key):
    """Slider jumlah item; tanpa slider jika item terlalu sedikit (slider butuh min < maks)."""
    if total <= 3:
        return total
    return st.slider(label, 3, min(maks, total), min(default, total), key=key)


def butuh_data(data, nama):
    if data.empty:
        st.warning(f"Tidak ada data {nama}.")
        return False
    return True


def grid_insight(items):
    cols = st.columns(len(items))
    for c, it in zip(cols, items):
        with c:
            insight_card(*it)


def insight_penjualan():
    menu, kat = mt.omzet_menu(df), mt.omzet_kategori(df)
    _, r_hari = mt.hari_rata(df)
    cnt, _, _, _ = mt.slot_jam(df)
    items = [
        (
            "Menu omzet tertinggi",
            menu.iloc[0]["Nama_Produk"],
            f"{mt.persen(menu.iloc[0]['Persen'], 2)} ({mt.rp_singkat(menu.iloc[0]['Omzet'])})",
            "trophy",
            "caramel",
        ),
        (
            "Kategori terbesar",
            kat.iloc[0]["Kategori"],
            f"{mt.persen(kat.iloc[0]['Persen'])} ({len(kat)} kategori)",
            "pie",
            "brown",
        ),
        (
            "Hari teramai",
            r_hari.idxmax(),
            f"Rata rata {mt.rp(r_hari.max())} per hari",
            "calendar",
            "sage",
        ),
    ]
    if cnt.values.sum() > 0:
        slot = cnt.sum(axis=1).idxmax()
        items.append(("Jam tersibuk", slot, f"{mt.angka(cnt.sum(axis=1).max())} transaksi", "clock", "amber"))
    return items


def _label_periode(ts, gran):
    if gran == "Harian":
        return tgl_id(ts)
    if gran == "Mingguan":
        return f"minggu {tgl_id(ts)}"
    return f"{NAMA_BULAN[ts.month]} {ts.year}"


# ------------------------------------------------------------------ Halaman 1: Analisis Penjualan
def halaman_penjualan():
    k = mt.kpi_penjualan(df)
    c = st.columns([1.35, 1, 1])
    with c[0]:
        kpi_card("Total Pendapatan", mt.rp(k["omzet"]), f"{k['hari']} hari aktif, rata rata {mt.rp(k['avg_hari'])} per hari", "banknote", "caramel", True)
    with c[1]:
        kpi_card("Total Transaksi", mt.angka(k["transaksi"]), f"{mt.angka(k['item_per_trx'], 2)} item per transaksi", "receipt", "brown")
    with c[2]:
        kpi_card("Produk Terjual", mt.angka(k["unit"]) + " unit", f"{df['Nama_Produk'].nunique()} produk", "bag", "sage")

    section("", eyebrow="")
    grid_insight(insight_penjualan())

    section("Tren dan kategori", "", eyebrow="")
    h = mt.harian(df)
    kat = mt.omzet_kategori(df)
    b = mt.bulanan_kelompok(df)
    banyak_bulan = len(b) > 1
    h2, r_hari = mt.hari_rata(df)
    ada_jam = df["Jam"].notna().any()
    l, r = st.columns([2, 1])
    with l:
        plot(ch.tren_omzet(h))
    with r:
        plot(ch.donut_kategori(kat))
    insight("Teratas: " + ", ".join(f"<b>{x.Kategori}</b> {mt.persen(x.Persen)}" for x in kat.head(3).itertuples()) + ".")

    section("Perbandingan", "", eyebrow="")
    l, r = st.columns([2, 1])
    with l:
        plot(ch.omzet_bulanan(b) if banyak_bulan else ch.omzet_hari(r_hari, h2["Omzet"].mean()))
    with r:
        plot(ch.unit_kategori(kat))
    if banyak_bulan:
        top, low = b.loc[b["Total"].idxmax()], b.loc[b["Total"].idxmin()]
        insight(f"Tertinggi: <b>{top['Bulan']}</b> ({mt.rp(top['Total'])}), terendah: <b>{low['Bulan']}</b> ({mt.rp(low['Total'])}).")

    section("Pembayaran dan pesanan", "", eyebrow="")
    bayar = mt.komposisi(df, "Metode_Pembayaran")
    l, r = st.columns(2)
    with l:
        plot(ch.komposisi_bar(bayar, "Metode_Pembayaran", "Distribusi Omzet menurut Metode Pembayaran"))
    with r:
        plot(ch.komposisi_bar(mt.komposisi(df, "Tipe_Pesanan"), "Tipe_Pesanan", "Omzet menurut Tipe Pesanan"))
    insight(f"Terbesar: <b>{bayar.iloc[0]['Metode_Pembayaran']}</b> ({mt.persen(bayar.iloc[0]['Persen'])}), {mt.angka(bayar.iloc[0]['Transaksi'])} transaksi.")

    section("Pola waktu", "", eyebrow="")
    if banyak_bulan and ada_jam:
        l, r = st.columns(2)
        with l:
            plot(ch.omzet_hari(r_hari, h2["Omzet"].mean()))
        with r:
            plot(ch.heatmap(mt.heatmap_hari_jam(df)))
    elif banyak_bulan:
        plot(ch.omzet_hari(r_hari, h2["Omzet"].mean()))
    elif ada_jam:
        plot(ch.heatmap(mt.heatmap_hari_jam(df)))
    sel = mt.selisih_akhir_pekan(h2)
    if sel:
        insight(f"Akhir pekan <b>{mt.rp(sel['wk'])}</b> dibanding hari kerja <b>{mt.rp(sel['wd'])}</b> ({mt.persen(sel['persen'])}), puncak <b>{r_hari.idxmax()}</b>.")


# ------------------------------------------------------------------ Halaman 2: Analisis Produk
def halaman_produk():
    katalog = df_all.loc[df_all["Kategori"].isin(f_kat), ["Nama_Produk", "Kategori"]].drop_duplicates()
    if f_prod:
        katalog = katalog[katalog["Nama_Produk"].isin(f_prod)]
    p = mt.ringkasan_produk(df, katalog)
    terjual = p[p["Unit"] > 0]
    n_nol = len(p) - len(terjual)
    by_unit = p.sort_values(["Unit", "Omzet"], ascending=False).reset_index(drop=True)
    by_omzet = p.sort_values(["Omzet", "Unit"], ascending=False).reset_index(drop=True)
    by_rendah = p.sort_values(["Unit", "Omzet"], ascending=True).reset_index(drop=True)
    total_unit = int(p["Unit"].sum())
    a, b, z = by_unit.iloc[0], by_omzet.iloc[0], by_rendah.iloc[0]

    c = st.columns([1.4, 1, 1, 1])
    with c[0]:
        kpi_card("Produk Terlaris", a["Nama_Produk"], f"{mt.angka(a['Unit'])} unit ({mt.persen(a['Unit'] / total_unit * 100)} unit)", "trophy", "caramel", True, True)
    with c[1]:
        kpi_card("Omzet Tertinggi", b["Nama_Produk"], f"{mt.rp(b['Omzet'])} ({mt.persen(b['Kontribusi'], 2)} omzet)", "banknote", "brown", teks=True)
    with c[2]:
        kpi_card("Penjualan Terendah", z["Nama_Produk"], f"{mt.angka(z['Unit'])} unit" if z["Unit"] else "Tidak terjual", "down", "amber", teks=True)
    with c[3]:
        kpi_card("Top 5 Produk", mt.persen(by_omzet["Kontribusi"].head(5).sum()), "Dari total omzet", "pie", "sage")

    section("Peringkat produk", "", eyebrow="")
    n = pilih_n("Jumlah produk", len(p), 8, 15, "n_prod")
    l, r = st.columns(2)
    with l:
        plot(ch.bar_produk(by_unit.head(n), "Unit", f"{n} Produk Terlaris (unit terjual)"))
    with r:
        plot(ch.bar_produk(by_omzet.head(n), "Omzet", f"{n} Produk dengan Omzet Tertinggi"))
    kedua = len(set(by_unit.head(n)["Nama_Produk"]) & set(by_omzet.head(n)["Nama_Produk"]))
    teks = (
        f"Terlaris: <b>{a['Nama_Produk']}</b> ({mt.angka(a['Unit'])} unit, {mt.persen(a['Unit'] / total_unit * 100, 2)}), "
        f"omzet terbesar: <b>{b['Nama_Produk']}</b> ({mt.persen(b['Kontribusi'], 2)}). "
    )
    teks += "Produk yang sama di puncak. " if a["Nama_Produk"] == b["Nama_Produk"] else "Dipengaruhi harga dan promo. "
    insight(teks + f"<b>{kedua}</b> dari {n} produk masuk keduanya.")

    section("Kontribusi omzet", "", eyebrow="")
    tinggi_grafik = max(480, 22 * len(terjual) + 130)
    l, r = st.columns(2)
    with l:
        plot(ch.treemap_kontribusi(p, tinggi_grafik))
    with r:
        plot(ch.bar_kontribusi(p, tinggi_grafik))
    rata = 100 / len(terjual) if len(terjual) else 0.0
    insight(
        f"Top 5: <b>{mt.persen(by_omzet['Kontribusi'].head(5).sum())}</b>, rata rata: <b>{mt.persen(rata, 2)}</b>, "
        f"di atas rata rata: <b>{int((terjual['Kontribusi'] > rata).sum())}</b>/{len(terjual)} produk."
    )

    section("Tren produk", "", eyebrow="")
    opsi = terjual.sort_values("Unit", ascending=False)["Nama_Produk"].tolist()
    default_prod = opsi[:3]
    if "t_prod" not in st.session_state or not st.session_state["t_prod"]:
        st.session_state["t_prod"] = default_prod
    else:
        sisa = [v for v in st.session_state["t_prod"] if v in opsi]
        st.session_state["t_prod"] = sisa or default_prod

    with card():
        c1, c2, c3 = st.columns([2.2, 1.9, 1.2])
        pilih = c1.multiselect("Produk", opsi, key="t_prod", max_selections=6, placeholder="Pilih produk")
        gran = c2.radio("Rentang waktu", list(mt.FREQ), index=1, horizontal=True, key="t_gran")
        metrik = c3.radio("Ukuran", ["Unit", "Omzet"], horizontal=True, key="t_metrik")

    if not pilih:
        st.info("Pilih minimal satu produk.")
    else:
        w = mt.tren_produk(df, pilih, gran, metrik)
        plot(ch.tren_produk_chart(w, metrik, gran))
        sat = " unit" if metrik == "Unit" else ""
        puncak = []
        for nm in pilih:
            if w[nm].sum() == 0:
                puncak.append(f"<b>{nm}</b>: nihil")
            else:
                pre = "Rp" if metrik == "Omzet" else ""
                nilai = f"{pre}{mt.angka(w[nm].max())}{sat}"
                puncak.append(f"<b>{nm}</b>: {_label_periode(w[nm].idxmax(), gran)} ({nilai})")
        catatan = " Awal atau akhir bisa tidak penuh." if gran != "Harian" else ""
        insight("Puncak: " + "; ".join(puncak) + "." + catatan)

    section("Performa kategori", "", eyebrow="")
    k = mt.kinerja_kategori(p)
    l, r = st.columns(2)
    with l:
        plot(ch.kategori_gabungan(k))
    with r:
        plot(ch.sebaran_kategori(p, k["Kategori"].tolist()))
    kt, kp = k.iloc[0], k.sort_values("Omzet_per_Produk").iloc[-1]
    teks = f"Omzet terbesar: <b>{kt['Kategori']}</b> ({mt.persen(kt['Kontribusi'])}, {int(kt['Jumlah_Produk'])} produk). "
    teks += (
        f"Rata rata tertinggi juga di sini ({mt.rp(kp['Omzet_per_Produk'])})."
        if kp["Kategori"] == kt["Kategori"]
        else f"Rata rata tertinggi: <b>{kp['Kategori']}</b> ({mt.rp(kp['Omzet_per_Produk'])})."
    )
    insight(teks)
    tbl(
        k[["Kategori", "Jumlah_Produk", "Unit", "Omzet", "Kontribusi", "Omzet_per_Produk", "Unit_per_Produk"]].round(2),
        rupiah=["Omzet", "Omzet per Produk"],
        column_config={"Kontribusi": st.column_config.ProgressColumn("Kontribusi (%)", format="%.1f%%", min_value=0, max_value=100)},
    )

    section("Permintaan harian menu", "", eyebrow="")
    hari_n = (df["Tanggal"].max() - df["Tanggal"].min()).days + 1
    if hari_n < 2:
        st.info("Pilih rentang minimal 2 hari untuk menghitung simpangan baku permintaan harian.")
    else:
        s = mt.statistik_menu(df)
        n3 = pilih_n("Jumlah menu", len(s), 10, 15, "n_minta")
        top_n = s.head(n3)["Nama_Produk"].tolist()
        l, r = st.columns(2)
        with l:
            plot(ch.top_prioritas(s, n3))
        with r:
            plot(ch.scatter_menu(s, top_n))
        t0, v0 = s.iloc[0], s.sort_values("CV", ascending=False).iloc[0]
        insight(
            f"Rata rata permintaan tertinggi: <b>{t0['Nama_Produk']}</b> ({mt.angka(t0['Rata2_Unit'], 2)} unit per hari, "
            f"simpangan baku {mt.angka(t0['StdDev_Unit'], 2)}). Fluktuasi relatif terbesar: "
            f"<b>{v0['Nama_Produk']}</b> (CV {mt.angka(v0['CV'], 2)}). Ini permintaan dari data penjualan, bukan level stok."
        )
        if hari_n < 30:
            insight("Rentang kurang dari 30 hari, simpangan baku mudah berubah.")
        tbl(s[["Nama_Produk", "Kategori", "Rata2_Unit", "StdDev_Unit", "Maks_Unit", "Hari_Tanpa_Jual_%", "CV"]].round(2))
        
    section("Penjualan terendah", "", eyebrow="")
    n2 = pilih_n("Jumlah produk", len(p), 5, 10, "n_rendah")
    rendah = by_rendah.head(n2)
    hari = (d1 - d0).days + 1
    med = float(p["Unit"].median())
    l, r = st.columns([1.35, 1])
    with l:
        plot(ch.bar_produk(rendah, "Unit", f"{n2} Produk dengan Penjualan Terendah (unit terjual)", max(300, 62 * n2 + 130)))
    with r:
        t0 = (
            f"<b>{z['Nama_Produk']}</b> ({z['Kategori']}) "
            + ("tidak terjual." if z["Unit"] == 0 else f"terendah: {mt.angka(z['Unit'])} unit ({mt.angka(z['Unit'] / hari, 2)} unit per hari).")
        )
        insight(t0)
        insight(
            f"{n2} terbawah: <b>{mt.persen(rendah['Kontribusi'].sum(), 2)}</b> omzet dan "
            f"<b>{mt.persen(rendah['Unit'].sum() / total_unit * 100, 2)}</b> unit, median {mt.angka(med)} unit."
        )
        sebaran = rendah["Kategori"].value_counts()
        insight("Kategori: " + ", ".join(f"<b>{kk}</b> ({v})" for kk, v in sebaran.items()) + ".")
        if n_nol:
            insight(f"<b>{n_nol}</b> produk tidak terjual.")
        if hari < 30:
            insight("Rentang kurang dari 30 hari, peringkat mudah berubah.")
        else:
            insight("Cek harga, posisi menu, dan promo.")

    section("Tabel peringkat", "", eyebrow="")
    with card():
        c1, c2 = st.columns([2, 1.4])
        q = c1.text_input("Cari produk", placeholder="Nama produk", key="rk_q")
        urut = c2.selectbox("Urutkan", ["Total omzet", "Jumlah unit terjual"], key="rk_urut")
    t = (by_omzet if urut == "Total omzet" else by_unit).copy()
    t.insert(0, "Peringkat", range(1, len(t) + 1))
    if q:
        t = t[t["Nama_Produk"].str.contains(q, case=False, na=False)]
    t = t[["Peringkat", "Nama_Produk", "Kategori", "Unit", "Omzet", "Kontribusi"]].rename(
        columns={"Nama_Produk": "Nama Produk", "Unit": "Unit Terjual", "Omzet": "Total Omzet", "Kontribusi": "Kontribusi Omzet (%)"}
    )
    a1, a2 = st.columns([4, 1])
    a1.caption(f"{len(t)} produk")
    a2.download_button(
        "Unduh CSV",
        t.round(2).to_csv(index=False).encode("utf-8"),
        file_name="peringkat_produk_starbud.csv",
        mime="text/csv",
        key="d_rank",
        icon=":material/download:",
        width="stretch",
    )
    with card():
        st.dataframe(
            t.round(2).style.format(precision=2).format(mt.rp, subset=["Total Omzet"]),
            hide_index=True,
            width="stretch",
            height=min(560, 44 + 38 * len(t)),
            row_height=38,
            column_config={
                "Unit Terjual": st.column_config.NumberColumn(format="%d"),
                "Kontribusi Omzet (%)": st.column_config.ProgressColumn(
                    format="%.2f%%", min_value=0, max_value=float(max(p["Kontribusi"].max(), 1))
                ),
            },
        )


# ------------------------------------------------------------------ Halaman 3: Rekomendasi AI
def _ringkasan_konteks_ai(data_filter, periode, fokus):
    k = mt.kpi_penjualan(data_filter)
    kat = mt.omzet_kategori(data_filter)[["Kategori", "Omzet", "Persen"]].head(5).to_dict("records")
    menu_top = mt.omzet_menu(data_filter)[["Nama_Produk", "Unit", "Omzet", "Persen"]].head(5).to_dict("records")
    h2, r_hari = mt.hari_rata(data_filter)
    sel = mt.selisih_akhir_pekan(h2)
    hari_ramai = f"{r_hari.idxmax()} (Rp{r_hari.max():,.0f})" if not r_hari.empty else "-"
    return (
        f"Periode: {periode}\n"
        f"Fokus analisis: {fokus}\n"
        f"KPI: Omzet Rp{k['omzet']:,.0f}, {k['transaksi']} transaksi, {k['unit']} unit, rata-rata Rp{k['avg_hari']:,.0f}/hari.\n"
        f"Hari omzet tertinggi: {hari_ramai}. Selisih akhir pekan vs hari kerja: {sel}.\n"
        f"Top Kategori: {kat}\n"
        f"Top 5 Menu: {menu_top}"
    )


@st.cache_data(ttl=1800, show_spinner="Menyusun rekomendasi AI...")
def minta_rekomendasi_ai(konteks_teks: str, fokus: str, pertanyaan_tambahan: str = "") -> str:
    api_key = db.secret("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY belum dikonfigurasi pada secrets.")
    client = genai.Client(api_key=api_key)
    tambahan = f"\nPertanyaan spesifik pengguna: {pertanyaan_tambahan}" if pertanyaan_tambahan.strip() else ""
    prompt = (
        f"Kamu adalah konsultan bisnis F&B untuk kedai kopi Starbud. "
        f"Berdasarkan data terfilter berikut:\n{konteks_teks}{tambahan}\n\n"
        f"Berikan rekomendasi strategis yang konkret, ringkas, dan dapat langsung dieksekusi terkait {fokus}. "
        f"Gunakan bahasa Indonesia yang jelas, sertakan angka pendukung dari data di atas, tanpa basa-basi pembuka."
    )

    daftar_model = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
    last_err = None

    for nama_model in daftar_model:
        for jeda in (1.0, 2.5):
            try:
                resp = client.models.generate_content(
                    model=nama_model,
                    contents=prompt,
                )
                if resp.text:
                    return resp.text
            except ServerError as e:
                last_err = e
                time.sleep(jeda)
            except ClientError as e:
                if getattr(e, "code", None) == 404 or "NOT_FOUND" in str(e):
                    last_err = e
                    break
                raise

    if last_err is not None:
        raise last_err
    return "Tidak ada respons rekomendasi yang dihasilkan."

def halaman_rekomendasi_ai():
    with card():
        c1, c2 = st.columns([1.5, 2.5], gap="medium")
        fokus = c1.selectbox(
            "Fokus rekomendasi",
            [
                "Strategi omzet & pola waktu",
                "Optimasi menu & bundling produk",
                "Evaluasi metode pembayaran & tipe pesanan",
            ],
            key="ai_fokus",
        )
        tanya = c2.text_input(
            "Pertanyaan tambahan (opsional)",
            placeholder="Contoh: Menu apa yang paling cocok dipromosikan di hari sepi?",
            key="ai_tanya",
        )
        col_btn, _ = st.columns([1.4, 2.6])
        buat = col_btn.button(
            "Buat Rekomendasi",
            type="primary",
            icon=":material/auto_awesome:",
            key="btn_ai_buat",
            width="stretch",
        )

        if buat:
            try:
                st.session_state["ai_hasil"] = minta_rekomendasi_ai(
                    _ringkasan_konteks_ai(df, PERIODE, fokus),
                    fokus,
                    tanya,
                )
                st.session_state["ai_meta"] = f"{PERIODE} · {fokus}"
            except Exception as e:  # noqa: BLE001
                st.error(f"Gagal membuat rekomendasi AI ({type(e).__name__}): {e}")

        if st.session_state.get("ai_hasil"):
            st.caption(f"Rekomendasi untuk: {st.session_state.get('ai_meta', PERIODE)}")
            st.markdown(st.session_state["ai_hasil"])
        else:
            st.info("Pilih fokus analisis lalu klik **Buat Rekomendasi** untuk menghasilkan saran berdasarkan filter aktif.")


# ------------------------------------------------------------------ Halaman 4: Detail Data
def tabel(data, kolom_cari, opsi_urut, nama_file, key, column_config=None):
    with card():
        c0, c1, c2 = st.columns([2.2, 1.6, 1.2])
        q = c0.text_input("Cari", placeholder="Menu atau ID transaksi", key=f"q_{key}")
        urut = c1.selectbox("Urutkan", opsi_urut, key=f"u_{key}")
        naik = c2.radio("Arah", ["Menurun", "Menaik"], horizontal=True, key=f"a_{key}") == "Menaik"
    if q:
        mask = pd.Series(False, index=data.index)
        for c in kolom_cari:
            mask |= data[c].astype(str).str.contains(q, case=False, na=False)
        data = data[mask]
    data = data.sort_values(urut, ascending=naik)
    tampil = data.copy()
    tampil["Tanggal"] = tampil["Tanggal"].dt.strftime("%Y-%m-%d")
    a, b = st.columns([4, 1])
    a.caption(f"{mt.angka(len(data))} baris")
    b.download_button(
        "Unduh CSV",
        tampil.to_csv(index=False).encode("utf-8"),
        file_name=nama_file,
        mime="text/csv",
        key=f"d_{key}",
        icon=":material/download:",
        width="stretch",
    )
    with card():
        st.dataframe(rapi(tampil), hide_index=True, width="stretch", height=520, row_height=38, column_config=column_config)


def halaman_detail():
    kol = [
        "Tanggal", "Waktu", "ID_Transaksi", "Nama_Produk", "Kategori", "Varian", "Jumlah",
        "Harga_Satuan_Rp", "Subtotal_Rp", "Is_Promo", "Metode_Pembayaran", "Tipe_Pesanan",
        "Hari", "Slot_Waktu",
    ]
    kol = [c for c in kol if c in df.columns]
    tabel(
        df[kol],
        ["ID_Transaksi", "Nama_Produk", "Kategori", "Metode_Pembayaran", "Tipe_Pesanan"],
        kol,
        "penjualan_starbud.csv",
        "p",
        column_config={
            "Harga Satuan Rp": st.column_config.NumberColumn("Harga Satuan", format="Rp %d"),
            "Subtotal Rp": st.column_config.NumberColumn("Subtotal", format="Rp %d"),
        },
    )


# ------------------------------------------------------------------ Navigasi horizontal dan transisi geser
def ganti_halaman(nama):
    st.session_state["hal"] = nama


def render_nav():
    cur = st.session_state.get("hal", NAMA_HAL[0])
    if cur not in NAMA_HAL:
        cur = NAMA_HAL[0]
    with st.container(key="navbar"):
        cols = st.columns(len(HALAMAN), gap="small")
        for i, (nama, ikon) in enumerate(HALAMAN):
            cols[i].button(
                nama,
                key=f"{'navon' if nama == cur else 'nav'}_{i}",
                icon=ikon,
                on_click=ganti_halaman,
                args=(nama,),
            )
    return cur


def kunci_halaman(cur):
    ss = st.session_state
    prev = ss.get("_hal_prev")
    if prev is None:
        ss["_arah"], ss["_par"] = "f", 0
    elif prev != cur:
        ss["_arah"] = "r" if NAMA_HAL.index(cur) > NAMA_HAL.index(prev) else "l"
        ss["_par"] = 1 - ss.get("_par", 0)
    ss["_hal_prev"] = cur
    return f"pg_{ss['_arah']}_{'ab'[ss['_par']]}"


# ------------------------------------------------------------------ Susun dashboard
df_all = get_data()
ada_data = not df_all.empty
# render_header()

HAL = render_nav()

if HAL == "Unggah Data":
    with st.container(key=kunci_halaman(HAL)):
        halaman_unggah()
    st.stop()

if not ada_data:
    st.info("Belum ada data. Buka tab Unggah Data untuk mengunggah CSV.")
    st.stop()

FILTER_KEYS = ["f_rentang", "f_tahun", "f_bulan", "f_kat", "f_prod", "f_bayar", "f_tipe"]


def reset_filter():
    for k in FILTER_KEYS:
        st.session_state.pop(k, None)


def _bersihkan(key, opsi):
    if key in st.session_state:
        st.session_state[key] = [v for v in st.session_state[key] if v in opsi]


tmin = df_all["Tanggal"].min().date()
tmax = df_all["Tanggal"].max().date()
versi_data = (tmin, tmax, len(df_all), round(float(df_all["Subtotal_Rp"].sum()), 2))
if st.session_state.get("_versi_data") != versi_data:
    reset_filter()
    st.session_state["_versi_data"] = versi_data

if "exp_filter" not in st.session_state:
    st.session_state["exp_filter"] = True

with st.expander(
    "Filter analisis",
    icon=":material/tune:",
    key="exp_filter",
):
    a1, a2, a3, a4 = st.columns([1.55, 1, 1.15, 1.7], gap="medium")
    rentang = a1.date_input(
        "Rentang tanggal",
        value=(tmin, tmax),
        min_value=tmin,
        max_value=tmax,
        key="f_rentang",
        format="DD/MM/YYYY",
    )
    tahun_opsi = sorted(df_all["Tahun"].unique().tolist())
    f_tahun = a2.multiselect("Tahun", tahun_opsi, placeholder="Semua tahun", key="f_tahun")
    sumber_bulan = df_all[df_all["Tahun"].isin(f_tahun)] if f_tahun else df_all
    bulan_opsi = [NAMA_BULAN[i] for i in sorted(sumber_bulan["Bulan_Ke"].unique())]
    _bersihkan("f_bulan", bulan_opsi)
    f_bulan = a3.multiselect("Bulan", bulan_opsi, placeholder="Semua bulan", key="f_bulan")
    kat_opsi = sorted(df_all["Kategori"].unique())
    f_kat = a4.multiselect("Kategori", kat_opsi, default=kat_opsi, key="f_kat")

    b1, b2, b3, b4 = st.columns([2, 1.55, 1.3, 0.9], gap="medium", vertical_alignment="bottom")
    prod_opsi = sorted(df_all.loc[df_all["Kategori"].isin(f_kat), "Nama_Produk"].unique())
    _bersihkan("f_prod", prod_opsi)
    f_prod = b1.multiselect("Produk", prod_opsi, placeholder="Semua produk", key="f_prod")
    bayar_opsi = sorted(df_all["Metode_Pembayaran"].unique())
    f_bayar = b2.multiselect("Pembayaran", bayar_opsi, default=bayar_opsi, key="f_bayar")
    tipe_opsi = sorted(df_all["Tipe_Pesanan"].unique())
    f_tipe = b3.multiselect("Tipe pesanan", tipe_opsi, default=tipe_opsi, key="f_tipe")
    b4.button("Atur ulang", on_click=reset_filter, icon=":material/restart_alt:", width="stretch", key="b_reset")
    info_filter = st.empty()

if isinstance(rentang, (tuple, list)):
    d0, d1 = (rentang[0], rentang[-1])
else:
    d0 = d1 = rentang
d0, d1 = pd.Timestamp(d0), pd.Timestamp(d1)

m = (
    df_all["Tanggal"].between(d0, d1)
    & df_all["Kategori"].isin(f_kat)
    & df_all["Metode_Pembayaran"].isin(f_bayar)
    & df_all["Tipe_Pesanan"].isin(f_tipe)
)
if f_tahun:
    m &= df_all["Tahun"].isin(f_tahun)
if f_bulan:
    m &= df_all["Bulan"].isin(f_bulan)
if f_prod:
    m &= df_all["Nama_Produk"].isin(f_prod)
df = df_all[m]

PERIODE = f"{tgl_id(d0)} sampai {tgl_id(d1)}"
info_filter.caption(f"{mt.angka(len(df))} dari {mt.angka(len(df_all))} baris | {PERIODE}")

with st.container(key=kunci_halaman(HAL)):
    if butuh_data(df, "penjualan"):
        {
            "Analisis Penjualan": halaman_penjualan,
            "Analisis Produk": halaman_produk,
            "Rekomendasi AI": halaman_rekomendasi_ai,
            "Detail Data": halaman_detail,
        }[HAL]()
