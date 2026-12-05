"""Jarvis başlatıcı.

  python main.py             -> paneli açık başlatır
  python main.py --arkaplan  -> gizli başlar ("Hey Jarvis" / Ctrl+Alt+J ile panel açılır)
  python main.py --konsol    -> pencere olmadan, konsolda çalışır
"""
import logging
import os
import sys
import threading
import traceback

import numpy as np
import sounddevice as sd

from jarvis import ayarlar, guvenlik, kayitci, tek_ornek
from jarvis.arac_kaydi import TUM_ARACLAR
from jarvis.araclar import sistem, tarayici
from jarvis.beyin import Beyin
from jarvis.dinle import Dinleyici
from jarvis.dongu import isle, uyandirma_ayikla
from jarvis.konus import Konusmaci

logging.getLogger("google_genai.models").setLevel(logging.ERROR)
PANEL_KISAYOLU = "ctrl+alt+h"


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


def pencere_olcusu() -> dict:
    """Pencereyi görev çubuğunu hesaba katarak ekrana sığdırır ve ortalar."""
    import ctypes
    from ctypes import wintypes
    alan = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(alan), 0)  # SPI_GETWORKAREA
    olcek = ctypes.windll.shcore.GetScaleFactorForDevice(0) / 100 if hasattr(ctypes.windll, "shcore") else 1.0
    gen, yuk = (alan.right - alan.left) / olcek, (alan.bottom - alan.top) / olcek
    w, h = int(min(1280, gen * 0.9)), int(min(800, yuk * 0.9))
    return {"width": w, "height": h, "x": int(alan.left / olcek + (gen - w) / 2), "y": int(alan.top / olcek + (yuk - h) / 2)}


def calistir(arayuz=None, sessiz_basla: bool = False) -> None:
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
    if arayuz:
        arayuz.mesaj("jarvis", "Sistemler hazır efendim.")
    if not sessiz_basla:
        durum("konusuyor")
        k.konus("Sistemler hazır efendim.")

    while True:
        try:
            durum("bekliyor")
            sonuc = d.uyanmayi_bekle(kesme=(lambda: not arayuz.kuyruk.empty()) if arayuz else None)
            if sonuc == "kesme":
                isle(arayuz.kuyruk.get(), b, k, arayuz)
                continue
            if arayuz:
                arayuz.goster(oto=True)
            durum("dinliyor")
            bip(True)
            metin = uyandirma_ayikla(d.komut_al())
            if not metin:  # sadece "Hey Jarvis" dendi: bir kez daha dinle
                metin = uyandirma_ayikla(d.komut_al())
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
    arkaplan = "--arkaplan" in sys.argv
    if sys.stderr is None:  # pythonw: hatalar ve çökmeler logs\cikti.log'a
        from jarvis import konsolsuz
        konsolsuz.duzelt(str(ayarlar.KOK / "logs" / "cikti.log"))
        print(f"--- Jarvis başladı {__import__('datetime').datetime.now():%Y-%m-%d %H:%M:%S} {sys.argv[1:]}", flush=True)

    if "--konsol" in sys.argv:
        try:
            calistir(None)
        except KeyboardInterrupt:
            pass
        finally:
            tarayici.kapat()
            os._exit(0)

    import webview
    from jarvis.arayuz import simge
    from jarvis.arayuz.pencere import Arayuz

    kutu: dict = {}

    def mesaj_geldi(m: str) -> None:  # ikinci açılış -> paneli göster
        if m == "goster" and "arayuz" in kutu:
            kutu["arayuz"].goster(oto=False)

    if not tek_ornek.baslat(mesaj_geldi):
        tek_ornek.gonder("goster")  # zaten çalışıyor: onun panelini aç
        return

    html = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis", "arayuz", "hud.html")
    pencere = webview.create_window("JARVIS", html, min_size=(900, 560), background_color="#04070c",
                                    hidden=True, **pencere_olcusu())
    arayuz = Arayuz(pencere)
    kutu["arayuz"] = arayuz
    pencere.expose(arayuz.api.yaz, arayuz.api.dinle, arayuz.api.onay, arayuz.api.sus, arayuz.api.sistem)
    pencere.events.closing += arayuz.kapaniyor

    def cikis() -> None:
        arayuz.cikis_istendi = True
        os._exit(0)

    def dinle() -> None:
        arayuz.goster(oto=True)
        arayuz.api.dinle()

    def arka_plan() -> None:
        from jarvis.arayuz import bekci
        bekci.baslat("JARVIS")
        try:
            import keyboard
            keyboard.add_hotkey(PANEL_KISAYOLU, arayuz.ac_kapa)
        except Exception as e:
            print(f"panel kısayolu kurulamadı: {e}", file=sys.stderr)
        try:
            simge.tepsi_baslat(goster=lambda: arayuz.goster(oto=False), dinle=dinle, cikis=cikis)
        except Exception as e:
            print(f"tepsi simgesi kurulamadı: {e}", file=sys.stderr)
        if not arkaplan:
            arayuz.goster(oto=False)
        threading.Thread(target=calistir, args=(arayuz, arkaplan), daemon=True).start()

    webview.start(arka_plan, gui="edgechromium")
    os._exit(0)


if __name__ == "__main__":
    main()
