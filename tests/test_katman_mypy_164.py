"""MOT-BAS-164: uvx mypy komut biçimi modül olarak kalmalı (Uygulama Denetimi önlemi)."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import katman


class MypyKomutBicimiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        (self.kok / "pyproject.toml").write_text(
            '[project]\nname="x"\n[tool.mypy]\nstrict = true\n',
            encoding="utf-8",
        )

    def test_tip_komut_modul_bicimi(self) -> None:
        p = katman.profil(self.ayar)
        tip = p["komutlar"].get("tip", "")
        self.assertIn("python -m mypy", tip, "mypy .exe biçimi Uygulama Denetimi'ne takılır")
        self.assertNotIn("uvx mypy", tip, "uvx mypy .exe biçimi yasak")
