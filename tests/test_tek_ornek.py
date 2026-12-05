import time

from jarvis import tek_ornek


def test_ikinci_ornek_ilkine_mesaj_iletir():
    gelen = []
    port = 48799
    assert tek_ornek.baslat(gelen.append, port=port) is True
    assert tek_ornek.baslat(lambda m: None, port=port) is False
    assert tek_ornek.gonder("goster", port=port) is True
    for _ in range(20):
        if gelen:
            break
        time.sleep(0.05)
    assert gelen == ["goster"]


def test_kimse_yoksa_gonder_false():
    assert tek_ornek.gonder("goster", port=48798) is False
