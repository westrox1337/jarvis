"""Jarvis başlatıcı. Varsayılan: HUD penceresi. '--konsol' ile pencere olmadan çalışır."""
import logging
import os
import sys
import threading
import traceback

import numpy as np
import sounddevice as sd

from jarvis import ayarlar, guvenlik, kayitci
from jarvis.arac_kaydi import TUM_ARACLAR
from jarvis.araclar import sistem, tarayici
from jarvis.beyin import Beyin
from jarvis.dinle import Dinleyici
from jarvis.dongu import isle
from jarvis.konus import Konusmaci

logging.getLogger("google_genai.models").setLevel(logging.ERROR)


def bip(yukari: bool = True) -> None:
    """Dinlemeye başlama/bitirme sesi."""
    oran = 24000
    t = np.linspace(0, 0.12, int(oran * 0.12), endpoint=False)
    f = np.linspace(660, 990, t.size) if yukari else np.linspace(880, 520, t.size)
    ses = 0.18 * np.sin(2 * np.pi * f * t) * np.hanning(t.size)
    try:
        sd.play(ses.astype(np.float32), oran)
        sd.wait()
    except Exception:
        pass


def calistir(arayuz=None) -> None:
    a = ayarlar.yukle()
    seviye = arayuz.seviye if arayuz else None
    durum = arayuz.durum if arayuz else (lambda ad: print(f"[{ad}]"))
    k = Konusmaci(a, seviye_fn=seviye)
    d = Dinleyici(a, seviye_fn=seviye)
    b = Beyin(a, TUM_ARACLAR)
    if arayuz:
        arayuz.bagla(k, d)
        guvenlik.set_onay_fonksiyonu(arayuz.onay_sor)
    else:
        guvenlik.set_onay_fonksiyonu(lambda aciklama: (k.konus(aciklama), d.evet_hayir_sor())[1])

    durum("baslatiliyor")
    sistem._uygulamalar()  # uygulama listesini önceden yükle
    d._uyandirma_modeli()
    durum("konusuyor")
    if arayuz:
        arayuz.mesaj("jarvis", "Sistemler hazır efendim.")
    k.konus("Sistemler hazır efendim.")

    while True:
        try:
            durum("bekliyor")
            sonuc = d.uyanmayi_bekle(kesme=(lambda: not arayuz.kuyruk.empty()) if arayuz else None)
            if sonuc == "kesme":
                isle(arayuz.kuyruk.get(), b, k, arayuz)
                continue
            durum("dinliyor")
            bip(True)
            metin = d.komut_al()
            bip(False)
            if not metin:
                if arayuz:
                    arayuz.mesaj("sistem", "Anlayamadım, tekrar dene.")
                continue
            if not arayuz:
                print(f"Sen: {metin}")
            isle(metin, b, k, arayuz)
        except Exception:
            hata = traceback.format_exc()
            kayitci.yaz("hata", hata)
            print(hata, file=sys.stderr)
            if arayuz:
                arayuz.mesaj("sistem", "Bir hata oldu, kayıt dosyasına yazıldı.")


def main() -> None:
    if "--konsol" in sys.argv:
        try:
            calistir(None)
        except KeyboardInterrupt:
            pass
        finally:
            tarayici.kapat()
            os._exit(0)

    import webview
    from jarvis.arayuz.pencere import Arayuz

    html = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis", "arayuz", "hud.html")
    pencere = webview.create_window("JARVIS", html, width=1280, height=780, min_size=(900, 600),
                                    background_color="#04070c")
    arayuz = Arayuz(pencere)
    pencere.expose(arayuz.api.yaz, arayuz.api.dinle, arayuz.api.onay, arayuz.api.sus, arayuz.api.sistem)

    def arka_plan():
        threading.Thread(target=calistir, args=(arayuz,), daemon=True).start()

    pencere.events.closed += lambda: os._exit(0)
    webview.start(arka_plan, gui="edgechromium")
    os._exit(0)


if __name__ == "__main__":
    main()
