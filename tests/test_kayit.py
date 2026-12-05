import subprocess

import pytest

from jarvis import guvenlik
from jarvis.araclar import kayit

ANAHTAR = r"HKCU\Software\JarvisTest"


@pytest.fixture(autouse=True)
def temizle(tmp_path, monkeypatch):
    monkeypatch.setattr(kayit, "YEDEK_KLASORU", tmp_path)
    yield
    subprocess.run(["reg", "delete", ANAHTAR, "/f"], capture_output=True)


def test_yaz_oku(monkeypatch):
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: True)
    kayit.kayit_yaz(ANAHTAR, "Deger", "merhaba")
    assert "merhaba" in kayit.kayit_oku(ANAHTAR, "Deger")


def test_yaz_once_yedek_alir(monkeypatch, tmp_path):
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: True)
    kayit.kayit_yaz(ANAHTAR, "Deger", "bir")
    kayit.kayit_yaz(ANAHTAR, "Deger", "iki")
    yedekler = list(tmp_path.glob("*.reg"))
    assert len(yedekler) >= 1
    assert "bir" in yedekler[-1].read_text(encoding="utf-16")


def test_onaysiz_yazmaz(monkeypatch):
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: False)
    sonuc = kayit.kayit_yaz(ANAHTAR, "Deger", "x")
    assert "İptal" in sonuc
    r = subprocess.run(["reg", "query", ANAHTAR], capture_output=True)
    assert r.returncode != 0


def test_dword(monkeypatch):
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: True)
    kayit.kayit_yaz(ANAHTAR, "Sayi", "5", "REG_DWORD")
    assert "0x5" in kayit.kayit_oku(ANAHTAR, "Sayi")
