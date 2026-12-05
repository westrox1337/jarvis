from jarvis.araclar import arama


class SahteDDGS:
    def text(self, sorgu, region, max_results):
        return [{"title": "Başlık A", "body": "özet a", "href": "https://a.com"}]

    def news(self, sorgu, region, max_results):
        return [{"title": "Haber B", "body": "özet b", "url": "https://b.com", "date": "2026-12-04T07:12:00+00:00"}]


def test_google_ara_sonuclari_birlestirir(monkeypatch):
    monkeypatch.setattr(arama, "DDGS", SahteDDGS)
    s = arama.google_ara("dolar")
    assert "Başlık A" in s and "özet a" in s and "Haber B" in s


def test_google_ara_hata_cokmez(monkeypatch):
    class Bozuk:
        def text(self, *a, **k): raise RuntimeError("ağ yok")
        def news(self, *a, **k): raise RuntimeError("ağ yok")
    monkeypatch.setattr(arama, "DDGS", Bozuk)
    assert "yapılamadı" in arama.google_ara("x")
