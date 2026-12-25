import os

from werkzeug.security import generate_password_hash

import app as aplikasi

SANDI = os.environ["ADMIN_PASS"]


def masuk(client, user=None, sandi=SANDI, url="/admin/login"):
    return client.post(url, data={"user": user or aplikasi.ADMIN_USER, "pass": sandi})


def test_admin_bisa_masuk_dengan_kata_sandi_dari_env(client):
    assert masuk(client).headers["Location"].endswith("/admin")
    assert client.get("/admin").status_code == 200


def test_kata_sandi_salah_ditolak(client):
    teks = masuk(client, sandi="bukan-sandinya").get_data(as_text=True)
    assert "Username atau kata sandi salah" in teks
    assert client.get("/admin").status_code == 302


def test_username_yang_tidak_ada_ditolak(client):
    assert "Username atau kata sandi salah" in masuk(client, user="tamu").get_data(as_text=True)


def test_tabel_admin_menyimpan_hash_bukan_kata_sandi_asli(client, db):
    row = db.execute("SELECT * FROM admin WHERE username=?", (aplikasi.ADMIN_USER,)).fetchone()
    assert row["password_hash"] != SANDI
    assert row["peran"] == "Admin"


def test_semua_halaman_admin_wajib_login(client):
    terbuka = {"admin_login", "admin_logout"}
    dicek = 0
    for rule in aplikasi.app.url_map.iter_rules():
        if not rule.rule.startswith("/admin") or rule.endpoint in terbuka:
            continue
        url = rule.rule.replace("<int:mid>", "1").replace("<int:tid>", "1").replace("<int:jid>", "1")
        resp = client.post(url) if "GET" not in rule.methods else client.get(url)
        assert resp.status_code == 302, url
        assert "/admin/login" in resp.headers["Location"], url
        dicek += 1
    assert dicek >= 10


def test_setelah_keluar_tidak_bisa_masuk_dasbor_lagi(admin):
    admin.get("/admin/logout")
    assert admin.get("/admin").status_code == 302


def test_admin_yang_dihapus_langsung_kehilangan_akses(admin, db):
    db.execute("DELETE FROM admin")
    db.commit()
    assert admin.get("/admin").status_code == 302


def test_setelah_login_kembali_ke_halaman_yang_tadi_dibuka(client):
    resp = masuk(client, url="/admin/login?next=/admin/penjualan")
    assert resp.headers["Location"].endswith("/admin/penjualan")


def test_next_ke_situs_lain_diabaikan(client):
    resp = masuk(client, url="/admin/login?next=//situs-lain.com/admin")
    assert resp.headers["Location"].endswith("/admin")


def test_server_menghapus_akun_admin_berkata_sandi_bawaan(client, db, monkeypatch):
    db.execute("INSERT INTO admin(username, password_hash) VALUES(?, ?)",
               ("laptop", generate_password_hash("admin123")))
    db.commit()
    monkeypatch.setattr(aplikasi, "MODE_LOKAL", False)
    aplikasi.init_db()
    nama = [r["username"] for r in db.execute("SELECT username FROM admin")]
    assert nama == [aplikasi.ADMIN_USER]


def test_ganti_kata_sandi_lewat_env_berlaku_setelah_restart(client, monkeypatch):
    monkeypatch.setattr(aplikasi, "ADMIN_HASH", generate_password_hash("kata-sandi-baru-sekali"))
    aplikasi.init_db()
    assert "Username atau kata sandi salah" in masuk(client).get_data(as_text=True)
    assert masuk(client, sandi="kata-sandi-baru-sekali").status_code == 302
