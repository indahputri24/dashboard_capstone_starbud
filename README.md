# Dashboard Analisis Produk Starbud

Alur: admin login di website Starbud (Supabase Auth), membuka halaman Dashboard Analisis Produk, Streamlit menerima tiket akses dan menampilkan dashboard tanpa login ulang. Admin unggah CSV bulanan, sistem validasi dan cleaning, data digabung ke riwayat di Supabase PostgreSQL. **Dashboard hanya untuk admin**; visitor tidak dapat melihat maupun mengubah data.

## 1. Perubahan file

| File | Status | Isi |
|---|---|---|
| `app.py` | diubah | Satu halaman **Dashboard Analisis Produk** + panel *Kelola data*. Diawali gerbang akses admin; form login dan tombol logout internal sudah dihapus. |
| `cleaning.py` | baru | Validasi struktur, cleaning otomatis, laporan (sebelum/sesudah, duplikat, diperbaiki, ditolak + alasan). |
| `db.py` | baru | Koneksi Supabase, klasifikasi baris (baru / sama / berbeda), penyimpanan dalam satu transaksi, riwayat upload. |
| `akses.py` | baru | Gerbang akses: verifikasi tiket dari website, cek role admin ke database, sesi, otorisasi tulis. |
| `supabase_schema.sql` | baru | Tabel `transaksi`, `riwayat_upload`, `koreksi_transaksi`, RLS. |
| `import_awal.py` | baru | Impor satu kali `all_data.csv` yang sudah ada ke database. |
| `data_loader.py` | diubah | Tambah kolom `Tahun`, `Periode` (YYYY-MM), `Label_Bulan`. Tidak lagi membaca CSV lokal. |
| `metrics.py` | diubah | `bulanan_kelompok` kini per bulan kalender. Sebelumnya mengelompokkan per nomor bulan, sehingga Jan 2026 dan Jan 2027 akan tercampur. |
| `theme.py` | diubah | Judul bagian utama, CSS responsif untuk iframe. |
| `charts.py` | tetap | Tidak diubah. |
| `.streamlit/config.toml` | diubah | Tema tetap; ditambah `toolbarMode`, `gatherUsageStats`. |
| `nextjs/` | baru | Halaman dan komponen iframe untuk project Next.js. |
| `tests/` | baru | 41 tes (cleaning, database, upload berulang, koreksi, rollback, akses admin, UI end-to-end). |

Tidak dipakai lagi di dashboard: analisis stok / pola permintaan menu (ABC-XYZ, rata-rata + 1 simpangan baku). Fungsinya masih ada di `metrics.py` dan `charts.py` tetapi tidak dipanggil.

## 2. Struktur database

* **`transaksi`**: satu baris = satu item pada satu transaksi. Kunci unik `(id_transaksi, nama_produk, varian)` mencegah data yang sama masuk dua kali. Ada `CHECK` (jumlah > 0, harga > 0, jam 0-23).
* **`riwayat_upload`**: nama file, periode, mode, waktu, pengunggah, checksum file, baris awal/bersih, ditambahkan, diperbarui, duplikat, ditolak, status (`berhasil`/`gagal`), catatan.
* **`koreksi_transaksi`**: nilai lama dan baru (JSON) setiap baris yang dikoreksi.

Penyimpanan berjalan dalam **satu transaksi database** dengan advisory lock per periode. Jika ada kegagalan di tengah, semua dibatalkan dan kegagalan dicatat di `riwayat_upload`.

Aturan pemrosesan:
* **Mode Tambah**: baris baru disimpan; baris yang sudah ada dilewati (dihitung duplikat). Data lama tidak pernah dihapus.
* **Mode Koreksi periode sebelumnya**: pilih periode yang dikoreksi dan unggah CSV-nya. Baris yang sudah ada dengan nilai berbeda diperbarui (jejak di `koreksi_transaksi`); baris baru ditambahkan; baris identik dilewati.
* Semua baris harus bertanggal di bulan yang dipilih; di luar itu ditolak. Jika lebih dari separuh baris bermasalah, file ditolak seluruhnya.
* Subtotal kosong dihitung dari jumlah x harga (x 0,9 bila berpromo, mengikuti catatan promo 10% di dashboard lama). Konstanta `PROMO_DISKON` ada di `cleaning.py`.

## 3. Konfigurasi Supabase

1. Buat project, lalu **SQL Editor** -> tempel `supabase_schema.sql` -> Run.
2. **Project Settings -> Database -> Connection string**: salin *Transaction pooler* (port 6543), bukan *Direct connection* (IPv6, gagal di banyak hosting).
3. Pastikan akun admin website memiliki role `admin` di `app_metadata` (satu-satunya tempat yang tidak bisa diubah pengguna sendiri):
   ```sql
   update auth.users
   set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"role":"admin"}'
   where email = 'admin@starbud.id';
   ```
   Jika website menyimpan role di tabel `public.profiles(id, role)`, atur `ADMIN_ROLE_SOURCE = "profiles"` (Streamlit) dan `STARBUD_ADMIN_ROLE_SOURCE=profiles` (Next.js). Jangan pernah memakai `user_metadata` untuk role: pengguna bisa mengubahnya sendiri.
4. Streamlit **tidak lagi memerlukan** SUPABASE_URL / anon key; ia hanya memakai koneksi database dan rahasia tiket.

## 4. Menjalankan dan deploy Streamlit

Lokal:
```bash
pip install -r requirements.txt
python import_awal.py data/all_data.csv --oleh pengelola@starbud.id --dry-run   # periksa dulu
python import_awal.py data/all_data.csv --oleh pengelola@starbud.id             # impor riwayat awal
python -m streamlit run app.py
```
Logo dan ikon opsional di `assets/logo.svg` dan `assets/icon.svg` (salin dari project lama).

Salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml` dan isi (`SUPABASE_DB_URL`, `DASHBOARD_TICKET_SECRET`, `STARBUD_WEBSITE_ORIGIN`, `ADMIN_ROLE`). Buat rahasia dengan `openssl rand -base64 48`; nilainya harus **sama persis** dengan `DASHBOARD_TICKET_SECRET` di Next.js.

Deploy ke Streamlit Community Cloud: push ke GitHub (tanpa `secrets.toml`), buat app dari `app.py`, isi **Settings -> Secrets** dengan nilai-nilai di atas. Jangan menyalakan "viewer authentication" bawaan Streamlit Cloud; autentikasi dilakukan lewat tiket dari website.

## 5. Integrasi Next.js (App Router)

1. `npm i jose @supabase/ssr @supabase/supabase-js server-only`
2. Salin `nextjs/app/*` dan `nextjs/lib/*` ke project. Jika website sudah punya helper Supabase server client, ganti isi `lib/supabase-server.ts` dengan milik Anda. Path alias `@/` harus menunjuk ke root project (default `create-next-app`).
3. Isi variabel dari `nextjs/.env.example` (rahasia tiket tanpa prefix `NEXT_PUBLIC_`).
4. Sesuaikan `LOGIN_PATH` di `page.tsx` (default `/login`).
5. Tambahkan menu untuk admin (`NAV_SNIPPET.md`). Menu hanya kenyamanan; perlindungan sebenarnya ada di server.
6. Bila website memakai CSP, gabungkan `next.config.snippet.js`.

**Unggah file di dalam iframe:** upload Streamlit memakai cookie XSRF. Jika Streamlit berada di situs berbeda dari website, browser yang memblokir cookie pihak ketiga dapat membuat unggah gagal. Jalankan Streamlit di **subdomain situs yang sama** (`dashboard.starbud.id`). Bila di-host sendiri, jangan kirim `X-Frame-Options: DENY`; gunakan `Content-Security-Policy: frame-ancestors https://starbud.id`.

## 6. Keamanan: bagaimana akses admin bekerja

```
Admin login di website (Supabase Auth)
  -> buka /dashboard-analisis-produk
  -> server Next.js: auth.getUser() ke Supabase + cek role admin   (visitor/anonim: redirect, tiket tidak pernah dibuat)
  -> server menerbitkan tiket JWT HS256: berlaku 60 detik, sekali pakai (jti), aud=starbud-dashboard
  -> iframe src = streamlit/?embed=true&tiket=...
  -> Streamlit: verifikasi tanda tangan/exp/aud/iss/umur maks, jti belum dipakai, hapus `tiket` dari URL
  -> Streamlit: cek ke database (auth.users) bahwa akun masih aktif dan role-nya admin
  -> sesi di memori server (maks 8 jam, cek ulang role tiap 5 menit)
  -> SETIAP penulisan: cek ulang role ke database tepat sebelum menyimpan
```
* Tanpa tiket sah: Streamlit hanya menampilkan "Akses ditolak"; **tidak ada data dibaca dan widget unggah tidak dirender**. URL Streamlit yang dibuka langsung tidak memberi akses.
* URL iframe hanya memuat tiket 60 detik. Tidak ada access/refresh token Supabase, kata sandi, atau service role key. Tiket bukan token Supabase dan tidak berlaku di layanan lain. Tiket yang umurnya lebih dari 2 menit ditolak walau tanda tangannya benar.
* Role pada tiket tidak dipercaya sendirian: yang menentukan adalah database. Admin yang diturunkan atau diblokir kehilangan akses tulis seketika dan akses baca paling lambat 5 menit.
* Saat sesi Streamlit berakhir, halaman website meminta tiket baru secara otomatis (maksimal 3 kali) selama admin masih login di website. Pekerjaan unggah yang belum disimpan pada saat itu hilang.
* Tabel memakai RLS tanpa policy: anon key tidak dapat membaca atau menulis tabel lewat API Supabase.
* Batasan yang perlu diketahui: tiket sekali pakai dicatat di memori proses Streamlit. Bila Anda menjalankan beberapa instance, tambahkan penyimpanan bersama (Streamlit Community Cloud memakai satu proses sehingga cukup). Tiket muncul di URL beberapa detik sebelum dihapus.

## 7. Pengujian

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q        # memakai Postgres lokal sementara (pgserver), tidak menyentuh Supabase Anda
```
Data di `tests/conftest.py` sintetis dan hanya dipakai tes. Aplikasi tidak pernah memakai data dummy.
