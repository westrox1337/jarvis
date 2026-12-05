from jarvis import ayarlar, dongu
from jarvis.dinle import Dinleyici


class SahteBeyin:
    def __init__(self): self.sorular = []
    def sor(self, m): self.sorular.append(m); return "tamam"


class SahteKonusmaci:
    def __init__(self): self.soylenen = []
    def konus(self, m): self.soylenen.append(m)


def test_bos_metin_yoksayilir():
    b, k = SahteBeyin(), SahteKonusmaci()
    dongu.isle("", b, k)
    dongu.isle("   ", b, k)
    assert b.sorular == [] and k.soylenen == []


def test_metin_beyne_gider_cevap_soylenir():
    b, k = SahteBeyin(), SahteKonusmaci()
    dongu.isle("not defteri aç", b, k)
    assert b.sorular == ["not defteri aç"] and k.soylenen == ["tamam"]


def test_evet_hayir_sor(monkeypatch):
    d = Dinleyici(ayarlar.yukle(), kisayol_kur=False)
    monkeypatch.setattr(d, "komut_al", lambda zaman_asimi=6.0: "evet gönder")
    assert d.evet_hayir_sor() is True
    monkeypatch.setattr(d, "komut_al", lambda zaman_asimi=6.0: "")
    assert d.evet_hayir_sor() is False


def test_sessizlik_esigi():
    from jarvis.dinle import _esik
    assert _esik([100, 120, 80]) >= 300
    assert _esik([1000, 1000]) == 3000


class _SahteAkis:
    def __init__(self, *a, **k): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def read(self, n):
        import numpy as np
        return np.zeros((n, 1), dtype=np.int16), False


def test_uyanma_kesme_ile_doner(monkeypatch):
    import jarvis.dinle as dn
    monkeypatch.setattr(dn.sd, "InputStream", _SahteAkis)
    d = Dinleyici(ayarlar.yukle(), kisayol_kur=False)
    d._model = type("M", (), {"reset": lambda s: None, "predict": lambda s, b: {"hey_jarvis": 0.0}})()
    sayac = {"n": 0}
    def kesme():
        sayac["n"] += 1
        return sayac["n"] > 3
    assert d.uyanmayi_bekle(kesme=kesme) == "kesme"


def test_uyanma_kelimesi_ile_doner(monkeypatch):
    import jarvis.dinle as dn
    monkeypatch.setattr(dn.sd, "InputStream", _SahteAkis)
    d = Dinleyici(ayarlar.yukle(), kisayol_kur=False)
    d._model = type("M", (), {"reset": lambda s: None, "predict": lambda s, b: {"hey_jarvis": 0.9}})()
    assert d.uyanmayi_bekle() == "uyandi"


def test_uyandirma_esigi_ayardan_gelir(monkeypatch):
    import jarvis.dinle as dn
    monkeypatch.setattr(dn.sd, "InputStream", _SahteAkis)
    a = ayarlar.yukle()
    a.uyandirma_esigi = 0.2
    d = Dinleyici(a, kisayol_kur=False)
    d._model = type("M", (), {"reset": lambda s: None, "predict": lambda s, b: {"hey_jarvis": 0.3}})()
    assert d.uyanmayi_bekle() == "uyandi"


def test_ayarlar_uyandirma_esigi_varsayilan():
    assert 0 < ayarlar.yukle().uyandirma_esigi <= 0.5


def test_uyandirma_kelimesi_komuttan_ayiklanir():
    assert dongu.uyandirma_ayikla("Hey Jarvis not defterini aç") == "not defterini aç"
    assert dongu.uyandirma_ayikla("hey jarvis") == ""
    assert dongu.uyandirma_ayikla("Jarvis, saat kaç") == "saat kaç"
    assert dongu.uyandirma_ayikla("hey carvis") == ""
    assert dongu.uyandirma_ayikla("Spotify'ı aç") == "Spotify'ı aç"
