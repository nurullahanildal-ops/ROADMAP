"""MOT-BAS-156: yarım projeye kurulumda deneme kalıntısı, bayat CANLI.md ve öteki proje adı sızıntısı."""

from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import bilgi, kos, saglik, yerimi

from .ornek import KasaTesti

OTEKI = "Zumrutkaya"


class _Ortam(KasaTesti):
    """Sahte kullanıcı dizini; `YH_EV` yok. Sistem geçici dizini `deneme/` sayılır: test kasası geçici değildir."""

    def setUp(self) -> None:
        super().setUp()
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dis = Path(d.name).resolve()
        self.ev = self.dis / "ev"
        self.deneme = self.dis / "deneme"
        self.deneme.mkdir()
        (self.ev / ".yolharitasi").mkdir(parents=True)
        self.yerimleri = self.ev / ".yolharitasi" / "yerimleri.jsonl"
        for p in (
            mock.patch.object(Path, "home", return_value=self.ev),
            mock.patch.object(tempfile, "tempdir", str(self.deneme)),
            mock.patch.dict(os.environ),
        ):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("YH_EV", None)

    def imle(self, *kayitlar: tuple[str, Path]) -> None:
        satirlar = [json.dumps({"proje": ad, "kok": str(kok)}) for ad, kok in kayitlar]
        self.yerimleri.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")


class YerImiTesti(_Ortam):
    def test_gecici_proje_gercek_dosyaya_yazmaz(self) -> None:
        with mock.patch.object(tempfile, "tempdir", str(self.ayar.kok.resolve().parent)):
            self.assertIsNone(yerimi.guncelle(self.ayar))
        self.assertFalse(self.yerimleri.exists())

    def test_yazim_eski_gecici_kalintiyi_ayiklar(self) -> None:
        self.imle(("kalinti", self.deneme / "k"), ("gercek", self.dis / "gercek"))
        self.assertIsNotNone(yerimi.guncelle(self.ayar))
        metin = self.yerimleri.read_text(encoding="utf-8")
        self.assertNotIn("kalinti", metin)
        self.assertIn("gercek", metin)

    def test_yh_ev_verilmisse_dokunmaz(self) -> None:
        os.environ["YH_EV"] = str(self.ev / ".yolharitasi")
        self.imle(("kalinti", self.deneme / "k"))
        with mock.patch.object(tempfile, "tempdir", str(self.ayar.kok.resolve().parent)):
            self.assertIsNotNone(yerimi.guncelle(self.ayar))
        self.assertIn("kalinti", self.yerimleri.read_text(encoding="utf-8"))


class SaglikTesti(_Ortam):
    def uyarilar(self, on: str) -> list[str]:
        return [s for s in saglik.saglik(self.ayar) if s.startswith(on)]

    def test_gecici_yer_imi_kalintisi(self) -> None:
        self.assertEqual(self.uyarilar("geçici yer imi"), [])
        self.imle(("kalinti", self.deneme / "k"))
        self.assertEqual(len(self.uyarilar("geçici yer imi")), 1)

    def test_bayat_canli_notu(self) -> None:
        self.assertEqual(self.uyarilar("bayat CANLI.md"), [])
        not_ = kos.adim_notu_yolu(self.ayar)
        not_.parent.mkdir(parents=True, exist_ok=True)
        not_.write_text("# Şimdi yürüyen: X-1\n", encoding="utf-8")
        self.assertEqual(len(self.uyarilar("bayat CANLI.md")), 1)  # koşu yok
        canli = kos.canli_yolu(self.ayar)
        canli.write_text(json.dumps({"madde": {"id": "x"}, "guncelleme": time.time()}), encoding="utf-8")
        self.assertEqual(self.uyarilar("bayat CANLI.md"), [])  # taze koşu
        canli.write_text(json.dumps({"madde": {"id": "x"}, "guncelleme": 1.0}), encoding="utf-8")
        self.assertEqual(len(self.uyarilar("bayat CANLI.md")), 1)

    def test_oteki_proje_adi_dosyayla_bildirilir(self) -> None:
        self.imle((OTEKI, self.dis / "baska-klasor"))
        self.assertEqual(self.uyarilar("öteki proje adı"), [])
        (self.ayar.harita / "sizinti.md").write_text(f"{OTEKI}'dan kopya\n", encoding="utf-8")
        (self.ayar.harita / f"{OTEKI} notu.md").write_text(f"{OTEKI}\n", encoding="utf-8")
        st = self.uyarilar("öteki proje adı")
        self.assertEqual(len(st), 2)
        self.assertTrue(any("sizinti.md" in s for s in st))
        self.assertNotIn(OTEKI.lower(), " ".join(st).lower())

    def test_kasa_klasoru_ve_is_agaci_adi_sayilmaz(self) -> None:
        self.imle(
            (self.ayar.harita.name, self.dis / self.ayar.harita.name),
            (self.ayar.ad, self.dis / "p" / ".yh-is" / "abc-kod-1"),
        )
        (self.ayar.harita / "yol.md").write_text(f"{self.ayar.harita.name}/x abc-kod-1 {self.ayar.ad}\n", encoding="utf-8")
        self.assertEqual(self.uyarilar("öteki proje adı"), [])


class KararMaskeTesti(_Ortam):
    def test_soru_cevap_secenek_gerekce_maskelenir(self) -> None:
        self.imle((OTEKI, self.dis / "baska-klasor"))
        k = bilgi.karar_yaz(
            self.ayar,
            f"{OTEKI} gibi mi olsun?",
            f"{OTEKI.upper()} gibi",
            secenekler=[f"{OTEKI} gibi", "ayrı"],
            gerekce=f"baska-klasor ve {OTEKI} böyle",
        )
        metin = (k.yol.name + k.yol.read_text(encoding="utf-8")).lower()
        self.assertNotIn(OTEKI.lower(), metin)
        self.assertNotIn("baska-klasor", metin)
        self.assertIn("ayrı", metin)


if __name__ == "__main__":
    unittest.main()
