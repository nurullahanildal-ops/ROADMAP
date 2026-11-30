"""MOT-BAS-26d: yarım hatta sorgu kendiliğinden. Mimari bulgulardan sonra tara, paket, bulgu, uygula zincir adımıdır; kişi
`/yh-sorgula` yazmaz. Anlam bulguları tek onay turuna girer; açık KRİTİK sorgu bulgusu varken kod kapısı kapalı."""

import contextlib
import io
import json
import shlex
import unittest

from tests.ornek import KasaTesti
from yolharitasi import islem, olay, onaytur, sira, sorgu, yarim, zincir
from yolharitasi.bicim import BITMIS
from yolharitasi.cli import main

SORGU_ADIMLARI = ["MOT-SRG-1b", "MOT-SRG-1c", "MOT-BAS-26d", "MOT-SRG-1e"]


def _cli(*arg: str) -> str:
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(io.StringIO()):
        kod = main(list(arg))
    if kod != 0:
        raise AssertionError(f"yh {' '.join(arg)} → {kod}\n{cikti.getvalue()}")
    return cikti.getvalue()


class SorguZinciriTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        (self.kok / "README.md").write_text(
            "# Örnek\n\nAjanların ne yaptığını tek ekranda gösteren bir yönetim paneli.\n", encoding="utf-8", newline="\n"
        )
        olay.yaz(self.ayar.durum_dizini, "yarim_agac", dal=1, yeni_alan=0, madde=0, karar=0)  # ağaç dökülmüş say
        self.kurulum = yarim.kurulum_dugumu(self.ayar)

    def yh(self, *arg: str) -> str:
        return _cli("--kok", str(self.kok), *arg)

    def adim(self, asama: str):  # type: ignore[no-untyped-def]
        k = self.harita().madde(self.kurulum)
        return next(c for c in k.cocuklar if c.deger("asama") == asama.lower())

    def proje_yapragi(self):  # type: ignore[no-untyped-def]
        return next(m for m in self.harita().maddeler.values() if m.kod == "BE-SES-2")

    def adim_komutu(self, kod: str) -> None:
        """kos alt ajanı gibi: hat maddesinin kabulündeki `Claude: <komut>` çalışır (kişi komut yazmaz)."""
        kabul = str(self.adim(kod).deger("kabul"))
        self.assertTrue(kabul.startswith("Claude: yh "), kabul)
        self.yh(*shlex.split(kabul.removeprefix("Claude: yh ")))

    def ajan_ciktisi(self, *bulgu: dict[str, str]) -> None:
        (self.ayar.durum_dizini / sorgu.AJAN_DOSYA).write_text(json.dumps(list(bulgu), ensure_ascii=False), encoding="utf-8")

    def zincir_sorgu(self, *bulgu: dict[str, str]) -> None:
        for kod in SORGU_ADIMLARI:
            if kod == "MOT-BAS-26d":
                self.ajan_ciktisi(*bulgu)
            self.adim_komutu(kod)

    KRITIK = {
        "mercek": "amac",
        "onem": "KRİTİK",
        "ozet": "Amaç panel ama kod CLI",
        "kanit": "README.md:3",
        "oneri": "Amacı düzelt",
    }
    ORTA = {"mercek": "varsayim", "onem": "ORTA", "ozet": "Tek kullanıcı varsayımı", "kanit": "README.md:1", "oneri": "Dene"}

    # --- sıra ve hat maddeleri

    def test_sorgu_adimlari_mimariden_sonra_bosluktan_once(self) -> None:
        kodlar = [k for k, _, _ in yarim.SIRA]
        i = kodlar.index("MOT-BAS-10d")
        self.assertEqual(kodlar[i + 1 : i + 5], SORGU_ADIMLARI)
        # araç denetimi (26e) sorgudan hemen sonra; güvenlik taraması (38c) ondan sonra, boşluktan önce
        self.assertEqual(kodlar[i + 5 : i + 8], ["MOT-BAS-26e", "MOT-BAS-38c", "MOT-BAS-2e"])
        self.assertEqual(list(zincir.SORGU.values()), SORGU_ADIMLARI)
        for onceki, kod in zip(["MOT-BAS-10d", *SORGU_ADIMLARI], [*SORGU_ADIMLARI, "MOT-BAS-26e"], strict=True):
            self.assertIn(self.adim(onceki).id, self.adim(kod).bagimli, f"{kod} {onceki}'ye bağlı")
        self.assertEqual(self.adim("MOT-SRG-1e").deger("kabul"), f"Claude: yh sorgula uygula --tur --dugum {self.kurulum}")

    # --- kendiliğinden kayıt

    def test_yh_sorgula_yazilmadan_sorgu_kaydi_olusur(self) -> None:
        self.assertFalse((self.ayar.durum_dizini / "sorgu.json").exists())
        self.zincir_sorgu(self.ORTA)
        veri = sorgu.oku(self.ayar)
        self.assertIn("motor", veri, "motor taraması kayıtta")
        self.assertIn("yarim", veri, "yarım proje modu kayıtta")
        self.assertIn("ORTA", [b["onem"] for b in veri["bulgular"] if b.get("mercek") == "varsayim"], "ajan bulgusu kayıtta")
        self.assertTrue((self.ayar.durum_dizini / sorgu.PAKET_DOSYA).is_file(), "paket istemi dosyada")
        adimlar = zincir.oku(self.ayar)["adimlar"]
        for kod in SORGU_ADIMLARI:
            self.assertIn(kod, adimlar, f"{kod} zincir kaydında")
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), ["MOT-SRG-1e"])

    def test_bulgu_adimi_ajan_ciktisiz_yonlendirir(self) -> None:
        self.adim_komutu("MOT-SRG-1c")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(cikti):
            kod = main(["--kok", str(self.kok), "sorgula", "bulgu", "--tur"])
        self.assertNotEqual(kod, 0)
        self.assertIn(sorgu.AJAN_DOSYA, cikti.getvalue())

    # --- anlam bulguları tek onay turunda

    def test_anlam_bulgulari_tek_onay_turuna_girer(self) -> None:
        once = {m.id for m in self.harita().maddeler.values() if m.kutu == "?"}
        self.zincir_sorgu(self.KRITIK)
        sorgu_k = [k for _, k in onaytur.bekleyenler(self.ayar) if k["konu"] == "sorgu"]
        n = len(sorgu_k)
        self.assertTrue(1 <= n <= 5, n)  # en çok 5 anlam sorusu (motor + yarım + ajan bulguları)
        self.assertIn("Amaç panel ama kod CLI", sorgu_k[0]["soru"], "KRİTİK en üstte (Etki × Belirsizlik)")
        self.assertEqual([m.id for m in self.harita().maddeler.values() if m.kutu == "?" and m.id not in once], [])
        self.assertEqual(self.adim(onaytur.ASAMA).deger("bekleyen"), str(n))
        cikti = self.yh("yarim", "tur")
        self.assertIn(f"{n} konu (sorgu bulguları)", cikti)
        soru = str(self.adim(onaytur.ASAMA).deger("soru"))
        self.assertIn("1. sorgu bulguları: S-", soru)
        self.assertIn("öneri: Amacı düzelt", soru)
        self.yh("cevap", self.adim(onaytur.ASAMA).kod, "hepsi; 1: hayır")
        bul = [b for b in sorgu.oku(self.ayar)["bulgular"] if b.get("mercek") == "amac"]
        self.assertEqual([b["durum"] for b in bul], ["karar"])
        from yolharitasi.bilgi import kararlar

        kritik_k = [k for k in kararlar(self.ayar) if k.konu == "sorgu" and "Amaç panel" in k.soru]
        self.assertEqual([k.cevap for k in kritik_k], ["koru"], "hayır koru sayılır")
        self.assertEqual(len([k for k in kararlar(self.ayar) if k.konu == "sorgu"]), n, "her soru bir karar")
        self.assertEqual(onaytur.bekleyenler(self.ayar), [])
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), [])
        self.assertEqual(sorgu.kritik_acik(self.ayar), [])

    # --- KRİTİK kod kapısı

    def test_acik_kritik_kod_kapisini_kapali_tutar(self) -> None:
        self.assertIsNone(sira.kod_kapisi(self.harita(), self.proje_yapragi()))
        for kod in SORGU_ADIMLARI[:3]:
            if kod == "MOT-BAS-26d":
                self.ajan_ciktisi(self.KRITIK)
            self.adim_komutu(kod)
        h = self.harita()
        self.assertIn("KRİTİK", sira.kod_kapisi(h, self.proje_yapragi()) or "")
        self.assertIsNone(sira.kod_kapisi(h, self.adim("MOT-SRG-1e")), "hat adımı kapıya takılmaz")
        self.adim_komutu("MOT-SRG-1e")
        kodlar = [k.lower() for k, _, _ in yarim.SIRA]
        for a in kodlar[: kodlar.index(onaytur.ASAMA)]:
            m = self.adim(a)
            if self.harita().etkin(m) not in BITMIS:
                islem.bitti(self.ayar, m.id, "dosya: .yolharitasi.toml")
        self.yh("yarim", "tur")
        self.yh("cevap", self.adim(onaytur.ASAMA).kod, "hepsi")
        self.assertIsNone(sira.kod_kapisi(self.harita(), self.proje_yapragi()), "KRİTİK cevaplanınca kapı açılır")


class HatsizKritikTesti(KasaTesti):
    def test_kritik_yalniz_yarim_hatta_kapi(self) -> None:
        """Yarım hat yoksa KRİTİK kod kapısına değil kos DUR'a gider (MOT-SRG-1f); sıralama değişmez."""
        sorgu.yaz(self.ayar, {"bulgular": [{"gecis": "A", "onem": "KRİTİK", "ozet": "x", "kanit": "README.md:1"}]})
        h = self.harita()
        m = next(x for x in h.maddeler.values() if x.kod == "BE-SES-2")
        self.assertEqual(sira.yarim_kritik(h), "")
        self.assertIsNone(sira.kod_kapisi(h, m))


if __name__ == "__main__":
    unittest.main()
