from jarvis import guvenlik as g


def test_korunan_dolayli_yollar():
    assert g.korunan_mu(r"c:\users\OZDEM\onedrive\belgeler\x.txt")
    assert g.korunan_mu(r"%USERPROFILE%\OneDrive\Belgeler\a")
    assert g.korunan_mu(r"C:\Users\ozdem\Desktop\..\OneDrive\Belgeler")
    assert g.korunan_mu(r"~\OneDrive\Belgeler")
    assert g.korunan_mu(r"C:\Users\ozdem\OneDrive\Belgeler")
    assert g.korunan_mu(r"C:\Users\ozdem\jarvis\main.py")
    assert not g.korunan_mu(r"C:\Users\ozdem\OneDrive\Desktop\a.txt")
    assert not g.korunan_mu(r"C:\Users\ozdem\OneDrive\BelgelerYedek\a.txt")


def test_ust_klasor_silinmesi_korunani_kapsar():
    # OneDrive'ı silmek Belgeler'i de siler
    assert g.korunan_icerir_mi(r"C:\Users\ozdem\OneDrive")
    assert g.korunan_icerir_mi(r"C:\Users\ozdem")
    assert not g.korunan_icerir_mi(r"C:\Users\ozdem\OneDrive\Desktop")


def test_powershell_degerlendir():
    assert g.powershell_degerlendir("Get-ChildItem") == "serbest"
    assert g.powershell_degerlendir(r"Remove-Item C:\temp\a.txt") == "onay"
    assert g.powershell_degerlendir(r"Remove-Item $env:USERPROFILE\OneDrive\Belgeler\x -Recurse") == "engel"
    assert g.powershell_degerlendir(r"del %USERPROFILE%\OneDrive\Belgeler\x") == "engel"
    assert g.powershell_degerlendir(r"Remove-Item C:\Users\ozdem\OneDrive -Recurse") == "engel"
    assert g.powershell_degerlendir("Stop-Computer") == "onay"
    assert g.powershell_degerlendir(r"reg add HKCU\Software\X /v a /d b") == "onay"
    assert g.powershell_degerlendir(r"Get-Content C:\Users\ozdem\OneDrive\Belgeler\a.txt") == "serbest"


def test_onay_cevabi_ayristirma():
    assert g.onay_cevabi_mi("evet gönder")
    assert g.onay_cevabi_mi("Evet")
    assert g.onay_cevabi_mi("onaylıyorum")
    assert not g.onay_cevabi_mi("hayır gönder")
    assert not g.onay_cevabi_mi("bilmem")
    assert not g.onay_cevabi_mi("")
    assert not g.onay_cevabi_mi("evet ama dur")
    assert not g.onay_cevabi_mi("yapma")


def test_onay_iste_varsayilan_red():
    g.set_onay_fonksiyonu(None)
    assert g.onay_iste("x") is False


def test_onay_iste_fonksiyonu_cagirir():
    g.set_onay_fonksiyonu(lambda a: a == "sil?")
    try:
        assert g.onay_iste("sil?") is True
    finally:
        g.set_onay_fonksiyonu(None)


def test_dolayli_silme_yollari_engellenir():
    belge = r"C:\Users\ozdem\OneDrive\Belgeler\x"
    for komut in [
        f'python -c "import shutil; shutil.rmtree(r\'{belge}\')"',
        f"[IO.Directory]::Delete('{belge}', $true)",
        f"(Get-Item '{belge}').Delete()",
        f"cmd /c rmdir /s /q {belge}",
        f"xcopy C:\temp\a {belge} /y",
    ]:
        assert g.powershell_degerlendir(komut) == "engel", komut


def test_korunan_okuma_serbest_kalir():
    assert g.powershell_degerlendir(r"Get-ChildItem C:\Users\ozdem\OneDrive\Belgeler") == "serbest"
    assert g.powershell_degerlendir(r"Start-Process explorer C:\Users\ozdem\OneDrive\Belgeler") == "serbest"


def test_dolayli_silme_korunmayan_yerde_onay_ister():
    m = r"C:\Users\ozdem\OneDrive\Desktop\x"
    for komut in [
        f'python -c "import shutil; shutil.rmtree(r\'{m}\')"',
        f"[IO.Directory]::Delete('{m}', $true)",
        f"cmd /c rmdir /s /q {m}",
        f"Set-Content {m}\a.txt 'x'",
        f"Move-Item {m} C:\temp",
    ]:
        assert g.powershell_degerlendir(komut) == "onay", komut
