import numpy as np

from jarvis import ayarlar
from jarvis.konus import Konusmaci


class HataVeren:
    def __init__(self, hata):
        self.hata = hata
        self.cagri = 0

    def __call__(self, metin):
        self.cagri += 1
        raise self.hata


def _konusmaci(monkeypatch, gemini):
    k = Konusmaci(ayarlar.yukle(), istemci=object())
    edge_cagri = []
    monkeypatch.setattr(k, "_gemini_sentezle", gemini)
    monkeypatch.setattr(k, "_edge_sentezle", lambda m: (edge_cagri.append(m), (np.zeros(10, dtype=np.float32), 24000))[1])
    return k, edge_cagri


def test_gemini_hata_edge_yedek(monkeypatch):
    k, edge = _konusmaci(monkeypatch, HataVeren(RuntimeError("ağ")))
    ses, oran = k.sentezle("merhaba")
    assert edge == ["merhaba"]
    assert oran == 24000


def test_429_gunluk_limit_gun_boyu_edge(monkeypatch):
    g = HataVeren(RuntimeError("429 RESOURCE_EXHAUSTED quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier"))
    k, edge = _konusmaci(monkeypatch, g)
    k.sentezle("bir")
    k.sentezle("iki")
    assert g.cagri == 1
    assert edge == ["bir", "iki"]
    assert k._gemini_kapali_bitis.date() > __import__("datetime").date.today()


def test_429_dakikalik_limit_bekleme_suresi_kadar(monkeypatch):
    import datetime as dt
    g = HataVeren(RuntimeError("429 RESOURCE_EXHAUSTED PerMinute Please retry in 41.5s."))
    k, edge = _konusmaci(monkeypatch, g)
    k.sentezle("bir")
    k.sentezle("iki")
    assert g.cagri == 1
    kalan = (k._gemini_kapali_bitis - dt.datetime.now()).total_seconds()
    assert 35 < kalan <= 43


def test_wav_ve_pcm_cozme():
    import io, wave
    pcm = (np.arange(100, dtype=np.int16)).tobytes()
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    ses, oran = Konusmaci._coz(b.getvalue(), "audio/wav")
    assert oran == 24000 and len(ses) == 100
    ses, oran = Konusmaci._coz(pcm, "audio/L16;codec=pcm;rate=24000")
    assert oran == 24000 and len(ses) == 100


def test_edge_calisan_event_loop_icinde_de_sentezler(monkeypatch):
    # Playwright sync API worker thread'de event loop bırakıyor; asyncio.run orada patlıyordu (18:12 kaydı)
    import asyncio
    import types
    import edge_tts
    import miniaudio

    class SahteIletisim:
        def __init__(self, *a, **k): pass
        async def stream(self):
            yield {"type": "audio", "data": b"mp3"}

    monkeypatch.setattr(edge_tts, "Communicate", SahteIletisim)
    monkeypatch.setattr(miniaudio, "decode", lambda b, **k: types.SimpleNamespace(samples=np.zeros(4, dtype=np.int16)))
    k = Konusmaci(ayarlar.yukle(), istemci=object())

    async def loop_icinde():
        return k._edge_sentezle("merhaba")

    ses, oran = asyncio.run(loop_icinde())
    assert oran == 24000 and len(ses) == 4


def test_edge_gecici_kopmada_tekrar_dener(monkeypatch):
    # 18:35 kaydı: ConnectionClosedBeforeAudio (1006) komutu düşürüyordu
    import time
    import types
    import edge_tts
    import miniaudio

    deneme = []

    class Iletisim:
        def __init__(self, *a, **k): pass
        async def stream(self):
            deneme.append(1)
            if len(deneme) < 3:
                raise RuntimeError("1006 closed before audio")
            yield {"type": "audio", "data": b"mp3"}

    monkeypatch.setattr(edge_tts, "Communicate", Iletisim)
    monkeypatch.setattr(miniaudio, "decode", lambda b, **k: types.SimpleNamespace(samples=np.zeros(4, dtype=np.int16)))
    monkeypatch.setattr(time, "sleep", lambda s: None)
    ses, oran = Konusmaci(ayarlar.yukle(), istemci=object())._edge_sentezle("merhaba")
    assert len(deneme) == 3 and len(ses) == 4


def test_ses_tamamen_cikmazsa_konus_hata_firlatmaz(monkeypatch):
    # onay sorusu sırasında TTS düşerse onay sessizce iptal oluyordu
    k = Konusmaci(ayarlar.yukle(), istemci=object())
    monkeypatch.setattr(k, "sentezle", HataVeren(RuntimeError("servis yok")))
    k.konus("merhaba")  # hata yükselmemeli
