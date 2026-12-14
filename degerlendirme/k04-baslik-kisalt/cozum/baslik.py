"""Başlık kısaltma."""


def _acik(parca: str) -> int | None:
    """Kapanmamış ilk açılışın yeri; yoksa None."""
    yigin: list[int] = []
    tirnak: int | None = None
    for i, c in enumerate(parca):
        if c == '"':
            tirnak = i if tirnak is None else None
        elif c in "(«":
            yigin.append(i)
        elif c in ")»" and yigin:
            yigin.pop()
    adaylar = [*yigin[:1], *([tirnak] if tirnak is not None else [])]
    return min(adaylar) if adaylar else None


def kisalt(baslik: str, sinir: int = 60) -> str:
    """Başlığı en çok `sinir` karaktere kısaltır; kısaltıldıysa sonuna … eklenir."""
    if len(baslik) <= sinir:
        return baslik
    sert = baslik[: sinir - 1] + "…"
    on = baslik[: sinir - 1]
    if " " not in on:
        return sert
    parca = on[: on.rfind(" ")].rstrip()
    i = _acik(parca)
    if i is not None:
        parca = parca[:i].rstrip()
    return parca + "…" if parca else sert
