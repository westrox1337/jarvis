"""Ses örneklerini ornekler/ klasörüne kaydeder. Beğendiğin sesi config.yaml'da tts_ses olarak yaz.
Çalıştır: .venv\Scripts\python.exe scripts\ses_ornekleri.py
"""
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from jarvis import ayarlar
from jarvis.konus import Konusmaci

CUMLE = "Merhaba efendim, ben Jarvis. Sistemler hazır, ne yapmamı istersiniz?"
SESLER = ["Kore", "Aoede", "Leda", "Zephyr", "Despina", "Sulafat", "Achernar", "Callirrhoe"]


def kaydet(ad, ses, oran):
    with wave.open(f"ornekler/{ad}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(oran); w.writeframes(ses.tobytes())


if __name__ == "__main__":
    os.makedirs("ornekler", exist_ok=True)
    a = ayarlar.yukle()
    k = Konusmaci(a)
    for s in SESLER:
        a.tts_ses = s
        try:
            kaydet(f"gemini_{s}", *k._gemini_sentezle(CUMLE)); print("ok", s)
        except Exception as e:
            print("hata", s, str(e)[:100])
    kaydet("edge_Emel", *k._edge_sentezle(CUMLE)); print("ok Emel")
