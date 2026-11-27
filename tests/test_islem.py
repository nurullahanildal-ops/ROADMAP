from __future__ import annotations

import shutil
import subprocess
import sys
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, olay
from yolharitasi.hata import YhHata


class BaslaBittiTesti(KasaTesti):
    def test_basla_imlec_ve_tek_yapilan(self) -> None:
        m = islem.basla(self.ayar)
        self.assertEqual(m.id, "be-ses-2")
        self.assertEqual(m.kutu, "/")
        with self.assertRaisesRegex(YhHata, "aynı anda tek"):
            islem.basla(self.ayar, "ui-ajn-2b")
        self.assertEqual(olay.oku(self.ayar.durum_dizini)[-1]["olay"], "basla")

    def test_basla_hazir_olmayan(self) -> None:
        with self.assertRaisesRegex(YhHata, "bekliyor: BE-SES-2"):
            islem.basla(self.ayar, "ui-ajn-1b")
        with self.assertRaisesRegex(YhHata, "korunan yol"):
            islem.basla(self.ayar, "be-ses-3")
        m = islem.basla(self.ayar, "be-ses-3", zorla=True)
        self.assertEqual(m.kutu, "/")

    def test_kanitsiz_bitti_reddedilir(self) -> None:
        for kanit in ("", "   ", "oldu bence", "test 11/12"):
            with self.assertRaises(YhHata):
                islem.bitti(self.ayar, "be-ses-2", kanit)
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")
        self.assertTrue(any(k["olay"] == "bitti_reddi" for k in olay.oku(self.ayar.durum_dizini)))

    def test_dogrulamasi_gecmeyen_bitti_reddedilir(self) -> None:
        py = sys.executable.replace("\\", "/")
        metin = self.not_metni("alanlar/UI-UX/Ajanlar ekranı.md").replace(
            "- [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b",
            "- [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b\n"
            f'    - dogrulama:: "{py}" -c "raise SystemExit(3)"',
        )
        self.not_yaz("alanlar/UI-UX/Ajanlar ekranı.md", metin)
        with self.assertRaisesRegex(YhHata, "doğrulama geçmedi"):
            islem.bitti(self.ayar, "ui-ajn-2b", "test 5/5")
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, " ")
        self.not_yaz("alanlar/UI-UX/Ajanlar ekranı.md", metin.replace("SystemExit(3)", "SystemExit(0)"))
        r = islem.bitti(self.ayar, "ui-ajn-2b", "test 5/5")
        self.assertEqual(r["dogrulama"], 1)

    def test_bitti_kanit_yazar_ve_ustu_kapatir(self) -> None:
        islem.bitti(self.ayar, "be-ses-2", "test 7/7")
        h = self.harita()
        self.assertEqual(h.madde("be-ses-2").kutu, "x")
        self.assertEqual(h.madde("be-ses-2").deger("kanit"), "test 7/7")
        islem.bitti(self.ayar, "ui-ajn-1b", "ölçüm: 12/12 görsel, 1,4 ms")
        h = self.harita()
        self.assertEqual(h.madde("ui-ajn-1").kutu, "x", "üst madde kendiliğinden biter")
        self.assertIn("otomatik_bitti", [k["olay"] for k in olay.oku(self.ayar.durum_dizini)])
        with self.assertRaisesRegex(YhHata, "üst madde"):
            islem.bitti(self.ayar, "ui-ajn-2", "test 1/1")

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_commit_kaniti_git_ile_dogrulanir(self) -> None:
        def git(*a: str) -> str:
            return subprocess.run(["git", "-C", str(self.kok), *a], capture_output=True, text=True, check=True).stdout

        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "ilk")
        sha = git("rev-parse", "--short", "HEAD").strip()
        with self.assertRaisesRegex(YhHata, "commit bulunamadı"):
            islem.bitti(self.ayar, "be-ses-2", "commit 0badc0de1")
        r = islem.bitti(self.ayar, "be-ses-2", f"commit {sha}")
        self.assertIn("commit", r["tur"])

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_baska_depo_commit_kaniti(self) -> None:
        diger = self.kok.parent / "diger-depo"
        diger.mkdir()
        self.addCleanup(shutil.rmtree, diger, True)

        def git(*a: str) -> str:
            return subprocess.run(["git", "-C", str(diger), *a], capture_output=True, text=True, check=True).stdout

        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "ilk")
        sha = git("rev-parse", "--short", "HEAD").strip()
        if not any(c.isalpha() for c in sha) or not any(c.isdigit() for c in sha):
            self.skipTest("SHA hem harf hem rakam içermiyor")
        with self.assertRaisesRegex(YhHata, "başka depo bulunamadı"):
            islem.bitti(self.ayar, "be-ses-2", f"yok-depo@{sha}")
        with self.assertRaisesRegex(YhHata, "commit bulunamadı"):
            islem.bitti(self.ayar, "be-ses-2", "diger-depo@0badc0de1")
        r = islem.bitti(self.ayar, "be-ses-2", f"diger-depo@{sha}")
        self.assertIn("commit", r["tur"])

    def test_iptal(self) -> None:
        with self.assertRaises(YhHata):
            islem.iptal(self.ayar, "ui-ajn-2b", "")
        islem.iptal(self.ayar, "ui-ajn-2b", "kapsam dışı")
        m = self.harita().madde("ui-ajn-2b")
        self.assertEqual((m.kutu, m.deger("iptal")), ("-", "kapsam dışı"))


class EkleTesti(KasaTesti):
    def test_numaralar(self) -> None:
        self.assertEqual(islem.ekle(self.ayar, "BE-SES", "Yeni üst"), "be-ses-6")
        self.assertEqual(islem.ekle(self.ayar, None, "alt", ust="be-ses-2"), "be-ses-2a")
        self.assertEqual(islem.ekle(self.ayar, None, "alt2", ust="be-ses-2"), "be-ses-2b")
        self.assertEqual(islem.ekle(self.ayar, "Ses yolu", "torun", ust="be-ses-2a"), "be-ses-2a-1")
        self.assertEqual(islem.ekle(self.ayar, "BE-SES", "torunun çocuğu", ust="be-ses-2a-1"), "be-ses-2a-1a")
        h = self.harita()
        m = h.madde("be-ses-2a-1")
        assert m.ust is not None
        self.assertEqual(m.ust.id, "be-ses-2a")
        self.assertEqual(h.madde("be-ses-2").kutu, " ")
        self.assertEqual([c.id for c in h.madde("be-ses-2").cocuklar], ["be-ses-2a", "be-ses-2b"])

    def test_bulundu_ve_bagimli(self) -> None:
        k = islem.ekle(
            self.ayar,
            "UI-AJN",
            "İş sırasında bulunan",
            bagimli=["be-ses-2"],
            bulundu="ui-ajn-2b",
            alanlar={"kabul": "görünür", "boyut": "S"},
        )
        m = self.harita().madde(k)
        self.assertEqual(m.deger("bulundu"), "ui-ajn-2b")
        self.assertEqual(m.bagimli, ["be-ses-2"])
        self.assertEqual(m.deger("boyut"), "S")
        self.assertEqual(m.blok, k)

    def test_numara_yeniden_kullanilmaz(self) -> None:
        k = islem.ekle(self.ayar, "BE-SES", "silinecek")
        metin = self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md")
        self.not_yaz("alanlar/Backend-Çekirdek/Ses yolu.md", "\n".join(s for s in metin.split("\n") if k not in s) + "\n")
        self.assertNotIn(k, self.harita().maddeler)
        self.assertEqual(islem.ekle(self.ayar, "BE-SES", "sonraki"), "be-ses-7")

    def test_bitmis_uste_alt_eklenince_ust_acilir(self) -> None:
        islem.ekle(self.ayar, None, "gerileme testi", ust="be-ses-1")
        self.assertEqual(self.harita().madde("be-ses-1").kutu, " ")

    def test_gecersiz_alan_degeri_reddedilir_nota_yazilmaz(self) -> None:
        once = self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md")
        for ad, deger, ipucu in (
            ("oncelik", "yuksek", "P0 | P1 | P2 | P3"),
            ("boyut", "XL", "S | M | L"),
            ("efor", "opus", "sonnet-low"),
            ("kisi", "ben", "karar | el"),
        ):
            with self.subTest(ad=ad):
                with self.assertRaises(YhHata) as c:
                    islem.ekle(self.ayar, "BE-SES", "kötü", alanlar={ad: deger})
                self.assertIn(ipucu, str(c.exception))
        self.assertEqual(self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md"), once)
        k = islem.ekle(self.ayar, "BE-SES", "iyi", alanlar={"oncelik": "P1", "boyut": "M", "efor": "opus-high", "kisi": "karar"})
        self.assertEqual(self.harita().madde(k).deger("oncelik"), "P1")

    def test_komut_yolu_gecersiz_degeri_yazmaz(self) -> None:
        import contextlib
        import io

        from yolharitasi.cli import main

        yol = "alanlar/Backend-Çekirdek/Ses yolu.md"
        once = self.not_metni(yol)
        kok = str(self.kok)
        for argv, ipucu in (
            (["ekle", "BE-SES", "kötü", "--oncelik", "yuksek"], "P0 | P1 | P2 | P3"),
            (["ayarla", "be-ses-2", "boyut", "XL", "--neden", "deneme"], "S | M | L"),
            (["ayarla", "be-ses-2", "kisi", "ben", "--neden", "deneme"], "karar | el"),
        ):
            with self.subTest(argv=argv):
                hata = io.StringIO()
                with contextlib.redirect_stderr(hata):
                    self.assertEqual(main(["--kok", kok, *argv]), 2)
                self.assertIn(ipucu, hata.getvalue())
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata), self.assertRaises(SystemExit):
            main(["--kok", kok, "oncelik", "be-ses-2", "yuksek", "--neden", "deneme"])
        self.assertIn("P0", hata.getvalue())
        self.assertEqual(self.not_metni(yol), once)

    def test_alan_ac(self) -> None:
        yol = islem.alan_ac(self.ayar, "UI-AYR", "Ayarlar ekranı", "UI")
        self.assertEqual(yol.name, "Ayarlar ekranı.md")
        self.assertEqual(islem.ekle(self.ayar, "UI-AYR", "ilk"), "ui-ayr-1")
        with self.assertRaises(YhHata):
            islem.alan_ac(self.ayar, "UI-AYR", "başka", "UI")


class KilitTesti(KasaTesti):
    def test_ikinci_yazici_bekler(self) -> None:
        with (
            olay.Kilit(self.ayar.durum_dizini),
            self.assertRaisesRegex(YhHata, "kilitli"),
            olay.Kilit(self.ayar.durum_dizini, bekle=0.2),
        ):
            pass
        with olay.Kilit(self.ayar.durum_dizini, bekle=0.2):
            pass


if __name__ == "__main__":
    unittest.main()


class KanitNoktalamaTesti(KasaTesti):
    def test_dosya_kaniti_sondaki_noktalama(self) -> None:
        (self.kok / "rapor.md").write_text("x\n", encoding="utf-8")
        r = islem.bitti(self.ayar, "be-ses-2", "dosya: rapor.md; ölçüm 1 kez")
        self.assertIn("dosya", r["tur"])
