"""Ses çıkışı: Gemini TTS, hata/limit durumunda Edge TTS (tr-TR-EmelNeural)."""
import asyncio
import io
import re
import sys
import threading
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Callable

import numpy as np
import sounddevice as sd

from jarvis.ayarlar import Ayarlar


class Konusmaci:
    def __init__(self, ayarlar: Ayarlar, istemci=None, seviye_fn: Callable[[float], None] | None = None):
        self.a = ayarlar
        if istemci is None:
            from jarvis.istemci import yeni_istemci
            istemci = yeni_istemci(ayarlar.gemini_api_key, 20000)
        self.istemci = istemci
        self.seviye_fn = seviye_fn
        self._gemini_kapali_bitis: datetime = datetime.min
        self._dur = threading.Event()

    # --- sentez ---
    @staticmethod
    def _coz(veri: bytes, mime: str) -> tuple[np.ndarray, int]:
        if veri[:4] == b"RIFF":
            with wave.open(io.BytesIO(veri)) as w:
                oran, kanal = w.getframerate(), w.getnchannels()
                ses = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
                if kanal > 1:
                    ses = ses.reshape(-1, kanal).mean(axis=1).astype(np.int16)
        else:
            m = re.search(r"rate=(\d+)", mime)
            oran = int(m.group(1)) if m else 24000
            ses = np.frombuffer(veri, dtype=np.int16)
        return ses, oran

    def _gemini_sentezle(self, metin: str) -> tuple[np.ndarray, int]:
        from google.genai import types
        r = self.istemci.models.generate_content(
            model=self.a.tts_model, contents=metin,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=self.a.tts_ses)))))
        d = r.candidates[0].content.parts[0].inline_data
        return self._coz(d.data, d.mime_type or "")

    def _edge_sentezle(self, metin: str) -> tuple[np.ndarray, int]:
        import edge_tts
        import miniaudio

        async def al() -> bytes:
            b = bytearray()
            async for parca in edge_tts.Communicate(metin, self.a.edge_ses, rate="+0%").stream():
                if parca["type"] == "audio":
                    b.extend(parca["data"])
            return bytes(b)

        # ayrı thread: Playwright sync API bu thread'de çalışan bir event loop bırakıyor, asyncio.run orada patlar
        for deneme in range(3):  # Edge servisi ara sıra bağlantıyı sesten önce kapatıyor (1006): tekrar dene
            try:
                with ThreadPoolExecutor(1) as ex:
                    mp3 = ex.submit(lambda: asyncio.run(al())).result()
                if mp3:
                    break
            except Exception:
                if deneme == 2:
                    raise
            time.sleep(0.7 * (deneme + 1))
        else:
            raise RuntimeError("Edge TTS boş ses döndürdü")
        d = miniaudio.decode(mp3, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=24000)
        return np.frombuffer(d.samples.tobytes(), dtype=np.int16), 24000

    def sentezle(self, metin: str) -> tuple[np.ndarray, int]:
        from jarvis.istemci import kota_bitisi, kota_hatasi_mi
        if datetime.now() >= self._gemini_kapali_bitis:
            try:
                return self._gemini_sentezle(metin)
            except Exception as e:
                if kota_hatasi_mi(e):
                    self._gemini_kapali_bitis = kota_bitisi(e)
                print(f"[konus] Gemini TTS hatası, Edge'e geçiyorum: {str(e)[:120]}", file=sys.stderr)
        return self._edge_sentezle(metin)

    # --- çalma ---
    def dur(self) -> None:
        self._dur.set()

    def konus(self, metin: str) -> None:
        metin = (metin or "").strip()
        if not metin:
            return
        try:
            ses, oran = self.sentezle(metin)
            self._cal(ses, oran)
        except Exception as e:  # ses çıkmazsa komut/onay düşmesin: metin panelde zaten görünüyor
            print(f"[konus] seslendirilemedi: {type(e).__name__}: {str(e)[:150]}", file=sys.stderr)

    def _cal(self, ses: np.ndarray, oran: int) -> None:
        self._dur.clear()
        blok = 1024
        veri = ses.astype(np.float32) / 32768.0
        with sd.OutputStream(samplerate=oran, channels=1, dtype="float32") as akis:
            for i in range(0, len(veri), blok):
                if self._dur.is_set():
                    break
                parca = veri[i:i + blok]
                akis.write(parca.reshape(-1, 1))
                if self.seviye_fn:
                    self.seviye_fn(float(min(1.0, np.sqrt(np.mean(parca ** 2)) * 4)))
        if self.seviye_fn:
            self.seviye_fn(0.0)


if __name__ == "__main__":
    from jarvis import ayarlar
    Konusmaci(ayarlar.yukle()).konus(" ".join(sys.argv[1:]) or "Merhaba, ben Jarvis.")
