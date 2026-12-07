from __future__ import annotations

import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import islem, olay
from yolharitasi.dosya import gecici_sil
from yolharitasi.hata import YhHata
from yolharitasi.kanit import _sha_gecerli, denetle


def _kisa_sha(tam: str) -> str:
    """Kanıtın tanıdığı en kısa önek (en az 7). `--short` SHA hepsi rakam çıkabilir (~%4); öyle SHA kanıt
    sayılmaz (sayıyla karışır), test rastgele düşerdi (MOT-BAS-18)."""
    return next(tam[:n] for n in range(7, len(tam) + 1) if _sha_gecerli(tam[:n]))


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

    def test_korunan_yol_bitti_kapisi(self) -> None:
        with self.assertRaisesRegex(YhHata, "kapatılamaz: kapı: korunan yol"):
            islem.bitti(self.ayar, "be-ses-3", "test 3/3")
        self.assertEqual(self.harita().madde("be-ses-3").kutu, " ")
        metin = self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md").replace(
            "  - dosyalar:: çekirdek/ses.py", "  - dosyalar:: çekirdek/ses.py\n  - onay:: kişi 2026-11-27"
        )
        self.not_yaz("alanlar/Backend-Çekirdek/Ses yolu.md", metin)
        islem.bitti(self.ayar, "be-ses-3", "test 3/3")
        self.assertEqual(self.harita().madde("be-ses-3").kutu, "x")

    def test_zorla_baslanan_korunan_madde_kapanir(self) -> None:
        islem.basla(self.ayar, "be-ses-3", zorla=True)
        islem.bitti(self.ayar, "be-ses-3", "test 3/3")
        self.assertEqual(self.harita().madde("be-ses-3").kutu, "x")

    def test_kanitsiz_bitti_reddedilir(self) -> None:
        for kanit in ("", "   ", "oldu bence", "test 11/12"):
            with self.assertRaises(YhHata):
                islem.bitti(self.ayar, "be-ses-2", kanit)
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")
        self.assertTrue(any(k["olay"] == "bitti_reddi" for k in olay.oku(self.ayar.durum_dizini)))

    def test_kanitta_ozel_ad_reddedilir_degeri_gunluge_girmez(self) -> None:
        """MOT-BAS-97: kanıta sızan kişisel ad / e-posta kapanışı durdurur; değer olay günlüğüne yazılmaz."""
        sizan = "ali.veli" + "@gizli-posta.org"
        with self.assertRaisesRegex(YhHata, "özel ad"):
            islem.bitti(self.ayar, "be-ses-2", f"test 7/7 · {sizan}")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ")
        ham = (self.ayar.durum_dizini / "olaylar.jsonl").read_text(encoding="utf-8")
        self.assertNotIn(sizan, ham)
        self.assertEqual(islem.bitti(self.ayar, "be-ses-2", "test 7/7")["id"], "BE-SES-2")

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

    def _kabul_ekle(self) -> None:
        h = self.harita()
        u = h.madde("ui-ajn-1")
        islem._alan(self.ayar, u.id, "kabul", "uçtan uca ölçüm")

    def test_kabullu_ust_kanitsiz_kapanmaz(self) -> None:
        """MOT-VRM-24: kendi kabulü olan üst, çocukları bitince açık kalır; `yh bitti` ile kapanır."""
        self._kabul_ekle()
        with self.assertRaisesRegex(YhHata, "üst madde"):
            islem.bitti(self.ayar, "ui-ajn-1", "test 1/1")
        islem.bitti(self.ayar, "be-ses-2", "test 7/7")
        self.assertNotIn("kanit_bekliyor", [k["olay"] for k in olay.oku(self.ayar.durum_dizini)])
        r = islem.bitti(self.ayar, "ui-ajn-1b", "ölçüm: 12/12 görsel")
        self.assertEqual(r["ust"], [])
        kayit = [k["id"] for k in olay.oku(self.ayar.durum_dizini) if k["olay"] == "kanit_bekliyor"]
        self.assertEqual(kayit, ["ui-ajn-1"], "MOT-VRM-27: bekleyiş günlüğe düşer")
        h = self.harita()
        u = h.madde("ui-ajn-1")
        self.assertEqual((u.kutu, h.etkin(u), h.bitmis(u.id)), (" ", " ", False), "MOT-VRM-26: haritada ve sırada açık")
        islem.bitti(self.ayar, "ui-ajn-1", "test 3/3")
        m = self.harita().madde("ui-ajn-1")
        self.assertEqual((m.kutu, m.deger("kanit")), ("x", "test 3/3"))
        self.assertTrue(self.harita().bitmis("ui-ajn-1"))

    def test_kabullu_ust_son_cocuk_iptal_acik_kalir(self) -> None:
        self._kabul_ekle()
        islem.bitti(self.ayar, "be-ses-2", "test 7/7")
        islem.iptal(self.ayar, "ui-ajn-1b", "gerek yok")
        self.assertEqual(self.harita().madde("ui-ajn-1").kutu, " ")
        self.assertEqual(olay.oku(self.ayar.durum_dizini)[-1]["olay"], "kanit_bekliyor")

    def test_kisi_kapisi_ture_gore_bitti(self) -> None:
        """MOT-BAS-9: `kisi::` maddesi onaysız kapanmaz; `[ ]` da `[/]` da; el kişinin beyanıyla, karar onayla."""
        with self.assertRaisesRegex(YhHata, "kişi:: el"):
            islem.bitti(self.ayar, "be-ses-5", "test 3/3")
        self.assertEqual(self.harita().madde("be-ses-5").kutu, " ")
        self.assertEqual(olay.oku(self.ayar.durum_dizini)[-1]["olay"], "bitti_reddi")
        islem.bitti(self.ayar, "be-ses-5", "kişi: kabloyu taktım")
        self.assertEqual(self.harita().madde("be-ses-5").kutu, "x")
        yol = "alanlar/UI-UX/Ajanlar ekranı.md"
        satir = "- [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b"
        for tur in ("karar", "§8", "onay"):
            with self.subTest(tur=tur):
                self.not_yaz(yol, self.not_metni(yol).replace(satir, f"{satir}\n    - kisi:: {tur}"))
                for kanit in ("test 5/5", "kişi: oldu"):
                    with self.assertRaisesRegex(YhHata, f"kişi:: {tur} onaysız"):
                        islem.bitti(self.ayar, "ui-ajn-2b", kanit)
                self.not_yaz(yol, self.not_metni(yol).replace(f"\n    - kisi:: {tur}", ""))
        self.not_yaz(yol, self.not_metni(yol).replace(satir, f"{satir}\n    - kisi:: karar"))
        islem.basla(self.ayar, "ui-ajn-2b", zorla=True)
        with self.assertRaisesRegex(YhHata, "onaysız"):
            islem.bitti(self.ayar, "ui-ajn-2b", "test 5/5")
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "/")
        islem._alan(self.ayar, "ui-ajn-2b", "onay", "kişi K-0001 2026-11-27")
        islem.bitti(self.ayar, "ui-ajn-2b", "test 5/5")
        self.assertEqual(self.harita().madde("ui-ajn-2b").kutu, "x")

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_commit_kaniti_git_ile_dogrulanir(self) -> None:
        def git(*a: str) -> str:
            return subprocess.run(["git", "-C", str(self.kok), *a], capture_output=True, text=True,
                encoding="utf-8", errors="replace", check=True).stdout

        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "ilk")
        sha = _kisa_sha(git("rev-parse", "HEAD").strip())
        with self.assertRaisesRegex(YhHata, "commit bulunamadı"):
            islem.bitti(self.ayar, "be-ses-2", "commit 0badc0de1")
        r = islem.bitti(self.ayar, "be-ses-2", f"commit {sha}")
        self.assertIn("commit", r["tur"])

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_baska_depo_commit_kaniti(self) -> None:
        diger = self.kok.parent / "diger-depo"
        diger.mkdir()
        self.addCleanup(gecici_sil, diger)

        def git(*a: str) -> str:
            return subprocess.run(["git", "-C", str(diger), *a], capture_output=True, text=True,
                encoding="utf-8", errors="replace", check=True).stdout

        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "ilk")
        sha = _kisa_sha(git("rev-parse", "HEAD").strip())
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


class KisaShaTesti(unittest.TestCase):
    def test_hepsi_rakam_sha_kanit_sayilmaz_onek_uzar(self) -> None:
        tam = "1234567" + "a" + "0" * 32
        with self.assertRaisesRegex(YhHata, "kanıt tanınmadı"):
            denetle(f"commit {tam[:7]}", Path("."))
        self.assertEqual(_kisa_sha(tam), tam[:8])
        self.assertEqual(_kisa_sha("abc1234" + "0" * 33), "abc1234")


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
            (["ekle", "BE-SES", "kötü", "--oncelik", "yuksek", "--sade", "Kötü iş"], "P0 | P1 | P2 | P3"),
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


class DevamNotuTesti(KasaTesti):
    """MOT-BAS-7: dolu alan notuna eklenen madde `<ad> N.md` devam notuna gider; `ust::` bağı ağacı korur."""

    YOL = "alanlar/Backend-Çekirdek/Ses yolu.md"

    def doldur(self) -> None:
        metin = self.not_metni(self.YOL) + "\n"
        while len(metin.encode("utf-8")) <= islem.DEVAM_SINIRI:
            metin += "Dolgu satırı: alan notunu büyütür, madde değildir.\n"
        self.not_yaz(self.YOL, metin)
        self.assertLess(len(metin.encode("utf-8")), 8 * 1024)

    def test_alt_madde_devam_notuna_bagla_gider(self) -> None:
        from yolharitasi.dogrula import dogrula

        self.doldur()
        once = self.not_metni(self.YOL)
        k = islem.ekle(self.ayar, None, "taşan alt", ust="be-ses-2", alanlar={"kabul": "görünür"})
        self.assertEqual(k, "be-ses-2a")
        self.assertEqual(self.not_metni(self.YOL), once, "dolu not büyümez")
        devam = self.not_metni("alanlar/Backend-Çekirdek/Ses yolu 2.md")
        self.assertIn("kod: BE-SES", devam)
        self.assertIn("(2. parça)", devam)
        self.assertIn("  - ust:: be-ses-2\n  - kabul:: görünür", devam)
        self.assertEqual(islem.ekle(self.ayar, None, "ikinci", ust="be-ses-2"), "be-ses-2b")
        self.assertEqual(islem.ekle(self.ayar, "BE-SES", "torun", ust="be-ses-2a"), "be-ses-2a-1")
        h = self.harita()
        self.assertEqual([c.id for c in h.madde("be-ses-2").cocuklar], ["be-ses-2a", "be-ses-2b"])
        torun = h.madde("be-ses-2a-1")
        self.assertEqual(torun.alan.yol.name, "Ses yolu 2.md")
        self.assertEqual([a.id for a in h.atalar(torun)][:2], ["be-ses-2a", "be-ses-2"])
        self.assertFalse(h.madde("be-ses-2").yaprak)
        bulgular = [str(b) for b in dogrula(self.ayar, h) if "Ses yolu" in b.yer]
        self.assertEqual([b for b in bulgular if "devam" in b or "8 KB" in b or "numara" in b], [])
        islem.bitti(self.ayar, "be-ses-2a-1", "test 1/1")
        islem.bitti(self.ayar, "be-ses-2b", "test 1/1")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, " ", "kabullü 2a kanıt bekliyor")
        islem.bitti(self.ayar, "be-ses-2a", "test 1/1")
        self.assertEqual(self.harita().madde("be-ses-2").kutu, "x", "devam notundaki çocuklar bitince üst biter")

    def test_kirik_bag_uyarilir_dongu_baglanmaz(self) -> None:
        from yolharitasi.dogrula import dogrula

        self.not_yaz(
            "alanlar/Backend-Çekirdek/Ses yolu 2.md",
            '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: BE-SES\n---\n# Ses yolu (2. parça)\n\n'
            "- [ ] **8** yetim [id:: be-ses-8] ^be-ses-8\n  - ust:: be-ses-99\n"
            "- [ ] **9** döngü [id:: be-ses-9] ^be-ses-9\n  - ust:: be-ses-9a\n"
            "  - [ ] **9a** çocuk [id:: be-ses-9a] ^be-ses-9a\n",
        )
        h = self.harita()
        self.assertIsNone(h.madde("be-ses-8").ust)
        self.assertIsNone(h.madde("be-ses-9").ust, "döngü kurulmaz")
        uyarilar = [b.mesaj for b in dogrula(self.ayar, h) if "devam bağı" in b.mesaj]
        self.assertEqual(len(uyarilar), 2, uyarilar)
        self.assertTrue(any("be-ses-99 yok" in u for u in uyarilar))
        self.assertTrue(any("döngü" in u for u in uyarilar))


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
