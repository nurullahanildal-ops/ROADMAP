"""unittest çıktısı özeti."""

import re

RAN = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)
SONUC = re.compile(r"^(OK|FAILED)\b(?: \((.*)\))?\s*$", re.MULTILINE)


def ozet(cikti: str) -> dict[str, object] | None:
    kosular = list(RAN.finditer(cikti))
    if not kosular:
        return None
    son = kosular[-1]
    m = SONUC.search(cikti, son.end())
    basarili = bool(m and m.group(1) == "OK")
    dusen = 0
    if m and m.group(2):
        for parca in m.group(2).split(","):
            ad, _, sayi = parca.strip().partition("=")
            if ad in ("failures", "errors", "unexpected successes") and sayi.isdigit():
                dusen += int(sayi)
    return {"kosan": int(son.group(1)), "basarili": basarili, "dusen": dusen}
