import pytest


@pytest.fixture(autouse=True)
def gercek_kayda_yazma(monkeypatch):
    """Testler logs\ altındaki gerçek kayıt dosyasına yazmasın."""
    from jarvis import kayitci
    monkeypatch.setattr(kayitci, "yaz", lambda kim, metin: None)
