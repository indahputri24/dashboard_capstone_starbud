"""Gerbang akses admin: tiket dari website + pemeriksaan role ke database."""
import time

import pytest
from streamlit.testing.v1 import AppTest

import akses
import db
from conftest import RAHASIA, buat_csv, buat_tiket, buat_user

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture()
def env(engine, pg_url, monkeypatch):
    monkeypatch.setenv("SUPABASE_DB_URL", pg_url)
    monkeypatch.setenv("DASHBOARD_TICKET_SECRET", RAHASIA)
    import streamlit as st
    st.cache_data.clear()
    akses._dipakai.clear()
    # data nyata di database agar terlihat bila ada kebocoran
    import cleaning
    b, l = cleaning.bersihkan(buat_csv(2026, 1), "2026-01")
    db.simpan(engine, b, l, "jan.csv", "tambah", "seed@starbud.id")
    return engine


def buka(tiket=None, state=None):
    at = AppTest.from_file(APP, default_timeout=60)
    if tiket:
        at.query_params["tiket"] = tiket
    for k, v in (state or {}).items():
        at.session_state[k] = v
    return at.run()


def ditolak(at):
    assert not at.exception
    assert any("Akses ditolak" in e.value for e in at.error)
    html = " ".join(m.value for m in at.markdown)
    assert "Total Pendapatan" not in html                       # tidak ada data bocor
    assert len(at.file_uploader) == 0 and len(at.sidebar.multiselect) == 0


# ------------------------------------------------------------ penolakan
def test_tanpa_tiket_ditolak(env):
    ditolak(buka())


def test_tidak_ada_form_login_internal(env):
    at = buka()
    assert len(at.text_input) == 0
    assert not any(b.label in ("Masuk", "Keluar") for b in at.button)


@pytest.mark.parametrize("ubah", [
    dict(rahasia="x" * 48),                    # tanda tangan salah
    dict(ttl=-60),                             # kedaluwarsa
    dict(aud="layanan-lain"),                  # audience salah
    dict(iss="penerbit-lain"),                 # penerbit salah
    dict(ttl=3600),                            # umur terlalu panjang (token jangka panjang ditolak)
    dict(role="visitor"),                      # role pada tiket bukan admin
    dict(hapus=("jti",)),                      # tanpa jti
    dict(hapus=("exp",)),                      # tanpa exp
])
def test_tiket_tidak_sah_ditolak(env, ubah):
    sub = buat_user(env, "admin")
    ditolak(buka(buat_tiket(sub, **ubah)))


def test_tiket_tanpa_algoritma_ditolak(env):
    import base64, json
    sub = buat_user(env, "admin")
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    now = int(time.time())
    palsu = b({"alg": "none", "typ": "JWT"}) + "." + b({"sub": sub, "role": "admin", "aud": akses.AUDIENCE, "iss": akses.ISSUER,
                                                       "iat": now, "exp": now + 60, "jti": "x"}) + "."
    ditolak(buka(palsu))


def test_role_diperiksa_ke_database_bukan_dari_tiket(env):
    """Tiket (valid, bertanda tangan) mengaku admin, tetapi di database akun ini visitor."""
    sub = buat_user(env, "visitor")
    ditolak(buka(buat_tiket(sub, role="admin")))


def test_akun_diblokir_atau_dihapus_ditolak(env):
    sub = buat_user(env, "admin")
    with env.begin() as con:
        con.exec_driver_sql("update auth.users set banned_until = now() + interval '1 day' where id = %s", (sub,))
    ditolak(buka(buat_tiket(sub)))


def test_sub_bukan_uuid_ditolak(env):
    ditolak(buka(buat_tiket("1 or 1=1")))


def test_tiket_sekali_pakai(env):
    sub = buat_user(env, "admin")
    t = buat_tiket(sub)
    assert not buka(t).error                    # pertama: lolos
    ditolak(buka(t))                            # dipakai ulang (sesi baru): ditolak


def test_rahasia_tidak_dikonfigurasi_fail_closed(env, monkeypatch):
    monkeypatch.setenv("DASHBOARD_TICKET_SECRET", "pendek")
    sub = buat_user(env, "admin")
    ditolak(buka(buat_tiket(sub, rahasia="pendek")))


def test_session_state_dipalsukan_tidak_memberi_akses_tulis(env):
    """wajib_admin() selalu cek ulang ke database: state yang berisi sub milik visitor ditolak."""
    palsu = {"sub": buat_user(env, "visitor"), "email": "v@x.id", "mulai": time.time(), "cek": time.time()}

    def skrip():
        import streamlit as st
        import akses
        try:
            akses.wajib_admin()
            st.write("LOLOS")
        except PermissionError:
            st.write("DITOLAK")

    at = AppTest.from_function(skrip, default_timeout=30)
    at.session_state["_admin"] = palsu
    at.run()
    assert at.markdown[0].value == "DITOLAK"


# ------------------------------------------------------------ penerimaan
def test_admin_sah_melihat_dashboard_dan_panel_unggah(env):
    sub = buat_user(env, "admin", "ani@starbud.id")
    at = buka(buat_tiket(sub))
    assert not at.exception and not at.error
    html = " ".join(m.value for m in at.markdown)
    assert "Total Pendapatan" in html and len(at.file_uploader) == 1
    assert "tiket" not in at.query_params                       # tiket dihapus dari URL
    assert at.session_state["_admin"]["email"] == "ani@starbud.id"


def test_sesi_berlanjut_tanpa_tiket_dan_tiap_rerun_tidak_perlu_tiket_baru(env):
    at = buka(buat_tiket(buat_user(env, "admin")))
    at.run()
    assert not at.error and len(at.file_uploader) == 1


def test_sesi_kedaluwarsa(env, monkeypatch):
    sub = buat_user(env, "admin")
    at = buka(state={"_admin": {"sub": sub, "email": "a@x.id", "mulai": time.time() - akses.SESI_MAKS_DETIK - 5, "cek": time.time()}})
    ditolak(at)


def test_pencabutan_role_berlaku_pada_cek_ulang(env):
    sub = buat_user(env, "admin")
    lama = {"sub": sub, "email": "a@x.id", "mulai": time.time(), "cek": time.time() - akses.CEK_ULANG_DETIK - 5}
    with env.begin() as con:
        con.exec_driver_sql("update auth.users set raw_app_meta_data = '{\"role\":\"visitor\"}' where id = %s", (sub,))
    ditolak(buka(state={"_admin": lama}))


# ------------------------------------------------------------ unggah: otorisasi tulis
def _unggah_dan_simpan(at, tahun=2026, bulan="Februari", seed=2):
    at.selectbox(key="u_tahun").select(tahun)
    at.selectbox(key="u_bulan").select(bulan)
    at.file_uploader[0].upload("f.csv", buat_csv(2026, 2, seed=seed).to_csv(index=False).encode(), "text/csv")
    at.run()
    next(b for b in at.button if "Periksa file" in b.label).click()
    at.run()
    next(b for b in at.button if "Simpan ke database" in b.label).click()
    at.run()


def test_admin_dapat_mengunggah_dan_menyimpan(env):
    sub = buat_user(env, "admin", "ani@starbud.id")
    n0 = len(db.muat_transaksi(env))
    at = buka(buat_tiket(sub))
    _unggah_dan_simpan(at)
    assert not at.exception and any("tersimpan" in s.value for s in at.success)
    assert len(db.muat_transaksi(env)) > n0
    assert db.riwayat_upload(env).iloc[0]["Diunggah Oleh"] == "ani@starbud.id"


def test_role_dicabut_di_tengah_sesi_menolak_penyimpanan(env):
    sub = buat_user(env, "admin")
    at = buka(buat_tiket(sub))
    with env.begin() as con:                    # admin diturunkan setelah halaman terbuka
        con.exec_driver_sql("update auth.users set raw_app_meta_data = '{\"role\":\"visitor\"}' where id = %s", (sub,))
    n0 = len(db.muat_transaksi(env))
    at.selectbox(key="u_tahun").select(2026)
    at.selectbox(key="u_bulan").select("Februari")
    at.file_uploader[0].upload("f.csv", buat_csv(2026, 2, seed=2).to_csv(index=False).encode(), "text/csv")
    at.run()
    next(b for b in at.button if "Periksa file" in b.label).click()
    at.run()
    next(b for b in at.button if "Simpan ke database" in b.label).click()
    at.run()
    assert any("Akses admin tidak berlaku" in e.value for e in at.error)
    assert len(db.muat_transaksi(env)) == n0


def test_cek_admin_sumber_profiles(env):
    with env.begin() as con:
        con.exec_driver_sql("create table if not exists public.profiles (id uuid primary key, role text)")
        con.exec_driver_sql("truncate public.profiles")
    a, v = buat_user(env, None, "a@x.id"), buat_user(env, None, "v@x.id")
    with env.begin() as con:
        con.exec_driver_sql("insert into public.profiles values (%s,'admin'), (%s,'visitor')", (a, v))
    assert db.cek_admin(env, a, "admin", "profiles") == "a@x.id"
    assert db.cek_admin(env, v, "admin", "profiles") is None
    assert db.cek_admin(env, a, "admin", "app_metadata") is None          # role tidak ada di app_metadata
    with pytest.raises(db.KonfigurasiError):
        db.cek_admin(env, a, "admin", "lainnya")


def test_penolakan_dengan_postmessage_ke_website_tidak_error(env, monkeypatch):
    monkeypatch.setenv("STARBUD_WEBSITE_ORIGIN", "https://starbud.id")
    ditolak(buka())
