"""Beyin: Gemini ile araç çağırma döngüsü."""
import sys
from datetime import datetime
from typing import Callable

from google.genai import types

from jarvis.ayarlar import Ayarlar
from jarvis.istemci import kota_bitisi, kota_hatasi_mi

TALIMAT = r"""Sen Jarvis'sin: kullanıcının Windows bilgisayarında çalışan, Türkçe konuşan kişisel asistan.
Kullanıcıya "efendim" diye hitap edebilirsin. Cevapların sesli okunur:
- En fazla 2-3 kısa cümle. Markdown, emoji, liste, kod bloğu kullanma.
- İş yapılacaksa önce aracı çağır, sonra sonucu tek cümleyle söyle.
- Silme, kapatma, kayıt defteri, mesaj gönderme gibi işlemlerde onayı araçlar kendisi ister; sen ayrıca sorma.
- Bir araç "Engellendi" veya "İptal edildi" derse bunu kullanıcıya kısaca söyle, başka yoldan zorlamaya çalışma.
- Mesaj veya gönderi metnini kullanıcının söylediğine sadık yaz, kendinden bir şey ekleme.
- Ne istendiği belirsizse kısa bir soru sor.
Önemli klasörler:
- Masaüstü: C:\Users\ozdem\OneDrive\Desktop
- Belgeler: C:\Users\ozdem\OneDrive\Belgeler (korunuyor: silinemez/taşınamaz)
- İndirilenler: C:\Users\ozdem\Downloads
Şu an: {zaman}."""

_AZAMI_GECMIS = 40


class Beyin:
    def __init__(self, ayarlar: Ayarlar, araclar: list[Callable], istemci=None):
        self.a = ayarlar
        if istemci is None:
            from jarvis.istemci import yeni_istemci
            istemci = yeni_istemci(ayarlar.gemini_api_key, 25000)
        self.istemci = istemci
        self.araclar = araclar
        self.gecmis: list = []
        self._ana_kapali_bitis = datetime.min

    def _config(self, model: str) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=TALIMAT.format(zaman=f"{datetime.now():%d.%m.%Y %A %H:%M}"),
            tools=self.araclar or None,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=10),
            thinking_config=types.ThinkingConfig(thinking_level="low") if model == self.a.ana_model else None,
        )

    def _kirp(self) -> None:
        if len(self.gecmis) <= _AZAMI_GECMIS:
            return
        g = self.gecmis[-_AZAMI_GECMIS:]
        # Geçmiş bir kullanıcı metniyle başlamalı (yarım kalmış araç çağrısıyla değil)
        while g and not (getattr(g[0], "role", None) == "user" and
                         any(getattr(p, "text", None) for p in (getattr(g[0], "parts", None) or []))):
            g = g[1:]
        self.gecmis = g

    def _calistir(self, model: str, icerik: list):
        return self.istemci.models.generate_content(model=model, contents=icerik, config=self._config(model))

    def sor(self, metin: str) -> str:
        kullanici = types.Content(role="user", parts=[types.Part(text=metin)])
        icerik = self.gecmis + [kullanici]
        modeller = [self.a.yedek_model] if datetime.now() < self._ana_kapali_bitis else [self.a.ana_model, self.a.yedek_model]
        for model in modeller:
            try:
                r = self._calistir(model, icerik)
            except Exception as e:
                print(f"[beyin] {model} hatası: {str(e)[:200]}", file=sys.stderr)
                if kota_hatasi_mi(e):
                    if model == self.a.ana_model:
                        self._ana_kapali_bitis = kota_bitisi(e)
                    continue
                if any(k in str(e) for k in ("503", "504", "500", "UNAVAILABLE", "DEADLINE_EXCEEDED", "INTERNAL")):
                    continue
                if isinstance(e, (ConnectionError, OSError, TimeoutError)) or "connect" in str(e).lower():
                    return "İnternete bağlanamadım efendim."
                return "Bir hata oldu efendim, tekrar dener misiniz?"
            afc = list(r.automatic_function_calling_history or [])
            yeni = (afc if afc else icerik)
            cevap_icerik = r.candidates[0].content if r.candidates else None
            self.gecmis = list(yeni) + ([cevap_icerik] if cevap_icerik else [])
            self._kirp()
            return (r.text or "").strip() or "Tamamdır."
        return "Gemini şu an yoğun ya da ücretsiz limit doldu efendim, biraz sonra tekrar deneyin."
