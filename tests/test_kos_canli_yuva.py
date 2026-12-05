"""MOT-HRT-48a: yuva adım halkası; CANLI.md yuva başına bölüm; tek madde kipi eskisi gibi."""

from __future__ import annotations

import os
import shutil
import time
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import esdongu, islem, kos, yuva


class YuvaAdimHalkasiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        kimlikler = [islem.ekle(self.ayar, "BE-YUV", f"İş {i}") for i in range(2)]
        h = self.harita()
        self.m = [h.madde(k) for k in kimlikler]
        self.a = self.ayar

    def ac(self, k: int, model: str = "sonnet") -> None:
        yuva.ac(self.a, k, self.m[k - 1], model, "medium", "iş ağacı", lambda: 100.0)

    def notu(self) -> str:
        return kos.adim_notu_yolu(self.a).read_text(encoding="utf-8")

    def test_halka_son_sekiz_adimi_tutar(self) -> None:
        self.ac(1)
        for i in range(11):
            yuva.arac(self.a, 1, "Bash", f"adım {i}", lambda i=i: 200.0 + i)
        x = yuva.liste(self.a)[0]
        self.assertEqual(x["adim"], 11)
        self.assertEqual(len(x["adimlar"]), 8)
        self.assertEqual(x["adimlar"][0], {"saat": 203.0, "arac": "Bash", "ayrinti": "adım 3"})
        self.assertEqual(x["adimlar"][-1]["ayrinti"], "adım 10")

    def test_ayni_madde_halkayi_korur_yeni_madde_sifirlar(self) -> None:
        self.ac(1)
        yuva.arac(self.a, 1, "Read")
        self.ac(1)
        self.assertEqual(len(yuva.liste(self.a)[0]["adimlar"]), 1)
        yuva.ac(self.a, 1, self.m[1], "sonnet", "medium", "iş ağacı")
        self.assertEqual(yuva.liste(self.a)[0]["adimlar"], [])

    def test_not_yuva_basina_bolum(self) -> None:
        self.ac(2, "opus")
        self.ac(1)
        yuva.arac(self.a, 1, "Read", "bir.py")
        yuva.arac(self.a, 2, "Bash", "testler")
        n = self.notu()
        bir, iki = f"## Yuva 1: {self.m[0].kod} · sonnet", f"## Yuva 2: {self.m[1].kod} · opus"
        self.assertEqual(n.splitlines()[0], f"# Şimdi yürüyen: {self.m[0].kod} · {self.m[1].kod}")
        self.assertLess(n.index(bir), n.index("**Read** · bir.py"))
        self.assertLess(n.index("**Read** · bir.py"), n.index(iki))
        self.assertLess(n.index(iki), n.index("**Bash** · testler"))

    def test_yeni_paket_oteki_yuvanin_adimlarini_silmez(self) -> None:
        self.ac(1)
        yuva.arac(self.a, 1, "Read", "bir.py")
        kos.canli_madde(self.a, self.m[1], "sonnet", "medium", "alt ajan")
        self.assertIn("**Read** · bir.py", self.notu())

    def test_kapanan_yuva_bolumu_gider_sonuncusu_son_yuruyen_olur(self) -> None:
        self.ac(1)
        self.ac(2)
        yuva.arac(self.a, 2, "Bash", "testler")
        yuva.kapat(self.a, 1)
        self.assertNotIn("## Yuva 1:", self.notu())
        self.assertIn("## Yuva 2:", self.notu())
        yuva.kapat(self.a, 2)
        n = self.notu()
        self.assertRegex(n.splitlines()[0], rf"^# Son yürüyen: {self.m[1].kod} — bitti \d\d:\d\d:\d\d \(yuva boşaldı\)$")
        self.assertIn("**Bash** · testler", n)
        kos.canli_bitir(self.a, "DUR plan bitti")
        self.assertIn("(DUR plan bitti)", self.notu().splitlines()[0])

    def test_tek_madde_kipi_eskisi_gibi(self) -> None:
        kos.canli_madde(self.a, self.m[0], "sonnet", "medium", "alt ajan")
        kos.canli_arac(self.a, "Bash", ayrinti="testler")
        n = self.notu()
        self.assertIn("## Adımlar", n)
        self.assertNotIn("## Yuva", n)
        self.assertNotIn("adimlar", kos.canli_oku(self.a)["madde"])

    def test_surucu_kaydi_yoksa_asama_yazilmaz(self) -> None:
        yuva.asama_yaz(self.a, "secim")
        yuva.tam_takim_yaz(self.a, {"baslangic": 1.0, "sha": "abc"})
        self.assertFalse(kos.canli_yolu(self.a).exists())

    def test_surucu_asamasi_yazilir_ve_kalkar(self) -> None:
        kos.canli_surucu(self.a, os.getpid(), lambda: 100.0)
        with yuva.asama(self.a, "secim", lambda: 100.0):
            self.assertEqual(
                kos.canli_oku(self.a)["asama"], {"ad": "secim", "metin": "sıradaki seçiliyor", "baslangic": 100.0}
            )
            self.assertIn("sıradaki seçiliyor 3 dk", kos.canli_metni(self.a, lambda: 280.0))
        self.assertNotIn("asama", kos.canli_oku(self.a))
        self.assertIn("madde arası", kos.canli_metni(self.a, lambda: 280.0))

    def test_secim_yalniz_surucu_surecinde(self) -> None:
        gorulen: list[object] = []

        def sahte(*_a: object) -> str:
            gorulen.append(kos.canli_oku(self.a).get("asama"))
            return "DUR deneme"

        with mock.patch.object(kos, "_sonraki", sahte):
            kos.canli_surucu(self.a, os.getpid() + 1)
            kos.sonraki(self.a)
            kos.canli_surucu(self.a, os.getpid())
            kos.sonraki(self.a)
        self.assertIsNone(gorulen[0])
        self.assertEqual(gorulen[1]["ad"], "secim")  # type: ignore[index]
        self.assertNotIn("asama", kos.canli_oku(self.a))

    def test_limit_bekleme_asamasi(self) -> None:
        kos.canli_surucu(self.a, os.getpid(), lambda: 100.0)
        gorulen: list[dict[str, object]] = []
        with mock.patch.object(kos, "hesap_dizinleri", lambda _a: ([], [])), mock.patch.object(kos, "_devir_karti"):
            kos._limit_bekle(
                self.a, ("five_hour", 5000.0), lambda _s: gorulen.append(kos.canli_oku(self.a)["asama"]), lambda: 100.0
            )
        saat = time.strftime("%H:%M", time.localtime(5000.0))
        self.assertEqual(gorulen[0]["metin"], f"limit bekleniyor {saat}")
        self.assertEqual(gorulen[0]["bitis"], 5000.0)
        self.assertNotIn("asama", kos.canli_oku(self.a))

    def test_tam_test_canli_kayitta(self) -> None:
        kos.canli_surucu(self.a, os.getpid(), lambda: 100.0)
        yuva.tam_takim_yaz(self.a, {"baslangic": 100.0, "sha": "abc", "hedef": "x"})
        self.assertEqual(kos.canli_oku(self.a)["tam_takim"], {"baslangic": 100.0, "sha": "abc"})
        self.assertIn("tam test koşuyor 3 dk", kos.canli_metni(self.a, lambda: 280.0))
        yuva.tam_takim_yaz(self.a, None)
        self.assertNotIn("tam_takim", kos.canli_oku(self.a))

    def test_yuva_asamasi_satir_ve_notta_kapaninca_gider(self) -> None:
        self.ac(1)
        yuva.arac(self.a, 1, "Bash", "testler")
        yuva.asama_yaz(self.a, "birlestirme", lambda: 100.0, k=1)
        self.assertTrue(yuva.satirlar(self.a, lambda: 220.0)[0].endswith("birleştiriyor 2 dk"))
        self.assertIn("Sürücü: birleştiriyor", self.notu())
        yuva.kapat(self.a, 1)
        self.assertNotIn("yuvalar", kos.canli_oku(self.a))


class UstYenidenAcTesti(KasaTesti):
    """MOT-HRT-53: birleşemeyen iş yeniden açılınca kendiliğinden kapanan üstler de açılır."""

    def test_yeniden_acilan_alt_madde_ustleri_acar(self) -> None:
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-UST", "Üst", "BE")
        dede = islem.ekle(self.ayar, "BE-UST", "Dede")
        ust = islem.ekle(self.ayar, "BE-UST", "Üst iş", ust=dede)
        alt = islem.ekle(self.ayar, "BE-UST", "Alt iş", ust=ust)
        islem.basla(self.ayar, alt)
        islem.bitti(self.ayar, alt, "test 1/1")
        self.assertEqual([self.harita().madde(k).kutu for k in (dede, ust, alt)], ["x", "x", "x"])
        esdongu._bosalt(self.ayar, alt)
        self.assertEqual([self.harita().madde(k).kutu for k in (dede, ust, alt)], [" ", " ", " "])


if __name__ == "__main__":
    unittest.main()
