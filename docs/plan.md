# Jarvis Uygulama Planı

**Goal:** Türkçe sesle komut alan, Gemini ücretsiz katmanıyla karar veren ve bilgisayarda (dosya, uygulama, regedit, arama, Gmail, WhatsApp, Instagram) kullanıcının yerine iş yapan bir masaüstü asistanı.

**Architecture:** Tek Python süreci, tek ana iş parçacığı. Döngü: uyandırma (openWakeWord / kısayol) → kayıt → Google STT → Gemini araç çağırma döngüsü → araçlar (her riskli araç `guvenlik.onay_iste` üzerinden sesli onay alır) → TTS (Gemini, yedek Edge). WhatsApp/Instagram, kurulu Edge tarayıcısı üzerinden Playwright kalıcı profil ile sürülür.

**Tech Stack:** Python 3.12, google-genai, SpeechRecognition, sounddevice, numpy, openwakeword (onnx), edge-tts, miniaudio, keyboard, pycaw, send2trash, playwright (channel="msedge"), python-dotenv, PyYAML, pytest.

**Spec:** `C:\Users\ozdem\jarvis\docs\tasarim.md`

## Global Constraints

- Ücretli servis yok. Beyin: `gemini-2.5-flash`, 429/limitte `gemini-2.5-flash-lite`.
- TTS: `gemini-2.5-flash-preview-tts`, hız 1.0x; hata/limitte `edge-tts` `tr-TR-EmelNeural`, rate `+0%`.
- STT dili `tr-TR`. Tüm sesli cevaplar Türkçe.
- Anahtarlar yalnızca `C:\Users\ozdem\jarvis\.env` içinde; `.gitignore` içinde `.env`, `tarayici_profili/`, `logs/`, `yedekler/`.
- Korunan klasörler: `C:\Users\ozdem\OneDrive\Belgeler`, `C:\Users\ozdem\jarvis`. Bunlarda silme/taşıma/üzerine yazma onayla bile yapılmaz. Masaüstü korunmaz.
- Silme her zaman Geri Dönüşüm Kutusu'na (`send2trash`).
- Onay gerektirenler: silme, kayıt defteri yazma, kapat/yeniden başlat, süreç sonlandırma, mesaj gönderme, paylaşım, takip/beğeni, riskli PowerShell kalıpları.
- Kayıt defteri yazmadan önce `reg export` → `C:\Users\ozdem\jarvis\yedekler\registry\`.
- Jarvis normal kullanıcı olarak çalışır; tüm komutlar `logs\` altına yazılır.
- Metin kodlaması UTF-8 (`PYTHONUTF8=1`; PowerShell çağrıları `[Console]::OutputEncoding=[Text.Encoding]::UTF8` ile başlar).

## Review Focus

1. **Yanlış duyulan komut** (STT "Ahmet"i "Mehmet" anlar): onay cümlesi alıcıyı ve mesajı birebir okumalı → `test_onay_aciklamasi_alici_ve_metni_icerir` (Task 9).
2. **Korunan klasöre dolaylı yol** (`..`, büyük/küçük harf, `%USERPROFILE%`, `$env:USERPROFILE`, `~`, `Documents` yönlendirmesi): engellenmeli → `test_korunan_dolayli_yollar` (Task 2).
3. **İnternet yok / Gemini 429**: çökmeden kısa sesli hata, yedek model → `test_429_yedek_modele_gecer`, `test_ag_hatasi_cokmez` (Task 6).
4. **Sessizlik / anlaşılmayan ses**: boş metin beyne gitmez, uyandırmaya döner → `test_bos_metin_yoksayilir` (Task 8).
5. **Belirsiz onay cevabı** ("hayır gönder", "bilmem"): sadece açık evet kelimeleri onaydır, içinde "hayır/iptal/dur" geçen her cevap ret → `test_onay_cevabi_ayristirma` (Task 2).

---

### Task 1: Kurulum, iskelet, ayarlar

**Files:**
- Create: `C:\Users\ozdem\jarvis\{.gitignore,.env,config.yaml,requirements.txt,jarvis\__init__.py,jarvis\ayarlar.py,jarvis\araclar\__init__.py,tests\test_ayarlar.py}`

**Interfaces:**
- Produces: `ayarlar.yukle() -> Ayarlar` (dataclass: `gemini_api_key:str, gmail_adres:str|None, gmail_sifre:str|None, korunan_klasorler:list[Path], ana_model:str, yedek_model:str, tts_model:str, tts_ses:str, edge_ses:str, kisayol:str, kok:Path`)

- [ ] Step 1: `winget install -e --id Python.Python.3.12`; `py -3.12 -m venv .venv`; `pip install -r requirements.txt`; `playwright` için ek indirme yok (Edge kullanılıyor).
- [ ] Step 2: `git init`; `.gitignore` yaz; `.env`'e `GEMINI_API_KEY` yaz.
- [ ] Step 3: Test yaz: `test_yukle_varsayilanlar` → `a.ana_model=="gemini-2.5-flash"`, `a.yedek_model=="gemini-2.5-flash-lite"`, `a.edge_ses=="tr-TR-EmelNeural"`, `Path(r"C:\Users\ozdem\OneDrive\Belgeler") in a.korunan_klasorler`, Masaüstü listede yok.
- [ ] Step 4: Fail gör, `ayarlar.py` yaz (dotenv + yaml), pass gör.
- [ ] Step 5: Commit `chore: iskelet ve ayarlar`.

### Task 2: Güvenlik katmanı

**Files:** Create `jarvis\guvenlik.py`, `tests\test_guvenlik.py`

**Interfaces:**
- Produces:
  - `korunan_mu(yol: str|Path) -> bool` — ortam değişkenlerini ve `~`'yi açar, `resolve()`, büyük/küçük harf duyarsız, alt yol kontrolü.
  - `powershell_degerlendir(komut: str) -> Literal["serbest","onay","engel"]` — komutta `$env:X`/`%X%`/`~` açılır; korunan yol + yazma/silme fiili (`Remove-Item|rm|del|rd|rmdir|Move-Item|mv|Set-Content|Out-File|Clear-Content|>`) → `engel`; riskli kalıp (`Remove-Item, Stop-Process, Stop-Computer, Restart-Computer, shutdown, reg , Set-ItemProperty, New-ItemProperty, Remove-ItemProperty, format, diskpart, bcdedit, icacls, takeown, cipher`) → `onay`; aksi `serbest`.
  - `onay_cevabi_mi(metin: str) -> bool` — evet kelimeleri: `evet, onaylıyorum, onayla, gönder, yap, tamam`; `hayır, iptal, dur, yapma, vazgeç` içeriyorsa `False`.
  - `set_onay_fonksiyonu(fn: Callable[[str], bool])`, `onay_iste(aciklama: str) -> bool` (fn yoksa `False`).
  - `class KorunanYolHatasi(Exception)`

- [ ] Step 1: Testler:
  - `test_korunan_dolayli_yollar`: `korunan_mu(r"c:\users\OZDEM\onedrive\belgeler\x.txt")`, `korunan_mu(r"%USERPROFILE%\OneDrive\Belgeler\a")`, `korunan_mu(r"C:\Users\ozdem\Desktop\..\OneDrive\Belgeler")` hepsi `True`; `korunan_mu(r"C:\Users\ozdem\OneDrive\Desktop\a.txt")` `False`.
  - `test_powershell_degerlendir`: `"Get-ChildItem"`→serbest; `"Remove-Item C:\temp\a.txt"`→onay; `"Remove-Item $env:USERPROFILE\OneDrive\Belgeler\x -Recurse"`→engel; `"Stop-Computer"`→onay.
  - `test_onay_cevabi_ayristirma`: `"evet gönder"`→True; `"hayır gönder"`→False; `"bilmem"`→False; `""`→False.
  - `test_onay_iste_varsayilan_red`: fonksiyon atanmadan `onay_iste("x") is False`.
- [ ] Step 2: Fail → yaz → pass. Commit `feat: güvenlik katmanı`.

### Task 3: Sistem ve dosya araçları

**Files:** Create `jarvis\araclar\sistem.py`, `jarvis\araclar\dosya.py`, `tests\test_dosya.py`, `tests\test_sistem.py`

**Interfaces:**
- Consumes: Task 2 fonksiyonları.
- Produces (hepsi `str` döner — Gemini'ye giden sonuç metni; hata da metin olarak döner, istisna fırlatmaz):
  - `powershell_calistir(komut: str) -> str` — `engel`→"Engellendi: korunan klasör"; `onay`→`onay_iste` yoksa "İptal edildi"; çıktı 4000 karakterle sınırlı; zaman aşımı 60 sn.
  - `uygulama_ac(ad: str) -> str` — `Get-StartApps` listesinden `difflib` eşleşmesi (eşik 0.5) → `explorer shell:AppsFolder\<AppID>`; bulunamazsa `os.startfile(ad)` dene.
  - `uygulama_kapat(ad: str) -> str` — onaylı `Stop-Process -Name`.
  - `ses_seviyesi(yuzde: int) -> str` (pycaw, 0–100 kırp), `sistem_bilgisi() -> str` (saat, tarih, pil).
  - `dosya_listele(yol:str)->str`, `dosya_oku(yol:str)->str` (ilk 8000 karakter), `dosya_yaz(yol:str, icerik:str)->str` (korunanda var olan dosyaya yazma engel, yeni dosya serbest), `dosya_tasi(kaynak:str, hedef:str)->str` (kaynak korunansa engel), `dosya_sil(yol:str)->str` (korunansa engel, aksi onay + `send2trash`).
- [ ] Step 1: Testler (`tmp_path`, `monkeypatch` ile `onay_iste`):
  - `test_sil_onaysiz_silmez`, `test_sil_onayla_geri_donusume` (send2trash mock çağrıldı), `test_sil_korunan_engel` (onay True olsa bile mock çağrılmadı, sonuçta "Engellendi").
  - `test_yaz_korunanda_var_olan_dosya_engel`.
  - `test_powershell_serbest_calisir`: `powershell_calistir("Write-Output merhaba")` içinde `"merhaba"`.
  - `test_powershell_turkce_karakter`: `Write-Output 'ığüşöç'` çıktısında `"ığüşöç"`.
- [ ] Step 2: Fail → yaz → pass. Commit `feat: sistem ve dosya araçları`.

### Task 4: Kayıt defteri aracı

**Files:** Create `jarvis\araclar\kayit.py`, `tests\test_kayit.py`

**Interfaces:**
- Produces: `kayit_oku(anahtar: str, deger_adi: str|None=None) -> str`; `kayit_yaz(anahtar: str, deger_adi: str, veri: str, tur: Literal["REG_SZ","REG_DWORD","REG_QWORD","REG_EXPAND_SZ"]="REG_SZ") -> str`.
- Yazma sırası: onay → anahtar varsa `reg export "<anahtar>" yedekler\registry\<zaman>_<güvenli_ad>.reg /y` → `reg add`. `HKLM` ile başlıyorsa `reg add` UAC ile yükseltilmiş (`Start-Process reg -Verb RunAs -Wait`).
- [ ] Step 1: Testler `HKCU\Software\JarvisTest` üzerinde: `test_yaz_oku` (onay True), `test_yaz_once_yedek_alir` (ikinci yazmada `.reg` dosyası oluştu), `test_onaysiz_yazmaz`. Teardown: `reg delete HKCU\Software\JarvisTest /f`.
- [ ] Step 2: Fail → yaz → pass. Commit `feat: kayıt defteri aracı`.

### Task 5: Ses çıkışı (konuş)

**Files:** Create `jarvis\konus.py`, `tests\test_konus.py`

**Interfaces:**
- Produces: `class Konusmaci(ayarlar)` ; `.konus(metin: str) -> None` (bloklar, çalınca döner); `.sentezle(metin: str) -> tuple[np.ndarray, int]`.
- Gemini TTS: `response_modalities=["AUDIO"]`, `speech_config.voice_config.prebuilt_voice_config.voice_name=ayarlar.tts_ses`; çıktı PCM 16-bit mono 24000 Hz. Hata → `edge_tts.Communicate(metin, edge_ses)` mp3 → `miniaudio.decode`. Çalma `sounddevice.play` + `wait`.
- Gemini TTS bir kez 429 alırsa o gün (tarih değişene kadar) doğrudan Edge kullanılır.
- [ ] Step 1: Testler: `test_gemini_hata_edge_yedek` (Gemini istemcisi istisna fırlatır → edge yolu çağrıldı), `test_429_sonra_gun_boyu_edge`.
- [ ] Step 2: Fail → yaz → pass. Manuel: `python -m jarvis.konus "Merhaba, ben Jarvis."` sesi duyuldu.
- [ ] Step 3: `ornekler.py`: `Kore, Aoede, Leda, Zephyr, Despina` + Edge Emel ile aynı cümleyi `ornekler\*.wav` olarak kaydet; kullanıcı seçer, `config.yaml` `tts_ses` güncellenir. Commit `feat: ses çıkışı`.

### Task 6: Beyin (Gemini araç döngüsü)

**Files:** Create `jarvis\beyin.py`, `jarvis\arac_kaydi.py`, `tests\test_beyin.py`

**Interfaces:**
- Consumes: Task 3, 4, 7, 9 araç fonksiyonları (kayıt `arac_kaydi.TUM_ARACLAR: list[Callable]`).
- Produces: `class Beyin(ayarlar, araclar: list[Callable], istemci=None)`; `.sor(metin: str) -> str` (sesli okunacak son cevap).
- google-genai otomatik fonksiyon çağırma (`tools=araclar`, `automatic_function_calling.maximum_remote_calls=10`); sohbet geçmişi son 20 tur.
- Sistem talimatı: Türkçe, kısa (en fazla 2–3 cümle) cevap; bilgisayar işlerini araçla yap; emin değilsen sor; mesaj/gönderi metnini kullanıcının söylediğine sadık yaz.
- 429 → `yedek_model` ile tekrar; o da 429 → "Bugünlük ücretsiz limit doldu." Ağ hatası → "İnternete bağlanamadım."
- [ ] Step 1: Testler sahte istemciyle: `test_429_yedek_modele_gecer`, `test_ag_hatasi_cokmez` (istisna fırlatmaz, Türkçe hata metni döner), `test_iki_429_limit_mesaji`.
- [ ] Step 2: Fail → yaz → pass. Manuel: `python -m jarvis.beyin "not defteri aç"` Notepad açıldı. Commit `feat: beyin`.

### Task 7: Arama ve Gmail araçları

**Files:** Create `jarvis\araclar\arama.py`, `jarvis\araclar\mail.py`, `tests\test_mail.py`

**Interfaces:**
- Produces: `google_ara(sorgu: str) -> str` (ayrı Gemini çağrısı, `tools=[Tool(google_search=GoogleSearch())]`, Türkçe 3–4 cümle özet); `tarayicida_ac(url: str) -> str`; `mail_listele(adet: int=10, sadece_okunmamis: bool=True) -> str` (gönderen, konu, tarih; `imap.gmail.com` SSL); `mail_oku(sira: int) -> str` (düz metin gövde, ilk 4000 karakter).
- Gmail bilgisi yoksa: "Gmail uygulama şifresi ayarlanmamış." döner. Mailler okundu olarak işaretlenmez (`BODY.PEEK[]`).
- [ ] Step 1: Testler: `test_mail_bilgisi_yoksa_mesaj`, `test_mail_listele_basliklari_coz` (sahte IMAP, `=?UTF-8?B?...?=` Türkçe konu çözülür).
- [ ] Step 2: Fail → yaz → pass. Manuel: `google_ara("bugün İstanbul hava durumu")` mantıklı özet. Commit `feat: arama ve gmail`.

### Task 8: Dinleme (uyandırma + STT)

**Files:** Create `jarvis\dinle.py`, `tests\test_dinle.py`

**Interfaces:**
- Produces: `class Dinleyici(ayarlar)`; `.uyanmayi_bekle() -> None` (openWakeWord `hey_jarvis` skor ≥ 0.5 veya `ayarlar.kisayol` basıldı); `.komut_al(zaman_asimi: float=8.0) -> str` (16 kHz kayıt, 1.2 sn sessizlikte dur, `recognize_google(language="tr-TR")`, anlaşılmazsa `""`); `.evet_hayir_sor() -> bool` (`komut_al` + `guvenlik.onay_cevabi_mi`).
- İlk çalıştırmada `openwakeword.utils.download_models()`.
- [ ] Step 1: Test: `test_bos_metin_yoksayilir` — ana döngü yardımcı fonksiyonu `isle(metin, beyin, konusmaci)` boş/boşluk metinde `beyin.sor` çağırmaz (Task 10'daki `main.isle` imzası).
- [ ] Step 2: Fail → yaz → pass. Manuel: "Hey Jarvis" algılandı; Türkçe cümle doğru yazıya döktü. Commit `feat: dinleme`.

### Task 9: WhatsApp ve Instagram (Playwright)

**Files:** Create `jarvis\araclar\tarayici.py`, `jarvis\araclar\whatsapp.py`, `jarvis\araclar\instagram.py`, `tests\test_mesajlasma.py`

**Interfaces:**
- Produces:
  - `tarayici.sayfa(url_baslangici: str) -> Page` — tek `launch_persistent_context(kok/"tarayici_profili", channel="msedge", headless=False)`; aynı siteye ait sekme varsa onu döner.
  - `whatsapp_okunmamis() -> str`, `whatsapp_sohbet_oku(kisi: str, adet: int=10) -> str`, `whatsapp_gonder(kisi: str, mesaj: str) -> str`.
  - `instagram_dm_oku(kisi: str|None=None) -> str`, `instagram_dm_gonder(kisi: str, mesaj: str) -> str`, `instagram_islem(islem: Literal["begen","takip_et","takibi_birak"], hedef: str) -> str`.
  - `gonderim_aciklamasi(platform: str, kisi: str, mesaj: str) -> str` → `f"{platform} üzerinden {kisi} kişisine şunu göndereceğim: {mesaj}. Göndereyim mi?"`
- Gönder/işlem: önce kişi aranır ve bulunan tam ad onay cümlesinde kullanılır; `onay_iste(gonderim_aciklamasi(...))` False → "Gönderilmedi."; adımlar arası 0.8–2.0 sn rastgele bekleme; giriş yapılmamışsa "WhatsApp'a giriş gerekli, QR kodu okut." döner.
- [ ] Step 1: Testler (Playwright'sız saf kısımlar): `test_onay_aciklamasi_alici_ve_metni_icerir`; `test_onaysiz_gonderilmez` (sayfa nesnesi mock, `fill`/`press` çağrılmadı).
- [ ] Step 2: Fail → yaz → pass.
- [ ] Step 3: Manuel (kullanıcıyla): QR ile giriş; okunmamışları oku; kullanıcının kendi numarasına ("Ben" / kendine mesaj) test mesajı. Instagram girişi; DM listesi okundu. Commit `feat: whatsapp ve instagram`.

### Task 10: Ana döngü ve başlatıcı

**Files:** Create `main.py`, `Jarvis.bat`, `jarvis\kayitci.py`

**Interfaces:**
- Consumes: `Dinleyici`, `Beyin`, `Konusmaci`, `guvenlik.set_onay_fonksiyonu`.
- Produces: `isle(metin: str, beyin, konusmaci) -> None`; `main()`.
- `set_onay_fonksiyonu(lambda a: (konusmaci.konus(a), dinleyici.evet_hayir_sor())[1])`.
- Döngü: uyan → kısa "Efendim?" → komut → `isle` → tekrar bekle. `Ctrl+C` temiz çıkış. Her tur `logs\<tarih>.log`'a (metin, araç çağrıları, sonuç).
- `Jarvis.bat`: `set PYTHONUTF8=1` + `.venv\Scripts\python.exe main.py`.
- [ ] Step 1: `pytest` tümü yeşil.
- [ ] Step 2: Uçtan uca manuel senaryolar: "Hey Jarvis, hesap makinesini aç"; "Google'da bugün dolar kaç ara"; "masaüstünde deneme.txt oluştur", sonra "onu sil" (onay sorulur, Geri Dönüşüm'e gider); "Belgeler'deki bir dosyayı sil" (engellendi denir); "okunmamış maillerimi oku"; WhatsApp okunmamışlar.
- [ ] Step 3: Commit `feat: ana döngü ve başlatıcı`.

### Task 11: HUD arayüzü (kullanıcı isteği: "taşaklı bir arayüz")

**Files:** Create `jarvis\arayuz\hud.html`, `jarvis\arayuz\pencere.py`, `tests\test_pencere.py`; Modify `main.py`

**Interfaces:**
- Consumes: Task 10 `isle`, `Dinleyici`, `Konusmaci`.
- Produces: `class Arayuz` — `durum(ad: Literal["bekliyor","dinliyor","dusunuyor","konusuyor"])`, `mesaj(kim: Literal["sen","jarvis","sistem"], metin: str)`, `seviye(deger: float)` (mikrofon/ses genliği 0–1), `onay_sor(aciklama: str) -> bool` (Evet/Hayır düğmesi VEYA sesli cevap, hangisi önce gelirse); JS'den `api.yaz(metin)` (klavyeyle komut), `api.dinle()` (mikrofon düğmesi).
- pywebview (Edge WebView2) ana iş parçacığında; Jarvis döngüsü tek arka plan iş parçacığında (Playwright da o iş parçacığında kalır). Python → JS: `window.evaluate_js` ile JSON olay.
- Görünüm: koyu arka plan, ortada canvas ile dönen halkalı, ses genliğine göre nabız atan çekirdek; duruma göre renk (bekliyor: soğuk mavi, dinliyor: camgöbeği, düşünüyor: kehribar, konuşuyor: beyaz-mavi); sağda konuşma kaydı; altta komut yazma kutusu; köşede saat, CPU/RAM, internet durumu.
- [ ] Step 1: Test: `test_olay_json_kacisi` — `Arayuz._olay_js("mesaj", {"metin": "a'b\"c</script>"})` geçerli JS üretir (json.dumps ile), metin bozulmadan taşınır.
- [ ] Step 2: Fail → yaz → pass. Manuel: pencere açılır, durumlar ve animasyon görünür, yazılan komut işlenir. Commit `feat: HUD arayüzü`.
