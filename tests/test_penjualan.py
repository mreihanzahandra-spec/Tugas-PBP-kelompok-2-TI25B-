from datetime import date, timedelta

from app import hitung_kredit


def jual(admin, **ubah):
    data = {"mobil_id": "2", "tanggal": date.today().isoformat(), "harga_jual": "", "sales_id": "1",
            "nama": "Budi", "telepon": "0812-3456-789", "alamat": "Sukabumi", "metode": "Tunai",
            "dp_persen": "30", "tenor_tahun": "4", "bunga_persen": "4.5"}
    data.update(ubah)
    return admin.post("/admin/penjualan/tambah", data=data, follow_redirects=True)


def test_hitung_kredit_sama_dengan_simulasi():
    k = hitung_kredit(1_200_000_000, 30, 4, 4.5)
    assert k["uang_muka"] == 360_000_000
    assert k["pokok"] == 840_000_000
    assert k["total_bunga"] == 151_200_000
    assert k["cicilan_bulanan"] == 20_650_000


def test_halaman_penjualan_wajib_login(client):
    r = client.get("/admin/penjualan")
    assert r.status_code == 302
    assert "/admin/login" in r.headers["Location"]


def test_penjualan_tunai_mengubah_status_jadi_terjual(admin, db):
    jual(admin)
    p = db.execute("SELECT * FROM penjualan").fetchone()
    assert p["metode"] == "Tunai"
    assert p["harga_jual"] == 1_180_000_000
    assert db.execute("SELECT status FROM mobil WHERE id=2").fetchone()["status"] == "Terjual"
    assert db.execute("SELECT COUNT(*) FROM kredit").fetchone()[0] == 0


def test_penjualan_kredit_menyimpan_cicilan(admin, db):
    jual(admin, mobil_id="1", metode="Kredit", harga_jual="1200000000")
    k = db.execute("SELECT * FROM kredit").fetchone()
    assert k["cicilan_bulanan"] == 20_650_000
    assert k["tenor_tahun"] == 4


def test_mobil_yang_sudah_terjual_tidak_bisa_dijual_lagi(admin, db):
    jual(admin)
    r = jual(admin, nama="Sari", telepon="0899999999")
    assert "sudah terjual" in r.get_data(as_text=True)
    assert db.execute("SELECT COUNT(*) FROM penjualan").fetchone()[0] == 1


def test_pelanggan_lama_dikenali_dari_nomor_telepon(admin, db):
    jual(admin, mobil_id="2", telepon="0812-3456-789")
    jual(admin, mobil_id="3", telepon="0812 3456 789", nama="Budi lagi")
    assert db.execute("SELECT COUNT(*) FROM pelanggan").fetchone()[0] == 1
    assert db.execute("SELECT COUNT(DISTINCT pelanggan_id) FROM penjualan").fetchone()[0] == 1


def test_tanggal_masa_depan_ditolak_dan_tidak_ada_yang_tersimpan(admin, db):
    besok = (date.today() + timedelta(days=1)).isoformat()
    r = jual(admin, tanggal=besok)
    assert "tidak boleh setelah hari ini" in r.get_data(as_text=True)
    assert db.execute("SELECT COUNT(*) FROM penjualan").fetchone()[0] == 0
    assert db.execute("SELECT status FROM mobil WHERE id=2").fetchone()["status"] == "Tersedia"


def test_tenor_di_luar_batas_ditolak(admin, db):
    r = jual(admin, metode="Kredit", tenor_tahun="9")
    assert "Tenor kredit" in r.get_data(as_text=True)
    assert db.execute("SELECT COUNT(*) FROM penjualan").fetchone()[0] == 0


def test_mobil_terjual_tidak_bisa_dihapus(admin, db):
    jual(admin)
    admin.post("/admin/mobil/2/hapus")
    assert db.execute("SELECT COUNT(*) FROM mobil WHERE id=2").fetchone()[0] == 1


def test_mobil_belum_terjual_tetap_bisa_dihapus(admin, db):
    admin.post("/admin/mobil/3/hapus")
    assert db.execute("SELECT COUNT(*) FROM mobil WHERE id=3").fetchone()[0] == 0


def test_rincian_penjualan_kredit_menampilkan_cicilan(admin, db):
    jual(admin, mobil_id="1", metode="Kredit", harga_jual="1200000000")
    jid = db.execute("SELECT id FROM penjualan").fetchone()["id"]
    teks = admin.get(f"/admin/penjualan/{jid}").get_data(as_text=True)
    assert "Rp 20.650.000" in teks
    assert "Rp 360.000.000" in teks
    assert "Budi" in teks


def test_rincian_penjualan_tunai_tanpa_bagian_kredit(admin, db):
    jual(admin)
    jid = db.execute("SELECT id FROM penjualan").fetchone()["id"]
    teks = admin.get(f"/admin/penjualan/{jid}").get_data(as_text=True)
    assert "Tunai" in teks
    assert "Cicilan per bulan" not in teks


def test_rincian_penjualan_yang_tidak_ada_menampilkan_404(admin):
    assert admin.get("/admin/penjualan/999").status_code == 404


def test_rincian_penjualan_wajib_login(client):
    assert client.get("/admin/penjualan/1").status_code == 302
