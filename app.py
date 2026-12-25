"""
AURUM MOTORS - Aplikasi Showroom Mobil Mewah
Stack : Python (Flask) + SQLite + ReportLab (PDF) + HTML/CSS/JavaScript
Jalankan : python app.py   ->  http://127.0.0.1:8080
Admin    : /admin/login  (admin / admin123 hanya saat python app.py di laptop; di server wajib isi .env)
"""
import io
import os
import re
import secrets
import sqlite3
from datetime import date, datetime
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "showroom.db")

MODE_LOKAL = __name__ == "__main__"
NILAI_LEMAH = {"admin123", "ganti-kunci-rahasia-ini"}


def rahasia(nama, bawaan_lokal):
    nilai = os.environ.get(nama, "")
    if MODE_LOKAL:
        return nilai or bawaan_lokal
    # Repo ini publik, jadi nilai bawaan yang tertulis di sini tidak boleh dipakai di server.
    if len(nilai) < 12 or nilai in NILAI_LEMAH:
        raise RuntimeError(f"{nama} belum diisi atau terlalu lemah. Isi di file .env (contoh: .env.contoh), minimal 12 karakter.")
    return nilai


app = Flask(__name__)
app.secret_key = rahasia("SECRET_KEY", "kunci-lokal-laptop")
# Cookie sesi tidak ikut terkirim dari situs lain saat mengirim formulir, dan tidak bisa dibaca JavaScript.
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True)

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_HASH = generate_password_hash(rahasia("ADMIN_PASS", "admin123"))

KELOMPOK = {
    "nama_kelompok": "Kelompok 2",
    "mata_kuliah": "Pemrograman Berbasis Platform",
    "kampus": "Universitas Nusa Putra",
}

SEED_ANGGOTA = [
    ("M Reihan Zahandra", "20260040026", "Ketua & Frontend Developer", 1),
    ("Muhammad Zaidan Ichsan", "20250040199", "UI/UX Designer", 2),
    ("Azka Parhan Muzahid", "20250040160", "Backend Developer", 3),
    ("Putri Nurulia Azzahra", "20250040126", "Database & Laporan PDF", 4),
    ("Novia Oktaviani", "20250040025", "Quality Assurance & Dokumentasi", 5),
]

SEED = [
    ("Mercedes-Benz", "C 300 AMG Line", 2023, 1250000000, "#2b2f36", "Obsidian Black", "Otomatis 9G-Tronic", "Bensin", 8200, "2.0L Turbo 4 Silinder", "258 hp", "Sedan sport mewah dengan interior kulit Nappa, MBUX generasi terbaru, dan paket AMG Line yang agresif namun berkelas.", "Tersedia", 1),
    ("BMW", "520i M Sport", 2022, 1180000000, "#1f3a5f", "Tanzanite Blue", "Otomatis 8-speed", "Bensin", 15400, "2.0L TwinPower Turbo", "184 hp", "Sedan eksekutif dengan keseimbangan sempurna antara kenyamanan perjalanan dan karakter berkendara yang sporty.", "Tersedia", 1),
    ("Porsche", "Macan S", 2023, 1950000000, "#8a1c1c", "Carmine Red", "PDK 7-speed", "Bensin", 5600, "3.0L V6 Twin-Turbo", "375 hp", "SUV kompak bertenaga dengan DNA sport car. Sasis presisi, akselerasi 0-100 km/jam hanya 4,6 detik.", "Tersedia", 1),
    ("Lexus", "LM 350h Executive", 2024, 2350000000, "#e8e4da", "Sonic Quartz", "e-CVT Hybrid", "Hybrid", 1800, "2.5L Hybrid", "250 hp", "MPV VIP dengan kabin first-class, kursi captain ottoman, dan layar 48 inci untuk penumpang belakang.", "Booking", 1),
    ("Range Rover", "Evoque Dynamic SE", 2022, 1450000000, "#3d4a3a", "Fuji White Green", "Otomatis 9-speed", "Bensin", 21000, "2.0L Ingenium Turbo", "249 hp", "SUV urban elegan dengan desain ikonik, kemampuan off-road, dan teknologi Pivi Pro.", "Tersedia", 0),
    ("Audi", "Q5 45 TFSI Quattro", 2021, 980000000, "#6b6f76", "Daytona Grey", "S tronic 7-speed", "Bensin", 32000, "2.0L TFSI", "245 hp", "SUV premium dengan penggerak quattro, Virtual Cockpit, dan kabin senyap yang menenangkan.", "Tersedia", 0),
    ("Toyota", "Alphard 2.5 G", 2022, 1380000000, "#14161a", "Black Mica", "CVT", "Bensin", 18500, "2.5L Dynamic Force", "182 hp", "Kenyamanan kelas utama untuk keluarga dan tamu penting, lengkap dengan pintu geser elektrik.", "Tersedia", 0),
    ("MINI", "Cooper S Countryman", 2023, 890000000, "#b8892b", "Enigmatic Gold", "Steptronic 7-speed", "Bensin", 9800, "2.0L TwinPower Turbo", "192 hp", "Kompak, lincah, dan penuh karakter. Pilihan stylish untuk gaya hidup kota.", "Terjual", 0),
]


SEED_SALES = [
    ("Dimas Pratama", "081200000001", 3),
    ("Sinta Lestari", "081200000002", 3),
    ("Rizky Maulana", "081200000003", 2),
]

# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS mobil(
        id INTEGER PRIMARY KEY AUTOINCREMENT, merek TEXT, model TEXT, tahun INTEGER,
        harga INTEGER, warna TEXT, warna_nama TEXT, transmisi TEXT, bahan_bakar TEXT,
        kilometer INTEGER, mesin TEXT, tenaga TEXT, deskripsi TEXT,
        status TEXT DEFAULT 'Tersedia', unggulan INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS test_drive(
        id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, telepon TEXT, mobil_id INTEGER,
        tanggal TEXT, jam TEXT, catatan TEXT, status TEXT DEFAULT 'Menunggu',
        dibuat TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS pesan(
        id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, email TEXT, isi TEXT,
        dibuat TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS pelanggan(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        telepon TEXT NOT NULL UNIQUE,
        alamat TEXT,
        dibuat TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS sales(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        telepon TEXT,
        target_unit INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS penjualan(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tanggal TEXT NOT NULL,
        pelanggan_id INTEGER NOT NULL REFERENCES pelanggan(id),
        mobil_id INTEGER NOT NULL UNIQUE REFERENCES mobil(id),
        sales_id INTEGER REFERENCES sales(id),
        metode TEXT NOT NULL CHECK(metode IN ('Tunai', 'Kredit')),
        harga_jual INTEGER NOT NULL CHECK(harga_jual > 0),
        dibuat TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS kredit(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        penjualan_id INTEGER NOT NULL UNIQUE REFERENCES penjualan(id) ON DELETE CASCADE,
        dp_persen REAL NOT NULL,
        uang_muka INTEGER NOT NULL,
        tenor_tahun INTEGER NOT NULL,
        bunga_persen REAL NOT NULL,
        pokok INTEGER NOT NULL,
        total_bunga INTEGER NOT NULL,
        cicilan_bulanan INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS admin(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        peran TEXT NOT NULL DEFAULT 'Admin',
        dibuat TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS anggota_kelompok(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        nim TEXT NOT NULL UNIQUE,
        peran TEXT NOT NULL,
        urutan INTEGER NOT NULL DEFAULT 0);
    """)
    if db.execute("SELECT COUNT(*) FROM anggota_kelompok").fetchone()[0] == 0:
        db.executemany("INSERT INTO anggota_kelompok(nama, nim, peran, urutan) VALUES(?,?,?,?)", SEED_ANGGOTA)
    # showroom.db yang sudah terisi sebelum ejaan nama ini dibetulkan ikut diperbaiki.
    db.execute("UPDATE anggota_kelompok SET nama='Azka Parhan Muzahid' WHERE nim='20250040160' AND nama='Azka Parhan Mujahid'")
    _sinkron_admin(db)
    if db.execute("SELECT COUNT(*) FROM mobil").fetchone()[0] == 0:
        db.executemany("""INSERT INTO mobil(merek,model,tahun,harga,warna,warna_nama,transmisi,
            bahan_bakar,kilometer,mesin,tenaga,deskripsi,status,unggulan)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", SEED)
    if db.execute("SELECT COUNT(*) FROM sales").fetchone()[0] == 0:
        db.executemany("INSERT INTO sales(nama, telepon, target_unit) VALUES(?,?,?)", SEED_SALES)
    db.commit()
    db.close()


def _sinkron_admin(db):
    # Kata sandi admin utama selalu diambil dari ADMIN_USER/ADMIN_PASS, jadi menggantinya cukup lewat .env lalu restart.
    db.execute("""INSERT INTO admin(username, password_hash) VALUES(?, ?)
        ON CONFLICT(username) DO UPDATE SET password_hash = excluded.password_hash""", (ADMIN_USER, ADMIN_HASH))
    if MODE_LOKAL:
        return
    # showroom.db ikut di repo, jadi akun dari laptop yang masih memakai admin123 bisa terbawa ke server.
    for row in db.execute("SELECT id, password_hash FROM admin").fetchall():
        if any(check_password_hash(row[1], lemah) for lemah in NILAI_LEMAH):
            db.execute("DELETE FROM admin WHERE id=?", (row[0],))


@app.template_filter("rupiah")
def rupiah(n):
    return "Rp " + f"{int(n or 0):,}".replace(",", ".")


@app.template_filter("ringkas")
def ringkas(n):
    n = int(n or 0)
    return f"Rp {n / 1e9:.2f} M".replace(".", ",") if n >= 1e9 else f"Rp {n / 1e6:.0f} Jt"


@app.context_processor
def inject_globals():
    return {"fav_ids": session.get("fav", []), "cmp_ids": session.get("cmp", []),
            "is_admin": "admin_id" in session, "tahun_ini": date.today().year}


def token_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = token_csrf


@app.before_request
def cek_csrf():
    # Setiap POST harus membawa token dari halaman kita sendiri, supaya situs lain tidak bisa mengirim formulir atas nama admin.
    if request.method != "POST":
        return
    kiriman = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
    if not session.get("csrf") or not secrets.compare_digest(kiriman.encode(), session["csrf"].encode()):
        abort(400)


@app.after_request
def header_keamanan(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return resp


def admin_required(f):
    @wraps(f)
    def wrap(*a, **k):
        aid = session.get("admin_id")
        # Dicek ke tabel admin, supaya akun yang sudah dihapus langsung kehilangan akses walau sesinya masih ada.
        if not aid or not get_db().execute("SELECT 1 FROM admin WHERE id=?", (aid,)).fetchone():
            session.pop("admin_id", None)
            flash("Silakan masuk sebagai admin terlebih dahulu.", "error")
            return redirect(url_for("admin_login", next=request.path))
        return f(*a, **k)
    return wrap


# ------------------------------------------------------------ halaman publik
@app.route("/")
def index():
    db = get_db()
    unggulan = db.execute("SELECT * FROM mobil WHERE unggulan=1 AND status!='Terjual' LIMIT 4").fetchall()
    stat = db.execute("""SELECT COUNT(*) total,
        SUM(status='Tersedia') tersedia, COUNT(DISTINCT merek) merek FROM mobil""").fetchone()
    return render_template("index.html", unggulan=unggulan, stat=stat)


@app.route("/katalog")
def katalog():
    q = request.args.get("q", "").strip()
    merek = request.args.get("merek", "")
    bbm = request.args.get("bbm", "")
    maks = request.args.get("maks", type=int)
    urut = request.args.get("urut", "baru")
    sql, p = "SELECT * FROM mobil WHERE 1=1", []
    if q:
        sql += " AND (merek LIKE ? OR model LIKE ?)"
        p += [f"%{q}%"] * 2
    if merek:
        sql += " AND merek=?"; p.append(merek)
    if bbm:
        sql += " AND bahan_bakar=?"; p.append(bbm)
    if maks:
        sql += " AND harga<=?"; p.append(maks * 1_000_000)
    sql += {"murah": " ORDER BY harga ASC", "mahal": " ORDER BY harga DESC",
            "tahun": " ORDER BY tahun DESC"}.get(urut, " ORDER BY id DESC")
    db = get_db()
    daftar_merek = [r[0] for r in db.execute("SELECT DISTINCT merek FROM mobil ORDER BY merek")]
    return render_template("katalog.html", mobil=db.execute(sql, p).fetchall(),
                           daftar_merek=daftar_merek, f=request.args)


@app.route("/mobil/<int:mid>")
def detail(mid):
    db = get_db()
    m = db.execute("SELECT * FROM mobil WHERE id=?", (mid,)).fetchone() or abort(404)
    serupa = db.execute("SELECT * FROM mobil WHERE id!=? AND status!='Terjual' ORDER BY ABS(harga-?) LIMIT 3",
                        (mid, m["harga"])).fetchall()
    return render_template("detail.html", m=m, serupa=serupa)


def _toggle(key, mid, limit=None):
    ids = session.get(key, [])
    if mid in ids:
        ids.remove(mid); aktif = False
    else:
        if limit and len(ids) >= limit:
            return ids, None
        ids.append(mid); aktif = True
    session[key] = ids
    return ids, aktif


@app.post("/favorit/<int:mid>")
def favorit_toggle(mid):
    ids, aktif = _toggle("fav", mid)
    return jsonify(aktif=aktif, jumlah=len(ids))


@app.route("/favorit")
def favorit():
    ids = session.get("fav", [])
    rows = []
    if ids:
        rows = get_db().execute(f"SELECT * FROM mobil WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall()
    return render_template("favorit.html", mobil=rows)


@app.post("/bandingkan/<int:mid>")
def bandingkan_toggle(mid):
    ids, aktif = _toggle("cmp", mid, limit=3)
    if aktif is None:
        return jsonify(error="Maksimal 3 mobil untuk dibandingkan.", jumlah=len(ids)), 400
    return jsonify(aktif=aktif, jumlah=len(ids))


@app.route("/bandingkan")
def bandingkan():
    ids = session.get("cmp", [])
    rows = []
    if ids:
        rows = get_db().execute(f"SELECT * FROM mobil WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall()
    return render_template("bandingkan.html", mobil=rows)


@app.route("/simulasi-kredit")
def kredit():
    harga = request.args.get("harga", type=int)
    return render_template("kredit.html", harga=harga or 1000000000,
                           mobil=get_db().execute("SELECT id,merek,model,harga FROM mobil WHERE status!='Terjual'").fetchall())


@app.route("/test-drive", methods=["GET", "POST"])
def test_drive():
    db = get_db()
    tersedia = db.execute("SELECT id,merek,model,tahun FROM mobil WHERE status='Tersedia'").fetchall()
    if request.method == "POST":
        d, err = _baca_form_test_drive(request.form, db)
        if err:
            flash(err, "error")
        else:
            db.execute("INSERT INTO test_drive(nama,telepon,mobil_id,tanggal,jam,catatan) VALUES(?,?,?,?,?,?)",
                       (d["nama"], d["telepon"], d["mobil_id"], d["tanggal"], d["jam"], d["catatan"]))
            db.commit()
            flash("Jadwal test drive diterima. Tim kami akan menghubungi Anda untuk konfirmasi.", "ok")
            return redirect(url_for("test_drive"))
    return render_template("test_drive.html", mobil=tersedia, pilih=request.args.get("mobil", type=int),
                           hari_ini=date.today().isoformat())


JAM_TEST_DRIVE = ("09:00", "10:30", "13:00", "14:30", "16:00")
POLA_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _baca_form_test_drive(f, db):
    nama = f.get("nama", "").strip()
    telepon = "".join(c for c in f.get("telepon", "") if c.isdigit())
    if not nama or len(telepon) < 8:
        return None, "Nama dan nomor telepon (min. 8 digit) wajib diisi."
    if len(nama) > 100 or len(f.get("catatan", "")) > 500:
        return None, "Nama maksimal 100 karakter dan catatan maksimal 500 karakter."
    mobil_id = f.get("mobil_id", type=int)
    if not db.execute("SELECT 1 FROM mobil WHERE id=? AND status='Tersedia'", (mobil_id,)).fetchone():
        return None, "Pilih mobil yang masih tersedia."
    try:
        tgl = datetime.strptime(f.get("tanggal", ""), "%Y-%m-%d").date()
    except ValueError:
        return None, "Tanggal tidak valid."
    if tgl < date.today():
        return None, "Tanggal test drive tidak boleh sebelum hari ini."
    jam = f.get("jam")
    if jam not in JAM_TEST_DRIVE:
        return None, "Pilih jam test drive yang tersedia."
    return {"nama": nama, "telepon": telepon, "mobil_id": mobil_id, "tanggal": tgl.isoformat(),
            "jam": jam, "catatan": f.get("catatan", "").strip()}, None


@app.route("/kontak", methods=["GET", "POST"])
def kontak():
    if request.method == "POST":
        f = request.form
        nama, email, isi = f.get("nama", "").strip(), f.get("email", "").strip(), f.get("isi", "").strip()
        if not nama or not isi:
            flash("Nama dan pesan wajib diisi.", "error")
        elif email and not POLA_EMAIL.match(email):
            flash("Format email tidak valid.", "error")
        elif len(nama) > 100 or len(isi) > 2000:
            flash("Nama maksimal 100 karakter dan pesan maksimal 2000 karakter.", "error")
        else:
            db = get_db()
            db.execute("INSERT INTO pesan(nama,email,isi) VALUES(?,?,?)", (nama, email, isi))
            db.commit()
            flash("Pesan terkirim. Terima kasih telah menghubungi kami.", "ok")
            return redirect(url_for("kontak"))
    return render_template("kontak.html")


def _daftar_anggota():
    return get_db().execute("SELECT id, nama, nim, peran FROM anggota_kelompok ORDER BY urutan, id").fetchall()


@app.route("/tentang")
def tentang():
    return render_template("tentang.html", k=dict(KELOMPOK, anggota=_daftar_anggota()))


@app.get("/api/anggota")
def api_anggota():
    return jsonify(kelompok=KELOMPOK, anggota=[dict(r) for r in _daftar_anggota()])


@app.get("/api/anggota/<int:aid>")
def api_anggota_detail(aid):
    r = get_db().execute("SELECT id, nama, nim, peran FROM anggota_kelompok WHERE id=?", (aid,)).fetchone()
    if not r:
        return jsonify(error="Anggota tidak ditemukan."), 404
    return jsonify(dict(r))


# ----------------------------------------------------------------- admin
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        row = get_db().execute("SELECT id, password_hash FROM admin WHERE username=?",
                               (request.form.get("user", ""),)).fetchone()
        if row and check_password_hash(row["password_hash"], request.form.get("pass", "")):
            session["admin_id"] = row["id"]
            tujuan = request.args.get("next", "")
            # Hanya boleh kembali ke halaman admin kita sendiri, bukan ke alamat situs lain.
            if not tujuan.startswith("/admin") or tujuan.startswith("//"):
                tujuan = url_for("admin_dashboard")
            return redirect(tujuan)
        flash("Username atau kata sandi salah.", "error")
    return render_template("admin/login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()
    s = db.execute("""SELECT COUNT(*) total, SUM(status='Tersedia') tersedia, SUM(status='Booking') booking,
        SUM(status='Terjual') terjual, COALESCE(SUM(CASE WHEN status!='Terjual' THEN harga END),0) nilai FROM mobil""").fetchone()
    per_merek = db.execute("SELECT merek, COUNT(*) n FROM mobil GROUP BY merek ORDER BY n DESC").fetchall()
    td = db.execute("SELECT COUNT(*) FROM test_drive WHERE status='Menunggu'").fetchone()[0]
    psn = db.execute("SELECT COUNT(*) FROM pesan").fetchone()[0]
    return render_template("admin/dashboard.html", s=s, per_merek=per_merek, td=td, psn=psn,
                           mobil=db.execute("SELECT * FROM mobil ORDER BY id DESC").fetchall())


def _form_mobil(f):
    # ValueError di sini ditangkap route dan pesannya ditampilkan ke admin.
    merek, model = f.get("merek", "").strip(), f.get("model", "").strip()
    if not merek or not model:
        raise ValueError("Merek dan model wajib diisi.")
    try:
        tahun, harga, km = int(f.get("tahun", "")), int(f.get("harga", "")), int(f.get("kilometer") or 0)
    except ValueError:
        raise ValueError("Tahun, harga, dan kilometer harus berupa angka.") from None
    if not 1990 <= tahun <= date.today().year + 1:
        raise ValueError(f"Tahun harus antara 1990 dan {date.today().year + 1}.")
    if harga <= 0 or km < 0:
        raise ValueError("Harga harus lebih dari 0 dan kilometer tidak boleh negatif.")
    if f.get("bahan_bakar", "Bensin") not in ("Bensin", "Hybrid", "Diesel", "Listrik"):
        raise ValueError("Bahan bakar tidak dikenal.")
    if f.get("status", "Tersedia") not in ("Tersedia", "Booking", "Terjual"):
        raise ValueError("Status mobil tidak dikenal.")
    warna = f.get("warna", "")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", warna):
        warna = "#222222"
    return (merek, model, tahun, harga, warna, f.get("warna_nama", ""),
            f.get("transmisi", ""), f.get("bahan_bakar", "Bensin"), km, f.get("mesin", ""),
            f.get("tenaga", ""), f.get("deskripsi", ""), f.get("status", "Tersedia"), 1 if f.get("unggulan") else 0)


@app.route("/admin/mobil/tambah", methods=["GET", "POST"])
@admin_required
def admin_tambah():
    if request.method == "POST":
        try:
            db = get_db()
            db.execute("""INSERT INTO mobil(merek,model,tahun,harga,warna,warna_nama,transmisi,bahan_bakar,
                kilometer,mesin,tenaga,deskripsi,status,unggulan) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", _form_mobil(request.form))
            db.commit()
            flash("Mobil berhasil ditambahkan.", "ok")
            return redirect(url_for("admin_dashboard"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("admin/form.html", m=None)


@app.route("/admin/mobil/<int:mid>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit(mid):
    db = get_db()
    m = db.execute("SELECT * FROM mobil WHERE id=?", (mid,)).fetchone() or abort(404)
    if request.method == "POST":
        try:
            db.execute("""UPDATE mobil SET merek=?,model=?,tahun=?,harga=?,warna=?,warna_nama=?,transmisi=?,
                bahan_bakar=?,kilometer=?,mesin=?,tenaga=?,deskripsi=?,status=?,unggulan=? WHERE id=?""",
                       _form_mobil(request.form) + (mid,))
            db.commit()
            flash("Perubahan disimpan.", "ok")
            return redirect(url_for("admin_dashboard"))
        except ValueError as e:
            flash(str(e), "error")
    return render_template("admin/form.html", m=m)


@app.post("/admin/mobil/<int:mid>/hapus")
@admin_required
def admin_hapus(mid):
    db = get_db()
    if db.execute("SELECT 1 FROM penjualan WHERE mobil_id=?", (mid,)).fetchone():
        flash("Mobil yang sudah terjual tidak bisa dihapus karena tercatat di riwayat penjualan.", "error")
        return redirect(url_for("admin_dashboard"))
    db.execute("DELETE FROM mobil WHERE id=?", (mid,))
    db.commit()
    flash("Mobil dihapus dari inventaris.", "ok")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/test-drive")
@admin_required
def admin_td():
    rows = get_db().execute("""SELECT t.*, m.merek, m.model FROM test_drive t
        LEFT JOIN mobil m ON m.id=t.mobil_id ORDER BY t.tanggal DESC, t.jam""").fetchall()
    return render_template("admin/test_drive.html", rows=rows)


@app.post("/admin/test-drive/<int:tid>")
@admin_required
def admin_td_status(tid):
    status = request.form.get("status")
    if status in ("Menunggu", "Dikonfirmasi", "Selesai", "Dibatalkan"):
        db = get_db()
        db.execute("UPDATE test_drive SET status=? WHERE id=?", (status, tid))
        db.commit()
    return redirect(url_for("admin_td"))


@app.route("/admin/pesan")
@admin_required
def admin_pesan():
    return render_template("admin/pesan.html", rows=get_db().execute("SELECT * FROM pesan ORDER BY id DESC").fetchall())


@app.route("/admin/penjualan")
@admin_required
def admin_penjualan():
    rows = get_db().execute("""SELECT p.*, m.merek, m.model, m.tahun, pl.nama AS pelanggan, pl.telepon,
            s.nama AS sales, k.tenor_tahun, k.cicilan_bulanan
        FROM penjualan p
        JOIN mobil m ON m.id = p.mobil_id
        JOIN pelanggan pl ON pl.id = p.pelanggan_id
        LEFT JOIN sales s ON s.id = p.sales_id
        LEFT JOIN kredit k ON k.penjualan_id = p.id
        ORDER BY p.tanggal DESC, p.id DESC""").fetchall()
    return render_template("admin/penjualan.html", rows=rows, total=sum(r["harga_jual"] for r in rows))


def hitung_kredit(harga, dp_persen, tenor_tahun, bunga_persen):
    # Rumusnya harus sama dengan simulasi kredit di static/js/app.js supaya angka di halaman publik dan di transaksi cocok.
    uang_muka = round(harga * dp_persen / 100)
    pokok = harga - uang_muka
    total_bunga = round(pokok * bunga_persen / 100 * tenor_tahun)
    return {"dp_persen": dp_persen, "uang_muka": uang_muka, "tenor_tahun": tenor_tahun,
            "bunga_persen": bunga_persen, "pokok": pokok, "total_bunga": total_bunga,
            "cicilan_bulanan": round((pokok + total_bunga) / (tenor_tahun * 12))}


def _baca_form_penjualan(f, db):
    m = db.execute("SELECT * FROM mobil WHERE id=?", (f.get("mobil_id", type=int),)).fetchone()
    if not m:
        return None, "Pilih mobil yang dijual."
    if m["status"] == "Terjual":
        return None, f"{m['merek']} {m['model']} sudah terjual."
    nama = f.get("nama", "").strip()
    telepon = "".join(c for c in f.get("telepon", "") if c.isdigit())
    if not nama or len(telepon) < 8:
        return None, "Nama pelanggan dan nomor telepon (min. 8 digit) wajib diisi."
    try:
        tanggal = datetime.strptime(f.get("tanggal", ""), "%Y-%m-%d").date()
    except ValueError:
        return None, "Tanggal penjualan tidak valid."
    if tanggal > date.today():
        return None, "Tanggal penjualan tidak boleh setelah hari ini."
    sales_id = f.get("sales_id", type=int)
    if sales_id and not db.execute("SELECT 1 FROM sales WHERE id=?", (sales_id,)).fetchone():
        return None, "Sales tidak ditemukan."
    harga = f.get("harga_jual", type=int) or m["harga"]
    if harga <= 0:
        return None, "Harga jual harus lebih dari 0."
    metode = f.get("metode")
    if metode not in ("Tunai", "Kredit"):
        return None, "Pilih metode pembayaran Tunai atau Kredit."
    kredit = None
    if metode == "Kredit":
        dp = f.get("dp_persen", type=float)
        tenor = f.get("tenor_tahun", type=int)
        bunga = f.get("bunga_persen", type=float)
        if dp is None or not 10 <= dp <= 70:
            return None, "Uang muka kredit harus 10 sampai 70 persen."
        if tenor is None or not 1 <= tenor <= 7:
            return None, "Tenor kredit harus 1 sampai 7 tahun."
        if bunga is None or not 1 <= bunga <= 12:
            return None, "Bunga flat harus 1 sampai 12 persen per tahun."
        kredit = hitung_kredit(harga, dp, tenor, bunga)
    return {"mobil": m, "nama": nama, "telepon": telepon, "alamat": f.get("alamat", "").strip(),
            "tanggal": tanggal.isoformat(), "sales_id": sales_id or None, "harga": harga,
            "metode": metode, "kredit": kredit}, None


def _id_pelanggan(db, nama, telepon, alamat):
    # Nomor telepon jadi penanda pelanggan lama, jadi pembeli yang sama tidak tercatat dua kali.
    row = db.execute("SELECT id FROM pelanggan WHERE telepon=?", (telepon,)).fetchone()
    if row:
        return row["id"]
    return db.execute("INSERT INTO pelanggan(nama, telepon, alamat) VALUES(?,?,?)",
                      (nama, telepon, alamat)).lastrowid


@app.route("/admin/penjualan/tambah", methods=["GET", "POST"])
@admin_required
def admin_penjualan_tambah():
    db = get_db()
    if request.method == "POST":
        d, err = _baca_form_penjualan(request.form, db)
        if not err:
            try:
                # Semua perubahan di blok ini tersimpan bersama, atau dibatalkan semua kalau ada yang gagal.
                with db:
                    pid = _id_pelanggan(db, d["nama"], d["telepon"], d["alamat"])
                    jual_id = db.execute("""INSERT INTO penjualan(tanggal, pelanggan_id, mobil_id, sales_id, metode, harga_jual)
                        VALUES(?,?,?,?,?,?)""", (d["tanggal"], pid, d["mobil"]["id"], d["sales_id"], d["metode"], d["harga"])).lastrowid
                    if d["kredit"]:
                        k = d["kredit"]
                        db.execute("""INSERT INTO kredit(penjualan_id, dp_persen, uang_muka, tenor_tahun, bunga_persen,
                            pokok, total_bunga, cicilan_bulanan) VALUES(?,?,?,?,?,?,?,?)""",
                                   (jual_id, k["dp_persen"], k["uang_muka"], k["tenor_tahun"], k["bunga_persen"],
                                    k["pokok"], k["total_bunga"], k["cicilan_bulanan"]))
                    db.execute("UPDATE mobil SET status='Terjual', unggulan=0 WHERE id=?", (d["mobil"]["id"],))
                flash(f"Penjualan {d['mobil']['merek']} {d['mobil']['model']} tercatat. Status mobil sekarang Terjual.", "ok")
                return redirect(url_for("admin_penjualan"))
            except sqlite3.IntegrityError:
                err = "Mobil ini sudah tercatat terjual."
        flash(err, "error")
    mobil = db.execute("SELECT id, merek, model, tahun, harga FROM mobil WHERE status!='Terjual' ORDER BY merek, model").fetchall()
    sales = db.execute("SELECT id, nama FROM sales ORDER BY nama").fetchall()
    return render_template("admin/penjualan_form.html", mobil=mobil, sales=sales, f=request.form,
                           pilih=request.form.get("mobil_id", type=int) or request.args.get("mobil", type=int),
                           hari_ini=date.today().isoformat())


@app.route("/admin/penjualan/<int:jid>")
@admin_required
def admin_penjualan_detail(jid):
    db = get_db()
    p = db.execute("""SELECT p.*, m.merek, m.model, m.tahun, m.harga AS harga_katalog,
            pl.nama AS pelanggan, pl.telepon, pl.alamat, s.nama AS sales, s.telepon AS telepon_sales
        FROM penjualan p
        JOIN mobil m ON m.id = p.mobil_id
        JOIN pelanggan pl ON pl.id = p.pelanggan_id
        LEFT JOIN sales s ON s.id = p.sales_id
        WHERE p.id=?""", (jid,)).fetchone() or abort(404)
    k = db.execute("SELECT * FROM kredit WHERE penjualan_id=?", (jid,)).fetchone()
    return render_template("admin/penjualan_detail.html", p=p, k=k)


# ------------------------------------------------------------- laporan PDF
GOLD, INK = colors.HexColor("#b08d4a"), colors.HexColor("#0f1d19")


def buat_pdf(judul, subjudul, header, baris, ringkasan, lebar, landscape_mode=True):
    buf = io.BytesIO()
    ukuran = landscape(A4) if landscape_mode else A4
    doc = SimpleDocTemplate(buf, pagesize=ukuran, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.7 * cm, title=judul, author="AURUM MOTORS")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontName="Times-Bold", fontSize=22, textColor=INK, alignment=0, spaceAfter=2)
    sub = ParagraphStyle("sub", parent=ss["Normal"], fontSize=9.5, textColor=colors.HexColor("#6b6f6c"))
    cell = ParagraphStyle("cell", parent=ss["Normal"], fontSize=8.5, leading=11)
    el = [Paragraph("AURUM MOTORS", ParagraphStyle("b", parent=sub, textColor=GOLD, fontName="Helvetica-Bold", fontSize=9)),
          Paragraph(judul, h1), Paragraph(subjudul, sub), Spacer(1, 10)]
    ring = Table([[Paragraph(f"<font size=8 color='#6b6f6c'>{k}</font><br/><b><font size=12>{v}</font></b>", ss["Normal"])
                   for k, v in ringkasan]], colWidths=[(ukuran[0] - 3 * cm) / max(len(ringkasan), 1)] * len(ringkasan))
    ring.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, GOLD), ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d9cfb8")),
                              ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                              ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#faf6ec"))]))
    el += [ring, Spacer(1, 12)]
    data = [header] + [[Paragraph(str(c), cell) for c in r] for r in baris] if baris else [header, ["Belum ada data."] + [""] * (len(header) - 1)]
    t = Table(data, colWidths=[w * cm for w in lebar], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), INK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#e6d3a3")),
                           ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f2e8")]),
                           ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#d9cfb8")),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    el.append(t)

    def footer(c, d):
        c.saveState()
        c.setFont("Helvetica", 8); c.setFillColor(colors.HexColor("#6b6f6c"))
        c.drawString(1.5 * cm, 0.9 * cm, f"AURUM MOTORS  |  Dicetak {datetime.now():%d %b %Y %H:%M}")
        c.drawRightString(ukuran[0] - 1.5 * cm, 0.9 * cm, f"Halaman {d.page}")
        c.setStrokeColor(GOLD); c.line(1.5 * cm, 1.3 * cm, ukuran[0] - 1.5 * cm, 1.3 * cm)
        c.restoreState()
    doc.build(el, onFirstPage=footer, onLaterPages=footer)
    buf.seek(0)
    return buf


@app.route("/admin/laporan/inventaris.pdf")
@admin_required
def laporan_inventaris():
    status = request.args.get("status", "")
    sql, p = "SELECT * FROM mobil", []
    if status in ("Tersedia", "Booking", "Terjual"):
        sql += " WHERE status=?"; p.append(status)
    rows = get_db().execute(sql + " ORDER BY merek, model", p).fetchall()
    total = sum(r["harga"] for r in rows)
    baris = [[i, f"{r['merek']} {r['model']}", r["tahun"], r["warna_nama"], r["transmisi"], r["bahan_bakar"],
              f"{r['kilometer']:,} km".replace(",", "."), rupiah(r["harga"]), r["status"]] for i, r in enumerate(rows, 1)]
    pdf = buat_pdf("Laporan Inventaris Kendaraan", f"Filter status: {status or 'Semua'}",
                   ["No", "Kendaraan", "Tahun", "Warna", "Transmisi", "BBM", "Kilometer", "Harga", "Status"], baris,
                   [("Jumlah unit", len(rows)), ("Total nilai stok", rupiah(total)),
                    ("Rata-rata harga", rupiah(total // len(rows)) if rows else "-")],
                   [1, 5.6, 1.6, 3.2, 3.6, 2, 2.4, 4, 2.3])
    return send_file(pdf, mimetype="application/pdf", download_name=f"laporan-inventaris-{date.today()}.pdf")


@app.route("/admin/laporan/test-drive.pdf")
@admin_required
def laporan_td():
    rows = get_db().execute("""SELECT t.*, m.merek, m.model FROM test_drive t
        LEFT JOIN mobil m ON m.id=t.mobil_id ORDER BY t.tanggal DESC""").fetchall()
    baris = [[i, r["nama"], r["telepon"], f"{r['merek'] or '-'} {r['model'] or ''}", r["tanggal"], r["jam"], r["status"]]
             for i, r in enumerate(rows, 1)]
    selesai = sum(1 for r in rows if r["status"] == "Selesai")
    pdf = buat_pdf("Laporan Jadwal Test Drive", "Rekap seluruh permintaan test drive pelanggan",
                   ["No", "Nama pelanggan", "Telepon", "Kendaraan", "Tanggal", "Jam", "Status"], baris,
                   [("Total permintaan", len(rows)), ("Selesai", selesai),
                    ("Menunggu", sum(1 for r in rows if r["status"] == "Menunggu"))],
                   [1, 5, 3.5, 6, 3, 2, 3.5])
    return send_file(pdf, mimetype="application/pdf", download_name=f"laporan-test-drive-{date.today()}.pdf")


@app.errorhandler(404)
def nf(_):
    if request.path.startswith("/api/"):
        return jsonify(error="Alamat tidak ditemukan."), 404
    return render_template("404.html"), 404


@app.errorhandler(400)
def permintaan_salah(_):
    pesan = "Formulir kedaluwarsa atau tidak valid. Muat ulang halaman lalu coba lagi."
    if request.path.startswith("/api/") or request.headers.get("X-CSRF-Token") is not None:
        return jsonify(error=pesan), 400
    return render_template("galat.html", judul="Permintaan tidak valid", pesan=pesan), 400


@app.errorhandler(500)
def galat_server(_):
    # Detail error hanya masuk log server, pengunjung cukup melihat pesan umum.
    pesan = "Terjadi kesalahan di server. Silakan coba lagi beberapa saat lagi."
    if request.path.startswith("/api/"):
        return jsonify(error=pesan), 500
    return render_template("galat.html", judul="Terjadi kesalahan", pesan=pesan), 500


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=int(os.environ.get("PORT", 8080)))
