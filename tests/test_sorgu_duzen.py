from __future__ import annotations

import contextlib
import io
import unittest
from datetime import datetime, timedelta
from unittest import mock

from tests.ornek import KasaTesti, kur
from yolharitasi import bilgi, cli, olay, sorgu, sorgu_paket, sorgu_tara, sorgu_uygula
from yolharitasi.ayar import yukle
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata

SES = "alanlar/Backend-Çekirdek/Ses yolu.md"
YABANCI = "Ajan kartlarında ajanlar ekranı görseli tıklanabilir"


class YanlisYerTesti(KasaTesti):
    def _ekle(self, *satirlar: str) -> None:
        self.not_yaz(SES, self.not_metni(SES) + "\n".join(satirlar) + "\n")

    def _l(self) -> list[dict[str, str]]:
        return [b for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"] if b["gecis"] == "L"]

    def _motor(self, ad: str) -> None:
        (self._gecici / ad).mkdir()
        t = self.kok / ".yolharitasi.toml"
        ek = f'\n[[motor]]\nad = "{ad}"\nkok = "../{ad}"\n'
        t.write_text(t.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")

    def test_yerli_yerinde_harita_bulgu_vermez(self) -> None:
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertNotIn("L", s["sayim"])
        self.assertEqual(self._l(), [])

    def test_baska_alanla_eslesen_madde_aday_ve_puanla_bulgu(self) -> None:
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        bul = self._l()
        self.assertEqual(len(bul), 1, bul)
        self.assertIn("BE-SES-6", bul[0]["ozet"])
        self.assertIn("aday alan UI-AJN", bul[0]["ozet"])
        self.assertRegex(bul[0]["ozet"], r"puan \d\.\d\d, kendi \d\.\d\d")
        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, bul[0]["kanit"]))
        yol, _, no = bul[0]["kanit"].rpartition(":")
        self.assertIn("be-ses-6", (self.ayar.kok / yol).read_text(encoding="utf-8").splitlines()[int(no) - 1])

    def test_sade_metni_de_okunur(self) -> None:
        self._ekle("- [ ] **6** Yeni iş [id:: be-ses-6] ^be-ses-6", f"  - sade:: {YABANCI}")
        self.assertEqual(len(self._l()), 1)

    def test_ayni_kodlu_devam_notu_ayri_alan_sayilmaz(self) -> None:
        yol = "alanlar/Backend-Çekirdek/Ses yolu 2.md"
        bas = '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: BE-SES\n---\n'
        self.not_yaz(yol, bas + f"# {YABANCI}\n")
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        self.assertEqual(self._l(), [])

    def test_bitmis_ve_kisa_madde_atlanir(self) -> None:
        self._ekle(
            f"- [x] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6",
            "- [ ] **7** Ajan kartı [id:: be-ses-7] ^be-ses-7",
        )
        self.assertEqual(self._l(), [])

    def test_baska_motor_adi_gecen_madde(self) -> None:
        self._motor("Pusula")
        self._ekle("- [ ] **6** Pusula'nın rapor çıktısı düzeltilir [id:: be-ses-6] ^be-ses-6")
        bul = self._l()
        self.assertEqual(len(bul), 1, bul)
        self.assertIn("aday motor Pusula", bul[0]["ozet"])

    def test_bozuk_motor_ayari_taramayi_durdurmaz(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[[motor]]\nad = "eksik"\n', encoding="utf-8", newline="\n")
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        self.assertEqual(len(self._l()), 1)

    def test_metin_ciktisinda_L_satiri(self) -> None:
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        _, cikti = sorgu_tara.calistir(self.ayar, self.harita())
        self.assertIn("L yanlış yer: 1", cikti)


class SiraTesti(KasaTesti):
    def _ekle(self, *satirlar: str) -> None:
        self.not_yaz(SES, self.not_metni(SES) + "\n".join(satirlar) + "\n")

    def _m(self) -> list[dict[str, str]]:
        return [b for b in sorgu_tara.tara(self.ayar, self.harita())["bulgular"] if b["gecis"] == "M"]

    @staticmethod
    def _madde(no: str, ek: str = "", dosya: str = "", kutu: str = " ", girinti: str = "") -> str:
        satir = f"{girinti}- [{kutu}] **{no}** İş {no} [id:: be-ses-{no}] {ek} ^be-ses-{no}"
        return satir + (f"\n{girinti}  - dosyalar:: {dosya}" if dosya else "")

    def test_sirali_harita_bulgu_vermez(self) -> None:
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertNotIn("M", s["sayim"])

    def test_ortak_dosya_bagsiz_madde_basina_tek_bulgu(self) -> None:
        self._ekle(*(self._madde(n, dosya="motor/a.py") for n in ("6", "7", "8")))
        bul = self._m()
        self.assertEqual(len(bul), 2, bul)
        ozet = " | ".join(b["ozet"] for b in bul)
        self.assertIn("BE-SES-7 sırasız olabilir: BE-SES-6 ile aynı dosya (motor/a.py)", ozet)
        self.assertIn("(+1 madde daha)", ozet)
        self.assertTrue(all(sorgu_paket.kanit_gecerli(self.ayar, b["kanit"]) for b in bul))

    def test_klasor_icindeki_dosya_ortaktir(self) -> None:
        self._ekle(self._madde("6", dosya="motor/"), self._madde("7", dosya="motor/a.py"))
        self.assertEqual(len(self._m()), 1)

    def test_dolayli_bag_yeter(self) -> None:
        self._ekle(
            self._madde("6", dosya="motor/a.py"),
            self._madde("7", "[dependsOn:: be-ses-6]"),
            self._madde("8", "[dependsOn:: be-ses-7]", "motor/a.py"),
        )
        self.assertEqual(self._m(), [])

    def test_ust_maddenin_bagi_alt_maddeleri_kapsar(self) -> None:
        self._ekle(
            self._madde("6"),
            self._madde("6a", dosya="motor/a.py", girinti="  "),
            self._madde("7", "[dependsOn:: be-ses-6]"),
            self._madde("7a", dosya="motor/a.py", girinti="  "),
        )
        self.assertEqual(self._m(), [])

    def test_ortak_ayari_ve_bitmis_madde_sayilmaz(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        ek = '\n[paralel]\nortak = ["docs/b.md"]\n'
        t.write_text(t.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")
        self._ekle(
            self._madde("6", dosya="docs/b.md, motor/a.py", kutu="x"),
            self._madde("7", dosya="docs/b.md, motor/a.py"),
            self._madde("8", dosya="docs/b.md"),
        )
        self.assertEqual(self._m(), [])

    def test_havuzdaki_madde_iki_tarafta_da_sayilmaz(self) -> None:
        havuz = "\n  - onay:: havuz"
        self._ekle(
            self._madde("6", dosya="motor/a.py") + havuz,
            self._madde("7", dosya="motor/a.py"),
            self._madde("8", dosya="motor/b.py"),
            self._madde("9", "[dependsOn:: be-ses-10]", "motor/b.py") + havuz,
            self._madde("10") + havuz,
        )
        self.assertEqual(self._m(), [])

    def test_havuz_alanindaki_maddeler_sayilmaz(self) -> None:
        self._ekle(*(self._madde(n, dosya="motor/a.py") for n in ("6", "7")))
        self.assertEqual(len(self._m()), 1)
        self.not_yaz(SES, self.not_metni(SES).replace("tur: alan\n", "tur: alan\ndurum: havuz\n", 1))
        self.assertEqual(self._m(), [])

    def test_numara_sirasina_ters_bag(self) -> None:
        self._ekle(self._madde("9", "[dependsOn:: be-ses-10]"), self._madde("10"))
        bul = self._m()
        self.assertEqual(len(bul), 1, bul)
        self.assertIn("BE-SES-9 numara sırasına ters bağlı: sonraki numaralı BE-SES-10", bul[0]["ozet"])

    def test_sirali_ve_bitmis_hedefli_bag_ters_sayilmaz(self) -> None:
        self._ekle(
            self._madde("9", "[dependsOn:: be-ses-11]"),
            self._madde("10", "[dependsOn:: be-ses-9]"),
            self._madde("11", kutu="x"),
        )
        self.assertEqual(self._m(), [])

    def test_iptal_maddeye_bag(self) -> None:
        self._ekle(
            self._madde("6", kutu="-") + "\n  - tasindi:: UI-AJN-9",
            self._madde("7", "[dependsOn:: be-ses-6]"),
            self._madde("8", "[dependsOn:: be-ses-6]", kutu="x"),
        )
        bul = self._m()
        self.assertEqual(len(bul), 1, bul)
        self.assertEqual(bul[0]["onem"], "ORTA")
        self.assertIn("BE-SES-7 iptal edilmiş BE-SES-6 maddesine bağlı (taşınmış: UI-AJN-9)", bul[0]["ozet"])

    def test_metin_ciktisinda_M_satiri(self) -> None:
        self._ekle(self._madde("9", "[dependsOn:: be-ses-10]"), self._madde("10"))
        _, cikti = sorgu_tara.calistir(self.ayar, self.harita())
        self.assertIn("M sıra: 1", cikti)


class GereklilikTesti(KasaTesti):
    def _madde(self, ek: str = "", kutu: str = " ") -> None:
        satir = f"- [{kutu}] **6** Eski fikir [id:: be-ses-6] {ek} ^be-ses-6"
        self.not_yaz(SES, self.not_metni(SES) + satir + "\n")

    def _olay(self, gun: int, tur: str = "ekle", **veri: object) -> None:
        zaman = (datetime.now().astimezone() - timedelta(days=gun)).isoformat(timespec="seconds")
        with mock.patch.object(olay, "simdi", return_value=zaman):
            olay.yaz(self.ayar.durum_dizini, tur, **(veri or {"id": "be-ses-6"}))

    def _bul(self, gecis: str) -> list[dict[str, str]]:
        bul = sorgu_tara.tara(self.ayar, self.harita())["bulgular"]
        return [b for b in bul if b["gecis"] == gecis and "BE-SES-6 " in b["ozet"]]

    def test_eski_amacsiz_kilometresiz_madde_havuz_onerisi(self) -> None:
        self._madde()
        self._olay(sorgu_tara.N_GUN + 5)
        bul = self._bul("N")
        self.assertEqual(len(bul), 1, bul)
        self.assertIn(f"{sorgu_tara.N_GUN + 5} gündür dokunulmamış; havuza", bul[0]["ozet"])
        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, bul[0]["kanit"]))

    def test_D_bulgusu_yinelenmez_ve_sayim_tutar(self) -> None:
        self._madde()
        once = sorgu_tara.tara(self.ayar, self.harita())["sayim"]["D"]
        self.assertEqual(len(self._bul("D")), 1)
        self._olay(90)
        self.assertEqual(self._bul("D"), [])
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertEqual(s["sayim"]["D"], once - 1)
        self.assertEqual(s["sayim"]["N"], 1)

    def test_izsiz_ve_yeni_dokunulmus_madde_bulgu_vermez(self) -> None:
        self._madde()
        self.assertEqual(self._bul("N"), [])
        self._olay(90)
        self._olay(1, "basla")
        self.assertEqual(self._bul("N"), [])
        self.assertEqual(len(self._bul("D")), 1)

    def test_fikir_yerlestirme_olayi_dokunus_sayilir(self) -> None:
        self._madde()
        self._olay(90, "fikir_yerlesti", maddeler=["be-ses-6"])
        self.assertEqual(len(self._bul("N")), 1)

    def test_kaynakli_kilometreli_ve_bitmis_madde_atlanir(self) -> None:
        taban = self.not_metni(SES)
        self._olay(90)
        for ek, kutu in (("\n  - kaynak:: [[R-1]]", " "), ("\n  - kilometre:: [[F1]]", " "), ("", "x")):
            self.not_yaz(SES, taban)
            self._madde(ek, kutu)
            self.assertEqual(self._bul("N"), [], (ek, kutu))

    def test_metin_ciktisinda_N_satiri(self) -> None:
        self._madde()
        self._olay(90)
        _, cikti = sorgu_tara.calistir(self.ayar, self.harita())
        self.assertIn("N gereklilik: 1", cikti)


class UygulaTesti(KasaTesti):
    def _ekle(self, *satirlar: str) -> None:
        self.not_yaz(SES, self.not_metni(SES) + "\n".join(satirlar) + "\n")

    def _bulgu(self, gecis: str, parca: str = "") -> str:
        sorgu_tara.calistir(self.ayar, self.harita())
        bul = sorgu.oku(self.ayar)["bulgular"]
        return sorgu_uygula.bulgu_no(next(b for b in bul if b["gecis"] == gecis and parca in b["ozet"]))

    def _cevap(self, no: str, cevap: str) -> str:
        return sorgu_uygula.calistir(self.ayar, self.harita(), [f"{no}={cevap}"])

    def _kayit(self, no: str) -> dict[str, str]:
        return next(b for b in sorgu.oku(self.ayar)["bulgular"] if sorgu_uygula.no_esit(b, no))

    def test_tasi_aday_alana_tasir_ve_sorgu_karari_yazar(self) -> None:
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        no = self._bulgu("L")
        cikti = self._cevap(no, "tasi")
        h = self.harita()
        self.assertEqual(h.madde("be-ses-6").kutu, "-")
        yeni = next(m for m in h.maddeler.values() if m.baslik.startswith(YABANCI) and m.kutu == " ")
        self.assertEqual(yeni.alan.kod, "UI-AJN")
        self.assertIn(f"BE-SES-6 taşındı: {yeni.kod}", cikti)
        k = bilgi.kararlar_bul(self.ayar, self._kayit(no)["karar"])
        self.assertEqual((k.kaynak, k.dugum.lower()), ("sorgu", yeni.id))
        self.assertNotIn("madde", self._kayit(no))

    def test_tasi_verilen_alana(self) -> None:
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        self._cevap(self._bulgu("L"), "tasi:GUV-ONY")
        yeni = [m for m in self.harita().maddeler.values() if m.baslik.startswith(YABANCI) and m.kutu == " "]
        self.assertEqual([m.alan.kod for m in yeni], ["GUV-ONY"])

    def test_oneri_cevabi_mekanik_uygulanir(self) -> None:
        self._ekle(f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6")
        self._cevap(self._bulgu("L"), "öneri")
        self.assertEqual(self.harita().madde("be-ses-6").kutu, "-")

    def test_motor_adayinda_hedefsiz_tasi_bulguyu_acik_birakir(self) -> None:
        YanlisYerTesti._motor(self, "Pusula")  # type: ignore[arg-type]
        self._ekle("- [ ] **6** Pusula'nın rapor çıktısı düzeltilir [id:: be-ses-6] ^be-ses-6")
        no = self._bulgu("L")
        once = len(bilgi.kararlar(self.ayar))
        with self.assertRaisesRegex(YhHata, "tasi:Pusula:<ALAN>"):
            self._cevap(no, "tasi")
        self.assertIsNone(self._kayit(no).get("durum"))
        self.assertEqual(len(bilgi.kararlar(self.ayar)), once)

    def test_tasi_baska_projeye(self) -> None:
        YanlisYerTesti._motor(self, "Pusula")  # type: ignore[arg-type]
        hedef = kur(self._gecici / "Pusula")
        self._ekle("- [ ] **6** Pusula'nın rapor çıktısı düzeltilir [id:: be-ses-6] ^be-ses-6")
        no = self._bulgu("L")
        cikti = self._cevap(no, "tasi:Pusula:GUV-ONY")
        self.assertIn("BE-SES-6 taşındı: Pusula:GUV-ONY-2", cikti)
        self.assertIn("guv-ony-2", Harita.yukle(yukle(hedef)).maddeler)
        self.assertEqual(bilgi.kararlar_bul(self.ayar, self._kayit(no)["karar"]).dugum.lower(), "be-ses-6")

    def test_havuz_maddeyi_havuza_alir(self) -> None:
        self._ekle("- [ ] **6** Eski fikir [id:: be-ses-6] ^be-ses-6")
        zaman = (datetime.now().astimezone() - timedelta(days=90)).isoformat(timespec="seconds")
        with mock.patch.object(olay, "simdi", return_value=zaman):
            olay.yaz(self.ayar.durum_dizini, "ekle", id="be-ses-6")
        no = self._bulgu("N")
        self._cevap(no, "havuz")
        self.assertEqual(self.harita().madde("be-ses-6").deger("onay"), "havuz")
        self.assertEqual(self._kayit(no)["durum"], "karar")

    def test_sirala_ortak_dosyada_butun_eksik_baglari_ekler(self) -> None:
        self._ekle(*(SiraTesti._madde(n, dosya="motor/a.py") for n in ("6", "7", "8")))
        self._cevap(self._bulgu("M", "BE-SES-8 sırasız"), "sirala")
        self.assertEqual(sorted(self.harita().madde("be-ses-8").bagimli), ["be-ses-6", "be-ses-7"])

    def test_sirala_iptal_maddeye_bagi_siler(self) -> None:
        self._ekle(SiraTesti._madde("6", kutu="-"), SiraTesti._madde("7", "[dependsOn:: be-ses-6, be-ses-2]"))
        self._cevap(self._bulgu("M", "iptal edilmiş"), "sırala")
        self.assertEqual(self.harita().madde("be-ses-7").bagimli, ["be-ses-2"])

    def test_sirala_ters_bagda_beklenen_maddeyi_one_alir(self) -> None:
        self._ekle(
            SiraTesti._madde("9", "[dependsOn:: be-ses-10]"),
            SiraTesti._madde("10", dosya="motor/b.py"),
            SiraTesti._madde("10a", girinti="  "),
        )
        self._cevap(self._bulgu("M", "numara sırasına ters"), "sirala")
        h = self.harita()
        dokuz, on = h.madde("be-ses-9"), h.madde("be-ses-10")
        self.assertLess(on.satir, dokuz.satir)
        self.assertEqual(dokuz.bagimli, ["be-ses-10"])
        self.assertEqual(on.deger("dosyalar"), "motor/b.py")
        self.assertEqual([c.id for c in on.cocuklar], ["be-ses-10a"])

    def test_gecise_uymayan_eylem_reddedilir(self) -> None:
        self._ekle(SiraTesti._madde("9", "[dependsOn:: be-ses-10]"), SiraTesti._madde("10"))
        no = self._bulgu("M")
        with self.assertRaisesRegex(YhHata, "uygulanmaz"):
            self._cevap(no, "havuz")
        self.assertIsNone(self._kayit(no).get("durum"))

    def test_duzen_uygula_kaynak_sorgu_yazar(self) -> None:
        self._ekle(SiraTesti._madde("6", kutu="-"), SiraTesti._madde("7", "[dependsOn:: be-ses-6, be-ses-2]"))
        no = self._bulgu("M", "iptal edilmiş")
        self._cevap(no, "sırala")
        k = bilgi.kararlar_bul(self.ayar, self._kayit(no)["karar"])
        self.assertEqual(k.kaynak, "sorgu")
        self.assertNotEqual(k.kaynak, "kisi")


class SablonSoruTesti(KasaTesti):
    def test_sablon_soru_farkli_madde_kimligi_celis_sayilmaz(self) -> None:
        bilgi.karar_yaz(
            self.ayar,
            "BE-SES-1 maddesi iptal edilmiş BE-SES-2 maddesine bağlı?",
            "sirala: BE-SES-1: iptal edilmiş BE-SES-2 bağı silindi",
            konu="sorgu",
            dugum="be-ses-1",
            kaynak="sorgu",
        )
        bilgi.karar_yaz(
            self.ayar,
            "BE-SES-1 maddesi iptal edilmiş BE-SES-3 maddesine bağlı?",
            "sirala: BE-SES-1: iptal edilmiş BE-SES-3 bağı silindi",
            konu="sorgu",
            dugum="be-ses-1",
            kaynak="sorgu",
        )
        s = sorgu_tara.tara(self.ayar, self.harita())
        a_bulgular = [b for b in s["bulgular"] if b["gecis"] == "A"]
        self.assertEqual(a_bulgular, [], a_bulgular)

    def test_gercek_celis_hala_bulgu_uretir(self) -> None:
        bilgi.karar_yaz(self.ayar, "Ses nereden?", "mikrofon", kapsam="proje", konu="ses")
        bilgi.karar_yaz(self.ayar, "Ses nereden gelir?", "dosya", kapsam="proje", konu="ses")
        s = sorgu_tara.tara(self.ayar, self.harita())
        self.assertTrue(any(b["gecis"] == "A" for b in s["bulgular"]))


class DuzenTuruTesti(KasaTesti):
    SATIR = f"- [ ] **6** {YABANCI} [id:: be-ses-6] ^be-ses-6\n"

    def setUp(self) -> None:
        super().setUp()
        self.motor = kur(self._gecici / "Pusula")
        (self._gecici / "bos").mkdir()
        t = self.kok / ".yolharitasi.toml"
        t.write_text(
            t.read_text(encoding="utf-8")
            + '\n[[motor]]\nad = "Pusula"\nkok = "../Pusula"\n\n[[motor]]\nad = "Boş"\nkok = "../bos"\n',
            encoding="utf-8",
            newline="\n",
        )

    def _boz(self, kok) -> None:  # type: ignore[no-untyped-def]
        y = kok / "yol-haritasi" / SES
        y.write_text(y.read_text(encoding="utf-8") + self.SATIR, encoding="utf-8", newline="\n")

    def _dosyalar(self) -> dict[object, bytes]:
        return {p: p.read_bytes() for p in self._gecici.rglob("*") if p.is_file()}

    def _nolar(self, metin: str) -> list[str]:
        return [s.split()[0] for s in metin.splitlines() if s.startswith("  ") and "S-" in s.split()[0]]

    def test_tum_iki_projeyi_tek_listede_verir_ve_yazmaz(self) -> None:
        self._boz(self.kok)
        self._boz(self.motor)
        once = self._dosyalar()
        metin = sorgu.duzen(self.ayar, tum=True)
        self.assertEqual(self._dosyalar(), once)
        nolar = self._nolar(metin)
        self.assertEqual([n.startswith("Pusula:") for n in nolar], [False, True])
        self.assertIn("atlandı Boş: yh kurulu değil", metin)
        self.assertIn("2 açık bulgu", metin)

    def test_tum_yoksa_yalniz_bu_proje(self) -> None:
        self._boz(self.motor)
        metin = sorgu.duzen(self.ayar)
        self.assertIn("0 açık bulgu", metin)
        self.assertNotIn("Pusula", metin)

    def test_motor_cevabi_motorda_uygulanir(self) -> None:
        self._boz(self.motor)
        no = self._nolar(sorgu.duzen(self.ayar, tum=True))[0]
        surucu = (self.kok / "yol-haritasi" / SES).read_bytes()
        metin = sorgu.duzen(self.ayar, tum=True, cevaplar=[f"{no}=tasi"])
        h = Harita.yukle(yukle(self.motor))
        self.assertEqual(h.madde("be-ses-6").kutu, "-")
        self.assertIn("Pusula:S-", metin)
        self.assertIn("0 açık bulgu", metin)
        self.assertEqual((self.kok / "yol-haritasi" / SES).read_bytes(), surucu)

    def test_koru_cevabi_yeniden_sorulmaz(self) -> None:
        self._boz(self.kok)
        no = self._nolar(sorgu.duzen(self.ayar))[0]
        sorgu.duzen(self.ayar, cevaplar=[f"{no}=koru"])
        self.assertIn("0 açık bulgu", sorgu.duzen(self.ayar))

    def test_listede_olmayan_projeye_cevap_yazmaz(self) -> None:
        once = self._dosyalar()
        with self.assertRaisesRegex(YhHata, "motor listesinde yok"):
            sorgu.duzen(self.ayar, cevaplar=["Yabancı:S-000000=koru"])
        self.assertEqual(self._dosyalar(), once)

    def test_komut_satiri(self) -> None:
        self._boz(self.motor)
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "sorgula", "duzen", "--tum"])
        self.assertEqual(kod, 0)
        self.assertIn("Pusula:S-", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
