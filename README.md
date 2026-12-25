# Aurum Motors - Aplikasi Showroom Mobil

Stack: Python (Flask), SQLite, ReportLab (PDF), HTML, CSS, JavaScript.

## Cara menjalankan
1. Pasang Python 3.9 atau lebih baru.
2. `pip install -r requirements.txt`
3. `python app.py`, lalu buka http://127.0.0.1:8080

Database `showroom.db` dibuat otomatis dengan 8 mobil contoh.

## Akun admin
Akun admin disimpan di tabel `admin` (username, hash kata sandi, peran). Akun utamanya dibuat ulang dari `ADMIN_USER` dan `ADMIN_PASS` setiap `init_db()` jalan, jadi untuk mengganti kata sandi cukup ubah nilainya lalu jalankan ulang aplikasi.

Saat dijalankan dengan `python app.py` di laptop sendiri, login `admin` / `admin123` tetap bisa dipakai.

Di server (misalnya PythonAnywhere), aplikasi menolak jalan sebelum `SECRET_KEY` dan `ADMIN_PASS` diisi di file `.env`.
Salin `.env.contoh` jadi `.env`, isi nilainya (minimal 12 karakter, bukan `admin123`), dan jangan commit file `.env`.
File WSGI di server membaca `.env` dengan python-dotenv, lalu menjalankan `from app import app as application, init_db` dan `init_db()`, supaya tabel baru ikut dibuat.

## Data kelompok
Nama kelompok, mata kuliah, dan kampus ada di blok `KELOMPOK` di `app.py`.
Daftar anggota disimpan di tabel `anggota_kelompok` (nama, NIM, peran, urutan). Isi awalnya dari `SEED_ANGGOTA` dan hanya dipakai kalau tabelnya masih kosong.
Halaman "Tentang kami" dan endpoint berikut membaca dari tabel itu:
- `GET /api/anggota`: data kelompok dan semua anggota (JSON)
- `GET /api/anggota/<id>`: satu anggota, atau 404 kalau tidak ada

## Fitur
- Beranda, katalog dengan pencarian, filter merek, bahan bakar, harga, dan urutan
- Detail mobil, favorit, dan perbandingan hingga 3 mobil
- Simulasi kredit interaktif
- Booking test drive dan formulir kontak
- Admin: dasbor statistik, tambah, ubah, hapus mobil, kelola status test drive, lihat pesan
- Laporan PDF: inventaris (bisa difilter status) dan jadwal test drive
- Halaman Tentang kami berisi daftar anggota kelompok, dari tabel `anggota_kelompok`
- Keamanan dasar: token CSRF di setiap formulir, cookie sesi SameSite, header keamanan, halaman error tanpa detail teknis
- Responsif untuk ponsel, fokus keyboard terlihat, mendukung reduced motion

## Struktur
app.py, templates/ (HTML), static/css/style.css, static/js/app.js
