import json
import threading

from jarvis.arayuz.pencere import Arayuz


class SahtePencere:
    def __init__(self): self.js = []
    def evaluate_js(self, kod): self.js.append(kod)


def test_olay_json_kacisi():
    kod = Arayuz._olay_js("mesaj", {"metin": "a'b\"c</script>\nğ"})
    assert kod.startswith("window.hud && hud(") and kod.endswith(")")
    veri = json.loads(kod[len("window.hud && hud("):-1])
    assert veri == {"tur": "mesaj", "metin": "a'b\"c</script>\nğ"}


def test_yazilan_komut_kuyruga_girer():
    a = Arayuz(SahtePencere())
    a.api.yaz("  not defteri aç ")
    a.api.yaz("   ")
    assert a.kuyruk.get_nowait() == "not defteri aç"
    assert a.kuyruk.empty()


def test_onay_dugmesi_cevabi_doner():
    a = Arayuz(SahtePencere())
    a.bagla(konusmaci=type("K", (), {"konus": lambda s, m: None})(),
            dinleyici=type("D", (), {"komut_al": lambda s, zaman_asimi=6.0: __import__("time").sleep(0.3) or ""})())
    threading.Timer(0.1, lambda: a.api.onay(True)).start()
    assert a.onay_sor("Silinsin mi?") is True
    assert any('"onay"' in k for k in a.pencere.js)


def test_onay_sesli_cevap():
    a = Arayuz(SahtePencere())
    a.bagla(konusmaci=type("K", (), {"konus": lambda s, m: None})(),
            dinleyici=type("D", (), {"komut_al": lambda s, zaman_asimi=6.0: "hayır"})())
    assert a.onay_sor("Gönderilsin mi?") is False


class GorunurPencere(SahtePencere):
    def __init__(self):
        super().__init__()
        self.gosterim, self.gizleme = 0, 0
    def show(self): self.gosterim += 1
    def hide(self): self.gizleme += 1


def test_uyaninca_acilir_is_bitince_gizlenir():
    import time
    p = GorunurPencere()
    a = Arayuz(p, gizleme_suresi=0.1)
    a.goster(oto=True)
    assert p.gosterim == 1
    a.durum("bekliyor")
    time.sleep(0.3)
    assert p.gizleme == 1


def test_goster_on_top_ozelligine_dokunmaz():
    # on_top ayarı UI dışı thread'den GIL tutarak WinForms'a yazar -> kilitlenme (18:05 py-spy dökümü)
    class OnTopYasak(GorunurPencere):
        def restore(self): pass
        def __setattr__(self, ad, deger):
            if ad == "on_top":
                self.__dict__["on_top_yazildi"] = True
            super().__setattr__(ad, deger)
    p = OnTopYasak()
    Arayuz(p).goster(oto=True)
    assert p.gosterim == 1
    assert "on_top_yazildi" not in p.__dict__


def test_elle_acilan_pencere_kendiliginden_gizlenmez():
    import time
    p = GorunurPencere()
    a = Arayuz(p, gizleme_suresi=0.1)
    a.goster(oto=False)
    a.durum("bekliyor")
    time.sleep(0.3)
    assert p.gizleme == 0


def test_yeni_is_gelince_gizleme_iptal():
    import time
    p = GorunurPencere()
    a = Arayuz(p, gizleme_suresi=0.2)
    a.goster(oto=True)
    a.durum("bekliyor")
    a.durum("dinliyor")
    time.sleep(0.35)
    assert p.gizleme == 0


def test_kapatma_dugmesi_gizler_cikmaz():
    p = GorunurPencere()
    a = Arayuz(p)
    assert a.kapaniyor() is False
    assert p.gizleme == 1
    a.cikis_istendi = True
    assert a.kapaniyor() is True
