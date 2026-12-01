"""Önem sırası (MOT-KOS-61a): `yh sira duzenle` öncelik yazar, kişinin önceliğini korur, ikinci çalışmada değişmez."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import islem, onemsira
from yolharitasi.cli import main

NOT = """---
tur: alan
kategori: "[[Backend-Çekirdek]]"
kod: BE-MOT
---
# Motor

- [ ] **1** Çok iş açan [id:: be-mot-1] ^be-mot-1
- [ ] **2** Bağlı bir [id:: be-mot-2] [dependsOn:: be-mot-1] ^be-mot-2
- [ ] **3** Bağlı iki [id:: be-mot-3] [dependsOn:: be-mot-1] ^be-mot-3
- [ ] **4** Öteki iş [id:: be-mot-4] ^be-mot-4
- [ ] **5** Kişinin P2'si [id:: be-mot-5] ^be-mot-5
  - oncelik:: P2
- [ ] **6** Sorun çözümü [id:: be-mot-6] ^be-mot-6
  - oncelik:: P0
"""
YOL = "alanlar/Backend-Çekirdek/Motor.md"


class OnemSiraTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(YOL, NOT)

    def cli(self, *argv: str) -> str:
        c = io.StringIO()
        with contextlib.redirect_stdout(c), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), *argv]), 0)
        return c.getvalue()

    def katman(self) -> dict[str, onemsira.Satir]:
        return {s.id: s for s in onemsira.siniflar(self.harita())}

    def test_katmanlar(self) -> None:
        k = self.katman()
        self.assertEqual(k["be-mot-6"].katman, "sorun")
        self.assertEqual(k["be-mot-1"].katman, "cok")
        self.assertEqual(k["be-mot-4"].katman, "oteki")
        self.assertEqual(k["be-mot-1"].yazilacak, "P2")
        self.assertEqual(k["be-mot-4"].yazilacak, "P3")

    def test_goster_yazmaz(self) -> None:
        cikti = self.cli("sira", "duzenle")
        self.assertIn("düzenlenecek", cikti)
        self.assertIsNone(self.harita().madde("be-mot-4").deger("oncelik"))

    def test_yazar_kisiye_dokunmaz_ve_ikinci_calisma_degismez(self) -> None:
        islem._alan(self.ayar, "be-mot-4", "oncelik", "P1")  # kişinin P1'i: P3'e inmez
        self.cli("sira", "duzenle", "--uygula")
        h = self.harita()
        self.assertEqual(h.madde("be-mot-1").deger("oncelik"), "P2")
        self.assertEqual(h.madde("be-mot-4").deger("oncelik"), "P1")
        self.assertEqual(h.madde("be-mot-5").deger("oncelik"), "P2")
        self.assertEqual(h.madde("be-mot-6").deger("oncelik"), "P0")
        once = self.not_metni(YOL)
        cikti = self.cli("sira", "duzenle", "--uygula")
        self.assertIn("sıra: 0 madde yeniden düzenlendi", cikti)
        self.assertEqual(self.not_metni(YOL), once)

    def test_sira_komutu_eskisi_gibi(self) -> None:
        self.assertIn("Çok iş açan", self.cli("sira"))
