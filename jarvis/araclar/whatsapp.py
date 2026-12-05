"""WhatsApp Web (Jarvis tarayıcısında). Göndermeden önce her zaman sesli onay alınır."""
from jarvis import guvenlik
from jarvis.araclar import tarayici
from jarvis.araclar.tarayici import bekle, gonderim_aciklamasi

URL = "https://web.whatsapp.com/"
_ARAMA = "#side [contenteditable='true'], #side input[type='text']"
_GIRIS = "WhatsApp'a giriş gerekli: Jarvis'in tarayıcısında çıkan QR kodu telefonundan okut (WhatsApp > Bağlı cihazlar)."


def _hazir_sayfa():
    s = tarayici.sayfa(URL)
    try:
        s.wait_for_selector("#pane-side", timeout=25000)
        return s
    except Exception:
        return None


def whatsapp_okunmamis() -> str:
    """WhatsApp sohbet listesini (son mesajlar ve okunmamış sayıları) okur."""
    try:
        s = _hazir_sayfa()
        if s is None:
            return _GIRIS
        arama = s.locator(_ARAMA).first
        if arama.count():
            arama.click()  # önceki kişi araması liste filtreli bırakmasın
            arama.press("Control+A")
            arama.press("Backspace")
        bekle(0.5, 1.0)
        return "Sohbet listesi:\n" + s.inner_text("#pane-side")[:4000]
    except Exception as e:
        return f"WhatsApp okunamadı: {e}"


def _sohbet_ac(kisi: str):
    """Kişiyi arayıp sohbetini açar. (sayfa, bulunan_ad) ya da hata metni döner."""
    s = _hazir_sayfa()
    if s is None:
        return _GIRIS
    arama = s.locator(_ARAMA).first
    arama.click()
    arama.press("Control+A")
    arama.press("Backspace")
    arama.type(kisi, delay=60)
    bekle(1.2, 2.0)
    # arama sonuçlarında "Sohbetler"/"Ortak Gruplar" başlıkları da row; gerçek sohbet satırında span[title] var
    sonuc = s.locator("#pane-side [role='row']:has(span[title]), #pane-side [role='listitem']:has(span[title])").first
    if sonuc.count() == 0:
        arama.press("Escape")
        return f"WhatsApp'ta kişi bulunamadı: {kisi}"
    ad_el = sonuc.locator("span[title]").first
    bulunan = ad_el.get_attribute("title") if ad_el.count() else sonuc.inner_text().split("\n")[0]
    sonuc.click()
    s.wait_for_selector("#main", timeout=10000)
    bekle(0.6, 1.2)
    return s, bulunan


def _yaz_gonder(s, mesaj: str) -> None:
    kutu = s.locator("#main footer [contenteditable='true']").first
    kutu.click()
    kutu.type(mesaj, delay=35)
    bekle(0.4, 0.9)
    kutu.press("Enter")


def whatsapp_sohbet_oku(kisi: str, adet: int = 10) -> str:
    """Bir kişinin/grubun WhatsApp sohbetindeki son mesajları okur."""
    try:
        r = _sohbet_ac(kisi)
        if isinstance(r, str):
            return r
        s, bulunan = r
        satirlar = [m.inner_text() for m in s.locator("#main [role='row']").all()[-int(adet):]]
        metin = "\n".join(satirlar) if satirlar else s.inner_text("#main")[-3000:]
        return f"{bulunan} ile son mesajlar:\n{metin[-4000:]}"
    except Exception as e:
        return f"WhatsApp okunamadı: {e}"


def whatsapp_gonder(kisi: str, mesaj: str) -> str:
    """Bir kişiye/gruba WhatsApp mesajı gönderir. Göndermeden önce kullanıcıdan sesli onay alır."""
    try:
        r = _sohbet_ac(kisi)
        if isinstance(r, str):
            return r
        s, bulunan = r
        if not guvenlik.onay_iste(gonderim_aciklamasi("WhatsApp", bulunan, mesaj)):
            return "Gönderilmedi."
        _yaz_gonder(s, mesaj)
        return f"Gönderildi: {bulunan}"
    except Exception as e:
        return f"WhatsApp mesajı gönderilemedi: {e}"
