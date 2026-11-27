from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import anadal
from yolharitasi.ayar import yukle
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata

KOK = Path(__file__).resolve().parent.parent
EK = '\n[[ana_dal]]\nkod = "ARAYUZ"\nad = "Arayüz"\nalanlar = ["UI-AJN"]\n'


class AnaDalTesti(KasaTesti):
    def toml_ekle(self, ek: str) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")

    def anadal_uyarilari(self) -> list[str]:
        return [str(b) for b in dogrula(yukle(self.kok)) if "ana dal" in b.mesaj]

    def test_esleme_okunur(self) -> None:
        self.assertEqual(self.ayar.ana_dallar, [])
        self.toml_ekle(EK)
        ayar = yukle(self.kok)
        self.assertEqual(ayar.ana_dallar[0].ad, "Arayüz")
        self.assertEqual(ayar.ana_dal("ui-ajn").kod, "ARAYUZ")  # type: ignore[union-attr]
        self.assertIsNone(ayar.ana_dal("BE-SES"))

    def test_eksik_esleme_uyari(self) -> None:
        self.assertEqual(self.anadal_uyarilari(), [])  # eşleme hiç kurulmadıysa susar
        self.toml_ekle(EK)
        uy = self.anadal_uyarilari()
        self.assertTrue(any("BE-SES" in u and "ana dala bağlı değil" in u for u in uy), uy)
        self.assertFalse(any("UI-AJN" in u for u in uy), uy)

    def test_fazla_alan_uyari(self) -> None:
        self.toml_ekle(EK.replace('["UI-AJN"]', '["UI-AJN", "XX-YOK"]'))
        self.assertTrue(any("XX-YOK" in u for u in self.anadal_uyarilari()))

    def test_oner_onayla_yaz(self) -> None:
        self.toml_ekle(EK)
        h = self.harita()
        eski = [d.kod for d in yukle(self.kok).ana_dallar]
        oneri = anadal.oner(yukle(self.kok), h)
        self.assertEqual([d.kod for d in oneri][: len(eski)], eski)
        self.assertIn("BE-SES", [a for d in oneri for a in d.alanlar])
        anadal.onayla(yukle(self.kok), h)
        ayar = yukle(self.kok)
        self.assertEqual(anadal.eksik(ayar, h), [])
        self.assertEqual(self.anadal_uyarilari(), [])
        self.assertEqual((self.kok / ".yolharitasi.toml").read_text(encoding="utf-8").count("[[ana_dal]]"), len(ayar.ana_dallar))
        anadal.onayla(ayar, h)  # ikinci yazım blokları çoğaltmaz
        self.assertEqual(len(yukle(self.kok).ana_dallar), len(ayar.ana_dallar))

    def test_tek_soru(self) -> None:
        ayar = yukle(self.kok)
        with self.assertRaises(YhHata):  # düğümsüz soru süzgeçte reddedilir
            anadal.sor(ayar, self.harita())
        kimlik = next(m.id for m in self.harita().maddeler.values() if m.kutu == " " and m.yaprak)
        cikti = anadal.sor(ayar, self.harita(), kimlik)
        self.assertIn("Ana dal eşlemesi", cikti)
        acik = [m for m in self.harita().maddeler.values() if m.kutu == "?" and "Ana dal eşlemesi" in str(m.deger("soru"))]
        self.assertEqual([m.id for m in acik], [kimlik])  # tek soru, tek madde
        anadal.onayla(ayar, self.harita())
        self.assertIn("eşleme tam", anadal.sor(yukle(self.kok), self.harita(), kimlik))

    def test_cli(self) -> None:
        ortam = dict(os.environ, PYTHONPATH=str(KOK / "motor"), YH_KOK=str(self.kok), PYTHONIOENCODING="utf-8")
        r = subprocess.run(
            [sys.executable, "-m", "yolharitasi", "anadal", "oner"], env=ortam, capture_output=True, text=True, encoding="utf-8"
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("eşlemesiz alan", r.stdout)
