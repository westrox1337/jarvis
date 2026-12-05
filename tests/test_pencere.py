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
