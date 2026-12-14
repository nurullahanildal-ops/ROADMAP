"""unittest çıktısından GitHub Actions bildirimi."""

import re

CERCEVE = re.compile(r'^  File "(.+)", line (\d+)')


def bildirimler(cikti: str, kok: str) -> list[str]:
    sonuc = []
    satirlar = cikti.splitlines()
    for i, s in enumerate(satirlar):
        if not s.startswith(("FAIL: ", "ERROR: ")):
            continue
        test = s.split(": ", 1)[1]
        dosya = satir = ""
        ileti = ""
        for j in range(i + 1, len(satirlar)):
            if satirlar[j].startswith("====="):
                break
            m = CERCEVE.match(satirlar[j])
            if m:
                dosya, satir = m.group(1), m.group(2)
                ileti = satirlar[j + 2] if j + 2 < len(satirlar) else ""
        sonuc.append(f"::error file={dosya},line={satir},title=Test düştü::{test}: {ileti}")
    return sonuc
