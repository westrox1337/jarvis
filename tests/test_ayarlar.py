from pathlib import Path
from jarvis import ayarlar


def test_yukle_varsayilanlar():
    a = ayarlar.yukle()
    assert a.ana_model == "gemini-flash-latest"
    assert a.yedek_model == "gemini-flash-lite-latest"
    assert a.edge_ses == "tr-TR-EmelNeural"
    assert a.gemini_api_key
    korunan = [str(p).lower() for p in a.korunan_klasorler]
    assert r"c:\users\ozdem\onedrive\belgeler" in korunan
    assert r"c:\users\ozdem\jarvis" in korunan
    assert not any("desktop" in k for k in korunan)
