from types import SimpleNamespace

from jarvis import ayarlar
from jarvis.beyin import Beyin


def _yanit(metin):
    icerik = SimpleNamespace(role="model", parts=[SimpleNamespace(text=metin)])
    return SimpleNamespace(text=metin, automatic_function_calling_history=[],
                           candidates=[SimpleNamespace(content=icerik)])


class SahteIstemci:
    def __init__(self, davranislar):
        self.davranislar = list(davranislar)
        self.modeller = []
        self.icerikler = []
        self.models = self

    def generate_content(self, model, contents, config):
        self.modeller.append(model)
        self.icerikler.append(list(contents))
        d = self.davranislar.pop(0)
        if isinstance(d, Exception):
            raise d
        return _yanit(d)


def _beyin(davranislar):
    ist = SahteIstemci(davranislar)
    return Beyin(ayarlar.yukle(), araclar=[], istemci=ist), ist


def test_429_yedek_modele_gecer():
    b, ist = _beyin([RuntimeError("429 RESOURCE_EXHAUSTED retry in 30s"), "tamam"])
    assert b.sor("not defteri aç") == "tamam"
    a = ayarlar.yukle()
    assert ist.modeller == [a.ana_model, a.yedek_model]


def test_429_sonrasi_ana_model_bekletilir():
    b, ist = _beyin([RuntimeError("429 retry in 30s"), "bir", "iki"])
    b.sor("x"); b.sor("y")
    a = ayarlar.yukle()
    assert ist.modeller == [a.ana_model, a.yedek_model, a.yedek_model]


def test_ag_hatasi_cokmez():
    b, _ = _beyin([ConnectionError("bağlantı yok")])
    assert "İnternet" in b.sor("merhaba")


def test_iki_429_limit_mesaji():
    b, _ = _beyin([RuntimeError("429 retry in 5s"), RuntimeError("429 retry in 5s")])
    assert "limit" in b.sor("merhaba")


def test_gecmis_korunur():
    b, ist = _beyin(["ilk", "ikinci"])
    b.sor("birinci soru")
    b.sor("ikinci soru")
    metinler = str(ist.icerikler[1])
    assert "birinci soru" in metinler and "ilk" in metinler


def test_503_504_yedek_modele_gecer():
    b, ist = _beyin([RuntimeError("503 UNAVAILABLE high demand"), "tamam"])
    assert b.sor("x") == "tamam"
    b2, _ = _beyin([RuntimeError("504 DEADLINE_EXCEEDED"), "olur"])
    assert b2.sor("x") == "olur"
