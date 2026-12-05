"""HUD penceresi ile Jarvis döngüsü arasındaki köprü."""
import json
import queue
import threading

import psutil

from jarvis import guvenlik


class _Api:
    """JS tarafına açılan fonksiyonlar (window.pywebview.api.*)."""

    def __init__(self, arayuz: "Arayuz"):
        self._a = arayuz

    def yaz(self, metin: str) -> None:
        metin = (metin or "").strip()
        if metin:
            self._a.kuyruk.put(metin)

    def dinle(self) -> None:
        if self._a.dinleyici is not None:
            self._a.dinleyici.tetikle()

    def onay(self, cevap: bool) -> None:
        self._a._onay_cevap = bool(cevap)
        self._a._onay_olay.set()

    def sus(self) -> None:
        if self._a.konusmaci is not None:
            self._a.konusmaci.dur()

    def sistem(self) -> dict:
        pil = psutil.sensors_battery()
        ag = any(s.isup for ad, s in psutil.net_if_stats().items() if "loopback" not in ad.lower())
        return {"cpu": psutil.cpu_percent(interval=None), "ram": psutil.virtual_memory().percent,
                "pil": round(pil.percent) if pil else None, "sarj": bool(pil and pil.power_plugged), "ag": ag}


class Arayuz:
    def __init__(self, pencere):
        self.pencere = pencere
        self.api = _Api(self)
        self.kuyruk: "queue.Queue[str]" = queue.Queue()
        self.konusmaci = None
        self.dinleyici = None
        self._onay_olay = threading.Event()
        self._onay_cevap = False
        self._son_seviye = -1.0

    def bagla(self, konusmaci, dinleyici) -> None:
        self.konusmaci, self.dinleyici = konusmaci, dinleyici

    @staticmethod
    def _olay_js(tur: str, veri: dict) -> str:
        return "window.hud && hud(" + json.dumps({"tur": tur, **veri}, ensure_ascii=False) + ")"

    def _gonder(self, tur: str, **veri) -> None:
        try:
            self.pencere.evaluate_js(self._olay_js(tur, veri))
        except Exception:
            pass

    def durum(self, ad: str) -> None:
        self._gonder("durum", ad=ad)

    def mesaj(self, kim: str, metin: str) -> None:
        self._gonder("mesaj", kim=kim, metin=metin)

    def seviye(self, deger: float) -> None:
        deger = round(float(deger), 2)
        if abs(deger - self._son_seviye) >= 0.04:
            self._son_seviye = deger
            self._gonder("seviye", deger=deger)

    def onay_sor(self, aciklama: str) -> bool:
        """Onay kartını gösterir, açıklamayı okur; Evet/Hayır düğmesi ya da sesli cevap (hangisi önce)."""
        self._onay_olay.clear()
        self._onay_cevap = False
        self._gonder("onay", metin=aciklama)
        self.mesaj("sistem", aciklama)
        try:
            if self.konusmaci is not None:
                self.konusmaci.konus(aciklama)

            def sesli():
                if self._onay_olay.is_set() or self.dinleyici is None:
                    return
                self.durum("dinliyor")
                cevap = self.dinleyici.komut_al(zaman_asimi=6.0)
                if cevap and not self._onay_olay.is_set():
                    self.mesaj("sen", cevap)
                    self._onay_cevap = guvenlik.onay_cevabi_mi(cevap)
                    self._onay_olay.set()

            t = threading.Thread(target=sesli, daemon=True)
            t.start()
            t.join(timeout=8.0)
            self._onay_olay.wait(timeout=12.0)  # sesli cevap yoksa düğme için ek süre
            return self._onay_cevap if self._onay_olay.is_set() else False
        finally:
            self._gonder("onay_bitti", sonuc=self._onay_cevap)
            self.durum("dusunuyor")
