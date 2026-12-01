"""Önem sırası (MOT-KOS-61a): `yh sira duzenle` öncelik yazar, kişinin önceliğini korur, ikinci çalışmada değişmez."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import islem, olay, onemsira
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

    def test_olay_kaydi_yazilan_maddeleri_listeler(self) -> None:
        self.cli("sira", "duzenle")  # yalnız göster: olay yok
        self.assertEqual([o for o in olay.oku(self.ayar.durum_dizini) if o["olay"] == "sira_duzenle"], [])
        self.cli("sira", "duzenle", "--uygula")
        kayitlar = [o for o in olay.oku(self.ayar.durum_dizini) if o["olay"] == "sira_duzenle"]
        self.assertEqual(len(kayitlar), 1)
        eslem = {m["kod"]: m["oncelik"] for m in kayitlar[0]["maddeler"]}
        self.assertEqual(kayitlar[0]["sayi"], len(eslem))
        self.assertEqual(eslem.get(self.harita().madde("be-mot-1").kod), "P2")
        self.cli("sira", "duzenle", "--uygula")  # yazacak kalmadı: yeni olay yok
        self.assertEqual(len([o for o in olay.oku(self.ayar.durum_dizini) if o["olay"] == "sira_duzenle"]), 1)

    def test_sira_komutu_eskisi_gibi(self) -> None:
        self.assertIn("Çok iş açan", self.cli("sira"))


class HemenFikirTesti(OnemSiraTesti):
    test_katmanlar = test_goster_yazmaz = test_sira_komutu_eskisi_gibi = None  # type: ignore[assignment]
    test_yazar_kisiye_dokunmaz_ve_ikinci_calisma_degismez = None  # type: ignore[assignment]

    def kart(self, oncelik: str = "") -> None:
        ek = f"oncelik: {oncelik}\n" if oncelik else ""
        (self.kok / "yol-haritasi" / "fikirler").mkdir(exist_ok=True)
        kart = f"---\ntur: fikir\nid: F-0001\ndurum: yerlesti\n{ek}---\n# F-0001 Bir fikir\n"
        self.not_yaz("fikirler/F-0001 Bir fikir.md", kart)
        eski = "- [ ] **4** Öteki iş [id:: be-mot-4] ^be-mot-4"
        m = NOT.replace(eski, eski + "\n  - kaynak:: [[F-0001 Bir fikir]]")
        self.not_yaz(YOL, m)

    def test_kart_oncelik_hemen(self) -> None:
        self.kart("hemen")
        self.assertEqual(self.katman()["be-mot-4"].katman, "hemen")
        self.assertEqual(self.katman()["be-mot-4"].yazilacak, "P1")

    def test_oncelik_yoksa_oteki(self) -> None:
        self.kart()
        self.assertEqual(self.katman()["be-mot-4"].katman, "oteki")

    def test_fikir_komutu_oncelik_yazar(self) -> None:
        self.kart()
        self.cli("fikir", "oncelik", "F-0001", "--oncelik", "hemen")
        self.assertEqual(self.katman()["be-mot-4"].katman, "hemen")

    def test_karar_cevabi_hemen(self) -> None:
        self.kart()
        self.cli("karar", "F-0001 ne zaman?", "--cevap", "hemen", "--konu", "fikir", "--dugum", "F-0001")
        self.assertEqual(self.katman()["be-mot-4"].katman, "hemen")
