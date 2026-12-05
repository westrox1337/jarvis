"""Gemini'ye verilen tüm araçlar."""
from jarvis.araclar import arama, dosya, kayit, mail, sistem

TUM_ARACLAR = [
    sistem.uygulama_ac, sistem.uygulama_kapat, sistem.powershell_calistir,
    sistem.ses_seviyesi, sistem.sistem_bilgisi,
    dosya.dosya_listele, dosya.dosya_oku, dosya.dosya_yaz, dosya.dosya_tasi, dosya.dosya_sil,
    kayit.kayit_oku, kayit.kayit_yaz,
    arama.google_ara, arama.tarayicida_ac,
    mail.mail_listele, mail.mail_oku,
]
