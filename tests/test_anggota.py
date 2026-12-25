import sqlite3

import pytest


def test_api_anggota_mengembalikan_lima_anggota_berurutan(client):
    data = client.get("/api/anggota").get_json()
    assert data["kelompok"]["nama_kelompok"] == "Kelompok 2"
    assert [a["nama"] for a in data["anggota"]][:2] == ["M Reihan Zahandra", "Muhammad Zaidan Ichsan"]
    assert len(data["anggota"]) == 5
    assert set(data["anggota"][0]) == {"id", "nama", "nim", "peran"}


def test_api_detail_anggota(client):
    data = client.get("/api/anggota/3").get_json()
    assert data["peran"] == "Backend Developer"


def test_api_anggota_yang_tidak_ada_mengembalikan_404_json(client):
    resp = client.get("/api/anggota/999")
    assert resp.status_code == 404
    assert resp.get_json()["error"] == "Anggota tidak ditemukan."


def test_halaman_tentang_membaca_data_dari_tabel(client, db):
    db.execute("UPDATE anggota_kelompok SET peran='Peran Uji' WHERE nim='20250040025'")
    db.commit()
    teks = client.get("/tentang").get_data(as_text=True)
    assert "Peran Uji" in teks
    assert "Putri Nurulia Azzahra" in teks


def test_nim_tidak_boleh_kembar(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO anggota_kelompok(nama, nim, peran) VALUES('Kembar', '20250040160', 'Uji')")


def test_init_db_tidak_mengisi_ulang_anggota(client, db):
    import app as aplikasi
    aplikasi.init_db()
    assert db.execute("SELECT COUNT(*) FROM anggota_kelompok").fetchone()[0] == 5


def test_ejaan_lama_di_database_dibetulkan_saat_init_db(client, db):
    import app as aplikasi
    db.execute("UPDATE anggota_kelompok SET nama='Azka Parhan Mujahid' WHERE nim='20250040160'")
    db.commit()
    aplikasi.init_db()
    assert db.execute("SELECT nama FROM anggota_kelompok WHERE nim='20250040160'").fetchone()[0] == "Azka Parhan Muzahid"


def test_data_kelompok_memakai_nama_mata_kuliah_dan_kampus_yang_benar(client):
    k = client.get("/api/anggota").get_json()["kelompok"]
    assert k == {"nama_kelompok": "Kelompok 2", "mata_kuliah": "Pemrograman Berbasis Platform",
                 "kampus": "Universitas Nusa Putra"}
