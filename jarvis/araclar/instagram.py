"""Instagram (Jarvis tarayıcısında). Gönderme/takip/beğeni öncesi her zaman sesli onay alınır."""
from typing import Literal

from jarvis import guvenlik
from jarvis.araclar import tarayici
from jarvis.araclar.tarayici import bekle, gonderim_aciklamasi

INBOX = "https://www.instagram.com/direct/inbox/"
_GIRIS = "Instagram'a giriş gerekli: Jarvis'in tarayıcısında Instagram'a bir kez giriş yap."


def _girisli(s) -> bool:
    bekle(1.5, 2.5)
    return s.locator("input[name='username']").count() == 0 and "accounts/login" not in s.url


def _git(url: str):
    s = tarayici.sayfa("https://www.instagram.com/")
    s.goto(url, wait_until="domcontentloaded", timeout=60000)
    return s if _girisli(s) else None


def instagram_dm_oku(kisi: str | None = None) -> str:
    """Instagram DM kutusunu ya da belirli bir kişiyle olan son mesajları okur."""
    try:
        if kisi:
            r = _sohbet_ac(kisi)
            if isinstance(r, str):
                return r
            s, bulunan = r
            return f"{bulunan} ile son mesajlar:\n" + s.inner_text("main")[-4000:]
        s = _git(INBOX)
        if s is None:
            return _GIRIS
        return "DM kutusu:\n" + s.inner_text("main")[:4000]
    except Exception as e:
        return f"Instagram okunamadı: {e}"


def _sohbet_ac(kisi: str):
    """DM kutusunda ya da profil üzerinden sohbeti açar. (sayfa, bulunan_ad) ya da hata metni döner."""
    s = _git(INBOX)
    if s is None:
        return _GIRIS
    aday = s.get_by_text(kisi, exact=False).first
    if aday.count():
        bulunan = aday.inner_text().split("\n")[0]
        aday.click()
    else:
        kullanici = kisi.strip().lstrip("@").replace(" ", "")
        s = _git(f"https://www.instagram.com/{kullanici}/")
        if s is None:
            return _GIRIS
        dugme = s.get_by_role("button", name="Mesaj gönder").or_(s.get_by_role("button", name="Message")).first
        if not dugme.count():
            return f"Instagram'da kişi bulunamadı: {kisi}"
        bulunan = kullanici
        dugme.click()
    s.wait_for_selector("div[role='textbox'][contenteditable='true']", timeout=15000)
    bekle(0.6, 1.2)
    return s, bulunan


def _yaz_gonder(s, mesaj: str) -> None:
    kutu = s.locator("div[role='textbox'][contenteditable='true']").first
    kutu.click()
    kutu.type(mesaj, delay=40)
    bekle(0.4, 0.9)
    kutu.press("Enter")


def instagram_dm_gonder(kisi: str, mesaj: str) -> str:
    """Instagram'da bir kişiye DM gönderir (kişi adı veya kullanıcı adı). Göndermeden önce sesli onay alır."""
    try:
        r = _sohbet_ac(kisi)
        if isinstance(r, str):
            return r
        s, bulunan = r
        if not guvenlik.onay_iste(gonderim_aciklamasi("Instagram", bulunan, mesaj)):
            return "Gönderilmedi."
        _yaz_gonder(s, mesaj)
        return f"Gönderildi: {bulunan}"
    except Exception as e:
        return f"Instagram mesajı gönderilemedi: {e}"


def _islem_uygula(islem: str, hedef: str) -> str:
    kullanici = hedef.strip().lstrip("@")
    s = _git(f"https://www.instagram.com/{kullanici}/")
    if s is None:
        return _GIRIS
    if islem == "takip_et":
        d = s.get_by_role("button", name="Takip Et").or_(s.get_by_role("button", name="Follow")).first
        if not d.count():
            return "Takip et düğmesi yok (zaten takip ediliyor olabilir)."
        d.click()
        return f"Takip edildi: {kullanici}"
    if islem == "takibi_birak":
        d = s.get_by_role("button", name="Takip").or_(s.get_by_role("button", name="Following")).first
        if not d.count():
            return "Bu hesap takip edilmiyor."
        d.click()
        bekle()
        s.get_by_text("Takibi Bırak").or_(s.get_by_text("Unfollow")).first.click()
        return f"Takipten çıkıldı: {kullanici}"
    if islem == "begen":
        s.locator("a[href*='/p/'], a[href*='/reel/']").first.click()
        bekle()
        s.locator("svg[aria-label='Beğen'], svg[aria-label='Like']").first.click()
        return f"{kullanici} hesabının son gönderisi beğenildi."
    return f"Bilinmeyen işlem: {islem}"


def instagram_islem(islem: Literal["begen", "takip_et", "takibi_birak"], hedef: str) -> str:
    """Instagram'da işlem yapar: 'begen' (hesabın son gönderisini beğen), 'takip_et', 'takibi_birak'. hedef = kullanıcı adı. Onay ister."""
    adlar = {"begen": "son gönderisini beğeneceğim", "takip_et": "hesabını takip edeceğim",
             "takibi_birak": "hesabını takipten çıkacağım"}
    if islem not in adlar:
        return f"Bilinmeyen işlem: {islem}"
    if not guvenlik.onay_iste(f"Instagram'da {hedef} {adlar[islem]}. Yapayım mı?"):
        return "İptal edildi."
    try:
        return _islem_uygula(islem, hedef)
    except Exception as e:
        return f"Instagram işlemi yapılamadı: {e}"
