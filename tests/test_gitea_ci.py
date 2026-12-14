"""Yerel Gitea CI iş akışı metin denetimi (EKO-GIT-10)."""

import unittest
from pathlib import Path

AKIS = Path(__file__).resolve().parents[1] / ".gitea" / "workflows" / "ci.yml"


class GiteaCiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.metin = AKIS.read_text(encoding="utf-8")

    def test_uc_denetim_kosar(self) -> None:
        for komut in (
            'py -3.12 -m tests.paralel --yeniden 1 --gh --ozet "${{ runner.temp }}/test-ozet.json"',
            "uvx ruff@0.17.7 check .",
            "uvx --python 3.12 mypy@2.4.1 motor",
        ):
            self.assertIn(f"run: {komut}", self.metin)

    def test_yerel_runner_ve_dar_tetikleme(self) -> None:
        self.assertIn("runs-on: windows\n", self.metin)
        self.assertNotIn("-latest", self.metin)
        self.assertNotIn("pull_request:", self.metin)

    def test_push_tetiklemesi_yok_zamanlanmis(self) -> None:
        # Gitea 1.22 yeni push'ta süren koşuyu iptal eder; sık iten koşu sürücüsüyle takım hiç bitmiyordu
        self.assertNotIn("\n  push:", self.metin)
        self.assertIn("\n  schedule:\n    - cron: ", self.metin)

    def test_gece_tek_kosu(self) -> None:
        # iki saatte bir değil, gecede bir: sık koşu makineyi tutuyordu (MOT-KOS-139e)
        self.assertIn('- cron: "0 1 * * *"', self.metin)
        self.assertNotIn("*/2", self.metin)

    def test_runner_baslatici_yukseltmez(self) -> None:
        # host kipinde işler başlatanın yetkisiyle koşar: betik yönetici istemez, ikinci kopya açmaz
        betik = (AKIS.parents[2] / "araclar" / "gitea" / "runner.ps1").read_text(encoding="utf-8")
        self.assertNotIn("RunAs", betik)
        self.assertNotIn("Highest", betik)
        self.assertIn("Get-Process -Name act_runner", betik)

    def test_arac_surumleri_github_ile_ayni(self) -> None:
        # ruff / mypy sabit sürüm: iki iş akışı aynı sürümü kullanır, yükseltme birlikte yapılır
        github = (AKIS.parents[2] / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("ruff==0.17.7 mypy==2.4.1", github)
        self.assertIn("python -m tests.paralel --yeniden 1 --gh --ozet", github)
        self.assertNotIn("unittest discover", github.split("steps:", 1)[1], "CI seri takımı koşmaz")

    def test_checkout_node20(self) -> None:
        # act_runner 0.2.11 node24 eylemini koşamaz: checkout@v5 ilk run'da 13 sn'de düştü (EKO-GIT-10).
        self.assertIn("uses: actions/checkout@v4\n", self.metin)
        self.assertNotIn("checkout@v5", self.metin)


if __name__ == "__main__":
    unittest.main()
