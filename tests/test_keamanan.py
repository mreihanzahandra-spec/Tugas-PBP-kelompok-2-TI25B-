import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import app as aplikasi

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
BESOK = (date.today() + timedelta(days=1)).isoformat()


def impor_app(**env):
    bersih = {k: v for k, v in os.environ.items() if k not in ("SECRET_KEY", "ADMIN_PASS", "ADMIN_USER")}
    bersih.update(env)
    return subprocess.run([sys.executable, "-c", "import app"], cwd=FOLDER_PROYEK, env=bersih,
                          capture_output=True, text=True)


def test_server_menolak_jalan_tanpa_secret_key():
    hasil = impor_app(ADMIN_PASS="kata-sandi-panjang-sekali")
    assert hasil.returncode != 0
    assert "SECRET_KEY belum diisi" in hasil.stderr


def test_server_menolak_admin123():
    hasil = impor_app(SECRET_KEY="kunci-rahasia-yang-panjang", ADMIN_PASS="admin123")
    assert hasil.returncode != 0
    assert "ADMIN_PASS belum diisi atau terlalu lemah" in hasil.stderr


def test_server_menolak_kata_sandi_pendek():
    assert impor_app(SECRET_KEY="kunci-rahasia-yang-panjang", ADMIN_PASS="pendek").returncode != 0


def test_server_jalan_kalau_rahasia_kuat():
    hasil = impor_app(SECRET_KEY="kunci-rahasia-yang-panjang", ADMIN_PASS="kata-sandi-panjang-sekali")
    assert hasil.returncode == 0, hasil.stderr


def test_laptop_boleh_memakai_nilai_bawaan(monkeypatch):
    monkeypatch.setattr(aplikasi, "MODE_LOKAL", True)
    monkeypatch.delenv("ADMIN_PASS", raising=False)
    assert aplikasi.rahasia("ADMIN_PASS", "admin123") == "admin123"


def test_mode_debug_mati_saat_diimpor_server():
    assert aplikasi.app.debug is False


def test_formulir_tanpa_token_csrf_ditolak(client, db):
    resp = client.post("/kontak", data={"nama": "A", "isi": "Halo", "csrf_token": ""})
    assert resp.status_code == 400
    assert "Muat ulang halaman" in resp.get_data(as_text=True)
    assert db.execute("SELECT COUNT(*) FROM pesan").fetchone()[0] == 0


def test_token_csrf_salah_ditolak(client):
    assert client.post("/admin/login", data={"user": "admin", "pass": "x", "csrf_token": "palsu"}).status_code == 400


def test_favorit_lewat_javascript_memakai_header_token(client):
    assert client.post("/favorit/1", headers={"X-CSRF-Token": "token-csrf-tes"}, data={"csrf_token": ""}).status_code == 200
    resp = client.post("/favorit/1", headers={"X-CSRF-Token": "palsu"}, data={"csrf_token": ""})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_halaman_memuat_token_untuk_formulir(client):
    teks = client.get("/kontak").get_data(as_text=True)
    assert 'name="csrf_token"' in teks and 'name="csrf-token"' in teks


def test_header_keamanan_terpasang(client):
    h = client.get("/").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "SAMEORIGIN"


def test_cookie_sesi_samesite_lax(client):
    assert aplikasi.app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def kirim_test_drive(client, **ubah):
    data = {"nama": "Budi", "telepon": "0812-3456-789", "mobil_id": "1", "tanggal": BESOK, "jam": "09:00"}
    data.update(ubah)
    return client.post("/test-drive", data=data, follow_redirects=True).get_data(as_text=True)


def test_test_drive_valid_tersimpan_dengan_telepon_angka_saja(client, db):
    assert "Jadwal test drive diterima" in kirim_test_drive(client)
    assert db.execute("SELECT telepon FROM test_drive").fetchone()[0] == "08123456789"


def test_test_drive_ke_mobil_terjual_ditolak(client, db):
    terjual = db.execute("SELECT id FROM mobil WHERE status='Terjual'").fetchone()[0]
    assert "Pilih mobil yang masih tersedia" in kirim_test_drive(client, mobil_id=str(terjual))
    assert "Pilih mobil yang masih tersedia" in kirim_test_drive(client, mobil_id="999")


def test_test_drive_jam_asing_ditolak(client):
    assert "Pilih jam test drive yang tersedia" in kirim_test_drive(client, jam="03:00")


def test_test_drive_tanggal_lampau_ditolak(client, db):
    kemarin = (date.today() - timedelta(days=1)).isoformat()
    assert "tidak boleh sebelum hari ini" in kirim_test_drive(client, tanggal=kemarin)
    assert db.execute("SELECT COUNT(*) FROM test_drive").fetchone()[0] == 0


def test_kontak_email_salah_ditolak(client, db):
    teks = client.post("/kontak", data={"nama": "A", "email": "bukan-email", "isi": "Halo"},
                       follow_redirects=True).get_data(as_text=True)
    assert "Format email tidak valid" in teks
    assert db.execute("SELECT COUNT(*) FROM pesan").fetchone()[0] == 0


def test_kontak_valid_tersimpan(client, db):
    client.post("/kontak", data={"nama": "A", "email": "a@contoh.com", "isi": "Halo"})
    assert db.execute("SELECT email FROM pesan").fetchone()[0] == "a@contoh.com"


def form_mobil(**ubah):
    data = {"merek": "Tesla", "model": "Model 3", "tahun": "2024", "harga": "900000000", "kilometer": "0",
            "warna": "#ffffff", "bahan_bakar": "Listrik", "status": "Tersedia"}
    data.update(ubah)
    return data


def test_tambah_mobil_tahun_aneh_ditolak_tanpa_error_server(admin, db):
    resp = admin.post("/admin/mobil/tambah", data=form_mobil(tahun="1800"))
    assert resp.status_code == 200
    assert "Tahun harus antara 1990" in resp.get_data(as_text=True)
    assert not db.execute("SELECT 1 FROM mobil WHERE merek='Tesla'").fetchone()


def test_tambah_mobil_tanpa_merek_ditolak(admin):
    teks = admin.post("/admin/mobil/tambah", data=form_mobil(merek="  ")).get_data(as_text=True)
    assert "Merek dan model wajib diisi" in teks


def test_tambah_mobil_harga_bukan_angka_ditolak(admin):
    teks = admin.post("/admin/mobil/tambah", data=form_mobil(harga="mahal")).get_data(as_text=True)
    assert "harus berupa angka" in teks


def test_tambah_mobil_valid_tersimpan(admin, db):
    admin.post("/admin/mobil/tambah", data=form_mobil())
    assert db.execute("SELECT harga FROM mobil WHERE merek='Tesla'").fetchone()[0] == 900000000


def test_error_server_menampilkan_pesan_umum(client, monkeypatch):
    def rusak():
        raise RuntimeError("detail rahasia")
    monkeypatch.setitem(aplikasi.app.view_functions, "tentang", rusak)
    monkeypatch.setitem(aplikasi.app.config, "PROPAGATE_EXCEPTIONS", False)
    resp = client.get("/tentang")
    assert resp.status_code == 500
    teks = resp.get_data(as_text=True)
    assert "Terjadi kesalahan di server" in teks and "detail rahasia" not in teks


def test_alamat_api_yang_tidak_ada_dijawab_json(client):
    resp = client.get("/api/tidak-ada")
    assert resp.status_code == 404 and resp.get_json()["error"]
