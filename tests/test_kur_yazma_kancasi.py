"""MOT-VRM-4c (R-11): yazma kancası kurulumda önerilir, yalnız onayla yazılır, çift kayıt olmaz."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import kur_kullanici  # noqa: E402


def _yazma_sayisi(cl: Path) -> int:
    d = json.loads((cl / "settings.json").read_text(encoding="utf-8"))
    return sum(
        1 for g in d["hooks"].get("PreToolUse", []) for h in g["hooks"] if str(h["command"]).endswith('yh_kanca.py" yazma')
    )


class YazmaKancasiTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.cl = Path(self._t.name) / ".claude-a"
        self.cl.mkdir()
        (self.cl / ".credentials.json").write_text("{}", encoding="utf-8")

    def test_onaysiz_yazilmaz_uyari_gosterir(self) -> None:
        kur_kullanici.kur(KOK, cl=self.cl, py="py -3", sor=lambda s: False)
        self.assertEqual(_yazma_sayisi(self.cl), 0)
        u = kur_kullanici.hesap_uyarilari(KOK, [self.cl])
        self.assertEqual(len(u), 1)
        self.assertIn("yazma kancası yok", u[0])

    def test_onayla_yazilir_ikinci_kez_cift_kayit_olmaz(self) -> None:
        sorular: list[str] = []

        def evet(s: str) -> bool:
            sorular.append(s)
            return True

        kur_kullanici.kur(KOK, cl=self.cl, py="py -3", sor=evet)
        self.assertEqual(_yazma_sayisi(self.cl), 1)
        d = json.loads((self.cl / "settings.json").read_text(encoding="utf-8"))
        eslesme = [g["matcher"] for g in d["hooks"]["PreToolUse"] if "yazma" in json.dumps(g)]
        self.assertEqual(eslesme, [kur_kullanici.YAZMA_ESLESME])
        self.assertEqual(kur_kullanici.hesap_uyarilari(KOK, [self.cl]), [])
        sorular.clear()
        kur_kullanici.kur(KOK, cl=self.cl, py="py -3", sor=evet)
        self.assertEqual(_yazma_sayisi(self.cl), 1)
        self.assertFalse([s for s in sorular if s.startswith("Yazma kancası")])

    def test_sorsuz_kurulum_yazmaz(self) -> None:
        kur_kullanici.kur(KOK, cl=self.cl, py="py -3")
        self.assertEqual(_yazma_sayisi(self.cl), 0)

    def test_baska_baslaticiyla_kurulu_kanca_sayilir(self) -> None:
        kur_kullanici.kur(KOK, cl=self.cl, py="py -3.12", sor=lambda s: True)
        kur_kullanici.kur(KOK, cl=self.cl, py="py -3", sor=lambda s: True)
        self.assertEqual(_yazma_sayisi(self.cl), 1)


if __name__ == "__main__":
    unittest.main()
