"""Kayıt defteri (regedit) araçları. Her yazmadan önce yedek alır ve onay ister."""
import re
import subprocess
from datetime import datetime
from typing import Literal

from jarvis import guvenlik
from jarvis.ayarlar import KOK

YEDEK_KLASORU = KOK / "yedekler" / "registry"
_TURLER = ("REG_SZ", "REG_DWORD", "REG_QWORD", "REG_EXPAND_SZ")


def _reg(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["reg", *args], capture_output=True, encoding="oem", errors="replace",
                          creationflags=subprocess.CREATE_NO_WINDOW)


def kayit_oku(anahtar: str, deger_adi: str | None = None) -> str:
    """Kayıt defterinden bir anahtarı veya değeri okur. Ör: anahtar='HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run'."""
    args = ["query", anahtar] + (["/v", deger_adi] if deger_adi else [])
    r = _reg(*args)
    return (r.stdout or r.stderr).strip()[:4000] or "Boş."


def _yedekle(anahtar: str) -> str | None:
    if _reg("query", anahtar).returncode != 0:
        return None
    YEDEK_KLASORU.mkdir(parents=True, exist_ok=True)
    guvenli = re.sub(r"[^\w]+", "_", anahtar)[-80:]
    dosya = YEDEK_KLASORU / f"{datetime.now():%Y%m%d_%H%M%S_%f}_{guvenli}.reg"
    r = _reg("export", anahtar, str(dosya), "/y")
    if r.returncode != 0:
        raise RuntimeError(f"Yedek alınamadı: {r.stderr.strip()}")
    return str(dosya)


def kayit_yaz(anahtar: str, deger_adi: str, veri: str,
              tur: Literal["REG_SZ", "REG_DWORD", "REG_QWORD", "REG_EXPAND_SZ"] = "REG_SZ") -> str:
    """Kayıt defterine bir değer yazar. Önce yedek alır ve kullanıcıdan onay ister. HKLM için yönetici izni penceresi açılır."""
    if tur not in _TURLER:
        return f"Geçersiz tür: {tur}"
    if not guvenlik.onay_iste(f"Kayıt defterinde {anahtar} altına {deger_adi} = {veri} yazacağım. Onaylıyor musun?"):
        return "İptal edildi."
    try:
        yedek = _yedekle(anahtar)
    except Exception as e:
        return f"Yedek alınamadığı için yazmadım: {e}"
    args = ["add", anahtar, "/v", deger_adi, "/t", tur, "/d", veri, "/f"]
    if anahtar.upper().startswith(("HKLM", "HKEY_LOCAL_MACHINE")):
        arglist = ",".join("'" + a.replace("'", "''") + "'" for a in args)
        r = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                            f"$p = Start-Process reg -ArgumentList {arglist} -Verb RunAs -Wait -PassThru -WindowStyle Hidden; exit $p.ExitCode"],
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        basarili = r.returncode == 0
    else:
        r = _reg(*args)
        basarili = r.returncode == 0
    if not basarili:
        return "Yazılamadı (izin verilmedi ya da hata oluştu)."
    return "Yazıldı." + (f" Yedek: {yedek}" if yedek else "")
