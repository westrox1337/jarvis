import pytest

from jarvis import guvenlik
from jarvis.araclar import instagram, whatsapp
from jarvis.araclar.tarayici import gonderim_aciklamasi


def test_onay_aciklamasi_alici_ve_metni_icerir():
    a = gonderim_aciklamasi("WhatsApp", "Ahmet Yılmaz", "akşam 8'de geliyorum")
    assert "WhatsApp" in a and "Ahmet Yılmaz" in a and "akşam 8'de geliyorum" in a
    assert a.endswith("Göndereyim mi?")


@pytest.mark.parametrize("modul,fonk", [(whatsapp, "whatsapp_gonder"), (instagram, "instagram_dm_gonder")])
def test_onaysiz_gonderilmez(monkeypatch, modul, fonk):
    gonderilen, sorulan = [], []
    monkeypatch.setattr(modul, "_sohbet_ac", lambda kisi: (object(), "Ahmet Yılmaz"))
    monkeypatch.setattr(modul, "_yaz_gonder", lambda sayfa, mesaj: gonderilen.append(mesaj))
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: (sorulan.append(a), False)[1])
    sonuc = getattr(modul, fonk)("ahmet", "selam")
    assert gonderilen == []
    assert "Gönderilmedi" in sonuc
    assert "Ahmet Yılmaz" in sorulan[0] and "selam" in sorulan[0]


@pytest.mark.parametrize("modul,fonk", [(whatsapp, "whatsapp_gonder"), (instagram, "instagram_dm_gonder")])
def test_onayla_gonderilir(monkeypatch, modul, fonk):
    gonderilen = []
    monkeypatch.setattr(modul, "_sohbet_ac", lambda kisi: (object(), "Ahmet Yılmaz"))
    monkeypatch.setattr(modul, "_yaz_gonder", lambda sayfa, mesaj: gonderilen.append(mesaj))
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: True)
    getattr(modul, fonk)("ahmet", "selam")
    assert gonderilen == ["selam"]


@pytest.mark.parametrize("modul,fonk", [(whatsapp, "whatsapp_gonder"), (instagram, "instagram_dm_gonder")])
def test_kisi_bulunamazsa_hata_metni(monkeypatch, modul, fonk):
    monkeypatch.setattr(modul, "_sohbet_ac", lambda kisi: "Kişi bulunamadı: zzz")
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: True)
    assert "bulunamadı" in getattr(modul, fonk)("zzz", "selam")


def test_instagram_islem_onaysiz_yapilmaz(monkeypatch):
    yapilan = []
    monkeypatch.setattr(instagram, "_islem_uygula", lambda islem, hedef: yapilan.append(islem) or "ok")
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: False)
    assert "İptal" in instagram.instagram_islem("takip_et", "birisi")
    assert yapilan == []
