"""Toplama belgesi: MOT-BAS-35b (TASARIM §28 ve skills/yh/reference/topla.md koddaki sözleşmeyle aynı)."""
import re
import unittest
from pathlib import Path

from yolharitasi import toplama

KOK = Path(__file__).resolve().parent.parent
TASARIM = KOK / "docs" / "TASARIM.md"
REF = KOK / "skills" / "yh" / "reference" / "topla.md"


def bolum28() -> str:
    metin = TASARIM.read_text(encoding="utf-8")
    m = re.search(r"^## 28\. Toplama.*?(?=^## \d|\Z)", metin, re.S | re.M)
    assert m, "TASARIM §28 Toplama yok"
    return m.group(0)


class TestToplamaBelge(unittest.TestCase):
    def test_tasarim_bolumu(self) -> None:
        b = bolum28()
        for s in ("F-0027", "K-0129", "K-0130", "K-0131", "K-0132", "skills/yh/reference/topla.md", "git bundle",
                  "yh topla tara", "yh topla uygula", "yh topla dogrula", "yh topla geri", "**Durum"):
            self.assertIn(s, b)
        self.assertIn("§28", TASARIM.read_text(encoding="utf-8").split("### 22.4", 1)[1].split("### 22.5", 1)[0],
                      "§22.4 yarım proje §28'e başvurur")

    def test_sozlesme_koddan_sapmaz(self) -> None:
        """Belgedeki türler, öneriler ve dosya adları toplama.py ile aynı; kod değişip belge kalırsa kırılır."""
        b, r = bolum28(), REF.read_text(encoding="utf-8")
        for metin in (b, r):
            for tur, _ in toplama.TURLER:
                self.assertIn(f"`{tur}`", metin)
            for oneri in toplama.ONERILER:
                self.assertIn(f"`{oneri}`", metin)
            for ad in ("_durum/toplama.json", "_durum/toplama_onay.json", "[A-Za-z0-9._-]{1,64}"):
                self.assertIn(ad, metin)
        self.assertEqual(toplama._KALEM.pattern, r"^[A-Za-z0-9._-]{1,64}$")

    def test_basvuru_notu_ve_skill(self) -> None:
        r = REF.read_text(encoding="utf-8")
        self.assertTrue(r.startswith("# topla (F-0027, TASARIM §28)"))
        self.assertIn("yh toplama onay\\|ret", r)
        # yapılmamış komut "var" diye yazılmaz (yarım iş yarım)
        for satir in r.splitlines():
            if satir.startswith("| `yh topla "):
                self.assertTrue(satir.rstrip().endswith(") |"), satir)
                self.assertIn("| yok (", satir)
        self.assertIn("`topla.md`", (KOK / "skills" / "yh" / "SKILL.md").read_text(encoding="utf-8"))
        for yol in (TASARIM, REF):
            self.assertNotIn(b"\r\n", yol.read_bytes(), f"LF: {yol.name}")


if __name__ == "__main__":
    unittest.main()
