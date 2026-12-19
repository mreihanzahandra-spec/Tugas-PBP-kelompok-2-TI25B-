# Aurum Motors - Aplikasi Showroom Mobil

Stack: Python (Flask), SQLite, ReportLab (PDF), HTML, CSS, JavaScript.

## Cara menjalankan
1. Pasang Python 3.9 atau lebih baru.
2. `pip install -r requirements.txt`
3. `python app.py`, lalu buka http://127.0.0.1:5000

Database `showroom.db` dibuat otomatis dengan 8 mobil contoh.

## Akun admin
Buka /admin/login. Default: `admin` / `admin123`.
Ganti lewat environment variable `ADMIN_USER`, `ADMIN_PASS`, dan `SECRET_KEY`.

## Mengisi data kelompok
Buka `app.py`, cari blok `KELOMPOK`, lalu ganti nama kelompok, kampus, dan nama, NIM, serta peran tiap anggota.
Halaman "Tentang kami" otomatis ikut berubah.

## Fitur
- Beranda, katalog dengan pencarian, filter merek, bahan bakar, harga, dan urutan
- Detail mobil, favorit, dan perbandingan hingga 3 mobil
- Simulasi kredit interaktif
- Booking test drive dan formulir kontak
- Admin: dasbor statistik, tambah, ubah, hapus mobil, kelola status test drive, lihat pesan
- Laporan PDF: inventaris (bisa difilter status) dan jadwal test drive
- Halaman Tentang kami berisi daftar anggota kelompok
- Responsif untuk ponsel, fokus keyboard terlihat, mendukung reduced motion

## Struktur
app.py, templates/ (HTML), static/css/style.css, static/js/app.js
