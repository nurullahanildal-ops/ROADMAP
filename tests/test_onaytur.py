"""MOT-BAS-26c: yarım hatta kişi gereken bütün onaylar tek soru turunda; cevapsız onay kod kapısını kapalı tutar, öteki
kişisiz adımlar sürer; cevap gelince zincir kaldığı yerden sürer."""

import contextlib
import io
import sys
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bosluk, islem, kesif, kos, onaytur, sira, taban, yarim, zincir
from yolharitasi.bicim import BITMIS
from yolharitasi.cli import main
from yolharitasi.hata import YhHata

PY = sys.executable.replace("\\", "/")


def _cli(*arg: str) -> str:
    cikti = io.StringIO()
    with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(io.StringIO()):
        kod = main(list(arg))
    if kod != 0:
        raise AssertionError(f"yh {' '.join(arg)} → {kod}\n{cikti.getvalue()}")
    return cikti.getvalue()


class OnayTuruTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        (self.kok / "README.md").write_text(
            "# Örnek\n\nAjanların ne yaptığını tek ekranda gösteren bir yönetim paneli.\n", encoding="utf-8", newline="\n"
        )
        sayac = "open('sayac.txt', 'a').write('x')"
        with (self.kok / ".yolharitasi.toml").open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"\n[tarif]\nbuild = '''\"{PY}\" -c \"{sayac}\"'''\n")
        self.kurulum = yarim.kurulum_dugumu(self.ayar)

    def yh(self, *arg: str) -> str:
        return _cli("--kok", str(self.kok), *arg)

    def adim(self, asama: str):  # type: ignore[no-untyped-def]
        k = self.harita().madde(self.kurulum)
        return next(c for c in k.cocuklar if c.deger("asama") == asama)

    def tur(self):  # type: ignore[no-untyped-def]
        return self.adim(onaytur.ASAMA)

    def proje_yapragi(self):  # type: ignore[no-untyped-def]
        h = self.harita()
        return next(m for m in h.maddeler.values() if m.kod == "BE-SES-2")

    def taban_calisti(self) -> bool:
        return (self.kok / "sayac.txt").is_file()

    def ertele_iki(self) -> None:
        self.yh("yarim", "amac", "--sor", "--tur")
        self.yh("yarim", "taban", "--tur", "--uygula")

    def test_bilinmeyen_tur_sorusunda(self) -> None:
        """MOT-DVR-12a: amaç adımının yazdığı bilinmeyen kayda geçer ve tek onay turu sorusunda listelenir."""
        self.ertele_iki()
        self.assertTrue(any(m.startswith(zincir.TABAN_YOK) for _, m in zincir.bilinmeyenler(self.ayar)))
        self.yh("yarim", "tur", "--dugum", self.kurulum)
        soru = self.tur().deger("soru") or ""
        self.assertIn("Bilinmeyenler (cevap istemez): ", soru)
        self.assertIn(zincir.TABAN_YOK, soru)

    def onceki_adimlari_kapat(self) -> None:
        """Kişisiz hat adımlarını kanıtla kapatır (zincir onay turuna kadar yürüdü)."""
        kodlar = [k.lower() for k, _, _ in yarim.SIRA]
        for a in kodlar[: kodlar.index(onaytur.ASAMA)]:
            m = self.adim(a)
            if self.harita().etkin(m) not in BITMIS:
                islem.bitti(self.ayar, m.id, "dosya: .yolharitasi.toml")

    # --- erteleme: soru maddeye düşmez, zincir sürer

    def test_tur_adimi_kod_kapisindan_once(self) -> None:
        kodlar = [k for k, _, _ in yarim.SIRA]
        self.assertEqual(kodlar.index("MOT-BAS-26c") + 1, kodlar.index("MOT-BAS-2h"))
        self.assertIn(self.tur().id, self.adim("mot-bas-2h").bagimli)
        self.assertEqual(self.tur().deger("kabul"), f"Claude: yh yarim tur --dugum {self.kurulum}")

    def test_turlu_soru_zinciri_durdurmaz(self) -> None:
        self.yh("yarim", "amac", "--sor", "--tur")
        self.assertEqual(self.harita().madde(self.kurulum).kutu, " ", "kurulum [?] olmadı")
        self.assertEqual([k["konu"] for _, k in onaytur.bekleyenler(self.ayar)], ["amac"])
        self.assertEqual(self.tur().deger("bekleyen"), "1")
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), ["MOT-BAS-2b"])
        paket = kos.sonraki(self.ayar, baslat=False)
        self.assertTrue(paket.startswith(f"PAKET {self.adim('mot-bas-2a').kod}"), paket[:120])

    def test_tursuz_soru_zinciri_durdurur(self) -> None:
        """Karşılaştırma: --tur olmadan amaç sorusu kurulumu [?] yapar, hat adımlarının hepsi bekler."""
        self.yh("yarim", "amac", "--sor")
        self.assertEqual(self.harita().madde(self.kurulum).kutu, "?")
        paket = kos.sonraki(self.ayar, baslat=False)
        self.assertFalse(paket.startswith(f"PAKET {self.adim('mot-bas-2a').kod}"), paket[:120])

    def test_taban_onaysiz_calismaz(self) -> None:
        cikti = self.yh("yarim", "taban", "--tur", "--uygula")
        self.assertIn("ertelendi", cikti)
        self.assertFalse(self.taban_calisti())
        self.assertEqual([k["konu"] for _, k in onaytur.bekleyenler(self.ayar)], ["taban"])

    def test_taban_sorusu_yan_etkiyi_gosterir(self) -> None:
        self.yh("yarim", "taban", "--tur", "--uygula")
        self.assertNotIn("yan etki", onaytur.bekleyenler(self.ayar)[0][1]["soru"])
        with (self.kok / ".yolharitasi.toml").open("a", encoding="utf-8", newline="\n") as f:
            f.write("test = 'curl https://example.invalid/x'\n")
        self.yh("yarim", "taban", "--tur", "--uygula")
        sorular = [k["soru"] for _, k in onaytur.bekleyenler(self.ayar)]
        self.assertTrue(any("yan etki (onaydan önce bak): test · ağ" in s for s in sorular), sorular)
        self.assertFalse(self.taban_calisti())

    def test_kurulum_eksik_ozetlerde_kirik_sayilmaz(self) -> None:
        sonuc = {"test": {"ok": False, "eksik": "node_modules yok"}, "lint": {"ok": False}}
        with mock.patch.object(kesif, "_oku_json", return_value={"sonuc": sonuc}), mock.patch.object(
            kesif, "kod_haritasi", return_value={"moduller": {}}
        ):
            self.assertIn("önceden kırık: lint · kurulum eksik: test", kesif.etki(self.ayar, "a.py"))
        with mock.patch.object(taban, "oku", return_value={"sonuc": sonuc}):
            kanit = " ".join(k for a in bosluk.analiz(self.ayar).asamalar for k in a.kanit)
        self.assertIn("kırık 1 (lint), kurulum eksik 1 (test)", kanit)

    def test_cevapsiz_onay_kod_kapisini_kapali_tutar(self) -> None:
        h = self.harita()
        self.assertIsNone(sira.kod_kapisi(h, self.proje_yapragi()))
        self.ertele_iki()
        h = self.harita()
        self.assertIn("onay turu cevapsız", sira.kod_kapisi(h, self.proje_yapragi()) or "")
        self.assertIsNone(sira.kod_kapisi(h, self.adim("mot-bas-2d")), "hat adımı kapıya takılmaz")

    # --- tek tur

    def test_butun_onaylar_tek_soruda(self) -> None:
        self.ertele_iki()
        once = {m.id for m in self.harita().maddeler.values() if m.kutu == "?"}
        cikti = self.yh("yarim", "tur")
        self.assertIn("2 konu", cikti)
        h = self.harita()
        yeni = [m for m in h.maddeler.values() if m.kutu == "?" and m.id not in once]
        self.assertEqual([m.id for m in yeni], [self.tur().id], "kişiye tek soru")
        soru = str(self.tur().deger("soru"))
        self.assertIn("1. amaç", soru)
        self.assertIn("2. taban komutları", soru)
        self.assertIn("yönetim paneli", soru, "amaç önerisi soruda")
        self.assertIn("zaten kişide", self.yh("yarim", "tur"))

    def test_cevap_gelince_zincir_kaldigi_yerden_surer(self) -> None:
        self.ertele_iki()
        self.onceki_adimlari_kapat()
        self.yh("yarim", "tur")
        h = self.harita()
        self.assertIn(self.tur().kod, sira.bekleme_nedeni(h, self.adim("mot-bas-2h")) or "", "kod kapısı adımı bekler")
        self.assertIn("onay turu cevapsız", sira.bekleme_nedeni(h, self.proje_yapragi()) or "")
        cikti = self.yh("cevap", self.tur().kod, "hepsi")
        self.assertIn("onay turu kapandı", cikti)
        self.assertTrue(self.taban_calisti(), "taban onayla bir kez çalıştı")
        from yolharitasi.bilgi import kararlar

        amac = [k for k in kararlar(self.ayar) if k.konu == "amac"]
        self.assertEqual(len(amac), 1)
        self.assertIn("yönetim paneli", amac[0].cevap)
        self.assertEqual(self.tur().kutu, "x")
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), [])
        self.assertEqual(onaytur.bekleyenler(self.ayar), [])
        h = self.harita()
        self.assertIsNone(sira.kod_kapisi(h, self.proje_yapragi()))
        self.assertIsNone(sira.bekleme_nedeni(h, self.adim("mot-bas-2h")), "zincir kod kapısı adımından sürer")
        self.assertIn(self.adim("mot-bas-2h").kod, [m.kod for m in sira.sirala(h, otomatik=True)])
        # yeniden koşan amaç adımı artık sormaz
        self.assertIn("CEVAP", self.yh("yarim", "amac", "--sor", "--tur"))
        self.assertEqual(onaytur.bekleyenler(self.ayar), [])

    def test_kismi_cevap_kalani_yeniden_sorar(self) -> None:
        self.ertele_iki()
        self.yh("yarim", "tur")
        cikti = self.yh("cevap", self.tur().kod, "1: Ajan paneli")
        self.assertIn("1 kaldı", cikti)
        self.assertFalse(self.taban_calisti())
        self.assertEqual([k["konu"] for _, k in onaytur.bekleyenler(self.ayar)], ["taban"])
        self.assertIn("onay turu cevapsız", sira.kod_kapisi(self.harita(), self.proje_yapragi()) or "")
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), ["MOT-BAS-2c"], "amaç uygulandı, taban bekliyor")
        cikti = self.yh("yarim", "tur")
        self.assertIn("1 konu", cikti)
        self.assertIn("1. taban komutları", str(self.tur().deger("soru")))
        self.yh("cevap", self.tur().kod, "1: hayır")
        self.assertFalse(self.taban_calisti(), "hayır: taban çalışmaz")
        self.assertIsNone(sira.kod_kapisi(self.harita(), self.proje_yapragi()))

    def test_bekle_hicbirini_uygulamaz(self) -> None:
        self.ertele_iki()
        self.yh("yarim", "tur")
        self.yh("cevap", self.tur().kod, "bekle")
        self.assertEqual(self.tur().kutu, "?")
        self.assertEqual(len(onaytur.bekleyenler(self.ayar)), 2)
        self.assertIn("onay turu cevapsız", sira.kod_kapisi(self.harita(), self.proje_yapragi()) or "")

    def test_ayni_konu_tek_numarada(self) -> None:
        """Amaç adımı ve boşluktaki amaç sorusu kişiye bir kez sorulur, cevap ikisine de yazılır."""
        self.yh("yarim", "amac", "--sor", "--tur")
        self.yh("yarim", "bosluk", "--sor", "--tur")
        kayit = [k for _, k in onaytur.bekleyenler(self.ayar)]
        amac = [k for k in kayit if k["suz_konu"] == "amac"]
        self.assertEqual(len(amac), 2)
        beklenen = onaytur.konu_sayisi(onaytur.bekleyenler(self.ayar))
        self.assertLess(beklenen, len(onaytur.bekleyenler(self.ayar)), "birleşen konu var")
        self.assertEqual(self.tur().deger("bekleyen"), str(beklenen), "durma satırı: birleşen konu tek sayılır")
        self.yh("yarim", "tur")
        soru = str(self.tur().deger("soru"))
        self.assertEqual(soru.count(": Projenin amacı"), 1, soru)
        self.assertIn(f"Tek onay turu: {self.tur().deger('bekleyen')} konu.", soru, "durma satırı ile soru aynı sayı")
        self.assertIn(f"Tek onay turu: {len(kayit) - 1} konu", soru)
        self.yh("cevap", self.tur().kod, "hepsi; 1: Ajan yönetim paneli")
        from yolharitasi.bilgi import kararlar

        amac_k = [k for k in kararlar(self.ayar) if k.konu == "amac"]
        self.assertEqual({k.cevap for k in amac_k}, {"Ajan yönetim paneli"})
        self.assertEqual(len(amac_k), 2, "iki soru maddesine de karar")
        self.assertEqual(onaytur.bekleyenler(self.ayar), [])
        bosluk = [m for m in self.harita().maddeler.values() if m.baslik.startswith("Boşluk:")]
        self.assertTrue(bosluk)
        self.assertTrue(all(m.deger("kisi") is None and m.deger("karar") for m in bosluk), "kişi işareti düştü, karar yazıldı")

    def test_mimari_bulgular_turda(self) -> None:
        for g, metin in {
            "cekirdek/__init__.py": "",
            "cekirdek/ortak.py": "X = 1\n" * 900,
            "cekirdek/is.py": "from api import uc\nfrom cekirdek import ortak\n",
            "api/__init__.py": "",
            "api/uc.py": "from cekirdek import ortak\n",
            **{f"modul{i}.py": "x = 1\n" for i in range(5)},
        }.items():
            y = self.kok / g
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_text(metin, encoding="utf-8", newline="\n")
        self.yh("yarim", "bulgular", "--uygula", "--tur")
        from yolharitasi import bulgular

        h = self.harita()
        km = bulgular.karar_maddesi(h, self.kurulum)
        self.assertIsNotNone(km)
        self.assertNotEqual(km.kutu, "?", "bulgu sorusu da tura ertelendi")
        buyuk = bulgular.bekleyen(h, self.kurulum)
        self.assertTrue(buyuk)
        self.assertEqual([k["konu"] for _, k in onaytur.bekleyenler(self.ayar)], ["bulgular"])
        self.yh("yarim", "tur")
        self.assertIn("1. mimari bulgular", str(self.tur().deger("soru")))
        self.yh("cevap", self.tur().kod, "hepsi")
        h = self.harita()
        self.assertTrue(all(sira.onayli(h.madde(m.id)) for m in buyuk), "büyük bulgular onaylandı")
        self.assertEqual(h.madde(km.id).kutu, "x")
        self.assertEqual(zincir.onay_bekleyenler(self.ayar), [])

    def test_liste_degisince_yeniden_sorulur_tur_doner_degil(self) -> None:
        """MOT-BAS-60: bulgu listesi soru ile cevap arasında değişti: eski konu kapanır, güncel liste yeni konu olur;
        eskiden konu 'bekliyor' kalır, her cevapta aynı hata döner, tur hiç bitmezdi."""
        for g, metin in {
            "cekirdek/__init__.py": "",
            "cekirdek/ortak.py": "X = 1\n" * 900,
            "cekirdek/is.py": "from api import uc\nfrom cekirdek import ortak\n",
            "api/__init__.py": "",
            "api/uc.py": "from cekirdek import ortak\n",
            **{f"modul{i}.py": "x = 1\n" for i in range(5)},
        }.items():
            y = self.kok / g
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_text(metin, encoding="utf-8", newline="\n")
        from yolharitasi import bulgular

        self.yh("yarim", "bulgular", "--uygula", "--tur")
        self.yh("yarim", "tur")
        km = bulgular.karar_maddesi(self.harita(), self.kurulum)
        islem._alan(self.ayar, km.id, "imza", "bayat0000000")  # liste soru ile cevap arasında değişti
        cikti = self.yh("cevap", self.tur().kod, "hepsi")
        self.assertIn("yeniden soruluyor", cikti)
        bekleyen = onaytur.bekleyenler(self.ayar)
        self.assertEqual([k["konu"] for _, k in bekleyen], ["bulgular"], "güncel liste yeni konu")
        self.assertTrue(all(k["dugum"] for _, k in bekleyen), "yeni konu kuruluma bağlı")
        self.yh("yarim", "tur")
        self.yh("cevap", self.tur().kod, "hepsi")
        self.assertEqual(onaytur.bekleyenler(self.ayar), [], "ikinci cevapta biter")
        self.assertEqual(self.harita().madde(km.id).kutu, "x")

    def test_konu_yoksa_tur_kapanir(self) -> None:
        self.onceki_adimlari_kapat()
        cikti = self.yh("yarim", "tur")
        self.assertIn("bekleyen kişi onayı yok", cikti)
        self.assertEqual(self.tur().kutu, "x")


class AyristirTesti(unittest.TestCase):
    def test_hepsi(self) -> None:
        self.assertEqual(onaytur.ayristir("hepsi", 3), {1: "", 2: "", 3: ""})

    def test_hepsi_degisiklikle(self) -> None:
        self.assertEqual(onaytur.ayristir("hepsi; 2: hayır", 3), {1: "", 2: "hayır", 3: ""})

    def test_yalniz_bazilari(self) -> None:
        self.assertEqual(onaytur.ayristir("1: Oyun motoru; 3: hiçbiri", 3), {1: "Oyun motoru", 3: "hiçbiri"})

    def test_anlasilmaz_ve_aralik_disi(self) -> None:
        with self.assertRaises(YhHata):
            onaytur.ayristir("belki", 2)
        with self.assertRaises(YhHata):
            onaytur.ayristir("5: x", 2)


class NumaralaTesti(unittest.TestCase):
    def test_fikir_kategori_birlesmez(self) -> None:
        """suz_konu "fikir" kategori: iki fikir sorusu ayrı numara alır; gerçek aynı konu tek numarada kalır."""
        sira = [
            ("a1", {"suz_konu": "fikir"}),
            ("a2", {"suz_konu": "fikir"}),
            ("a3", {"suz_konu": "amac"}),
            ("a4", {"suz_konu": "amac"}),
        ]
        self.assertEqual(onaytur.numarala(sira), [1, 2, 3, 3])


if __name__ == "__main__":
    unittest.main()
