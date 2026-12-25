import os
import sqlite3

import pytest
from flask.testing import FlaskClient

# Tes mengimpor app seperti server, jadi rahasianya harus terisi sebelum import.
os.environ["SECRET_KEY"] = "kunci-rahasia-khusus-tes"
os.environ["ADMIN_PASS"] = "kata-sandi-tes-123"

import app as aplikasi  # noqa: E402

TOKEN_TES = "token-csrf-tes"


class KlienBerToken(FlaskClient):
    # Browser asli mendapat token dari formulir; di tes token dititipkan otomatis ke setiap POST.
    def post(self, *args, **kwargs):
        kwargs.setdefault("data", {}).setdefault("csrf_token", TOKEN_TES)
        return super().post(*args, **kwargs)


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Tes memakai database sementara supaya showroom.db milikmu tidak ikut berubah.
    monkeypatch.setattr(aplikasi, "DB_PATH", str(tmp_path / "tes.db"))
    aplikasi.init_db()
    aplikasi.app.config["TESTING"] = True
    monkeypatch.setattr(aplikasi.app, "test_client_class", KlienBerToken)
    with aplikasi.app.test_client() as c:
        with c.session_transaction() as s:
            s["csrf"] = TOKEN_TES
        yield c


@pytest.fixture
def admin(client):
    client.post("/admin/login", data={"user": aplikasi.ADMIN_USER, "pass": os.environ["ADMIN_PASS"]})
    return client


@pytest.fixture
def db(client):
    con = sqlite3.connect(aplikasi.DB_PATH)
    con.row_factory = sqlite3.Row
    yield con
    con.close()
