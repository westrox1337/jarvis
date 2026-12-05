"""Sistem araçları: PowerShell, uygulama aç/kapat, ses seviyesi, sistem bilgisi."""
import difflib
import json
import os
import subprocess
from datetime import datetime

import psutil

from jarvis import guvenlik

_ONEK = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; "
_uygulama_onbellek: list[tuple[str, str]] | None = None


def _ps(komut: str, zaman_asimi: int = 60) -> str:
    r = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", _ONEK + komut],
        capture_output=True, timeout=zaman_asimi, cwd=os.path.expanduser("~"),
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return (r.stdout + r.stderr).decode("utf-8", errors="replace").strip()


def powershell_calistir(komut: str) -> str:
    """Bir PowerShell komutu çalıştırır ve çıktısını döner. Riskli komutlar onay ister, korunan klasörlere yazma engellenir."""
    karar = guvenlik.powershell_degerlendir(komut)
    if karar == "engel":
        return "Engellendi: komut korunan bir klasöre dokunuyor."
    if karar == "onay" and not guvenlik.onay_iste(f"Şu komutu çalıştıracağım: {komut}. Onaylıyor musun?"):
        return "İptal edildi."
    try:
        return _ps(komut)[:4000] or "(komut çıktı vermedi, tamamlandı)"
    except subprocess.TimeoutExpired:
        return "Komut 60 saniyede bitmedi, durdurdum."
    except Exception as e:
        return f"Hata: {e}"


def _uygulamalar() -> list[tuple[str, str]]:
    global _uygulama_onbellek
    if _uygulama_onbellek is None:
        ham = _ps("Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress")
        try:
            veri = json.loads(ham)
            _uygulama_onbellek = [(d["Name"], d["AppID"]) for d in veri]
        except Exception:
            _uygulama_onbellek = []
    return _uygulama_onbellek


def _eslestir(ad: str, uygulamalar: list[tuple[str, str]]) -> tuple[str, str] | None:
    hedef = ad.lower().strip()
    en_iyi, puan = None, 0.0
    for isim, appid in uygulamalar:
        i = isim.lower()
        p = 1.0 if hedef == i else difflib.SequenceMatcher(None, hedef, i).ratio()
        if hedef in i and p < 0.85:
            p = 0.85
        if p > puan:
            en_iyi, puan = (isim, appid), p
    return en_iyi if puan >= 0.5 else None


def uygulama_ac(ad: str) -> str:
    """Bilgisayarda kurulu bir uygulamayı adıyla açar (ör. 'Chrome', 'Spotify', 'Hesap Makinesi')."""
    bulunan = _eslestir(ad, _uygulamalar())
    try:
        if bulunan:
            subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{bulunan[1]}"])
            return f"Açıldı: {bulunan[0]}"
        os.startfile(ad)
        return f"Açıldı: {ad}"
    except Exception:
        return f"'{ad}' adında bir uygulama bulamadım."


def uygulama_kapat(ad: str) -> str:
    """Çalışan bir uygulamayı süreç adıyla kapatır (ör. 'chrome', 'spotify'). Onay ister."""
    ad = ad.lower().removesuffix(".exe")
    surecler = [p for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower().removesuffix(".exe") == ad]
    if not surecler:
        return f"'{ad}' adında çalışan bir uygulama yok."
    if not guvenlik.onay_iste(f"{ad} uygulamasını kapatacağım. Kaydedilmemiş işler kaybolabilir. Kapatayım mı?"):
        return "İptal edildi."
    for p in surecler:
        try:
            p.terminate()
        except Exception:
            pass
    return f"Kapatıldı: {ad}"


def ses_seviyesi(yuzde: int) -> str:
    """Bilgisayarın ana ses seviyesini 0-100 arasına ayarlar."""
    yuzde = max(0, min(100, int(yuzde)))
    try:
        from pycaw.pycaw import AudioUtilities
        hoparlor = AudioUtilities.GetSpeakers()
        hoparlor.EndpointVolume.SetMasterVolumeLevelScalar(yuzde / 100, None)
        return f"Ses seviyesi %{yuzde}."
    except Exception as e:
        return f"Ses ayarlanamadı: {e}"


def sistem_bilgisi() -> str:
    """Saat, tarih, pil durumu, CPU ve RAM kullanımını döner."""
    simdi = datetime.now()
    pil = psutil.sensors_battery()
    pil_metni = f"Pil %{pil.percent:.0f}{' (şarjda)' if pil.power_plugged else ''}" if pil else "Pil bilgisi yok"
    return (f"Saat {simdi:%H:%M}, tarih {simdi:%d.%m.%Y}. {pil_metni}. "
            f"CPU %{psutil.cpu_percent(interval=0.3):.0f}, RAM %{psutil.virtual_memory().percent:.0f}.")
