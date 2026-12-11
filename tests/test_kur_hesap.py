"""MOT-HRT-36a: kur_kullanici --hesap DIZIN + eksik hesap uyarısı (kos durum, kokpit)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import kur_kullanici  # noqa: E402


class HesapKurTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.a = Path(self._t.name) / ".claude-a"
        self.b = Path(self._t.name) / ".claude-b"
        for d in (self.a, self.b):
            d.mkdir()
            (d / ".credentials.json").write_text("{}", encoding="utf-8")

    def test_kurulmamis_hesap_uyarilir_kurulunca_susar(self) -> None:
        u = kur_kullanici.hesap_uyarilari(KOK, [self.a, self.b])
        self.assertEqual(len(u), 2)
        self.assertIn("kurulu değil", u[0])
        self.assertIn("--hesap", u[0])
        kur_kullanici.kur(KOK, cl=self.a, py="py -3", sor=lambda s: True)  # yazma kancası da onaylı
        u = kur_kullanici.hesap_uyarilari(KOK, [self.a, self.b])
        self.assertEqual(len(u), 1)
        self.assertIn(str(self.b), u[0])

    def test_hesap_bayragi_her_hesaba_komut_skill_kanca_kurar(self) -> None:
        eski, kur_kullanici._sor = kur_kullanici._sor, lambda soru: True  # input() beklemesin; yazma kancası onaylı
        self.addCleanup(setattr, kur_kullanici, "_sor", eski)
        denetlenen: list[Path] = []
        eski_o, kur_kullanici.ortam_denetle = kur_kullanici.ortam_denetle, lambda hd, kur=False: denetlenen.append(hd) or ""
        self.addCleanup(setattr, kur_kullanici, "ortam_denetle", eski_o)  # gerçek program çağrılmasın (MOT-EKP-8)
        kur_kullanici.main(["--hesap", str(self.a), "--hesap", str(self.b)])
        self.assertEqual(denetlenen, [self.a, self.b])  # her hesapta ortam denetimi de yazılır
        for d in (self.a, self.b):
            self.assertTrue((d / "commands" / "yh.md").is_file())
            self.assertTrue((d / "skills" / "yh" / "SKILL.md").is_file())
            self.assertIn(kur_kullanici.KANCA, (d / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(kur_kullanici.hesap_uyarilari(KOK, [self.a, self.b]), [])

    def test_eski_dosya_uyarilir(self) -> None:
        kur_kullanici.kur(KOK, cl=self.a, py="py -3")
        (self.a / "commands" / "yh.md").write_text("eski\n", encoding="utf-8")
        u = kur_kullanici.hesap_uyarilari(KOK, [self.a])
        self.assertEqual(len(u), 1)
        self.assertIn("1 eski", u[0])

    def test_baska_depo_yolundaki_kancalar_silinir(self) -> None:
        """2026-12-11: depo taşındı, eski kopyadan kurulum eski yolun kancalarını geri ekledi; yeni kurulum onları
        silmediği için her olayda iki kopya da çalıştı, eski klasöre yazıldı."""
        import json

        eski_depo = Path(self._t.name) / "eski-yer"
        kur_kullanici.kur(KOK, cl=self.a, py="py -3", sor=lambda s: True)
        ayar = self.a / "settings.json"
        d = json.loads(ayar.read_text(encoding="utf-8"))
        d["hooks"]["Notification"] = [{"hooks": [{"type": "command", "command": "baska"}]}]
        # eski yerden kurulmuş gibi: bütün yh kancaları eski yolu gösterir
        ayar.write_text(json.dumps(d).replace(KOK.as_posix(), eski_depo.as_posix()), encoding="utf-8")
        kur_kullanici.kur(KOK, cl=self.a, py="py -3", sor=lambda s: True)
        metin = (self.a / "settings.json").read_text(encoding="utf-8")
        self.assertNotIn(eski_depo.as_posix(), metin)
        self.assertIn(f"{KOK.as_posix()}/hooks/yh_kanca.py", metin)
        d = json.loads(metin)
        self.assertEqual(d["hooks"]["Notification"][0]["hooks"][0]["command"], "baska", "yh dışı kanca kalır")
        for olay in ("SessionStart", "UserPromptSubmit", "Stop", "SessionEnd"):
            self.assertEqual(len(d["hooks"][olay]), 1, olay)


if __name__ == "__main__":
    unittest.main()
