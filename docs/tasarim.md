# Jarvis — Tasarım Belgesi

Tarih: 2026-12-05

## 1. Amaç

Kullanıcının Windows bilgisayarında çalışan, Türkçe konuşan, sesle komut alan ve
bilgisayarda kullanıcının yerine iş yapan bir asistan. Sohbet ikinci planda; asıl
iş komut yerine getirmek. Hiçbir ücretli servis kullanılmayacak.

## 2. Hedefler

- Sesle uyandırma ("Hey Jarvis") ve Türkçe sesli komut.
- Türkçe, doğal, 1.0x hızda sesli cevap.
- Uygulama açma / kapatma.
- Dosya ve klasör işlemleri, PowerShell komutları (geniş erişim).
- Kayıt defteri (regedit) okuma / yazma.
- Google'da arama yapıp sonucu sesli özetleme.
- Gmail okuma ve özetleme.
- WhatsApp ve Instagram: mesajları okuma, özetleme, kullanıcı adına mesaj
  yazma / gönderme ve diğer işlemler.

## 3. Hedef dışı

- Uzun sohbet / arkadaşlık asistanı.
- Grok'un "Liora" sesinin birebir kopyası (sadece ücretli xAI API'de var).
- Çevrimdışı çalışma (internet gerekir).

## 4. Asla olmaması gerekenler (anti-hedefler)

- Proje klasörlerinden bir şey silmek.
- Kullanıcının onayı olmadan birine mesaj göndermek, paylaşım yapmak, takip etmek.
- Yedek almadan kayıt defterini değiştirmek.
- WhatsApp / Instagram hesabının kapatılmasına yol açacak otomasyon.
- Ücret çıkarmak.

## 5. Kısıtlar

- Donanım: i5-1135G7, 7.8 GB RAM, harici ekran kartı yok → yerel büyük dil modeli
  kullanılamaz, beyin bulutta (Gemini ücretsiz katman).
- Python kurulu değil → `winget` ile Python 3.12 kurulacak.
- Gemini ücretsiz katmanında dakikalık ve günlük istek limiti var; limit Google
  tarafından belirlenir ve değişebilir.
- API anahtarı yalnızca `C:\Users\ozdem\jarvis\.env` içinde tutulur.

## 6. Yaklaşımlar

### Beyin
| Seçenek | Artı | Eksi |
|---|---|---|
| **Gemini API ücretsiz katman (seçildi)** | Ücretsiz, iyi Türkçe, araç çağırma (function calling) | İnternet şart, günlük limit, veriler Google'a gider |
| Yerel model (Ollama) | Çevrimdışı, gizli | Bu donanımda çok yavaş, Türkçesi zayıf |
| Ücretli API (GPT, Grok vb.) | En güçlü | Ücretli — kullanıcı istemiyor |

### WhatsApp / Instagram
| Seçenek | Artı | Eksi |
|---|---|---|
| **A) Tarayıcı otomasyonu — Playwright (kullanıcı seçti)** | Ücretsiz, insan gibi davranır, ban riski en düşük | Yavaşça, site tasarımı değişince düzeltme gerekebilir |
| B) Resmi olmayan kütüphaneler (`whatsapp-web.js`, `instagrapi`) | Hızlı | Instagram'da yüksek hesap kapatılma riski |
| C) Resmi API'ler | Kararlı | Sadece işletme hesapları, kişisel hesaba uymaz |

### Ses
| Seçenek | Artı | Eksi |
|---|---|---|
| **Gemini TTS ana ses + Edge "Emel" yedek (seçildi)** | Ücretsiz, doğal; limit dolunca kesintisiz yedek | Gemini TTS günlük limiti düşük olabilir |
| Sadece Edge TTS | Sınırsız ücretsiz | Daha robotik |
| Grok / xAI ses | Kullanıcının istediği ses | Ücretli |

## 7. Mimari

```
Mikrofon
  → Uyandırma kelimesi: openWakeWord "hey_jarvis" (çevrimdışı, ücretsiz)
  → Kayıt (sessizlik algılanınca durur)
  → Konuşmayı yazıya çevirme: Google Web Speech (SpeechRecognition kütüphanesi, tr-TR, ücretsiz)
  → Beyin: Gemini (google-genai SDK) + araç çağırma döngüsü
        gemini-2.5-flash, limit dolarsa gemini-2.5-flash-lite
  → Araçlar (aşağıda)
  → Cevap metni → Ses: Gemini TTS, hata/limit → edge-tts tr-TR-EmelNeural
  → Hoparlör
```

Klavye kısayolu (ör. `Ctrl+Alt+J`) uyandırma kelimesine alternatif olarak dinlemeyi başlatır.

### Araçlar (Gemini'ye verilen fonksiyonlar)

| Araç | Ne yapar |
|---|---|
| `uygulama_ac(ad)` / `uygulama_kapat(ad)` | Başlat menüsü kısayolları + bilinen yollar üzerinden uygulama açar / kapatır |
| `powershell_calistir(komut)` | PowerShell komutu çalıştırır, çıktıyı döner (güvenlik filtresinden geçer) |
| `dosya_listele / dosya_oku / dosya_yaz / dosya_tasi / dosya_sil` | Dosya işlemleri; silme her zaman Geri Dönüşüm Kutusu'na |
| `kayit_oku(anahtar)` / `kayit_yaz(anahtar, değer)` | Kayıt defteri; yazmadan önce `reg export` yedeği |
| `google_ara(sorgu)` | Gemini'nin Google Search özelliğiyle arayıp kaynaklı özet döner |
| `tarayicida_ac(url)` | Varsayılan tarayıcıda sayfa açar |
| `mail_listele / mail_oku` | Gmail IMAP (uygulama şifresi ile) |
| `whatsapp_okunmamis / whatsapp_sohbet_oku / whatsapp_gonder` | Playwright ile web.whatsapp.com |
| `instagram_dm_oku / instagram_dm_gonder / instagram_islem` | Playwright ile instagram.com |
| `sistem_bilgisi` | Pil, ses seviyesi, saat, vb. |
| `ses_seviyesi(değer)` | Ses aç/kıs |

## 8. Güvenlik kuralları

1. **Korunan klasörler** (`config.yaml` içinde, kullanıcı düzenleyebilir):
   - `C:\Users\ozdem\OneDrive\Belgeler`
   - `C:\Users\ozdem\jarvis`
   Masaüstü (`C:\Users\ozdem\OneDrive\Desktop`) korunan listede değildir:
   Jarvis orada tam yetkilidir; silme yine Geri Dönüşüm Kutusu'na ve onaylı.
   Bu klasörlerde ve altlarında silme / üzerine yazma / taşıma **tamamen
   engellenir** (onayla bile yapılmaz). PowerShell komutları da bu yollar için
   taranır.
2. **Silme** her zaman Geri Dönüşüm Kutusu'na (`send2trash`), kalıcı silme yok.
3. **Sesli onay gereken işlemler:** silme, kayıt defteri yazma, kapat/yeniden
   başlat, süreç sonlandırma, mesaj gönderme, paylaşım, takip/beğeni, riskli
   PowerShell kalıpları (`Remove-Item`, `reg`, `Set-ItemProperty HKLM`,
   `Stop-Computer`, `format`, `diskpart`, `bcdedit`, `icacls`, vb.).
   Jarvis ne yapacağını okur, kullanıcı "evet / onaylıyorum / gönder" demezse iptal.
4. **Kayıt defteri:** her yazmadan önce ilgili anahtar
   `C:\Users\ozdem\jarvis\yedekler\registry\` altına `.reg` olarak yedeklenir.
   HKLM değişiklikleri UAC penceresi üzerinden yetki ister.
5. Jarvis normal kullanıcı olarak çalışır (sürekli yönetici değil).
6. Her komut ve araç çağrısı `C:\Users\ozdem\jarvis\logs\` altına kaydedilir.
7. WhatsApp / Instagram işlemleri arasına insan benzeri gecikmeler eklenir,
   toplu mesaj gönderimi yapılmaz.

## 9. Dosya yapısı

```
C:\Users\ozdem\jarvis\
  .env                 GEMINI_API_KEY, GMAIL_ADRES, GMAIL_UYGULAMA_SIFRESI
  config.yaml          korunan klasörler, ses adı, kısayol, model adları
  main.py              başlatma, ana döngü
  jarvis\
    dinle.py           uyandırma kelimesi + kayıt + yazıya çevirme
    konus.py           Gemini TTS + Edge yedek
    beyin.py           Gemini araç çağırma döngüsü, sistem talimatı
    guvenlik.py        korunan yollar, onay gereken işlemler, PowerShell filtresi
    araclar\
      sistem.py  dosya.py  kayit.py  arama.py  mail.py  whatsapp.py  instagram.py
  tarayici_profili\    Playwright kalıcı oturumu (WhatsApp/Instagram girişleri)
  yedekler\  logs\  docs\
  Jarvis.bat           çift tıkla başlat
```

## 10. Kurulum adımları (kullanıcının yapacakları)

1. Python kurulumunu onaylamak (UAC penceresi çıkabilir).
2. Gmail: 2 adımlı doğrulama açık değilse açmak, myaccount.google.com/apppasswords
   adresinden "uygulama şifresi" oluşturup Jarvis'e vermek.
3. İlk açılışta WhatsApp Web QR kodunu telefonla okutmak, Instagram'a bir kez giriş yapmak.
4. Ses örneklerinden birini seçmek.

## 11. Kurucuya bırakılanlar

- Uyandırma eşiği, sessizlik süresi gibi ayarların ince ayarı.
- WhatsApp / Instagram sayfa seçicilerinin (selector) belirlenmesi.
- Uygulama adlarını eşleştirme yöntemi.
- Windows açılışında otomatik başlatma (isteğe bağlı, sonradan).

## 12. Verilen kararlar (kullanıcı düzeltebilir)

- Uyandırma kelimesi "Hey Jarvis" (openWakeWord'ün hazır modeli; Türkçe özel
  kelime eğitimi zahmetli).
- Gmail erişimi IMAP + uygulama şifresi ile (Google Cloud projesi kurmaktan basit).
- Korunan klasör listesi: Belgeler ve jarvis klasörü. Masaüstü kullanıcının isteğiyle tam erişimli.
- Silme hep Geri Dönüşüm Kutusu'na.
- Arayüz: konsol penceresi (sonradan sistem tepsisi simgesi eklenebilir).
