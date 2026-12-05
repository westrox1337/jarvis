from pathlib import Path

import pytest

from jarvis import guvenlik
from jarvis.araclar import dosya


@pytest.fixture
def cop(monkeypatch):
    silinenler = []
    monkeypatch.setattr(dosya, "send2trash", lambda p: silinenler.append(str(p)))
    return silinenler


def test_sil_onaysiz_silmez(tmp_path, cop, monkeypatch):
    f = tmp_path / "a.txt"; f.write_text("x")
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: False)
    sonuc = dosya.dosya_sil(str(f))
    assert cop == []
    assert "İptal" in sonuc


def test_sil_onayla_geri_donusume(tmp_path, cop, monkeypatch):
    f = tmp_path / "a.txt"; f.write_text("x")
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: True)
    dosya.dosya_sil(str(f))
    assert cop == [str(f.resolve())]


def test_sil_korunan_engel(cop, monkeypatch):
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: True)
    sonuc = dosya.dosya_sil(r"C:\Users\ozdem\jarvis\config.yaml")
    assert cop == []
    assert "Engellendi" in sonuc


def test_yaz_korunanda_var_olan_dosya_engel():
    sonuc = dosya.dosya_yaz(r"C:\Users\ozdem\jarvis\config.yaml", "bozuk")
    assert "Engellendi" in sonuc
    assert "bozuk" not in Path(r"C:\Users\ozdem\jarvis\config.yaml").read_text(encoding="utf-8")


def test_yaz_ve_oku(tmp_path):
    f = tmp_path / "b.txt"
    dosya.dosya_yaz(str(f), "merhaba ığüşöç")
    assert "merhaba ığüşöç" in dosya.dosya_oku(str(f))


def test_tasi_korunan_kaynak_engel(tmp_path):
    sonuc = dosya.dosya_tasi(r"C:\Users\ozdem\jarvis\config.yaml", str(tmp_path / "c.yaml"))
    assert "Engellendi" in sonuc
    assert Path(r"C:\Users\ozdem\jarvis\config.yaml").exists()


def test_listele(tmp_path):
    (tmp_path / "x.txt").write_text("1")
    assert "x.txt" in dosya.dosya_listele(str(tmp_path))
