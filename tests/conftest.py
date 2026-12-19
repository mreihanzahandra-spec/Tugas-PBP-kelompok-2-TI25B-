import pytest

import app as aplikasi


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Tes memakai database sementara supaya showroom.db milikmu tidak ikut berubah.
    monkeypatch.setattr(aplikasi, "DB_PATH", str(tmp_path / "tes.db"))
    aplikasi.init_db()
    aplikasi.app.config["TESTING"] = True
    with aplikasi.app.test_client() as c:
        yield c


@pytest.fixture
def admin(client):
    client.post("/admin/login", data={"user": aplikasi.ADMIN_USER, "pass": "admin123"})
    return client


@pytest.fixture
def db(client):
    import sqlite3
    con = sqlite3.connect(aplikasi.DB_PATH)
    con.row_factory = sqlite3.Row
    yield con
    con.close()
