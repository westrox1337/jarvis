"""Günlük log dosyası: logs/YYYY-MM-DD.log"""
from datetime import datetime

from jarvis.ayarlar import KOK


def yaz(kim: str, metin: str) -> None:
    try:
        klasor = KOK / "logs"
        klasor.mkdir(exist_ok=True)
        with open(klasor / f"{datetime.now():%Y-%m-%d}.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%H:%M:%S} [{kim}] {metin}\n")
    except Exception:
        pass
