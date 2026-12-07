"""Projeler arası taşıma: hedef projeyi çözme ve yazma sınırı (MOT-DZN-2a)."""

from __future__ import annotations

import contextlib
import dataclasses
import io
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli, olay, proje, tasi
from yolharitasi.ayar import yukle
from yolharitasi.dogrula import dogrula
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata

from . import ornek

KAYNAK = "alanlar/UI-UX/Ajanlar ekranı.md"


class ProjeTasimaTesti(ornek.KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.motor = ornek.kur(self._gecici / "modelleyici")
        (self._gecici / "kurulu değil").mkdir()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + '\n[[motor]]\nad = "Modelleyici"\nkok = "../modelleyici"\ntakma = ["model"]\n'
            + '\n[[motor]]\nad = "Ses"\nkok = "../kurulu değil"\n'
            + '\n[[motor]]\nad = "Ses Motoru"\nkok = "../modelleyici 2"\n',
            encoding="utf-8",
            newline="\n",
        )

    def _dosyalar(self) -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in self._gecici.rglob("*") if p.is_file()}

    def _hedef(self) -> Harita:
        return Harita.yukle(yukle(self.motor))

    def _hatalar(self, kok: Path) -> set[str]:
        return {str(b) for b in dogrula(yukle(kok)) if b.seviye == "hata"}

    def test_dal_hedef_projeye_yeni_kimlikle_gider(self) -> None:
        # ui-ajn-1b dışarıdaki be-ses-2'ye bağlı: bağsız kardeş taşınır
        once = (self._hatalar(self.kok), self._hatalar(self.motor))
        r = tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES")
        self.assertEqual(r.eslesme, {"ui-ajn-1a": "be-ses-6"})
        self.assertEqual(self._hedef().madde("be-ses-6").deger("kanit"), "test 4/4")
        eski = self.harita().madde("ui-ajn-1a")
        self.assertEqual((eski.kutu, eski.deger("tasindi")), ("-", "Modelleyici:BE-SES-6"))
        self.assertNotIn("be-ses-6", self.harita().maddeler)
        self.assertEqual((self._hatalar(self.kok), self._hatalar(self.motor)), once)
        kayit = [k for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == "tasi"]
        self.assertEqual([(k["id"], k["yeni"], k["proje"]) for k in kayit], [("ui-ajn-1a", "be-ses-6", "Modelleyici")])

    def test_dal_ici_baglar_hedefte_cevrilir(self) -> None:
        metin = self.not_metni(KAYNAK).replace(
            "[dependsOn:: be-ses-2] ^ui-ajn-1b", "[dependsOn:: ui-ajn-1a] ^ui-ajn-1b\n    - bulundu:: UI-AJN-1a"
        )
        self.not_yaz(KAYNAK, metin)
        r = tasi.tasi(self.ayar, "ui-ajn-1", "Modelleyici:BE-SES")
        b = self._hedef().madde(r.eslesme["ui-ajn-1b"])
        self.assertEqual(b.bagimli, ["be-ses-6a"])
        self.assertEqual(b.deger("bulundu"), "BE-SES-6a")

    def test_sim_iki_projeye_de_yazmaz(self) -> None:
        once = self._dosyalar()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "tasi", "ui-ajn-1a", "--hedef", "model:BE-SES", "--sim"])
        self.assertEqual(kod, 0)
        self.assertIn("hedef: Modelleyici:BE-SES", cikti.getvalue())
        self.assertEqual(self._dosyalar(), once)

    def test_yazilamayan_hedefte_hicbir_sey_yazilmaz(self) -> None:
        once = self._dosyalar()
        for hedef, neden in (
            ("baska:BE-SES", "yh proje ekle"),
            ("Ses:BE-SES", "/yh-kur"),
            ("Ses Motoru:BE-SES", "klasör yok"),
            ("model ile ses motoru:BE-SES", "belirsiz"),
            ("model:YOK-ALN", "alan yok"),
            (":BE-SES", "gerekli"),
        ):
            with self.subTest(hedef=hedef), self.assertRaisesRegex(YhHata, neden):
                tasi.tasi(self.ayar, "ui-ajn-1a", hedef)
        sonra = self._dosyalar()
        self.assertEqual(sonra, once)
        self.assertFalse((self._gecici / "kurulu değil" / "yol-haritasi").exists())

    def test_bagli_komut_satirindan_calisir(self) -> None:
        # --bagli birlikte: dış bağlı madde reddedilir (çıkış 2)
        kod = cli.main(["--kok", str(self.kok), "tasi", "ui-ajn-1b", "--hedef", "model:BE-SES", "--bagli", "birlikte"])
        self.assertEqual(kod, 2)
        # --bagli kir (varsayılan): dış bağ ikinci bağa dönüşür, başarılı (çıkış 0)
        kod = cli.main(["--kok", str(self.kok), "tasi", "ui-ajn-1b", "--hedef", "model:BE-SES", "--bagli", "kir"])
        self.assertEqual(kod, 0)

    def test_proje_siniri_asan_bag_reddedilir(self) -> None:
        once = self._dosyalar()
        with self.assertRaisesRegex(YhHata, "UI-AJN-1b -> be-ses-2"):
            tasi.tasi(self.ayar, "ui-ajn-1b", "model:BE-SES", bagli="birlikte")
        self.not_yaz(KAYNAK, self.not_metni(KAYNAK).replace("[id:: ui-ajn-2]", "[id:: ui-ajn-2] [dependsOn:: ui-ajn-1a]"))
        with self.assertRaisesRegex(YhHata, "UI-AJN-2 -> ui-ajn-1a"):
            tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES", bagli="birlikte")
        degisen = {p for p, b in self._dosyalar().items() if once.get(p) != b}
        self.assertEqual(degisen, {self.kok / "yol-haritasi" / KAYNAK})

    def test_bagli_kir_asan_bag_ikinciye_donusur(self) -> None:
        # ui-ajn-1b -> be-ses-2 (kaynak projede); bagli kir varsayılanı ile başarılı taşınır
        r = tasi.tasi(self.ayar, "ui-ajn-1b", "model:BE-SES")
        yeni_id = r.eslesme["ui-ajn-1b"]
        hedef_m = self._hedef().madde(yeni_id)
        self.assertEqual(hedef_m.bagimli, ["ikinci:örnek:be-ses-2"])

    def test_bagli_kir_giris_baglari_guncellenir(self) -> None:
        # ui-ajn-2 -> ui-ajn-1a; ui-ajn-1a taşındıktan sonra kaynak güncellenir
        self.not_yaz(KAYNAK, self.not_metni(KAYNAK).replace("[id:: ui-ajn-2]", "[id:: ui-ajn-2] [dependsOn:: ui-ajn-1a]"))
        r = tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES")
        yeni_id = r.eslesme["ui-ajn-1a"]
        kaynak_m = self.harita().madde("ui-ajn-2")
        self.assertEqual(kaynak_m.bagimli, [f"ikinci:modelleyici:{yeni_id}"])

    def test_geldigi_eklenir(self) -> None:
        tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES")
        m = self._hedef().madde("be-ses-6")
        self.assertEqual(m.deger("geldigi"), "Örnek:UI-AJN-1a")

    def test_iki_gunluge_olay(self) -> None:
        tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES")
        kaynak_kayit = [k for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == "tasi"]
        hedef_kayit = [k for k in olay.oku(yukle(self.motor).durum_dizini) if k["olay"] == "tasi"]
        self.assertEqual(len(kaynak_kayit), 1)
        self.assertEqual(len(hedef_kayit), 1)
        self.assertEqual(hedef_kayit[0]["proje"], "Örnek")

    def test_hedef_bozulursa_iki_proje_de_geri_alinir(self) -> None:
        once = {p: b for p, b in self._dosyalar().items() if p.suffix == ".md"}
        with (
            mock.patch.object(tasi, "_hatalar", side_effect=[[], [], [], ["yeni hata"]]),
            self.assertRaisesRegex(YhHata, "geri alındı.*Örnek"),
        ):
            tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES")
        self.assertEqual({p: b for p, b in self._dosyalar().items() if p.suffix == ".md"}, once)

    def _fikir_bagli(self) -> str:
        """ui-ajn-1a'ya fikir, karar ve dış belge bağı ekler; fikir ve karar notu yalnız kaynak kasada."""
        for ad in ("fikirler", "kararlar"):
            (self.kok / "yol-haritasi" / ad).mkdir(exist_ok=True)
        self.not_yaz("fikirler/F-0001 Fikir.md", "---\ntur: fikir\n---\n# Fikir\n")
        self.not_yaz("kararlar/K-0001 Karar.md", "---\ntur: karar\n---\n# Karar\n")
        ek = "".join(
            f"\n    - {x}" for x in ("kaynak:: [[F-0001 Fikir]]", "karar:: [[K-0001 Karar]]", "kaynak:: [[plan#Giriş]]")
        )
        self.not_yaz(KAYNAK, self.not_metni(KAYNAK).replace("^ui-ajn-1a", "^ui-ajn-1a" + ek))
        return "ui-ajn-1a"

    def test_not_bagli_madde_tasinir_ve_sim_ayni_sonucu_soyler(self) -> None:
        kimlik = self._fikir_bagli()
        once = (self._hatalar(self.kok), self._hatalar(self.motor))
        dosyalar = self._dosyalar()
        sim = tasi.tasi(self.ayar, kimlik, "model:BE-SES", sim=True)
        self.assertEqual(self._dosyalar(), dosyalar)
        r = tasi.tasi(self.ayar, kimlik, "model:BE-SES")
        self.assertEqual((sim.eslesme, sim.satirlar, sim.hedef.yol), (r.eslesme, r.satirlar, r.hedef.yol))
        m = self._hedef().madde(r.eslesme[kimlik])
        self.assertEqual(m.alanlar["kaynak"], ["ikinci:Örnek:F-0001", "[[plan#Giriş]]"])
        self.assertEqual(m.deger("karar"), "ikinci:Örnek:K-0001")
        self.assertEqual((self._hatalar(self.kok), self._hatalar(self.motor)), once)

    def test_birlikte_not_bagini_simde_de_reddeder(self) -> None:
        kimlik = self._fikir_bagli()
        once = self._dosyalar()
        for sim in (True, False):
            with self.assertRaisesRegex(YhHata, "not bağı"):
                tasi.tasi(self.ayar, kimlik, "model:BE-SES", sim=sim, bagli="birlikte")
        self.assertEqual({p: b for p, b in self._dosyalar().items() if p in once}, once)

    def test_dolu_hedefte_sim_ayni_devam_notunu_soyler(self) -> None:
        with mock.patch.object(tasi.islem, "DEVAM_SINIRI", 1):
            dosyalar = self._dosyalar()
            sim = tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES", sim=True)
            self.assertEqual(self._dosyalar(), dosyalar)
            r = tasi.tasi(self.ayar, "ui-ajn-1a", "model:BE-SES")
        self.assertNotIn(sim.hedef.yol, dosyalar)
        self.assertEqual((sim.hedef.yol, sim.satirlar), (r.hedef.yol, r.satirlar))

    def test_salt_okunur_ayar_baska_projeye_yazmaz(self) -> None:
        oa = dataclasses.replace(self.ayar, salt_okuma=True)
        with self.assertRaisesRegex(YhHata, "salt okunur"):
            tasi.tasi(oa, "ui-ajn-1a", "model:BE-SES")

    def test_hedef_motor_cozumu(self) -> None:
        for ad in ("Örnek", "ÖR"):
            self.assertIsNone(proje.hedef_motor(self.ayar, ad))
        for ad in ("MODELLEYİCİ", "model", "modelleyiciye"):
            m = proje.hedef_motor(self.ayar, ad)
            assert m is not None
            self.assertEqual(m.ad, "Modelleyici")


class BosMotorListesiTesti(ornek.KasaTesti):
    def test_tasi_neyin_eklenecegini_soyler_ve_yazmaz(self) -> None:
        """MOT-DZN-2c: `[[motor]]` yokken `yh tasi` başka projeye yazmaz, `yh proje ekle` der."""
        once = {p: p.read_bytes() for p in self._gecici.rglob("*") if p.is_file()}
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), "tasi", "ui-ajn-1a", "--hedef", "model:BE-SES"])
        self.assertNotEqual(kod, 0)
        for parca in ("motor listesi boş", "yh proje ekle <yol>", "/yh-kur"):
            self.assertIn(parca, hata.getvalue())
        self.assertEqual({p: p.read_bytes() for p in self._gecici.rglob("*") if p.is_file()}, once)


class IkinciBagAyristirmaTesti(ornek.KasaTesti):
    def test_ikinci_bag_coz(self) -> None:
        from yolharitasi.bicim import ikinci_bag_coz

        self.assertEqual(ikinci_bag_coz("ikinci:Modelleyici:BE-SES-6"), ("Modelleyici", "BE-SES-6"))
        self.assertEqual(ikinci_bag_coz("ikinci:Ses Motoru:UI-AJN-1a"), ("Ses Motoru", "UI-AJN-1a"))
        self.assertIsNone(ikinci_bag_coz("be-ses-2"))
        self.assertIsNone(ikinci_bag_coz("ikinci:"))
        self.assertIsNone(ikinci_bag_coz(""))

    def test_ikinci_bag_dependson_ayrıstırılır(self) -> None:
        self.not_yaz(
            KAYNAK,
            self.not_metni(KAYNAK).replace(
                "[dependsOn:: be-ses-2] ^ui-ajn-1b",
                "[dependsOn:: ikinci:Modelleyici:BE-SES-6] ^ui-ajn-1b",
            ),
        )
        m = self.harita().madde("ui-ajn-1b")
        self.assertEqual(m.bagimli, ["ikinci:modelleyici:be-ses-6"])

    def test_ikinci_bag_cozulemeyen_uyari(self) -> None:
        self.not_yaz(
            KAYNAK,
            self.not_metni(KAYNAK).replace(
                "[dependsOn:: be-ses-2] ^ui-ajn-1b",
                "[dependsOn:: ikinci:BilinmeyenProje:BE-SES-2] ^ui-ajn-1b",
            ),
        )
        bulgular = dogrula(self.ayar)
        hatalar = [str(b) for b in bulgular if b.seviye == "hata"]
        uyarilar = [str(b) for b in bulgular if b.seviye == "uyari"]
        self.assertFalse(any("bilinmeyenproje" in h.lower() for h in hatalar))
        self.assertTrue(any("bilinmeyenproje" in u.lower() for u in uyarilar))

    def test_geldigi_alani_bilinen(self) -> None:
        from yolharitasi.bicim import BILINEN_ALANLAR

        self.assertIn("geldigi", BILINEN_ALANLAR)
        self.not_yaz(
            KAYNAK,
            self.not_metni(KAYNAK).replace(
                "^ui-ajn-1a",
                "^ui-ajn-1a\n    - geldigi:: Modelleyici:BE-SES-5",
            ),
        )
        hatalar = {str(b) for b in dogrula(self.ayar) if b.seviye == "hata"}
        self.assertFalse(any("geldigi" in h for h in hatalar))
        self.assertEqual(self.harita().madde("ui-ajn-1a").deger("geldigi"), "Modelleyici:BE-SES-5")


if __name__ == "__main__":
    unittest.main()
