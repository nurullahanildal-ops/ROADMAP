"""P12: hafıza satır etiketi — `[soylendi]` / `[tahmin]`, kural okuyucular yalnız `[soylendi]` görür, `yh hafiza onayla`
(yalnız etkileşimli, işçide red), tek seferlik ve geri alınabilir geçiş."""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bilgi, cli, hafiza, hazirla, katman
from yolharitasi.hata import YhHata

ESKI_DERS = """# Eski ders

- Tarih: 2026-11-01

## Belirti
motor/eski_modul.py takılıyor

## Çözüm
kilidi kaldır

```
kod satırı etiketlenmez
```
"""


class HafizaTaban(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        t = self.kok / ".yolharitasi.toml"
        if "hafiza =" not in t.read_text(encoding="utf-8"):
            t.write_text(t.read_text(encoding="utf-8") + '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n',
                         encoding="utf-8", newline="\n")
        self.dizin = hafiza.dizin(self.ayar)
        self.dizin.mkdir(parents=True, exist_ok=True)

    def onayla(self, ref: str, cevap: str = "evet", etkilesimli: bool = True) -> str:
        return hafiza.onayla(self.ayar, ref, sor=lambda _: cevap, etkilesimli=lambda: etkilesimli)


class KuralOkuyucu(HafizaTaban):
    def test_tahmin_kural_okuyucuda_gorunmez_onaylanan_gorunur(self) -> None:
        yol = bilgi.ders_yaz(self.ayar, "Kilit dersi", "motor/kilit_modulu.py asılı kalıyor", "eski kilit", "kilidi sil")
        metin = yol.read_text(encoding="utf-8")
        self.assertIn("[tahmin] motor/kilit_modulu.py asılı kalıyor (kanıt: yh ders ekle; tarih: ", metin)
        self.assertEqual(katman.dersler(self.ayar, ["motor/kilit_modulu.py"]), [])  # tahmin kural değil
        no = next(i for i, s in enumerate(metin.splitlines(), 1) if "kilit_modulu" in s)
        self.assertIn("artık [soylendi]", self.onayla(f"{yol.name}:{no}"))
        self.assertIn("[soylendi] motor/kilit_modulu.py asılı kalıyor", yol.read_text(encoding="utf-8"))
        self.assertEqual(katman.dersler(self.ayar, ["motor/kilit_modulu.py"]), [str(yol)])

    def test_kural_metni(self) -> None:
        etiketli = "# D\n\n## Çözüm\n- [soylendi] kural A\n[tahmin] B (kanıt: x; tarih: 2026-12-13)\netiketsiz C\n"
        self.assertEqual(hafiza.kural_metni(etiketli), "# D\n\n## Çözüm\n- kural A\n")
        self.assertEqual(hafiza.kural_metni(ESKI_DERS), ESKI_DERS)  # geçiş öncesi eski not olduğu gibi

    def test_tahmin_yakala_satiri_onlem_acmaz(self) -> None:
        tahminli = "# D\n\n## Nasıl yakalanır\n[tahmin] grep kilit (kanıt: x; tarih: 2026-12-13)\n"
        soylenen = "# D\n\n## Nasıl yakalanır\n[soylendi] grep kilit\n"
        self.assertEqual(hazirla._yakala_satiri(hafiza.kural_metni(tahminli)), "")
        self.assertEqual(hazirla._yakala_satiri(hafiza.kural_metni(soylenen)), "grep kilit")


class EkleOnayla(HafizaTaban):
    def test_ekle_kanitsiz_olmaz_onayla_soylendi_yapar(self) -> None:
        with self.assertRaisesRegex(YhHata, "kanıtsız"):
            hafiza.ekle(self.ayar, "Laptop gece kapanıyor", "")
        self.assertEqual(hafiza.ekle(self.ayar, "Laptop gece kapanıyor", "3 gece koşusu 02:00'de kesildi"), "H-0001")
        self.assertEqual(hafiza.ekle(self.ayar, "İkinci tahmin", "olay günlüğü"), "H-0002")
        t = hafiza.tahminler(self.ayar)
        self.assertEqual([x["kimlik"] for x in t], ["H-0001", "H-0002"])
        self.assertIn("(kanıt: 3 gece koşusu 02:00'de kesildi; tarih: ", t[0]["metin"])
        self.assertEqual(self.onayla("H-0001", cevap="hayır"), "onaylanmadı")
        self.assertIn("artık [soylendi]", self.onayla("h-0001"))
        self.assertEqual([x["kimlik"] for x in hafiza.tahminler(self.ayar)], ["H-0002"])
        satir = next(s for s in (self.dizin / "tahminler.md").read_text(encoding="utf-8").splitlines() if "^h-0001" in s)
        self.assertTrue(satir.startswith("- [soylendi] Laptop gece kapanıyor"), satir)
        self.assertIn("(onay: ", satir)
        with self.assertRaisesRegex(YhHata, "yok ya da zaten onaylı"):
            self.onayla("H-0001")

    def test_iscide_ve_etkilesimsiz_onay_reddi(self) -> None:
        hafiza.ekle(self.ayar, "Tahmin", "kanıt")
        with mock.patch.dict(os.environ, {"YH_KOS_SURUCU": "1"}), self.assertRaisesRegex(YhHata, "işçi oturumunda"):
            self.onayla("H-0001")
        with self.assertRaisesRegex(YhHata, "etkileşimli terminalde"):
            self.onayla("H-0001", etkilesimli=False)
        self.assertEqual(len(hafiza.tahminler(self.ayar)), 1)
        with self.assertRaisesRegex(YhHata, r"\[tahmin\] satırı değil"):
            (self.dizin / "Eski ders.md").write_text(ESKI_DERS, encoding="utf-8")
            self.onayla("Eski ders.md:7")

    def test_komut(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "hafiza", "ekle", "--tahmin", "T", "--kanit", "K"]), 0)
            self.assertEqual(cli.main(["--kok", str(self.kok), "hafiza"]), 0)
        self.assertIn("H-0001 eklendi", cikti.getvalue())
        self.assertIn("1 tahmin", cikti.getvalue())
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata), mock.patch("sys.stdin", io.StringIO("evet\n")):
            self.assertEqual(cli.main(["--kok", str(self.kok), "hafiza", "onayla", "H-0001"]), 2)
        self.assertIn("etkileşimli terminalde", hata.getvalue())


class Gecis(HafizaTaban):
    def test_tek_seferlik_ve_geri_alinabilir(self) -> None:
        eski = self.dizin / "Eski ders.md"
        eski.write_text(ESKI_DERS, encoding="utf-8", newline="\n")
        (self.dizin / "00_INDEX.md").write_text("# Hafıza dersleri\n\n- [[Eski ders]] — x\n", encoding="utf-8")
        yeni = bilgi.ders_yaz(self.ayar, "Yeni ders", "b", "s", "c")  # zaten etiketli: dokunulmaz
        yeni_metin = yeni.read_text(encoding="utf-8")
        sonuc = hafiza.gecis(self.ayar)
        self.assertIn("1 not, 2 satır [soylendi] oldu", sonuc)
        metin = eski.read_text(encoding="utf-8")
        self.assertIn("[soylendi] motor/eski_modul.py takılıyor", metin)
        self.assertIn("[soylendi] kilidi kaldır", metin)
        self.assertIn("- Tarih: 2026-11-01", metin)  # üst bilgi etiketlenmez
        self.assertIn("\nkod satırı etiketlenmez\n", metin)  # kod bloğu etiketlenmez
        self.assertEqual(yeni.read_text(encoding="utf-8"), yeni_metin)
        self.assertNotIn("[soylendi]", (self.dizin / "00_INDEX.md").read_text(encoding="utf-8"))
        self.assertEqual(katman.dersler(self.ayar, ["motor/eski_modul.py"]), [str(eski)])  # kural olmaya devam eder
        with self.assertRaisesRegex(YhHata, "zaten yapıldı"):
            hafiza.gecis(self.ayar)
        self.assertIn("geri alındı: 1 not", hafiza.geri_al(self.ayar))
        self.assertEqual(eski.read_text(encoding="utf-8"), ESKI_DERS)
        with self.assertRaisesRegex(YhHata, "geri alınacak"):
            hafiza.geri_al(self.ayar)

    def test_geciste_sonra_degisen_not_ustune_yazilmaz(self) -> None:
        eski = self.dizin / "Eski ders.md"
        eski.write_text(ESKI_DERS, encoding="utf-8", newline="\n")
        hafiza.gecis(self.ayar)
        eski.write_text(eski.read_text(encoding="utf-8") + "[soylendi] kişi sonradan ekledi\n", encoding="utf-8")
        self.assertIn("dokunulmadı: Eski ders.md (geçişten sonra değişmiş)", hafiza.geri_al(self.ayar))
        self.assertIn("kişi sonradan ekledi", eski.read_text(encoding="utf-8"))

    def test_yedek_olay_ve_kayit(self) -> None:
        (self.dizin / "Eski ders.md").write_text(ESKI_DERS, encoding="utf-8", newline="\n")
        hafiza.gecis(self.ayar)
        yedekler = list(Path(self.ayar.durum_dizini / "hafiza_gecis").rglob("Eski ders.md"))
        self.assertEqual(len(yedekler), 1)
        self.assertEqual(yedekler[0].read_text(encoding="utf-8"), ESKI_DERS)
