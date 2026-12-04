"""Uji end-to-end alur dashboard (sebagai admin) terhadap Postgres sungguhan: unggah berulang, duplikasi, filter."""
import datetime as dt
import time

import pytest
from streamlit.testing.v1 import AppTest

import cleaning
import db
from conftest import RAHASIA, buat_csv, buat_user

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture()
def admin(engine, pg_url, monkeypatch):
    monkeypatch.setenv("SUPABASE_DB_URL", pg_url)
    monkeypatch.setenv("DASHBOARD_TICKET_SECRET", RAHASIA)
    import streamlit as st
    st.cache_data.clear()
    return engine, buat_user(engine, "admin", "ani@starbud.id")


def buka(sub):
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["_admin"] = {"sub": sub, "email": "ani@starbud.id", "mulai": time.time(), "cek": time.time()}
    return at.run()


def tombol(at, label):
    return next(b for b in at.button if label in b.label)


def unggah(at, df, tahun, bulan, mode=None):
    at.selectbox(key="u_tahun").select(tahun)
    at.selectbox(key="u_bulan").select(bulan)
    if mode:
        at.radio(key="u_mode").set_value(mode)
    at.file_uploader[0].upload("data.csv", df.to_csv(index=False).encode(), "text/csv")
    at.run()
    tombol(at, "Periksa file").click()
    at.run()


def test_database_kosong_admin_melihat_panel_unggah(admin):
    eng, sub = admin
    at = buka(sub)
    assert not at.exception and any("Belum ada transaksi" in i.value for i in at.info)
    assert len(at.file_uploader) == 1


def test_alur_unggah_berulang_hingga_dashboard(admin):
    eng, sub = admin
    at = buka(sub)
    jan = buat_csv(2026, 1, kotor=True)
    unggah(at, jan, 2026, "Januari")
    assert not at.exception and any("Baris setelah cleaning" in m.label for m in at.metric)
    tombol(at, "Simpan ke database").click()
    at.run()
    assert any("Periode 2026-01 tersimpan" in s.value for s in at.success)
    n_jan = len(db.muat_transaksi(eng))
    assert n_jan > 0

    at = buka(sub)
    unggah(at, buat_csv(2026, 2, seed=2), 2026, "Februari")
    tombol(at, "Simpan ke database").click()
    at.run()
    n_total = len(db.muat_transaksi(eng))
    assert n_total > n_jan

    at = buka(sub)                                           # Januari diunggah ulang: tidak ada yang baru
    unggah(at, jan, 2026, "Januari")
    assert tombol(at, "Simpan ke database").disabled
    assert any("sudah pernah diunggah" in w.value for w in at.warning)
    assert len(db.muat_transaksi(eng)) == n_total

    at = buka(sub)                                           # dashboard: seluruh riwayat, 3 KPI, tanpa stok/ABC-XYZ
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert all(k in html for k in ("Total Pendapatan", "Total Transaksi", "Total Produk Terjual"))
    assert "ABC-XYZ" not in html and "Pola Permintaan" not in html
    at.sidebar.multiselect(key="f_bulan").set_value(["Feb"])
    at.run()
    assert not at.exception and "dari" in at.sidebar.caption[0].value


def test_kasus_tepi_filter(admin):
    eng, sub = admin
    for y, m_, seed in ((2026, 1, 1), (2026, 2, 2)):
        b, l = cleaning.bersihkan(buat_csv(y, m_, seed=seed), f"{y}-{m_:02d}", db.ambil_referensi(eng))
        db.simpan(eng, b, l, "x.csv", "tambah", "a@b.c")
    at = buka(sub)
    assert not at.exception
    at.sidebar.multiselect(key="f_prod").set_value(["Kopi Susu"]); at.run()
    assert not at.exception, at.exception
    at.sidebar.multiselect(key="f_prod").set_value([]); at.run()
    at.sidebar.date_input(key="f_rentang").set_value((dt.date(2026, 1, 10), dt.date(2026, 1, 10))); at.run()
    assert not at.exception, at.exception
    at.sidebar.date_input(key="f_rentang").set_value((dt.date(2026, 1, 1), dt.date(2026, 2, 28))); at.run()
    at.sidebar.multiselect(key="f_tahun").set_value([2026]); at.sidebar.multiselect(key="f_bulan").set_value(["Jan", "Feb"]); at.run()
    assert not at.exception
    at.sidebar.multiselect(key="f_bayar").set_value([]); at.run()
    assert not at.exception and any("Tidak ada data" in w.value for w in at.warning)
