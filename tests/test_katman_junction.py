"""EKO-KSF-56: proje profili taraması junction / sembolik bağ klasörlerine girmez."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import katman, kesif


@unittest.skipUnless(os.name == "nt", "junction Windows'a özgü")
class ProfilJunctionTesti(unittest.TestCase):
    def setUp(self) -> None:
        ic, dis = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        self.addCleanup(ic.cleanup)
        self.addCleanup(dis.cleanup)
        self.kok = Path(ic.name).resolve()
        (Path(dis.name) / "package.json").write_text('{"license": "dis"}', encoding="utf-8")
        (Path(dis.name) / "dis.py").write_text("", encoding="utf-8")
        (self.kok / "ic.py").write_text("", encoding="utf-8")
        bag = self.kok / "bag"
        subprocess.run(["cmd", "/c", "mklink", "/J", str(bag), dis.name], check=True, capture_output=True)
        self.addCleanup(os.rmdir, bag)  # temizlik hedefin içine girmesin: önce bağ kalkar (LIFO)

    def test_dosya_taramasi_baga_girmez(self) -> None:
        self.assertEqual([p.name for p in katman._dosyalar(self.kok)], ["ic.py"])

    def test_profil_bag_arkasindaki_manifesti_okumaz(self) -> None:
        v = katman.profil(kesif.gecici_ayar(self.kok), zorla=True)
        self.assertEqual(v["manifestler"], [])
        self.assertEqual(v["lisans"], "")
        self.assertEqual(v["diller"], {"Python": 1})


if __name__ == "__main__":
    unittest.main()
