"""EKO-KPT-18: işin başlangıç / bitiş sha kaydı ve panelde aralık."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from motor.yolharitasi import kos

from tests.test_eklenti_bant_islem import NODE, node
from tests.test_kokpit_operasyon import JS, SIMDI, ajan, makine, model


class ShaKayitTesti(unittest.TestCase):
    def ayar(self, d: str) -> mock.Mock:
        a = mock.Mock()
        a.durum_dizini = Path(d)
        a.kok = Path(d)
        return a

    def test_bas_korunur_son_yazilir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            a = self.ayar(d)
            with mock.patch("motor.yolharitasi.koruma._git", return_value=(0, "aaa1111\n")):
                kos.sha_basla(a, "x-1")
            with mock.patch("motor.yolharitasi.koruma._git", return_value=(0, "bbb2222\n")):
                kos.sha_basla(a, "x-1")  # ikinci çağrı başlangıcı değiştirmez
            self.assertEqual(kos.sha_oku(a), {"x-1": {"bas": "aaa1111"}})
            kos.sha_bitir(a, "x-1", "ccc3333")
            self.assertEqual(kos.sha_oku(a)["x-1"], {"bas": "aaa1111", "son": "ccc3333"})

    def test_bilinmeyen_bos_kalir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            a = self.ayar(d)
            with mock.patch("motor.yolharitasi.koruma._git", return_value=(128, "")):
                kos.sha_basla(a, "x-2")
            kos.sha_bitir(a, "x-2", None)
            self.assertEqual(kos.sha_oku(a), {})


@unittest.skipUnless(NODE, "node yok")
class ShaPanelTesti(unittest.TestCase):
    def test_aralik_ve_bilinmeyen(self) -> None:
        import json

        def ciz(**ek: str) -> str:
            m = model(makine("ana", True, ajanlar=[ajan("MOT-A-1", **ek)]))
            return node(f"const k=require({json.dumps(JS.as_posix())});const m={json.dumps(m)};"
                        f"process.stdout.write(k.operasyonHtml(m,null,{SIMDI},{{}},null))")

        h = ciz(sha_bas="aaa1111", sha_son="ccc3333")
        self.assertIn("<code>aaa1111</code> → <code>ccc3333</code>", h)
        h = ciz()
        self.assertIn("henüz commit yok", h)
        self.assertNotIn("<code>None</code>", h)


if __name__ == "__main__":
    unittest.main()
