"""Gemini'ye verilen tüm araçlar."""
from jarvis.araclar import arama, dosya, instagram, kayit, mail, sistem, whatsapp

TUM_ARACLAR = [
    sistem.uygulama_ac, sistem.uygulama_kapat, sistem.powershell_calistir,
    sistem.ses_seviyesi, sistem.sistem_bilgisi,
    dosya.dosya_listele, dosya.dosya_oku, dosya.dosya_yaz, dosya.dosya_tasi, dosya.dosya_sil,
    kayit.kayit_oku, kayit.kayit_yaz,
    arama.google_ara, arama.tarayicida_ac,
    mail.mail_listele, mail.mail_oku,
    whatsapp.whatsapp_okunmamis, whatsapp.whatsapp_sohbet_oku, whatsapp.whatsapp_gonder,
    instagram.instagram_dm_oku, instagram.instagram_dm_gonder, instagram.instagram_islem,
]
