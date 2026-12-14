"""Not yazma."""

from pathlib import Path


def yaz(yol: Path, metin: str) -> None:
    yol.write_text(metin, encoding="utf-8")
