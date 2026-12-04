"""Akses dashboard khusus admin Starbud, berdasarkan login di website Next.js (Supabase Auth).

Alur:
  1. Server Next.js memverifikasi sesi Supabase + role admin, lalu menerbitkan TIKET: JWT HS256 yang
     berlaku <= 2 menit, memiliki jti unik, dan hanya untuk audience "starbud-dashboard".
  2. Tiket dikirim ke iframe lewat query `tiket`. Tiket BUKAN token Supabase dan tidak bisa dipakai ke layanan lain.
  3. Streamlit memverifikasi tanda tangan, kedaluwarsa, audience, penerbit, masa berlaku maksimum, dan
     memakai jti hanya sekali. Parameter `tiket` langsung dihapus dari URL.
  4. Identitas pada tiket TIDAK dipercaya sendirian: role admin diperiksa langsung ke database
     (auth.users) saat sesi dimulai, tiap CEK_ULANG_DETIK, dan SELALU tepat sebelum menulis data.
  5. Sesi hanya hidup di memori server (st.session_state), maksimal SESI_MAKS_DETIK.
Tanpa tiket valid, tidak ada data yang dibaca dan tidak ada widget unggah yang dirender (fail closed).
"""
from __future__ import annotations

import threading
import time

import jwt

import db

AUDIENCE = "starbud-dashboard"
ISSUER = "starbud-website"
MAKS_UMUR_TIKET_DETIK = 120        # tiket dengan masa berlaku lebih panjang ditolak
TOLERANSI_JAM_DETIK = 10
SESI_MAKS_DETIK = 8 * 3600
CEK_ULANG_DETIK = 300
PESAN_TOLAK_POSTMESSAGE = "starbud:dashboard-akses-ditolak"

_dipakai: dict[str, float] = {}     # jti -> waktu kedaluwarsa (sekali pakai)
_kunci = threading.Lock()


class AksesDitolak(Exception):
    pass


def _rahasia() -> str:
    s = db.secret("DASHBOARD_TICKET_SECRET")
    if not s or len(s) < 32:
        raise db.KonfigurasiError("DASHBOARD_TICKET_SECRET belum diatur atau kurang dari 32 karakter.")
    return s


def _role_admin() -> str:
    return db.secret("ADMIN_ROLE", "admin") or "admin"


def _sumber_role() -> str:
    return db.secret("ADMIN_ROLE_SOURCE", "app_metadata") or "app_metadata"


def verifikasi_tiket(tiket: str) -> dict:
    """Validasi tiket dan tandai sekali pakai. Melempar AksesDitolak bila tidak sah."""
    try:
        p = jwt.decode(tiket, _rahasia(), algorithms=["HS256"], audience=AUDIENCE, issuer=ISSUER,
                       leeway=TOLERANSI_JAM_DETIK, options={"require": ["exp", "iat", "sub", "jti", "aud", "iss"]})
    except jwt.PyJWTError as e:
        raise AksesDitolak("Tiket tidak valid atau kedaluwarsa.") from e
    if p["exp"] - p["iat"] > MAKS_UMUR_TIKET_DETIK:
        raise AksesDitolak("Tiket tidak valid.")
    if p.get("role") != _role_admin():
        raise AksesDitolak("Akun tidak memiliki izin admin.")
    now = time.time()
    with _kunci:
        for j in [j for j, e in _dipakai.items() if e < now]:
            del _dipakai[j]
        if p["jti"] in _dipakai:
            raise AksesDitolak("Tiket sudah pernah dipakai.")
        _dipakai[p["jti"]] = p["exp"] + TOLERANSI_JAM_DETIK
    return p


def _cek_db(sub: str) -> str:
    """Email admin bila role admin masih berlaku di database; selain itu AksesDitolak. Gagal = ditolak."""
    try:
        email = db.cek_admin(db.get_engine(), sub, _role_admin(), _sumber_role())
    except Exception as e:  # noqa: BLE001 - fail closed
        raise AksesDitolak("Tidak dapat memverifikasi akses saat ini.") from e
    if not email:
        raise AksesDitolak("Akun tidak memiliki izin admin.")
    return email


# ------------------------------------------------------------------ Integrasi st.session_state
def _sesi():
    import streamlit as st
    return st.session_state


def _bersihkan_sesi():
    _sesi().pop("_admin", None)


def admin_aktif(paksa_cek: bool = False) -> dict | None:
    """Identitas admin pada sesi ini, atau None. Memeriksa kedaluwarsa sesi dan mengecek ulang role ke database."""
    a = _sesi().get("_admin")
    if not a:
        return None
    now = time.time()
    if now - a["mulai"] > SESI_MAKS_DETIK:
        _bersihkan_sesi()
        return None
    if paksa_cek or now - a["cek"] > CEK_ULANG_DETIK:
        try:
            a["email"] = _cek_db(a["sub"])
        except AksesDitolak:
            _bersihkan_sesi()
            return None
        a["cek"] = now
    return a


def wajib_admin() -> dict:
    """Dipanggil tepat sebelum operasi tulis. Selalu mengecek ulang ke database; session_state saja tidak cukup."""
    a = admin_aktif(paksa_cek=True)
    if not a:
        raise PermissionError("Akses admin tidak berlaku. Muat ulang halaman dashboard dari website Starbud.")
    return a


def masuk_dari_tiket() -> dict | None:
    import streamlit as st
    tiket = st.query_params.get("tiket")
    if not tiket:
        return None
    st.query_params.pop("tiket", None)           # jangan biarkan tiket menetap di URL
    try:
        p = verifikasi_tiket(tiket)
        email = _cek_db(p["sub"])
    except (AksesDitolak, db.KonfigurasiError):
        return None
    now = time.time()
    st.session_state["_admin"] = {"sub": p["sub"], "email": email, "mulai": now, "cek": now}
    return st.session_state["_admin"]


def tampilkan_ditolak():
    import streamlit as st
    import streamlit.components.v1 as components
    st.error("Akses ditolak. Dashboard Analisis Produk hanya untuk admin Starbud dan dibuka melalui website Starbud setelah login.")
    origin = db.secret("STARBUD_WEBSITE_ORIGIN")
    if origin:   # beri tahu halaman website agar meminta tiket baru (hanya berhasil bila admin masih login di website)
        components.html(f'<script>window.top.postMessage({{type:"{PESAN_TOLAK_POSTMESSAGE}"}}, {origin!r});</script>', height=0)


def pastikan_admin() -> dict:
    """Gerbang di awal app.py. Bila tidak sah: tampilkan penolakan dan hentikan skrip sebelum data apa pun dibaca."""
    import streamlit as st
    a = admin_aktif() or masuk_dari_tiket()
    if a is None:
        tampilkan_ditolak()
        st.stop()
    return a
