"""Tek bir komutun işlenmesi."""
import re

from jarvis import kayitci

_UYANDIRMA = re.compile(r"^\s*(hey|hay|hei)?[\s,]*(jarvis|carvis|çarvis|jarviz|carviz|cervis)\b[\s,.!?]*", re.I)


def uyandirma_ayikla(metin: str) -> str:
    """Komutun başındaki 'Hey Jarvis' kısmını atar (STT farklı yazabilir)."""
    return _UYANDIRMA.sub("", metin or "", count=1).strip()


def isle(metin: str, beyin, konusmaci, arayuz=None) -> None:
    metin = (metin or "").strip()
    if not metin:
        return
    kayitci.yaz("sen", metin)
    if arayuz:
        arayuz.mesaj("sen", metin)
        arayuz.durum("dusunuyor")
    cevap = beyin.sor(metin)
    kayitci.yaz("jarvis", cevap)
    if arayuz:
        arayuz.mesaj("jarvis", cevap)
        arayuz.durum("konusuyor")
    konusmaci.konus(cevap)
