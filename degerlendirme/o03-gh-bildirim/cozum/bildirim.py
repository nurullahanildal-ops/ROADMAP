"""unittest çıktısından GitHub Actions bildirimi."""

import re

CERCEVE = re.compile(r'^  File "(.+)", line (\d+)')


def _veri(s: str) -> str:
    return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _ozellik(s: str) -> str:
    return _veri(s).replace(":", "%3A").replace(",", "%2C")


def _goreli(yol: str, kok: str) -> str | None:
    y = yol.replace("\\", "/")
    k = kok.replace("\\", "/").rstrip("/") + "/"
    if y.lower().startswith(k.lower()):
        return y[len(k):]
    return None


def _blok(satirlar: list[str], kok: str) -> tuple[str | None, str, str]:
    dosya: str | None = None
    satir = ""
    ileti = ""
    cercevede = False
    for s in satirlar:
        m = CERCEVE.match(s)
        if m:
            cercevede = True
            g = _goreli(m.group(1), kok)
            if g is not None:
                dosya, satir = g, m.group(2)
            ileti = ""
            continue
        if cercevede and s and not s.startswith(" ") and not ileti:
            ileti = s
            cercevede = False
    return dosya, satir, ileti


def bildirimler(cikti: str, kok: str) -> list[str]:
    sonuc = []
    satirlar = cikti.splitlines()
    for i, s in enumerate(satirlar):
        if not s.startswith(("FAIL: ", "ERROR: ")):
            continue
        test = s.split(": ", 1)[1]
        blok = []
        for t in satirlar[i + 1:]:
            if t.startswith(("=====", "FAIL: ", "ERROR: ")) or t.startswith("Ran "):
                break
            blok.append(t)
        dosya, satir, ileti = _blok(blok, kok)
        yer = f"file={_ozellik(dosya)},line={satir}," if dosya is not None else ""
        sonuc.append(f"::error {yer}title={_ozellik('Test düştü')}::{_veri(test + ': ' + ileti)}")
    return sonuc
