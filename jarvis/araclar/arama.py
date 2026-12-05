"""Web araması (ücretsiz, anahtarsız: ddgs) ve tarayıcıda sayfa açma."""
import webbrowser

from ddgs import DDGS


def google_ara(sorgu: str) -> str:
    """İnternette arama yapar; güncel haber ve web sonuçlarının başlık ve özetlerini döner. Sonucu kullanıcıya kısaca özetle."""
    satirlar = []
    hatalar = 0
    try:
        for r in DDGS().news(sorgu, region="tr-tr", max_results=3):
            satirlar.append(f"[haber {str(r.get('date', ''))[:10]}] {r['title']}: {r['body']}")
    except Exception:
        hatalar += 1
    try:
        for r in DDGS().text(sorgu, region="tr-tr", max_results=5):
            satirlar.append(f"{r['title']}: {r['body']} ({r['href']})")
    except Exception:
        hatalar += 1
    if not satirlar:
        return "Arama yapılamadı." if hatalar else "Sonuç bulunamadı."
    return "\n".join(satirlar)[:5000]


def tarayicida_ac(url: str) -> str:
    """Bir web sayfasını veya Google arama sonuçlarını varsayılan tarayıcıda açar. Adres değilse Google'da arar."""
    if not url.startswith(("http://", "https://")):
        if "." in url and " " not in url:
            url = "https://" + url
        else:
            from urllib.parse import quote_plus
            url = "https://www.google.com/search?q=" + quote_plus(url)
    webbrowser.open(url)
    return f"Açıldı: {url}"
