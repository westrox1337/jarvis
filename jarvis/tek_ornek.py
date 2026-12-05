"""Aynı anda tek Jarvis: ikinci açılış ilkine mesaj (ör. 'goster') gönderip kapanır."""
import socket
import threading
from typing import Callable

PORT = 48721


def baslat(on_mesaj: Callable[[str], None], port: int = PORT) -> bool:
    """Bu süreç ilk örnekse dinlemeye başlar ve True döner; başka örnek çalışıyorsa False."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        s.bind(("127.0.0.1", port))
    except OSError:
        s.close()
        return False
    s.listen(4)

    def dongu():
        while True:
            try:
                c, _ = s.accept()
                with c:
                    veri = c.recv(256).decode("utf-8", errors="ignore").strip()
                if veri:
                    on_mesaj(veri)
            except Exception:
                continue

    threading.Thread(target=dongu, daemon=True).start()
    return True


def gonder(mesaj: str, port: int = PORT) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2) as c:
            c.sendall(mesaj.encode("utf-8"))
        return True
    except OSError:
        return False
