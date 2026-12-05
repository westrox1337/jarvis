"""Güvenlik katmanı: korunan klasörler, PowerShell filtresi, onay mekanizması."""
import os
import re
import sys
from pathlib import Path
from typing import Callable, Literal

from jarvis import ayarlar

_EV = Path(os.path.expanduser("~"))
_KORUNAN: list[Path] = [p.resolve() for p in ayarlar.yukle().korunan_klasorler]
_onay_fn: Callable[[str], bool] | None = None


class KorunanYolHatasi(Exception):
    pass


def _ac(yol: str) -> str:
    """Ortam değişkenlerini ($env:X, %X%, $X) ve ~ işaretini açar."""
    yol = re.sub(r"\$env:(\w+)", lambda m: os.environ.get(m.group(1), m.group(0)), yol, flags=re.I)
    yol = os.path.expandvars(yol)
    return os.path.expanduser(yol)


def _coz(yol: str | Path) -> Path:
    p = Path(_ac(str(yol).strip().strip("\"'")))
    if not p.is_absolute():
        p = _EV / p
    return p.resolve()


def _altinda_mi(cocuk: Path, ata: Path) -> bool:
    c, a = str(cocuk).lower().rstrip("\\"), str(ata).lower().rstrip("\\")
    return c == a or c.startswith(a + "\\")


def korunan_mu(yol: str | Path) -> bool:
    """Yol korunan bir klasörün kendisi ya da içinde mi?"""
    p = _coz(yol)
    return any(_altinda_mi(p, k) for k in _KORUNAN)


def korunan_icerir_mi(yol: str | Path) -> bool:
    """Yol korunan olmasa da onu silmek/taşımak korunanı etkiler mi (üst klasör)?"""
    p = _coz(yol)
    return any(_altinda_mi(p, k) or _altinda_mi(k, p) for k in _KORUNAN)


# Korunan bir yolla birlikte geçtiğinde komutu engelleyen her türlü yazma/silme/çalıştırma ifadesi
_YAZMA = re.compile(
    r"(?<![\w-])(remove-item|ri|rm|del|delete|erase|rd|rmdir|rmtree|unlink|remove|move-item|mv|move|"
    r"set-content|out-file|clear-content|add-content|rename-item|rename|ren|robocopy|xcopy|copy-item|copy|cp|"
    r"clear-item|new-item|write|writealltext|mklink|python|py|pythonw|node|cmd|wsl|bash|powershell|pwsh|"
    r"iex|invoke-expression|start-job|invoke-command)(?![\w-])|>",
    re.I,
)
_RISKLI = re.compile(
    r"(?<![\w-])(remove-item|ri|rm|del|erase|rd|rmdir|stop-process|kill|taskkill|stop-computer|"
    r"restart-computer|shutdown|reg|set-itemproperty|new-itemproperty|remove-itemproperty|"
    r"format|format-volume|diskpart|bcdedit|icacls|takeown|cipher|clear-recyclebin|"
    r"invoke-expression|iex|copy-item|move-item|robocopy|set-executionpolicy|"
    r"disable-computerrestore|vssadmin|wmic|stop-service|set-service|uninstall-package|"
    r"delete|rmtree|unlink|python|py|pythonw|node|cmd|wsl|bash|powershell|pwsh|start-job|invoke-command|"
    r"mv|move|ren|rename-item|set-content|out-file|clear-content|xcopy)(?![\w-])|"
    r"-enc(odedcommand)?\b",
    re.I,
)
_TOKEN = re.compile(r'"[^"]*"|\'[^\']*\'|[^\s;|,()]+')


def _yol_tokenlari(komut: str) -> list[str]:
    sonuc = []
    for t in _TOKEN.findall(komut):
        t = t.strip("\"'")
        if "\\" in t or "/" in t or t.startswith("~") or t.startswith(".."):
            sonuc.append(t)
    return sonuc


def powershell_degerlendir(komut: str) -> Literal["serbest", "onay", "engel"]:
    acik = _ac(komut)
    if _YAZMA.search(acik):
        for t in _yol_tokenlari(acik):
            try:
                if korunan_icerir_mi(t):
                    return "engel"
            except (OSError, ValueError):
                continue
        # Değişkenle parça parça kurulan yollara karşı: korunan klasör adı geçiyorsa engelle
        dusuk = acik.lower()
        if any(k.name.lower() in dusuk for k in _KORUNAN):
            return "engel"
    if _RISKLI.search(acik):
        return "onay"
    return "serbest"


_EVET = {"evet", "onaylıyorum", "onayla", "onaylıyom", "gönder", "yap", "tamam", "olur", "sil"}
_HAYIR = {"hayır", "iptal", "dur", "yapma", "vazgeç", "gönderme", "silme", "hayir", "olmaz"}


def _kucuk(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower()


def onay_cevabi_mi(metin: str) -> bool:
    kelimeler = re.findall(r"\w+", _kucuk(metin or ""))
    if any(k in _HAYIR for k in kelimeler):
        return False
    return any(k in _EVET for k in kelimeler)


def set_onay_fonksiyonu(fn: Callable[[str], bool] | None) -> None:
    global _onay_fn
    _onay_fn = fn


def onay_iste(aciklama: str) -> bool:
    if _onay_fn is None:
        return False
    try:
        return bool(_onay_fn(aciklama))
    except Exception as e:
        print(f"[onay] onay sorulamadı, iptal sayıldı: {e!r}", file=sys.stderr)
        return False
