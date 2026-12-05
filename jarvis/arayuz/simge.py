"""Jarvis simgesi (tepsi ve kısayollar için) ve sistem tepsisi menüsü."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ICO = Path(__file__).with_name("jarvis.ico")


def resim(boyut: int = 256) -> Image.Image:
    r = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
    d = ImageDraw.Draw(r)
    m = boyut // 16
    d.ellipse([m, m, boyut - m, boyut - m], fill=(4, 7, 12, 255), outline=(79, 209, 255, 255), width=max(2, boyut // 20))
    ic = boyut // 3
    parlak = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
    ImageDraw.Draw(parlak).ellipse([ic, ic, boyut - ic, boyut - ic], fill=(150, 230, 255, 255))
    r.alpha_composite(parlak.filter(ImageFilter.GaussianBlur(boyut // 24)))
    k = int(boyut * .42)
    d.ellipse([k, k, boyut - k, boyut - k], fill=(255, 255, 255, 255))
    return r


def ico_olustur() -> Path:
    if not ICO.exists():
        resim(256).save(ICO, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return ICO


def tepsi_baslat(goster, dinle, cikis) -> None:
    """Saatin yanına Jarvis simgesi ekler (tıkla: paneli aç)."""
    import pystray
    menu = pystray.Menu(
        pystray.MenuItem("Paneli aç", lambda i, m: goster(), default=True),
        pystray.MenuItem("Dinle  (Ctrl+Alt+J)", lambda i, m: dinle()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Çıkış", lambda i, m: (i.stop(), cikis())),
    )
    pystray.Icon("jarvis", resim(64), "Jarvis — \"Hey Jarvis\" de", menu).run_detached()
