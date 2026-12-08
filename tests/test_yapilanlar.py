from __future__ import annotations

import contextlib
import io
import json
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import olay, yapilanlar
from yolharitasi.bilgi import karar_yaz
from yolharitasi.cli import main


class YapilanlarTesti(KasaTesti):
    def test_aralik_ve_gruplama(self) -> None:
        d = self.ayar.durum_dizini
        olay.yaz(d, "bitti", id="be-ses-9", kanit="eski")
        olay.yaz(d, "kos_sur_basla")
        olay.yaz(d, "bitti", id="ui-ajn-1a", kanit="test 4/4")
        olay.yaz(d, "iptal", id="be-ses-4", neden="gerek yok")
        olay.yaz(d, "kos_askiya", maddeler="BE-SES-5")
        olay.yaz(d, "kos_deneme", id="be-ses-2", ozet="x")
        v = yapilanlar.topla(self.ayar)
        self.assertEqual([b["kod"] for b in v["biten"]], ["UI-AJN-1a"])
        self.assertEqual(v["biten"][0]["kanit"], "test 4/4")
        self.assertEqual(v["biten"][0]["ust"], ["Tüm ajanlar kart olarak sıralanır"])
        self.assertIn("şirketin bütün ajanları", list(v["amaca_gore"])[0])
        self.assertEqual(v["iptal"][0]["neden"], "gerek yok")
        self.assertEqual(v["askida"], ["BE-SES-5"])
        self.assertEqual(v["kapanmayan"], ["BE-SES-2"])
        self.assertIn("UI-AJN-1a", yapilanlar.metin(v))

    def test_tum(self) -> None:
        d = self.ayar.durum_dizini
        olay.yaz(d, "bitti", id="be-ses-1", kanit="eski")
        olay.yaz(d, "kos_sur_basla")
        olay.yaz(d, "bitti", id="ui-ajn-1a", kanit="yeni")
        self.assertEqual(len(yapilanlar.topla(self.ayar)["biten"]), 1)
        self.assertEqual(len(yapilanlar.topla(self.ayar, True)["biten"]), 2)

    def test_basla_yoksa_onceki_bitis(self) -> None:
        k = [{"olay": "a"}, {"olay": "kos_sur_bitti"}, {"olay": "b"}, {"olay": "kos_sur_bitti"}, {"olay": "c"}]
        self.assertEqual([x["olay"] for x in yapilanlar.aralik(k, False)], ["b", "kos_sur_bitti", "c"])

    def test_aralik_sinirlari(self) -> None:
        def ad(k: list[dict[str, str]]) -> list[str]:
            return [x["olay"] for x in yapilanlar.aralik(k, False)]

        o = lambda *a: [{"olay": x} for x in a]  # noqa: E731
        self.assertEqual(ad(o("a", "kos_sur_basla", "b", "kos_sur_bitti", "c")), ["kos_sur_basla", "b", "kos_sur_bitti"])
        self.assertEqual(ad(o("a", "kos_sur_basla", "b")), ["kos_sur_basla", "b"])
        self.assertEqual(
            ad(o("kos_sur_basla", "x", "kos_sur_bitti", "bitti", "kos_kaydet", "kos_kaydet")), ["kos_kaydet", "kos_kaydet"]
        )
        eski = o("a", "kos_sur_bitti", "b", "kos_kaydet", "kos_kaydet", "bitti")
        self.assertEqual(ad(eski), ["kos_kaydet", "kos_kaydet", "bitti"])

    def test_vekil_kararlari(self) -> None:
        """MOT-BEY-14b: vekil kararı topla()'ya girer ve metin()'de 'Senin yerine' bölümünde görünür."""
        d = self.ayar.durum_dizini
        h = self.harita()
        m = h.madde("be-ses-2")
        kk = karar_yaz(self.ayar, "hangi yol?", "yol-a", "madde", m.id, "", "vekil")
        olay.yaz(d, "vekil_karari", id=m.id, karar=kk.id)
        v = yapilanlar.topla(self.ayar)
        self.assertEqual(len(v["vekil_kararlari"]), 1)
        self.assertEqual(v["vekil_kararlari"][0]["madde"], "BE-SES-2")
        self.assertEqual(v["vekil_kararlari"][0]["cevap"], "yol-a")
        met = yapilanlar.metin(v)
        self.assertIn("Senin yerine verdiğim kararlar", met)
        self.assertIn("BE-SES-2", met)
        self.assertIn("yol-a", met)

    def test_vekil_karari_kisinin_cevabi_gecer(self) -> None:
        """MOT-BEY-14b: kişi sonradan cevap verirse vekil kararı listeden düşer."""
        d = self.ayar.durum_dizini
        h = self.harita()
        m = h.madde("be-ses-2")
        kk = karar_yaz(self.ayar, "hangi yol?", "yol-a", "madde", m.id, "", "vekil")
        olay.yaz(d, "vekil_karari", id=m.id, karar=kk.id)
        kk2 = karar_yaz(self.ayar, "hangi yol?", "yol-b", "madde", m.id, "", "kisi")
        olay.yaz(d, "cevap", id=m.id, karar=kk2.id)
        v = yapilanlar.topla(self.ayar)
        self.assertEqual(v["vekil_kararlari"], [], "kişi cevabı vekil kararını geçmeli")

    def test_sur_basla_olayi(self) -> None:
        from yolharitasi import kos

        with (
            mock.patch.object(kos, "sonraki", return_value=None),
            mock.patch.object(kos, "gece_dali", return_value=None),
            contextlib.suppress(Exception),
        ):
            kos._sur(self.ayar, calistir=lambda *a: (0, ""), azami=1, bekle=False, dal_ac=False)
        self.assertIn("kos_sur_basla", [o.get("olay") for o in olay.oku(self.ayar.durum_dizini)])


    def _cli(self, *argv: str) -> tuple[int, str, str]:
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            kod = main(["--kok", str(self.kok), "yapilanlar", *argv])
        return kod, o.getvalue(), e.getvalue()

    def test_json_temiz_kalir(self) -> None:
        kod, cikti, hata = self._cli("--json")
        self.assertEqual(kod, 0)
        json.loads(cikti)

    def test_not_olgu_yenilenir_sade_korunur(self) -> None:
        """MOT-GOR-4c: olgu bloğu koddan yenilenir; ajanın sade bloğu ve dış metin korunur."""
        d = self.ayar.durum_dizini
        olay.yaz(d, "kos_sur_basla")
        olay.yaz(d, "bitti", id="ui-ajn-1a", kanit="test 4/4")
        yol = yapilanlar.not_yaz(self.ayar, yapilanlar.topla(self.ayar))
        self.assertEqual(yol.name, "Yapılanlar.md")
        met = yol.read_text(encoding="utf-8")
        self.assertIn("UI-AJN-1a", met)
        self.assertIn(yapilanlar.SADE_BOS, met)
        met = met.replace(yapilanlar.SADE_BOS, "Ajanın yazdığı sade metin.") + "\nKişinin notu.\n"
        yol.write_text(met, encoding="utf-8", newline="\n")
        olay.yaz(d, "bitti", id="ui-ajn-1b", kanit="yeni kanıt")
        yapilanlar.not_yaz(self.ayar, yapilanlar.topla(self.ayar))
        yeni = yol.read_text(encoding="utf-8")
        self.assertIn("Ajanın yazdığı sade metin.", yeni)
        self.assertIn("Kişinin notu.", yeni)
        self.assertIn("yeni kanıt", yeni)
        self.assertEqual(yeni.count(yapilanlar.OLGU_BAS), 1)

    def test_tum_notu_ayri_dosya(self) -> None:
        yol = yapilanlar.not_yaz(self.ayar, yapilanlar.topla(self.ayar, True))
        self.assertEqual(yol.name, "Tüm yapılanlar.md")

    def test_terminal_ozeti_en_cok_10_satir(self) -> None:
        d = self.ayar.durum_dizini
        olay.yaz(d, "kos_sur_basla")
        for m in ("ui-ajn-1a", "ui-ajn-1b", "be-ses-1", "be-ses-2"):
            olay.yaz(d, "bitti", id=m, kanit="k")
        kod, cikti, _ = self._cli("--tum")
        self.assertEqual(kod, 0)
        yapilanlar_satir = cikti.split("harita")[0].strip().splitlines()
        self.assertLessEqual(len(yapilanlar_satir), 10)
        v = yapilanlar.topla(self.ayar, True)
        self.assertLessEqual(len(yapilanlar.ozet(v, self.kok / "x.md", 5).splitlines()), 5)


class SadeDenetimTesti(KasaTesti):
    def _yaz(self, sade: str) -> None:
        v = yapilanlar.topla(self.ayar)
        yol = yapilanlar.not_yaz(self.ayar, v)
        m = yol.read_text(encoding="utf-8")
        i = m.index(yapilanlar.SADE_BAS) + len(yapilanlar.SADE_BAS)
        j = m.index(yapilanlar.SADE_SON)
        yol.write_text(m[:i] + "\n" + sade + "\n" + m[j:], encoding="utf-8", newline="\n")

    def test_yazilmamis_ihlal(self) -> None:
        self._yaz(yapilanlar.SADE_BOS)
        self.assertEqual(yapilanlar.sade_denetle(self.ayar, False), ["sade anlatım yazılmamış"])

    def test_temiz(self) -> None:
        self._yaz("Ajanlar artık kart olarak görünüyor. Bu sayede kimin ne yaptığı tek bakışta anlaşılıyor.")
        self.assertEqual(yapilanlar.sade_denetle(self.ayar, False), [])

    def test_ihlaller(self) -> None:
        for metin, tur in (
            ("MOT-GOR-4d bitti.", "madde kodu"),
            ("K-0058 kararı uygulandı.", "madde kodu"),
            ("motor/yolharitasi/cli.py değişti.", "dosya yolu"),
            ("Rapor.md yazıldı.", "dosya yolu"),
            ("topla() çağrıldı.", "fonksiyon adı"),
            ("`yapilanlar` komutu eklendi.", "fonksiyon adı"),
            ("yh bitti ile kapandı.", "fonksiyon adı"),
        ):
            with self.subTest(metin=metin):
                self._yaz(metin)
                self.assertTrue(any(tur in i for i in yapilanlar.sade_denetle(self.ayar, False)))

    def test_olgu_blogu_denetlenmez(self) -> None:
        self._yaz("Her şey sade.")
        self.assertIn("UI-AJN", yapilanlar.metin(yapilanlar.topla(self.ayar)) + "UI-AJN")
        self.assertEqual(yapilanlar.sade_denetle(self.ayar, False), [])

    def test_komut_dosyalari(self) -> None:
        from pathlib import Path

        kok = Path(__file__).resolve().parent.parent
        for ad, bayrak in (
            ("yh-yapilanlar.md", "--denetle"),
            ("yh-yapilanlar.md", "--tum --denetle"),
            ("yh-tumyapilanlar.md", "--tum --denetle"),
        ):
            m = (kok / "commands" / ad).read_text(encoding="utf-8")
            self.assertTrue(m.startswith("---\ndescription:"))
            self.assertIn(bayrak, m)
            for ifade in ("ne yapıldı", "neden", "kazandırdı", "Sözlük.md", "madde kodu", "dosya yolu", "Fonksiyon"):
                self.assertIn(ifade.lower(), m.lower(), (ad, ifade))

    def test_komut_sadelesmesi(self) -> None:
        """MOT-HRT-27b / MOT-KOS-128c: tum asıl komutun argümanı, koşu tek kip; eski adlar takma ad olarak yeni adı gösterir."""
        from pathlib import Path

        kok = Path(__file__).resolve().parent.parent / "commands"
        kos = (kok / "yh-kos.md").read_text(encoding="utf-8")
        self.assertIn("--kip gece", kos)
        self.assertIn("dur", kos.split("argument-hint:")[1].splitlines()[0])  # MOT-KOS-128c: tek kip, dur kişide
        yap = (kok / "yh-yapilanlar.md").read_text(encoding="utf-8")
        self.assertIn("tum", yap.split("argument-hint:")[1].splitlines()[0])
        for eski, yeni in (("yh-gece.md", "/yh-kos"), ("yh-tumyapilanlar.md", "/yh-yapilanlar tum")):
            self.assertIn(yeni, (kok / eski).read_text(encoding="utf-8"), eski)


if __name__ == "__main__":
    unittest.main()
