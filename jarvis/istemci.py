"""Ortak Gemini istemcisi."""
from google import genai
from google.genai import types


def yeni_istemci(api_key: str, zaman_asimi_ms: int = 30000) -> genai.Client:
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(
        api_version="v1beta", timeout=zaman_asimi_ms,
        retry_options=types.HttpRetryOptions(attempts=1)))


def kota_hatasi_mi(hata: Exception | str) -> bool:
    s = str(hata)
    return "429" in s or "RESOURCE_EXHAUSTED" in s


def kota_bitisi(hata: Exception | str):
    """429 mesajından modelin ne zamana kadar kullanılamayacağını çıkarır."""
    import re
    from datetime import datetime, timedelta
    s = str(hata)
    simdi = datetime.now()
    if "PerDay" in s:
        return datetime.combine(simdi.date() + timedelta(days=1), datetime.min.time())
    m = re.search(r"retry in ([\d.]+)s", s)
    return simdi + timedelta(seconds=float(m.group(1)) if m else 60)
