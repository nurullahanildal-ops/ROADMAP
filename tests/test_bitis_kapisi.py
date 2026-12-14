"""P20 bitmiş iş kapısı: `yh bitti` öncesi test, test izi, CHANGELOG ve büyük iş araştırma denetimi (sahte git deposu)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import bitis_kapisi, islem, olay
from yolharitasi.ayar import Ayar
from yolharitasi.hata import YhHata

KANIT_TESTLI = "test 5/5 · Ran 5 tests in 1.2s · OK"
CHANGELOG = "# Değişiklikler\n\n## [Yayımlanmamış]\n\n### Eklendi\n\n- eski satır\n\n## [0.1.0]\n\n- ilk\n"


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class KapiTabani(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        k = self.kok
        (k / "motor").mkdir()
        (k / "motor" / "a.py").write_text("x = 1\n", encoding="utf-8")
        (k / "tests").mkdir()
        (k / "tests" / "test_a.py").write_text("# test\n", encoding="utf-8")
        (k / "docs").mkdir()
        (k / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8", newline="\n")
        (k / ".gitignore").write_text("yol-haritasi/_durum/\n", encoding="utf-8")
        g(k, "init", "-q", "-b", "main")
        g(k, "config", "user.email", "t@t")
        g(k, "config", "user.name", "t")
        g(k, "add", ".")
        g(k, "commit", "-qm", "taban")
        self.a = self.ayar
        self.kimlik = islem.ekle(self.a, "BE-SES", "Kapı işi")
        self.m = self.harita().madde(self.kimlik)

    def yaz(self, goreli: str, metin: str = "y = 2\n") -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def degisiklik_notu(self) -> None:
        self.yaz("CHANGELOG.md", CHANGELOG.replace("- eski satır\n", "- eski satır\n- yeni davranış\n"))

    def eksik(self, kanit: str = KANIT_TESTLI, m: object = None) -> list[str]:
        return bitis_kapisi.denetle(self.a, m or self.m, kanit, kok=self.kok)  # type: ignore[arg-type]


class DenetimTesti(KapiTabani):
    def test_tam_is_eksiksiz(self) -> None:
        self.yaz("motor/a.py")
        self.yaz("tests/test_a.py", "# yeni test\n")
        self.degisiklik_notu()
        self.assertEqual(self.eksik(), [])

    def test_motor_degisti_test_degismedi(self) -> None:
        self.yaz("motor/a.py")
        self.degisiklik_notu()
        e = self.eksik()
        self.assertEqual(len(e), 1, e)
        self.assertIn("motor/ değişti ama tests/ değişmedi", e[0])

    def test_yeni_motor_dosyasi_izlenmeyen_de_sayilir(self) -> None:
        self.yaz("motor/yeni.py")
        self.degisiklik_notu()
        self.assertIn("tests/ değişmedi", " ".join(self.eksik()))

    def test_kanitta_test_izi_yok(self) -> None:
        self.yaz("motor/a.py")
        self.yaz("tests/test_a.py", "# yeni\n")
        self.degisiklik_notu()
        for kanit in ("test 5/5", "dosya: motor/a.py", "Ran 5 tests in 1s · FAILED (failures=1) · OK değil"):
            with self.subTest(kanit=kanit):
                e = self.eksik(kanit)
                self.assertEqual(len(e), 1, e)
                self.assertIn("kanıtta test izi yok", e[0])

    def test_test_izi_bicimleri(self) -> None:
        for kanit in ("Ran 4419 tests in 439.2s (4 süreç) OK (skipped=21)", "py -m tests.paralel: OK",
                      "unittest OK", "test 3/3 · unittest discover OK"):
            with self.subTest(kanit=kanit):
                self.assertTrue(bitis_kapisi.test_izi(kanit))
        self.assertFalse(bitis_kapisi.test_izi("test 3/3"))

    def test_yalniz_test_degisti_test_izi_ister(self) -> None:
        self.yaz("tests/test_a.py", "# yeni\n")
        self.assertEqual(self.eksik(), [], "motor değişmedi: CHANGELOG ve test dizini şartı yok")
        self.assertIn("kanıtta test izi yok", " ".join(self.eksik("dosya: tests/test_a.py")))

    def test_degisiklik_notu_degismedi(self) -> None:
        self.yaz("motor/a.py")
        self.yaz("tests/test_a.py", "# yeni\n")
        e = self.eksik()
        self.assertEqual(len(e), 1, e)
        self.assertIn("CHANGELOG.md [Yayımlanmamış] bölümü değişmedi", e[0])

    def test_degisiklik_notu_baska_bolumde_sayilmaz(self) -> None:
        self.yaz("motor/a.py")
        self.yaz("tests/test_a.py", "# yeni\n")
        self.yaz("CHANGELOG.md", CHANGELOG.replace("- ilk\n", "- ilk\n- geçmişe eklenen\n"))
        self.assertIn("bölümü değişmedi", " ".join(self.eksik()))

    def test_belge_degisikligi_serbest(self) -> None:
        self.yaz("docs/not.md", "# not\n")
        self.assertEqual(self.eksik("dosya: docs/not.md"), [])

    def test_dalin_commitleri_sayilir(self) -> None:
        """Ağaç temiz ama dal ana dala göre motor/ değiştirmiş: commit'li iş de denetlenir."""
        g(self.kok, "switch", "-qc", "yh/is/BE-SES-9")
        self.yaz("motor/a.py")
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-qm", "is")
        self.assertEqual(g(self.kok, "status", "--porcelain", "--", "motor", "tests", "CHANGELOG.md"), "")
        e = " ".join(self.eksik())
        self.assertIn("tests/ değişmedi", e)
        self.assertIn("bölümü değişmedi", e)

    def test_dalda_degisiklik_notu_commitli(self) -> None:
        g(self.kok, "switch", "-qc", "yh/is/BE-SES-9")
        self.yaz("motor/a.py")
        self.yaz("tests/test_a.py", "# yeni\n")
        self.degisiklik_notu()
        g(self.kok, "add", ".")
        g(self.kok, "commit", "-qm", "is")
        self.assertEqual(self.eksik(), [])

    def test_git_okunamazsa_denetlenemedi(self) -> None:
        bos = self._gecici / "git yok"
        bos.mkdir()
        e = bitis_kapisi.denetle(self.a, self.m, KANIT_TESTLI, kok=bos)
        self.assertEqual(len(e), 1, e)
        self.assertTrue(e[0].startswith("denetlenemedi"), e)

    def test_buyuk_is_arastirma_ister(self) -> None:
        kimlik = islem.ekle(self.a, "BE-SES", "Büyük iş", alanlar={"boyut": "L"})
        m = self.harita().madde(kimlik)
        e = self.eksik("dosya: x", m)
        self.assertEqual(len(e), 1, e)
        self.assertIn(f"arastirma:: alanı ya da hafıza dizininde {m.kod} anan not yok", e[0])

    def test_buyuk_is_arastirma_alani_yeter(self) -> None:
        kimlik = islem.ekle(
            self.a, "BE-SES", "Büyük iş", alanlar={"boyut": "L", "arastirma": "docs/arastirma.md: üç benzer araç kıyaslandı"}
        )
        self.assertEqual(self.eksik("dosya: x", self.harita().madde(kimlik)), [])

    def test_buyuk_is_hafiza_notu_yeter(self) -> None:
        kimlik = islem.ekle(self.a, "BE-SES", "Büyük iş", alanlar={"boyut": "L"})
        m = self.harita().madde(kimlik)
        hafiza = self.kok / "yol-haritasi" / "hafiza"
        hafiza.mkdir(parents=True)
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n', encoding="utf-8")
        a = self.ayar
        (hafiza / "Başka.md").write_text(f"# başka\n{m.kod}X değil\n", encoding="utf-8")
        self.assertIn("anan not yok", " ".join(bitis_kapisi.denetle(a, m, "dosya: x", kok=self.kok)))
        (hafiza / "Ders.md").write_text(f"# ders\nkaynak: {m.kod} araştırması\n", encoding="utf-8")
        self.assertEqual(bitis_kapisi.denetle(a, m, "dosya: x", kok=self.kok), [])

    def test_kucuk_is_arastirma_istemez(self) -> None:
        self.assertEqual(self.eksik("dosya: x"), [])


class KipTesti(KapiTabani):
    def kip(self, deger: str | None) -> Ayar:
        a = self.ayar
        if deger is not None:
            a.ham.setdefault("kos", {})["bitis_kapisi"] = deger
        return a

    def olaylar(self, ad: str) -> list[dict]:  # type: ignore[type-arg]
        return [x for x in olay.oku(self.a.durum_dizini) if x.get("olay") == ad]

    def testsiz_kod(self) -> None:
        self.yaz("motor/a.py")
        self.degisiklik_notu()

    def test_sert_kipte_testsiz_kod_kapanmaz(self) -> None:
        self.testsiz_kod()
        with self.assertRaises(YhHata) as c:
            islem.bitti(self.kip("sert"), self.kimlik, KANIT_TESTLI)
        mesaj = str(c.exception)
        self.assertIn("bitmiş iş kapısı 1 eksik buldu", mesaj)
        self.assertIn("1. motor/ değişti ama tests/ değişmedi", mesaj)
        self.assertEqual(self.harita().madde(self.kimlik).kutu, " ", "madde açık kalır")
        ret = self.olaylar("bitti_reddi")
        self.assertEqual([r["id"] for r in ret], [self.kimlik])
        self.assertFalse(self.olaylar("bitti"))

    def test_sert_kipte_eksiksiz_is_kapanir(self) -> None:
        self.yaz("motor/a.py")
        self.yaz("tests/test_a.py", "# yeni\n")
        self.degisiklik_notu()
        islem.bitti(self.kip("sert"), self.kimlik, KANIT_TESTLI)
        self.assertEqual(self.harita().madde(self.kimlik).kutu, "x")
        self.assertFalse(self.olaylar("bitis_eksik"))

    def test_uyari_kipte_kapanir_ve_bitis_eksik_yazilir(self) -> None:
        self.testsiz_kod()
        r = islem.bitti(self.kip("uyari"), self.kimlik, KANIT_TESTLI)
        self.assertEqual(self.harita().madde(self.kimlik).kutu, "x")
        e = self.olaylar("bitis_eksik")
        self.assertEqual(len(e), 1)
        self.assertEqual(e[0]["id"], self.kimlik)
        self.assertEqual(e[0]["sayi"], 1)
        self.assertIn("tests/ değişmedi", e[0]["eksik"][0])
        self.assertTrue(any(u.startswith("bitmiş iş kapısı: motor/") for u in r["uyari"]), r)

    def test_ayarsiz_uyari_kipi(self) -> None:
        self.assertEqual(bitis_kapisi.kip(self.kip(None)), "uyari")
        self.testsiz_kod()
        islem.bitti(self.kip(None), self.kimlik, KANIT_TESTLI)
        self.assertEqual(self.harita().madde(self.kimlik).kutu, "x")
        self.assertEqual(len(self.olaylar("bitis_eksik")), 1)

    def test_kapali_kipte_denetim_yok(self) -> None:
        self.testsiz_kod()
        from unittest import mock

        with mock.patch.object(bitis_kapisi, "denetle", side_effect=AssertionError("kapalı kipte denetim koşmaz")):
            islem.bitti(self.kip("kapali"), self.kimlik, KANIT_TESTLI)
        self.assertEqual(self.harita().madde(self.kimlik).kutu, "x")
        self.assertFalse(self.olaylar("bitis_eksik"))

    def test_eksiksiz_iste_olay_yok(self) -> None:
        self.yaz("docs/not.md", "# not\n")
        r = islem.bitti(self.kip(None), self.kimlik, "test 1/1")
        self.assertFalse(self.olaylar("bitis_eksik"))
        self.assertFalse([u for u in r.get("uyari", []) if u.startswith("bitmiş iş kapısı")])

    def test_gecersiz_kip_reddedilir(self) -> None:
        with self.assertRaises(YhHata) as c:
            islem.bitti(self.kip("acik"), self.kimlik, KANIT_TESTLI)
        self.assertIn("bitis_kapisi geçersiz", str(c.exception))
        self.assertEqual(self.harita().madde(self.kimlik).kutu, " ")

