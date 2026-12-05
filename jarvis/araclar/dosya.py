"""Dosya ve klasör araçları. Silme her zaman Geri Dönüşüm Kutusu'na gider."""
import shutil
from datetime import datetime
from pathlib import Path

from send2trash import send2trash

from jarvis import guvenlik

_ENGEL = "Engellendi: bu yol korunan bir klasörde, dokunamam."


def dosya_listele(yol: str) -> str:
    """Bir klasördeki dosya ve klasörleri listeler. 'masaüstü' için C:\\Users\\ozdem\\OneDrive\\Desktop kullan."""
    try:
        p = guvenlik._coz(yol)
        satirlar = []
        for c in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:200]:
            if c.is_dir():
                satirlar.append(f"[klasör] {c.name}")
            else:
                satirlar.append(f"{c.name} ({c.stat().st_size // 1024} KB, "
                                f"{datetime.fromtimestamp(c.stat().st_mtime):%d.%m.%Y %H:%M})")
        return f"{p}:\n" + ("\n".join(satirlar) or "(boş)")
    except Exception as e:
        return f"Hata: {e}"


def dosya_oku(yol: str) -> str:
    """Bir metin dosyasının içeriğini okur (ilk 8000 karakter)."""
    try:
        p = guvenlik._coz(yol)
        return p.read_text(encoding="utf-8", errors="replace")[:8000]
    except Exception as e:
        return f"Hata: {e}"


def dosya_yaz(yol: str, icerik: str) -> str:
    """Bir dosyaya metin yazar; dosya yoksa oluşturur, varsa üzerine yazar."""
    try:
        p = guvenlik._coz(yol)
        if p.exists() and guvenlik.korunan_mu(p):
            return _ENGEL
        if p.exists() and not guvenlik.onay_iste(f"{p.name} dosyasının üzerine yazacağım. Yapayım mı?"):
            return "İptal edildi."
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8")
        return f"Yazıldı: {p}"
    except Exception as e:
        return f"Hata: {e}"


def dosya_tasi(kaynak: str, hedef: str) -> str:
    """Bir dosya ya da klasörü taşır veya adını değiştirir."""
    try:
        k, h = guvenlik._coz(kaynak), guvenlik._coz(hedef)
        if guvenlik.korunan_icerir_mi(k) or (h.exists() and guvenlik.korunan_mu(h)):
            return _ENGEL
        if not guvenlik.onay_iste(f"{k.name} öğesini {h} konumuna taşıyacağım. Yapayım mı?"):
            return "İptal edildi."
        shutil.move(str(k), str(h))
        return f"Taşındı: {k} -> {h}"
    except Exception as e:
        return f"Hata: {e}"


def dosya_sil(yol: str) -> str:
    """Bir dosya ya da klasörü Geri Dönüşüm Kutusu'na gönderir (onay ister)."""
    try:
        p = guvenlik._coz(yol)
        if guvenlik.korunan_icerir_mi(p):
            return _ENGEL
        if not p.exists():
            return f"Bulunamadı: {p}"
        if not guvenlik.onay_iste(f"{p.name} öğesini Geri Dönüşüm Kutusu'na göndereceğim. Sileyim mi?"):
            return "İptal edildi."
        send2trash(str(p))
        return f"Geri Dönüşüm Kutusu'na gönderildi: {p}"
    except Exception as e:
        return f"Hata: {e}"
