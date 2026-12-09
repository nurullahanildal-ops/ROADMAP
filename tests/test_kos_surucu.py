from __future__ import annotations

import subprocess

from tests.kos_taban import KosTabani
from yolharitasi import kos


class SonPassTesti(KosTabani):
    def test_yok_ise_none(self) -> None:
        self.assertIsNone(kos.son_pass_sha(self.ayar))

    def test_yaz_oku_ve_ata_degilse_none(self) -> None:
        kos.son_pass_yaz(self.ayar, "")
        self.assertIsNone(kos.son_pass_sha(self.ayar))
        kos.son_pass_yaz(self.ayar, "0" * 40)
        self.assertIsNone(kos.son_pass_sha(self.ayar))  # depoda yok / HEAD'in atası değil

    def test_head_atasi_doner(self) -> None:
        kok = self.ayar.kod_kok
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run([*g, "init", "-q"], cwd=kok, check=True)
        subprocess.run([*g, "commit", "-q", "--allow-empty", "-m", "x"], cwd=kok, check=True)
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=kok, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True
        ).stdout.strip()
        kos.son_pass_yaz(self.ayar, sha)
        self.assertEqual(kos.son_pass_sha(self.ayar), sha)
