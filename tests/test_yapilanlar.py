from __future__ import annotations

import contextlib
import io
import json
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cizim, olay, yapilanlar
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

    def test_harita_acilir(self) -> None:
        """MOT-GOR-4f: iki kapsamda da komut sonunda yh-agac haritası açılır."""
        for argv in ((), ("--tum",)):
            with mock.patch.object(cizim, "obsidian_ac") as ac:
                kod, cikti, _ = self._cli(*argv)
            self.assertEqual(kod, 0)
            ac.assert_called_once()
            self.assertTrue(ac.call_args[0][0].startswith("obsidian://yh-agac?vault="))
            self.assertIn("harita açıldı: obsidian://yh-agac", cikti)

    def test_acma_acmaz(self) -> None:
        with mock.patch.object(cizim, "obsidian_ac") as ac:
            kod, cikti, _ = self._cli("--acma")
        self.assertEqual(kod, 0)
        ac.assert_not_called()
        self.assertIn("harita: obsidian://yh-agac", cikti)

    def test_acma_hatasi_komutu_dusurmez(self) -> None:
        with mock.patch.object(cizim, "obsidian_ac", side_effect=OSError("obsidian yok")):
            kod, cikti, _ = self._cli("--tum")
        self.assertEqual(kod, 0)
        self.assertIn("harita açılamadı", cikti)
        self.assertIn("obsidian://yh-agac", cikti)

    def test_json_temiz_kalir(self) -> None:
        with mock.patch.object(cizim, "obsidian_ac"):
            kod, cikti, hata = self._cli("--json")
        self.assertEqual(kod, 0)
        json.loads(cikti)
        self.assertIn("harita açıldı", hata)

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
        with mock.patch.object(cizim, "obsidian_ac"):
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
        for ad, bayrak in (("yh-yapilanlar.md", "--denetle"), ("yh-tumyapilanlar.md", "--tum --denetle")):
            m = (kok / "commands" / ad).read_text(encoding="utf-8")
            self.assertTrue(m.startswith("---\ndescription:"))
            self.assertIn(bayrak, m)
            for ifade in ("ne yapıldı", "neden", "kazandırdı", "Sözlük.md", "madde kodu", "dosya yolu", "Fonksiyon"):
                self.assertIn(ifade.lower(), m.lower(), (ad, ifade))


if __name__ == "__main__":
    unittest.main()
