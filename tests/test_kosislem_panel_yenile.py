"""Koşu sonu düğmesi bitince panel eski veriyi göstermez: `yh commit uygula` harita.json'u yeniler.

Belirti: panelde Commit et onaylandı, commit'ler yapıldı, ama "Koşu sonu (13)" ve açık Commit et düğmesi kaldı;
eklenti diskteki eski `_durum/harita.json`'u yeniden gönderiyordu."""

from __future__ import annotations

import json
import subprocess

from tests.ornek import KasaTesti
from yolharitasi import cli, haritaveri


class PanelYenileTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        for k in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
                  ["config", "core.autocrlf", "false"]):
            self.g(*k)
        (self.kok / "ilk.txt").write_text("a\n", encoding="utf-8", newline="\n")
        (self.kok / ".gitignore").write_text("yol-haritasi/_durum/\n", encoding="utf-8", newline="\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")

    def g(self, *a: str) -> None:
        subprocess.run(["git", *a], cwd=self.kok, capture_output=True, check=True)

    def dugme(self) -> dict:
        v = json.loads(haritaveri.yol(self.ayar).read_text(encoding="utf-8"))
        return next(d for d in v["pano"]["kosu_sonu"]["dugmeler"] if d["ad"] == "commit")

    def test_commit_uygula_harita_json_yeniler(self) -> None:
        (self.kok / "ilk.txt").write_text("b\n", encoding="utf-8", newline="\n")
        haritaveri.yaz(self.ayar, self.harita())
        self.assertTrue(self.dugme()["acik"], "önce commit'lenecek değişiklik var")

        kod = cli.main(["--kok", str(self.kok), "commit", "uygula", "--sahipsiz"])

        self.assertEqual(kod, 0)
        d = self.dugme()
        self.assertFalse(d["acik"], "commit sonrası panel verisi yenilenmiş olmalı")
        self.assertIn("değişiklik yok", d["neden"])


if __name__ == "__main__":
    import unittest

    unittest.main()
