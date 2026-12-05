"""Gmail okuma (IMAP + uygulama şifresi). Mailler okundu olarak işaretlenmez."""
import email
import email.message
import html
import imaplib
import re
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime

from jarvis import ayarlar

_son_liste: list[bytes] = []


def _bilgiler() -> tuple[str | None, str | None]:
    a = ayarlar.yukle()
    return a.gmail_adres, a.gmail_sifre


def _baglan():
    adres, sifre = _bilgiler()
    m = imaplib.IMAP4_SSL("imap.gmail.com", timeout=20)
    m.login(adres, sifre)
    return m


def _baslik(deger) -> str:
    return str(make_header(decode_header(deger or ""))).strip()


def _govde(msj: email.message.Message) -> str:
    duz, htm = None, None
    for p in msj.walk() if msj.is_multipart() else [msj]:
        if p.get_content_maintype() == "multipart" or p.get("Content-Disposition", "").startswith("attachment"):
            continue
        yuk = p.get_payload(decode=True)
        if yuk is None:
            continue
        metin = yuk.decode(p.get_content_charset() or "utf-8", errors="replace")
        if p.get_content_type() == "text/plain" and duz is None:
            duz = metin
        elif p.get_content_type() == "text/html" and htm is None:
            htm = metin
    if duz is None and htm:
        htm = re.sub(r"(?is)<(script|style).*?</\1>", " ", htm)
        duz = html.unescape(re.sub(r"<[^>]+>", " ", htm))
    return re.sub(r"\s+", " ", duz or "").strip()


def mail_listele(adet: int = 10, sadece_okunmamis: bool = True) -> str:
    """Gmail gelen kutusundaki son mailleri (gönderen, konu, tarih) listeler. Numara ile mail_oku çağrılabilir."""
    global _son_liste
    adres, sifre = _bilgiler()
    if not adres or not sifre:
        return "Gmail uygulama şifresi ayarlanmamış. .env dosyasına GMAIL_ADRES ve GMAIL_UYGULAMA_SIFRESI yazılmalı."
    try:
        m = _baglan()
        m.select("INBOX", readonly=True)
        _, veri = m.search(None, "UNSEEN" if sadece_okunmamis else "ALL")
        idler = veri[0].split()[::-1][: max(1, min(int(adet), 30))]
        _son_liste = idler
        satirlar = []
        for i, mid in enumerate(idler, 1):
            _, d = m.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            h = email.message_from_bytes(d[0][1])
            try:
                tarih = f"{parsedate_to_datetime(h['Date']):%d.%m %H:%M}"
            except Exception:
                tarih = ""
            satirlar.append(f"{i}. {_baslik(h['From'])} | {_baslik(h['Subject'])} | {tarih}")
        m.logout()
        return "\n".join(satirlar) or ("Okunmamış mail yok." if sadece_okunmamis else "Gelen kutusu boş.")
    except Exception as e:
        return f"Gmail'e bağlanamadım: {e}"


def mail_oku(sira: int) -> str:
    """mail_listele'nin verdiği sıradaki (1 = en yeni) mailin içeriğini okur."""
    adres, sifre = _bilgiler()
    if not adres or not sifre:
        return "Gmail uygulama şifresi ayarlanmamış."
    try:
        m = _baglan()
        m.select("INBOX", readonly=True)
        idler = _son_liste
        if not idler:
            _, veri = m.search(None, "ALL")
            idler = veri[0].split()[::-1]
        mid = idler[int(sira) - 1]
        _, d = m.fetch(mid, "(BODY.PEEK[])")
        msj = email.message_from_bytes(d[0][1])
        m.logout()
        return (f"Gönderen: {_baslik(msj['From'])}\nKonu: {_baslik(msj['Subject'])}\n\n" + _govde(msj))[:4000]
    except IndexError:
        return "O numarada mail yok."
    except Exception as e:
        return f"Gmail'e bağlanamadım: {e}"
