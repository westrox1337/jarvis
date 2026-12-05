# Jarvis

Türkçe konuşan, sesle komut alan kişisel bilgisayar asistanı. Ücretsiz servislerle çalışır
(Gemini ücretsiz katmanı, Google konuşma tanıma, Edge sesi, DuckDuckGo araması).

## Kullanım

| Ne | Nasıl |
|---|---|
| Uyandır | **"Hey Jarvis"** de ya da **Ctrl + Alt + J** |
| Paneli aç / gizle | **Ctrl + Alt + H**, saatin yanındaki Jarvis simgesi ya da masaüstündeki **Jarvis** kısayolu |
| Yazarak komut ver | Panelin altındaki kutu |
| Konuşmayı sustur | Panelde **Esc** |
| Kapat | Tepsi simgesi > **Çıkış** (pencerenin X'i sadece gizler) |

Windows açılınca Jarvis arka planda, pencere olmadan başlar. "Hey Jarvis" deyince panel açılır,
iş bitince 15 saniye sonra kendiliğinden gizlenir.

Örnek komutlar: "Spotify'ı aç", "dolar kaç lira", "masaüstünde neler var", "okunmamış maillerimi oku",
"WhatsApp'ta okunmamış mesajlarım ne", "Ahmet'e WhatsApp'tan akşam geliyorum yaz", "sesi yüzde 30 yap".

## Güvenlik

- **Korunan klasörler** (`config.yaml` > `korunan_klasorler`): silinemez, taşınamaz, üzerine yazılamaz.
- Silinen her şey **Geri Dönüşüm Kutusu**'na gider.
- Silme, kapatma, kayıt defteri, mesaj gönderme, takip/beğeni öncesi **onay** sorulur
  (sesli "evet/hayır" ya da paneldeki düğmeler). Cevap gelmezse işlem yapılmaz.
- Kayıt defteri değişikliklerinden önce yedek: `yedekler\registry\`.
- Her komut kaydı: `logs\`.

## Dosyalar

```
main.py                 başlatıcı (--arkaplan, --konsol)
config.yaml             modeller, ses, kısayol, korunan klasörler
.env                    API anahtarı ve Gmail uygulama şifresi (gizli, paylaşma)
Jarvis.bat              paneli aç
Jarvis-konsol.bat       pencere olmadan, konsolda çalıştır (sorun ararken)
Kurulum.bat             kurulum / onarım + kısayollar + Windows açılışında başlatma
scripts\
  kurulum.ps1                   Kurulum.bat'ın yaptığı iş
  otomatik-baslatma-kapat.ps1   Windows açılışında başlamayı kapatır
  ses_ornekleri.py              ses örneklerini ornekler\ klasörüne kaydeder
jarvis\                 kaynak kod (beyin, dinle, konus, guvenlik, araclar\, arayuz\)
tests\                  otomatik testler (.venv\Scripts\python.exe -m pytest)
docs\                   tasarım ve plan
```

## Ayarlar

- **Ses:** `config.yaml` > `tts_ses` (Kore, Aoede, Leda, Zephyr, Sulafat...). Gemini ücretsiz ses kotası
  dakikada 3 cevap; aşılınca Edge "Emel" sesi kullanılır.
- **Gmail:** Google hesabında 2 adımlı doğrulamayı aç, myaccount.google.com/apppasswords adresinden
  uygulama şifresi al, `.env` içine `GMAIL_ADRES` ve `GMAIL_UYGULAMA_SIFRESI` yaz.
- **WhatsApp / Instagram:** Jarvis kendi Edge penceresini kullanır; ilk seferde QR okut / giriş yap.

## Sorun giderme

- Çalışmıyor gibi: `Jarvis-konsol.bat` ile aç, hatayı gör. Ayrıntılar `logs\` içinde.
- Paketler bozuldu: `Kurulum.bat`.
- "Hey Jarvis"i duymuyor: Windows Ayarlar > Gizlilik > Mikrofon'da masaüstü uygulamalarına izin ver.
