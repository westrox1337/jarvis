"""Jarvis'in kendi tarayıcısı (kurulu Edge, kalıcı profil). Tüm çağrılar aynı iş parçacığından yapılmalı."""
import random
import time

from jarvis.ayarlar import KOK

_pw = None
_baglam = None


def _baglam_al():
    global _pw, _baglam
    if _baglam is not None:
        try:
            _ = _baglam.pages
            return _baglam
        except Exception:
            _baglam = None
    from playwright.sync_api import sync_playwright
    if _pw is None:
        _pw = sync_playwright().start()
    _baglam = _pw.chromium.launch_persistent_context(
        str(KOK / "tarayici_profili"), channel="msedge", headless=False,
        locale="tr-TR", viewport=None, args=["--start-maximized"],
        permissions=["notifications"])  # izin sorma penceresi/şeridi tıklamaları engellemesin
    return _baglam


def sayfa(url: str):
    """Verilen siteye ait açık sekmeyi döner, yoksa yeni sekmede açar."""
    global _baglam
    try:
        return _sayfa(url)
    except Exception as e:
        if "closed" not in str(e).lower():  # yavaş ağ vb.: tarayıcıyı kapatıp açmanın faydası yok
            raise
        # kullanıcı Jarvis'in tarayıcısını kapattıysa bağlam ölü kalır: sıfırdan açıp bir kez daha dene
        try:
            _baglam.close()
        except Exception:
            pass
        _baglam = None
        return _sayfa(url)


def _sayfa(url: str):
    b = _baglam_al()
    alan = url.split("/")[2]
    for s in b.pages:
        if alan in (s.url or ""):
            s.bring_to_front()
            return s
    s = b.pages[0] if (b.pages and b.pages[0].url in ("about:blank", "")) else b.new_page()
    s.goto(url, wait_until="domcontentloaded", timeout=60000)
    return s


def bekle(az: float = 0.8, cok: float = 2.0) -> None:
    """İnsan benzeri rastgele bekleme."""
    time.sleep(random.uniform(az, cok))


def gonderim_aciklamasi(platform: str, kisi: str, mesaj: str) -> str:
    return f"{platform} üzerinden {kisi} kişisine şunu göndereceğim: {mesaj}. Göndereyim mi?"


def kapat() -> None:
    global _pw, _baglam
    try:
        if _baglam:
            _baglam.close()
        if _pw:
            _pw.stop()
    except Exception:
        pass
    _pw = _baglam = None
