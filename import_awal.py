"""Impor satu kali: muat CSV riwayat yang sudah ada (mis. all_data.csv dari notebook) ke database.

Berkas dipecah per bulan lalu diproses lewat pipeline yang sama dengan unggahan di dashboard
(validasi, cleaning, pencegahan duplikat, riwayat upload). Aman dijalankan ulang.

    python import_awal.py data/all_data.csv --oleh email-anda@starbud.id
    python import_awal.py data/all_data.csv --oleh email-anda@starbud.id --dry-run
"""
import argparse

import cleaning
import db


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--oleh", required=True, help="identitas yang dicatat pada riwayat_upload")
    ap.add_argument("--dry-run", action="store_true", help="hanya periksa dan tampilkan ringkasan, tanpa menyimpan")
    a = ap.parse_args()

    eng = db.get_engine()
    db.init_schema(eng)
    raw = cleaning.baca_csv(a.csv)
    raw = cleaning._kanonik_kolom(raw)
    tgl = cleaning.parse_tanggal(raw["Tanggal"])
    per = tgl.dt.strftime("%Y-%m")
    if per.isna().all():
        raise SystemExit("Tidak ada tanggal yang dapat dibaca.")
    per = per.fillna(per.mode().iloc[0])          # baris bertanggal rusak ikut bulan terbanyak agar dilaporkan sebagai ditolak
    cs = cleaning.checksum(open(a.csv, "rb").read())
    for periode in sorted(per.unique()):
        bagian = raw[per == periode]
        bersih, lap = cleaning.bersihkan(bagian, periode, db.ambil_referensi(eng))
        status = f"{periode}: awal {lap.n_awal}, bersih {lap.n_akhir}, duplikat file {lap.n_duplikat}, ditolak {lap.n_ditolak}, diperbaiki {lap.n_diperbaiki}"
        if not lap.valid:
            print(status, "-> DILEWATI:", "; ".join(lap.galat))
            continue
        if a.dry_run:
            print(status, "->", db.pratinjau(eng, bersih))
            continue
        h = db.simpan(eng, bersih, lap, f"{a.csv} [{periode}]", "tambah", a.oleh, cs)
        print(status, f"-> ditambahkan {h['ditambahkan']}, duplikat {h['duplikat']}")


if __name__ == "__main__":
    main()
