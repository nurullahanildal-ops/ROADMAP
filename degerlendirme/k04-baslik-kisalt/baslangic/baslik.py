"""Başlık kısaltma."""


def kisalt(baslik: str, sinir: int = 60) -> str:
    """Başlığı en çok `sinir` karaktere kısaltır; kısaltıldıysa sonuna … eklenir."""
    if len(baslik) <= sinir:
        return baslik
    return baslik[: sinir - 1] + "…"
