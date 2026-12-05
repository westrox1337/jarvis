"""Tek bir komutun işlenmesi."""
from jarvis import kayitci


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
