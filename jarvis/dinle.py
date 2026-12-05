"""Dinleme: 'Hey Jarvis' uyandırma kelimesi / kısayol, kayıt ve Türkçe konuşmayı yazıya çevirme."""
import sys
import threading
import time
from typing import Callable

import numpy as np
import sounddevice as sd
import speech_recognition as sr

from jarvis import guvenlik
from jarvis.ayarlar import Ayarlar

ORAN = 16000
BLOK = 1280  # 80 ms


def _esik(gurultu_rms: list[float]) -> float:
    """Ortam gürültüsüne göre konuşma eşiği (en az 300)."""
    return max(300.0, float(np.mean(gurultu_rms)) * 3) if gurultu_rms else 300.0


class Dinleyici:
    def __init__(self, ayarlar: Ayarlar, seviye_fn: Callable[[float], None] | None = None, kisayol_kur: bool = True):
        self.a = ayarlar
        self.seviye_fn = seviye_fn
        self._tetik = threading.Event()
        self._model = None
        if kisayol_kur:
            try:
                import keyboard
                keyboard.add_hotkey(ayarlar.kisayol, self.tetikle)
            except Exception as e:
                print(f"[dinle] kısayol kurulamadı: {e}", file=sys.stderr)

    def tetikle(self) -> None:
        """Kısayol veya arayüz düğmesi: uyandırma kelimesini beklemeden dinlemeye başla."""
        self._tetik.set()

    def _uyandirma_modeli(self):
        if self._model is None:
            from openwakeword.model import Model
            self._model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        return self._model

    def _seviye(self, blok: np.ndarray) -> float:
        rms = float(np.sqrt(np.mean(blok.astype(np.float32) ** 2)))
        if self.seviye_fn:
            self.seviye_fn(min(1.0, rms / 4000))
        return rms

    def uyanmayi_bekle(self, kesme: Callable[[], bool] | None = None) -> str:
        """'uyandi' (kelime/kısayol/düğme) ya da 'kesme' (kesme() True döndü, ör. yazılı komut geldi) döner."""
        model = self._uyandirma_modeli()
        model.reset()
        esik = getattr(self.a, "uyandirma_esigi", 0.5)
        en_yuksek, tepe, son_kayit = 0.0, 0, time.time()
        with sd.InputStream(samplerate=ORAN, channels=1, dtype="int16", blocksize=BLOK) as akis:
            while True:
                if self._tetik.is_set():
                    self._tetik.clear()
                    return "uyandi"
                if kesme is not None and kesme():
                    return "kesme"
                blok, _ = akis.read(BLOK)
                blok = blok[:, 0]
                skor = float(model.predict(blok).get("hey_jarvis", 0.0))
                en_yuksek, tepe = max(en_yuksek, skor), max(tepe, int(np.abs(blok).max()))
                if time.time() - son_kayit >= 1.0:  # tanı: belirgin skorları kaydet
                    if en_yuksek >= 0.05:
                        print(f"[uyandirma] skor={en_yuksek:.2f} esik={esik} ses_tepe={tepe}", file=sys.stderr, flush=True)
                    en_yuksek, tepe, son_kayit = 0.0, 0, time.time()
                if skor >= esik:
                    model.reset()
                    return "uyandi"

    def komut_al(self, zaman_asimi: float = 8.0) -> str:
        """Konuşmayı kaydeder (1.2 sn sessizlikte durur) ve Türkçe yazıya çevirir. Anlaşılmazsa ''."""
        parcalar: list[np.ndarray] = []
        gurultu: list[float] = []
        basladi = False
        sessiz_sure = 0.0
        bas = time.time()
        blok_sure = BLOK / ORAN
        with sd.InputStream(samplerate=ORAN, channels=1, dtype="int16", blocksize=BLOK) as akis:
            while time.time() - bas < zaman_asimi:
                blok, _ = akis.read(BLOK)
                blok = blok[:, 0].copy()
                rms = self._seviye(blok)
                if len(gurultu) < 4:  # ilk 0.3 sn ortam gürültüsü
                    gurultu.append(rms)
                    parcalar.append(blok)
                    continue
                parcalar.append(blok)
                if rms > _esik(gurultu):
                    basladi, sessiz_sure = True, 0.0
                elif basladi:
                    sessiz_sure += blok_sure
                    if sessiz_sure >= 1.2:
                        break
                elif time.time() - bas > 5.0:
                    break  # 5 sn içinde konuşma başlamadı
        if self.seviye_fn:
            self.seviye_fn(0.0)
        if not basladi:
            return ""
        ses = np.concatenate(parcalar).tobytes()
        try:
            return sr.Recognizer().recognize_google(sr.AudioData(ses, ORAN, 2), language="tr-TR")
        except sr.UnknownValueError:
            return ""
        except sr.RequestError as e:
            print(f"[dinle] konuşma tanıma hatası: {e}", file=sys.stderr)
            return ""

    def evet_hayir_sor(self) -> bool:
        return guvenlik.onay_cevabi_mi(self.komut_al(zaman_asimi=6.0))
