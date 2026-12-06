"""Yerel Gitea CI iş akışı metin denetimi (EKO-GIT-10)."""

import unittest
from pathlib import Path

AKIS = Path(__file__).resolve().parents[1] / ".gitea" / "workflows" / "ci.yml"


class GiteaCiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.metin = AKIS.read_text(encoding="utf-8")

    def test_uc_denetim_kosar(self) -> None:
        for komut in (
            "py -3.12 -m unittest discover -s tests -t .",
            "uvx ruff check .",
            "uvx --python 3.12 mypy motor",
        ):
            self.assertIn(f"run: {komut}", self.metin)

    def test_yerel_runner_ve_dar_tetikleme(self) -> None:
        self.assertIn("runs-on: windows\n", self.metin)
        self.assertNotIn("-latest", self.metin)
        self.assertNotIn("pull_request:", self.metin)


if __name__ == "__main__":
    unittest.main()
