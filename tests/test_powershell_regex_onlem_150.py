"""MOT-BAS-150 önlem: PowerShell tek tırnakta .NET regex sonu tek ters bölü geçersiz.

Ders: `-notmatch '\\WindowsApps\\'` yerine tek bölü yazılınca desen sonda tek `\\` ile biter; .NET regex onu geçersiz
sayar, `$ErrorActionPreference='SilentlyContinue'` hatayı yutar, hiçbir eşleşme dönmez.
Önlem: motorun ürettiği bütün PowerShell metinleri taranır; `-match`, `-notmatch`, `-replace`, `-split`,
`-Pattern` sonrasındaki tek tırnaklı desen sonda tek (tek sayıda) ters bölüyle bitmemeli ve derlenebilmeli.
"""

from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

MOTOR = Path(__file__).resolve().parents[1] / "motor" / "yolharitasi"

# PowerShell regex işleci + tek tırnaklı desen ('' tek tırnak içinde kaçış).
_DESEN = re.compile(
    r"-(?:c|i)?(?:not)?match\s+'((?:[^']|'')*)'"
    r"|-(?:c|i)?replace\s+'((?:[^']|'')*)'"
    r"|-(?:c|i)?split\s+'((?:[^']|'')*)'"
    r"|-Pattern\s+'((?:[^']|'')*)'",
    re.IGNORECASE,
)


def desenler(metin: str) -> list[str]:
    """Metindeki PowerShell tek tırnaklı regex desenleri (PowerShell kaçışı çözülmüş)."""
    cikti = []
    for m in _DESEN.finditer(metin):
        ham = next(g for g in m.groups() if g is not None)
        cikti.append(ham.replace("''", "'"))
    return cikti


def sorun(desen: str) -> str | None:
    """Desen geçersizse nedeni; değilse None."""
    sondaki = len(desen) - len(desen.rstrip("\\"))
    if sondaki % 2 == 1:
        return "sonda tek ters bölü (kaçış yarım kalır; çift yaz)"
    try:
        re.compile(desen)
    except re.error as e:
        return f"derlenmiyor: {e}"
    return None


def _ps_metinleri() -> list[tuple[str, int, str]]:
    """Motor modüllerindeki PowerShell işleci içeren bütün dizgi sabitleri (dosya, satır, değer)."""
    bulunan = []
    for yol in sorted(MOTOR.glob("*.py")):
        agac = ast.parse(yol.read_text(encoding="utf-8"), filename=str(yol))
        for dugum in ast.walk(agac):
            if isinstance(dugum, ast.Constant) and isinstance(dugum.value, str) and _DESEN.search(dugum.value):
                bulunan.append((yol.name, dugum.lineno, dugum.value))
    return bulunan


class PowerShellRegexOnlemTesti(unittest.TestCase):
    def test_hatali_desen_yakalanir(self) -> None:
        # Dersin belirtisi: tek bölü yazılmış desen.
        metin = r"Where-Object { $_.Source -notmatch '\WindowsApps\' }"
        self.assertEqual(desenler(metin), ["\\WindowsApps\\"])
        self.assertIn("tek ters bölü", sorun(desenler(metin)[0]) or "")

    def test_dogru_desen_gecer(self) -> None:
        metin = r"$_.Source -notmatch '\\WindowsApps\\' ; $s -replace '[\r\n|]',' ' ; Select-String -Pattern 'oauthAccount'"
        ds = desenler(metin)
        self.assertEqual(len(ds), 3)
        for d in ds:
            self.assertIsNone(sorun(d), d)

    def test_tek_tirnak_kacisi_cozulur(self) -> None:
        self.assertEqual(desenler("$a -match 'it''s\\\\'"), ["it's\\\\"])

    def test_motor_betikleri_temiz(self) -> None:
        metinler = _ps_metinleri()
        # Bilinen betik taranıyor olmalı (tarama boşa dönmesin).
        self.assertTrue(any(ad == "makine.py" for ad, _, _ in metinler), "makine.py PowerShell betiği bulunamadı")
        hatalar = [
            f"{ad}:{satir}: '{d}' — {neden}"
            for ad, satir, metin in metinler
            for d in desenler(metin)
            if (neden := sorun(d))
        ]
        self.assertEqual(hatalar, [], "\n".join(hatalar))


if __name__ == "__main__":
    unittest.main()
