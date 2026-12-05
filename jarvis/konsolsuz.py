"""pythonw (konsolsuz) çalışmada çıktı/hata kaybını ve geçersiz std tanıtıcılarını düzeltir.

Konsolsuz süreçte sys.stdout/sys.stderr None olur (hatalar kaybolur) ve Windows std tanıtıcıları
geçersiz olabilir; alt süreç başlatan kütüphaneler (SpeechRecognition -> flac.exe) bu yüzden
'WinError 50' ile düşebilir. duzelt() hepsini bir kayıt dosyasına bağlar ve çökme izini açar.
"""
import ctypes
import faulthandler
import msvcrt
import os
import sys

_dosya = None


def duzelt(kayit_yolu: str) -> None:
    global _dosya
    os.makedirs(os.path.dirname(os.path.abspath(kayit_yolu)), exist_ok=True)
    _dosya = open(kayit_yolu, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = _dosya
    faulthandler.enable(_dosya)  # yerel çökmeler (segfault) de kayda düşer
    k32 = ctypes.windll.kernel32
    k32.SetStdHandle.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    tanitici = msvcrt.get_osfhandle(_dosya.fileno())
    k32.SetStdHandle(ctypes.c_uint32(-11 & 0xFFFFFFFF), tanitici)  # STD_OUTPUT_HANDLE
    k32.SetStdHandle(ctypes.c_uint32(-12 & 0xFFFFFFFF), tanitici)  # STD_ERROR_HANDLE
    bos = open(os.devnull, "rb")
    k32.SetStdHandle(ctypes.c_uint32(-10 & 0xFFFFFFFF), msvcrt.get_osfhandle(bos.fileno()))  # STD_INPUT_HANDLE
    globals()["_bos"] = bos
