-- Skema Starbud. Aman dijalankan berulang (idempoten).
-- Semua objek berawalan sb_ agar tidak bentrok dengan tabel lain yang sudah ada di database.
-- Jalankan di Supabase: SQL Editor -> New query -> tempel -> Run.

create table if not exists sb_riwayat_upload (
  id                  bigint generated always as identity primary key,
  nama_file           text        not null,
  periode             char(7)     not null,                    -- 'YYYY-MM'
  mode                text        not null check (mode in ('tambah', 'koreksi')),
  waktu_upload        timestamptz not null default now(),
  diunggah_oleh       text        not null,
  checksum            text,                                    -- SHA-256 isi file
  jumlah_baris_awal   integer     not null,
  jumlah_baris_bersih integer     not null default 0,
  jumlah_ditambahkan  integer     not null default 0,
  jumlah_diperbarui   integer     not null default 0,
  jumlah_duplikat     integer     not null default 0,          -- duplikat dalam file + sudah ada di database
  jumlah_ditolak      integer     not null default 0,
  status              text        not null check (status in ('berhasil', 'gagal')),
  catatan             text
);

create table if not exists sb_transaksi (
  id                 bigint generated always as identity primary key,
  id_transaksi       text          not null,
  tanggal            date          not null,
  jam                smallint      check (jam between 0 and 23),
  waktu              text,
  nama_produk        text          not null,
  kategori           text          not null,
  varian             text          not null default '',
  jumlah             integer       not null check (jumlah > 0),
  harga_satuan_rp    numeric(14,2) not null check (harga_satuan_rp > 0),
  subtotal_rp        numeric(14,2) not null check (subtotal_rp >= 0),
  is_promo           boolean       not null default false,
  metode_pembayaran  text          not null,
  tipe_pesanan       text          not null,
  segmen_pelanggan   text          not null default 'Tidak Diketahui',
  periode            char(7)       not null,
  upload_id          bigint        references sb_riwayat_upload(id),
  dibuat_pada        timestamptz   not null default now(),
  diperbarui_pada    timestamptz,
  -- Satu baris = satu item pada satu transaksi. Kunci ini mencegah data yang sama masuk dua kali.
  constraint sb_transaksi_kunci unique (id_transaksi, nama_produk, varian)
);
create index if not exists idx_sb_transaksi_tanggal on sb_transaksi (tanggal);
create index if not exists idx_sb_transaksi_periode on sb_transaksi (periode);

-- Jejak audit koreksi: nilai lama dan baru setiap baris yang diperbarui.
create table if not exists sb_koreksi_transaksi (
  id            bigint generated always as identity primary key,
  transaksi_id  bigint      not null references sb_transaksi(id),
  upload_id     bigint      not null references sb_riwayat_upload(id),
  waktu         timestamptz not null default now(),
  nilai_lama    jsonb       not null,
  nilai_baru    jsonb       not null
);

-- Keamanan: RLS aktif TANPA policy = anon key / authenticated key tidak bisa membaca atau menulis
-- lewat API Supabase. Hanya koneksi server Streamlit (role postgres) yang dapat mengakses tabel.
alter table sb_riwayat_upload    enable row level security;
alter table sb_transaksi         enable row level security;
alter table sb_koreksi_transaksi enable row level security;