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
    def __init__(self, pencere, gizleme_suresi: float = 15.0):
        self.pencere = pencere
        self.gizleme_suresi = gizleme_suresi
        self.cikis_istendi = False
        self.gorunur = False
        self._oto = False
        self._gizle_zamanlayici: threading.Timer | None = None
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

    # --- görünürlük ---
    def goster(self, oto: bool = False) -> None:
        """Pencereyi gösterir. oto=True: uyandırma ile açıldı, iş bitince kendiliğinden gizlenir."""
        self._iptal_gizle()
        self._oto = oto and (self._oto or not self.gorunur)
        if not self.gorunur:
            try:
                self.pencere.show()      # Show + Activate (UI thread'inde): öne gelir
                self.pencere.restore()
                # on_top YAZMA: pywebview onu UI dışı thread'den GIL tutarak ayarlar -> pencere kilitlenir
            except Exception:
                pass
            self.gorunur = True

    def gizle(self) -> None:
        self._iptal_gizle()
        self._oto = False
        try:
            self.pencere.hide()
        except Exception:
            pass
        self.gorunur = False

    def ac_kapa(self) -> None:
        self.gizle() if self.gorunur else self.goster(oto=False)

    def kapaniyor(self) -> bool:
        """Pencerenin X düğmesi: çıkış istenmediyse kapatmak yerine gizler."""
        if self.cikis_istendi:
            return True
        self.gizle()
        return False

    def _iptal_gizle(self) -> None:
        if self._gizle_zamanlayici is not None:
            self._gizle_zamanlayici.cancel()
            self._gizle_zamanlayici = None

    def durum(self, ad: str) -> None:
        self._gonder("durum", ad=ad)
        self._iptal_gizle()
        if ad == "bekliyor" and self._oto and self.gorunur:
            self._gizle_zamanlayici = threading.Timer(self.gizleme_suresi, self.gizle)
            self._gizle_zamanlayici.daemon = True
            self._gizle_zamanlayici.start()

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
        self.goster(oto=True)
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
