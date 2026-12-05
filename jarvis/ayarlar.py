"""config.yaml ve .env dosyalarından ayarları yükler."""
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

KOK = Path(__file__).resolve().parent.parent


@dataclass
class Ayarlar:
    gemini_api_key: str
    gmail_adres: str | None
    gmail_sifre: str | None
    korunan_klasorler: list[Path]
    ana_model: str
    yedek_model: str
    tts_model: str
    tts_ses: str
    edge_ses: str
    kisayol: str
    uyandirma_esigi: float = 0.5
    kok: Path = field(default=KOK)


def yukle(kok: Path = KOK) -> Ayarlar:
    load_dotenv(kok / ".env", override=True)
    with open(kok / "config.yaml", encoding="utf-8") as f:
        c = yaml.safe_load(f) or {}
    return Ayarlar(
        gemini_api_key=os.environ.get("GEMINI_API_KEY", ""),
        gmail_adres=os.environ.get("GMAIL_ADRES") or None,
        gmail_sifre=(os.environ.get("GMAIL_UYGULAMA_SIFRESI") or "").replace(" ", "") or None,
        korunan_klasorler=[Path(p) for p in c.get("korunan_klasorler", [])],
        ana_model=c.get("ana_model", "gemini-flash-lite-latest"),
        yedek_model=c.get("yedek_model", "gemini-3.8-flash"),
        tts_model=c.get("tts_model", "gemini-3.8-flash-lite-tts"),
        tts_ses=c.get("tts_ses", "Kore"),
        edge_ses=c.get("edge_ses", "tr-TR-EmelNeural"),
        kisayol=c.get("kisayol", "ctrl+alt+j"),
        uyandirma_esigi=float(c.get("uyandirma_esigi", 0.5)),
        kok=kok,
    )
