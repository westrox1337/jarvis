from jarvis import guvenlik
from jarvis.araclar import sistem


def test_powershell_serbest_calisir():
    assert "merhaba" in sistem.powershell_calistir("Write-Output merhaba")


def test_powershell_turkce_karakter():
    assert "ığüşöç" in sistem.powershell_calistir("Write-Output 'ığüşöç'")


def test_powershell_engel():
    sonuc = sistem.powershell_calistir(r"Remove-Item C:\Users\ozdem\OneDrive\Belgeler\yok.txt")
    assert "Engellendi" in sonuc


def test_powershell_onaysiz_riskli_iptal(monkeypatch):
    monkeypatch.setattr(guvenlik, "_onay_fn", lambda a: False)
    assert "İptal" in sistem.powershell_calistir("Stop-Process -Name hicyokboyle")


def test_uygulama_eslestir():
    uygulamalar = [("Hesap Makinesi", "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"),
                   ("Not Defteri", "Microsoft.WindowsNotepad_8wekyb3d8bbwe!App")]
    assert sistem._eslestir("hesap makinası", uygulamalar)[1].startswith("Microsoft.WindowsCalculator")
    assert sistem._eslestir("zzzqqq", uygulamalar) is None


def test_sistem_bilgisi():
    assert "Saat" in sistem.sistem_bilgisi()
