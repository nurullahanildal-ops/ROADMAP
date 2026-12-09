"""EKO-KSF-42: depoyu tarayan bekçi testi `[ekip] her_zaman` listesinde olmalı. Değişen dosyayı import etmediği için
etkilenen test seçimi onu bulamaz; listede yoksa dal "geçti" alır, test birleşik ağaçta düşer (S-0163)."""

from __future__ import annotations

import re
import tomllib
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]

# depo klasörünü tarayan ama bekçi olmayan test: neden listede değil
MUAF = {
    "tests/test_ekip_durum.py": "harita notlarını yalnız hız ölçümü için örnek veri olarak okur",
}

_KOK_TANIMI = re.compile(r"^(\w+)\s*=\s*(?:Path\(__file__\)[^\n]*?(?:parents\[1\]|\.parent\.parent))\s*$", re.M)


def depo_tarar_mi(metin: str) -> bool:
    """Depo kökünden (ya da ondan türeyen sabitten) `glob` / `rglob` / `git ls-files --others` yapıyor mu."""
    kokler = set(_KOK_TANIMI.findall(metin))
    if not kokler:
        return False
    for _ in range(2):  # KOK / "x" ile türeyen modül sabitleri
        desen = "|".join(sorted(kokler))
        kokler |= set(re.findall(rf"^([A-Z_]+)\s*=\s*(?:{desen})\s*/", metin, re.M))
    desen = "|".join(sorted(kokler))
    tarama = rf"(?<![\w.])(?:{desen})\b(?:\s*/\s*[\w\"'.\-]+)*\s*\)?\.r?glob\("
    return bool(re.search(tarama, metin) or re.search(r"\"ls-files\",\s*\"--others\"", metin))


class BekciListesiTesti(unittest.TestCase):
    def test_depoyu_tarayan_test_her_zaman_listesinde(self) -> None:
        ham = tomllib.loads((KOK / ".yolharitasi.toml").read_text(encoding="utf-8"))
        liste = set(ham["ekip"]["her_zaman"])
        tarayan = {
            f"tests/{p.name}"
            for p in (KOK / "tests").glob("test_*.py")
            if depo_tarar_mi(p.read_text(encoding="utf-8"))
        }
        eksik = sorted(tarayan - liste - set(MUAF))
        self.assertEqual(eksik, [], ".yolharitasi.toml [ekip] her_zaman listesine ekle (bekçi değilse MUAF'a nedeniyle)")

    def test_listedeki_dosyalar_var(self) -> None:
        ham = tomllib.loads((KOK / ".yolharitasi.toml").read_text(encoding="utf-8"))
        self.assertEqual([y for y in ham["ekip"]["her_zaman"] if not (KOK / y).is_file()], [])

    def test_tarama_bicimleri_taninir(self) -> None:
        bas = "KOK = Path(__file__).resolve().parents[1]\n"
        for govde in (
            'for p in KOK.rglob("*"): pass',
            'x = (KOK / "motor").rglob("*.py")',
            'ALT = KOK / "sablonlar"\nx = ALT.glob("*/a.toml")',
        ):
            self.assertTrue(depo_tarar_mi(bas + govde), govde)
        self.assertFalse(depo_tarar_mi(bas + 'x = self.kok.rglob("*.md")'))


if __name__ == "__main__":
    unittest.main()
