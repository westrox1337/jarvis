"""Nöbetçi: pencere donarsa tüm iş parçacıklarının yığınını kayda yazar (tanı için)."""
import ctypes
import faulthandler
import sys
import threading
import time

_u = ctypes.windll.user32


def yanit_veriyor_mu(baslik: str, ms: int = 2000) -> bool | None:
    h = _u.FindWindowW(None, baslik)
    if not h:
        return None
    s = ctypes.c_size_t()
    return bool(_u.SendMessageTimeoutW(h, 0, 0, 0, 0x0002, ms, ctypes.byref(s)))  # WM_NULL, SMTO_ABORTIFHUNG


def baslat(baslik: str = "JARVIS", aralik: float = 3.0) -> None:
    def dongu():
        dondu = False
        while True:
            time.sleep(aralik)
            durum = yanit_veriyor_mu(baslik)
            if durum is False and not dondu:
                dondu = True
                print(f"[bekci] {time.strftime('%H:%M:%S')} pencere yanıt vermiyor, yığın dökümü:", file=sys.stderr, flush=True)
                try:
                    faulthandler.dump_traceback(file=sys.stderr, all_threads=True)
                except Exception as e:
                    print(f"[bekci] döküm alınamadı: {e}", file=sys.stderr, flush=True)
            elif durum and dondu:
                dondu = False
                print(f"[bekci] {time.strftime('%H:%M:%S')} pencere yeniden yanıt veriyor", file=sys.stderr, flush=True)

    threading.Thread(target=dongu, daemon=True, name="bekci").start()
