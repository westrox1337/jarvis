from email.message import EmailMessage
from email.header import Header

from jarvis.araclar import mail


class SahteIMAP:
    def __init__(self, mesajlar):
        self.mesajlar = mesajlar

    def login(self, a, b): pass
    def select(self, kutu, readonly=False): return "OK", [b""]
    def search(self, charset, kriter):
        return "OK", [" ".join(str(i + 1) for i in range(len(self.mesajlar))).encode()]
    def fetch(self, num, parca):
        return "OK", [(b"x", self.mesajlar[int(num) - 1])]
    def logout(self): pass


def _mesaj(konu, gonderen, govde):
    m = EmailMessage()
    m["Subject"] = Header(konu, "utf-8").encode()
    m["From"] = gonderen
    m["Date"] = "Sat, 05 Dec 2026 10:00:00 +0300"
    m.set_content(govde)
    return m.as_bytes()


def test_mail_bilgisi_yoksa_mesaj(monkeypatch):
    monkeypatch.setattr(mail, "_bilgiler", lambda: (None, None))
    assert "ayarlanmamış" in mail.mail_listele()


def test_mail_listele_basliklari_coz(monkeypatch):
    monkeypatch.setattr(mail, "_bilgiler", lambda: ("a@gmail.com", "x"))
    monkeypatch.setattr(mail, "_baglan", lambda: SahteIMAP([_mesaj("Şişli'de toplantı ığüö", "Ali <ali@x.com>", "selam")]))
    sonuc = mail.mail_listele()
    assert "Şişli'de toplantı ığüö" in sonuc
    assert "Ali" in sonuc


def test_mail_oku_govde(monkeypatch):
    monkeypatch.setattr(mail, "_bilgiler", lambda: ("a@gmail.com", "x"))
    monkeypatch.setattr(mail, "_baglan", lambda: SahteIMAP([_mesaj("k", "b@x.com", "gövde metni çğ")]))
    assert "gövde metni çğ" in mail.mail_oku(1)


def test_mail_modulu_tek_basina_yuklenir():
    import subprocess, sys
    r = subprocess.run([sys.executable, "-c", "import jarvis.araclar.mail"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
