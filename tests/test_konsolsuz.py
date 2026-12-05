"""pythonw (konsolsuz) altında hata çıktısı kaybolmamalı ve alt süreçler çalışmalı."""
import subprocess
import sys
from pathlib import Path

PYTHONW = Path(sys.executable).with_name("pythonw.exe")
KOK = Path(__file__).resolve().parent.parent

BETIK = r'''
import subprocess, sys, ctypes
sys.path.insert(0, {kok!r})
sonuc = []
sonuc.append("stderr=" + ("yok" if sys.stderr is None else "var"))
{duzelt}
print("stderr-deneme", file=sys.stderr)
try:
    subprocess.Popen(["cmd", "/c", "exit 0"], stdin=subprocess.PIPE, stdout=subprocess.PIPE).communicate()
    sonuc.append("altsurec=ok")
except Exception as e:
    sonuc.append("altsurec=" + repr(e))
open({cikti!r}, "w", encoding="utf-8").write(";".join(sonuc))
'''


def _calistir(tmp_path, duzelt: str) -> str:
    cikti = tmp_path / "sonuc.txt"
    betik = tmp_path / "b.py"
    betik.write_text(BETIK.format(kok=str(KOK), duzelt=duzelt, cikti=str(cikti)), encoding="utf-8")
    # Explorer/kısayol gibi konsolsuz başlat
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    f"Start-Process -FilePath '{PYTHONW}' -ArgumentList '\"{betik}\"' -Wait"], timeout=60)
    return cikti.read_text(encoding="utf-8") if cikti.exists() else "cikti-yok"


def test_pythonw_hata_cikisi_kaybolur(tmp_path):
    assert "stderr=yok" in _calistir(tmp_path, "")


def test_duzelt_hata_cikisini_dosyaya_yazar_ve_alt_surec_calisir(tmp_path):
    kayit = tmp_path / "cikti.log"
    sonuc = _calistir(tmp_path, f"from jarvis import konsolsuz; konsolsuz.duzelt({str(kayit)!r})")
    assert "altsurec=ok" in sonuc
    assert "stderr-deneme" in kayit.read_text(encoding="utf-8")


def test_duzelt_std_tanitici_dosyayi_gosterir(tmp_path):
    kayit = tmp_path / "cikti.log"
    duzelt = (f"from jarvis import konsolsuz; konsolsuz.duzelt({str(kayit)!r}); "
              "import msvcrt; sonuc.append('tanitici=' + str(ctypes.windll.kernel32.GetStdHandle(-12) == "
              "msvcrt.get_osfhandle(sys.stderr.fileno())))")
    assert "tanitici=True" in _calistir(tmp_path, duzelt)
