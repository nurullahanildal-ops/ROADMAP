"""Write aracı Windows'ta CRLF yazabilir; depodaki kaynak dosyalar LF kalmalı (.gitattributes eol=lf)."""

import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KLASORLER = ("motor", "tests", "skills", "docs", "commands", "hooks", "sablonlar", "eklenti", "yerel")
UZANTILAR = {".py", ".md", ".toml", ".json", ".jsonl", ".html", ".txt", ".yml", ".yaml"}


def _dosyalar() -> list[Path]:
    sonuc = [p for p in KOK.glob("*") if p.is_file() and p.suffix in UZANTILAR]
    for k in KLASORLER:
        d = KOK / k
        if d.is_dir():
            sonuc += [p for p in d.rglob("*") if p.is_file() and p.suffix in UZANTILAR and "__pycache__" not in p.parts]
    return sonuc


class SatirSonuTesti(unittest.TestCase):
    def test_kaynak_dosyalarda_crlf_yok(self) -> None:
        crlf = [str(p.relative_to(KOK)) for p in _dosyalar() if b"\r\n" in p.read_bytes()]
        self.assertEqual(crlf, [], "CRLF içeren dosya var; LF'e çevir (Write aracı CRLF yazabilir)")

    def test_gitattributes_lf_zorunlu(self) -> None:
        self.assertIn("eol=lf", (KOK / ".gitattributes").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
