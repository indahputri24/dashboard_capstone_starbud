"""Pengganti sementara website: membuat tiket admin (persis seperti server Next.js) dan mencetak URL dashboard.

Dipakai untuk uji lokal sebelum website jadi. Tiket berlaku 60 detik dan sekali pakai: buka URL-nya segera.
Untuk sesi baru (mis. setelah refresh browser), jalankan lagi.

    python dev_tiket.py --email admin@starbud.id --buka
Membaca SUPABASE_DB_URL dan DASHBOARD_TICKET_SECRET dari .streamlit/secrets.toml atau variabel lingkungan.
"""
import argparse
import time
import uuid
import webbrowser

import jwt
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

import db


def buat_tiket(sub: str, email: str, role: str = "admin", rahasia: str | None = None) -> str:
    rahasia = rahasia or db.secret("DASHBOARD_TICKET_SECRET")
    if not rahasia or len(rahasia) < 32:
        raise SystemExit("DASHBOARD_TICKET_SECRET belum diatur (minimal 32 karakter).")
    now = int(time.time())
    return jwt.encode({"sub": sub, "email": email, "role": role, "iss": "starbud-website", "aud": "starbud-dashboard",
                       "iat": now, "exp": now + 60, "jti": str(uuid.uuid4())}, rahasia, algorithm="HS256")


def cari_user(engine, email: str):
    with engine.connect() as con:
        return con.execute(text("select id, raw_app_meta_data->>'role' from auth.users where email = :e and deleted_at is null"),
                           {"e": email}).first()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True, help="email akun admin yang ada di Supabase Auth")
    ap.add_argument("--url", default="http://localhost:8501")
    ap.add_argument("--buka", action="store_true", help="buka browser otomatis")
    a = ap.parse_args()
    try:
        u = cari_user(db.get_engine(), a.email)
    except OperationalError as e:
        print("\nGAGAL terhubung ke database Supabase.")
        print("Pesan database:", str(e.orig).strip().splitlines()[0] if e.orig else "tidak diketahui")
        petunjuk = db.diagnosa_url(db.secret("SUPABASE_DB_URL"))
        for t in petunjuk or ["URL tampak benar; periksa kata sandi database (Project Settings -> Database -> Reset database password)."]:
            print(" -", t)
        raise SystemExit(1)
    if not u:
        raise SystemExit(f"Akun {a.email} tidak ditemukan di auth.users. Buat dulu di Supabase: Authentication -> Users.")
    if u[1] != db.secret("ADMIN_ROLE", "admin"):
        raise SystemExit(f"Akun ditemukan tetapi role-nya {u[1]!r}, bukan admin. Jalankan di SQL Editor:\n"
                         f"update auth.users set raw_app_meta_data = coalesce(raw_app_meta_data,'{{}}'::jsonb) || '{{\"role\":\"admin\"}}' "
                         f"where email = '{a.email}';")
    rahasia = db.secret("DASHBOARD_TICKET_SECRET") or ""
    url = f"{a.url.rstrip('/')}/?tiket={buat_tiket(str(u[0]), a.email)}"
    print(f"\nAkun: {a.email} (role admin ok). Panjang rahasia tiket: {len(rahasia)} karakter, "
          f"sidik jari: {__import__('hashlib').sha256(rahasia.encode()).hexdigest()[:8]}")
    print("Sidik jari ini harus SAMA dengan yang dicetak Streamlit saat dijalankan dengan STARBUD_DEBUG_AKSES=1.")
    print("\nBuka URL ini dalam 60 detik, SEKALI saja (jangan refresh/buka dua kali):\n\n" + url + "\n")
    if a.buka:
        webbrowser.open(url)


if __name__ == "__main__":
    main()