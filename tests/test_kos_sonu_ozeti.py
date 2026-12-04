from __future__ import annotations

import shutil
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos


class SonuOzetiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        # makineye bağlı terimler (proje adları, çalışma dizini) yol adında gizli sayılmasın; ev yolu denetimi sürer
        yama = mock.patch("yolharitasi.gizlilik.terimler", return_value={"gizlisozcuk"})
        yama.start()
        self.addCleanup(yama.stop)
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"dosyalar": "a/x.py", "sade": "Birinci iş düzgün"})

    def ozet(self, degisen: list[str], kayit: list[dict[str, object]]) -> dict[str, object]:
        with mock.patch("yolharitasi.git.commitlenmemis", return_value=degisen):
            return kos.sonu_ozeti(self.ayar, kayit)

    def test_dosyalar_madde_basina_ve_sahipsiz(self) -> None:
        o = self.ozet(["a/x.py", "b/y.py", "c/z.py", "yol-haritasi/Roadmap.md"], [])
        kod = str(self.harita().madde(self.bir).kod)
        self.assertEqual(o["commit"]["maddeler"], {kod: ["a/x.py"]})  # type: ignore[index]
        self.assertEqual(o["commit"]["sahipsiz"], ["b/y.py", "c/z.py"])  # type: ignore[index]
        metinler = [s["metin"] for s in o["satirlar"]]  # type: ignore[attr-defined]
        self.assertIn("Birinci iş düzgün: 1 dosya commit'lenmemiş.", metinler)
        self.assertIn("Hiçbir işe bağlı olmayan 2 dosya commit'lenmemiş.", metinler)
        # panel satırı açınca dosyaları listeler (tık editörde açar); yolda çıkan satırlarda dosya alanı yok
        dosya = {s["metin"]: s.get("dosyalar") for s in o["satirlar"]}  # type: ignore[attr-defined]
        self.assertEqual(dosya["Birinci iş düzgün: 1 dosya commit'lenmemiş."], ["a/x.py"])
        self.assertEqual(dosya["Hiçbir işe bağlı olmayan 2 dosya commit'lenmemiş."], ["b/y.py", "c/z.py"])

    def test_dosya_tek_ise_sayilir_kasa_ise_yazilmaz(self) -> None:
        """MOT-HRT-43: iki iş aynı dosyayı istese de tek satır (commit düğmesiyle aynı sahip); harita kasası işe yazılmaz."""
        islem.ekle(self.ayar, "BE-KOS", "İkinci iş", alanlar={"dosyalar": "a/x.py, yol-haritasi/", "sade": "İkinci iş"})
        o = self.ozet(["a/x.py", "yol-haritasi/_durum/olaylar.jsonl"], [])
        self.assertEqual(sum(v.count("a/x.py") for v in o["commit"]["maddeler"].values()), 1)  # type: ignore[index]
        self.assertNotIn("yol-haritasi/_durum/olaylar.jsonl", str(o["commit"]))
        commit = [s for s in o["satirlar"] if s["tur"] == "commit"]  # type: ignore[attr-defined]
        self.assertEqual(len(commit), 1)

    def test_gizli_dosya_ayri_satir(self) -> None:
        from yolharitasi import gizlilik

        p = self.kok / "b" / "ev.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"C:\\Users\\{gizlilik._ev_adi()}\\belgeler\n", encoding="utf-8")
        o = self.ozet(["b/ev.txt"], [])
        self.assertEqual(o["commit"]["sahipsiz"], [])  # type: ignore[index]
        metin = [s["metin"] for s in o["satirlar"]]  # type: ignore[attr-defined]
        self.assertEqual(len(metin), 1)
        self.assertTrue(metin[0].startswith("Kişisel bilgi var, commit düğmesi atlar: b/ev.txt ("), metin[0])
        self.assertEqual(o["satirlar"][0]["dosyalar"], ["b/ev.txt"])  # type: ignore[index]

    def test_yolda_cikanlar_sorun_ret_commit_hatasi_soru(self) -> None:
        k = [
            {"olay": "sorun", "id": self.bir, "neden": "test kırık"},
            {"olay": "bitti_reddi", "id": self.bir, "neden": "kanıt yok"},
            {"olay": "kos_commit_hata", "id": self.bir, "hata": "kilit"},
            {"olay": "kos_kaydet", "id": self.bir, "sonuc": "soru"},
            {"olay": "kos_kaydet", "id": self.bir, "sonuc": "soru"},
        ]
        islem._kutu(self.ayar, self.bir, "?")  # soru hâlâ kişide bekliyor
        o = self.ozet([], k)
        self.assertEqual([s["tur"] for s in o["yolda"]], ["sorun", "ret", "commit_hata", "soru"])  # type: ignore[attr-defined]
        for s in o["yolda"]:  # type: ignore[attr-defined]
            self.assertTrue(s["ne_yapmali"])
            self.assertTrue(s["kod"])
        self.assertEqual(o["commit"]["sayi"], 0)  # type: ignore[index]

    def test_sonradan_kapanan_is_yolda_kalmaz(self) -> None:
        """Ret ya da soru koşuda çıktı, sonra madde kapandı / cevaplandı: satır eskidir, yeni koşuyu beklemeden düşer."""
        k = [
            {"olay": "bitti_reddi", "id": self.bir, "neden": "testler geçmemiş"},
            {"olay": "kos_kaydet", "id": self.bir, "sonuc": "soru"},
        ]
        self.assertEqual([s["tur"] for s in self.ozet([], k)["yolda"]], ["ret"])  # type: ignore[attr-defined]
        islem._kutu(self.ayar, self.bir, "x")
        self.assertEqual(self.ozet([], k)["yolda"], [])

    def test_temiz_agac_bos(self) -> None:
        o = self.ozet([], [])
        self.assertEqual(o["satirlar"], [])

    def test_rapor_iki_bolum_ne_yapmali(self) -> None:
        k = [{"olay": "sorun", "id": self.bir, "neden": "test kırık"}]
        with (
            mock.patch("yolharitasi.git.commitlenmemis", return_value=["b/y.py"]),
            mock.patch("yolharitasi.olay.oku", return_value=k),
        ):
            metin = kos.rapor_yaz(self.ayar, 0, "bitti")
        self.assertIn("## Commit'lenmemiş değişiklikler", metin)
        self.assertIn("Hiçbir işe bağlı olmayan 1 dosya commit'lenmemiş. Ne yapmalı: Hangi işe ait olduğuna bak.", metin)
        self.assertIn("## Yolda çıkanlar", metin)
        self.assertIn("Ne yapmalı: Sorunu çöz ya da kapat.", metin)

    def test_rapor_temizse_bolum_yok(self) -> None:
        with mock.patch("yolharitasi.git.commitlenmemis", return_value=[]):
            metin = kos.rapor_yaz(self.ayar, 0, "bitti")
        self.assertNotIn("## Yolda çıkanlar", metin)
        self.assertNotIn("## Commit'lenmemiş değişiklikler", metin)


class SonuBolumleriTesti(KasaTesti):
    def test_durum_ve_devir_ayni_satirlari_verir(self) -> None:
        from yolharitasi import devir

        with mock.patch("yolharitasi.git.commitlenmemis", return_value=["zz/q.py"]):
            durum = kos.durum_metni(self.ayar)
            kart = devir.kart(self.ayar, yaz=False)
        self.assertIn("## Commit'lenmemiş değişiklikler", durum)
        self.assertIn("Hiçbir işe bağlı olmayan 1 dosya commit'lenmemiş.", durum)
        self.assertIn("Commit  Hiçbir işe bağlı olmayan 1 dosya commit'lenmemiş.", kart)

    def test_bolum_bos_ozette_yok(self) -> None:
        self.assertEqual(kos.sonu_bolumleri({"satirlar": []}), [])


class UcYerAyniSatirTesti(SonuOzetiTesti):
    """MOT-KOS-49b / MOT-KOS-57: rapor bölümleri, durum çıktısı ve panel aynı koşu sonu satırlarını gösterir."""

    def test_rapor_durum_panel_ayni_satirlar(self) -> None:
        from yolharitasi import haritaveri
        from yolharitasi.harita import Harita

        k = [
            {"olay": "kos_sur_basla"},
            {"olay": "sorun", "id": self.bir, "neden": "test kırık"},
            {"olay": "bitti_reddi", "id": self.bir, "neden": "kanıt yok"},
        ]
        with (
            mock.patch("yolharitasi.git.commitlenmemis", return_value=["a/x.py", "b/y.py"]),
            mock.patch("yolharitasi.olay.oku", return_value=k),
        ):
            ozet = kos.sonu_ozeti(self.ayar)
            beklenen = [ln for ln in kos.sonu_bolumleri(ozet) if ln.startswith("- ")]
            rapor = kos.rapor_yaz(self.ayar, 0, "bitti")
            durum = kos.durum_metni(self.ayar)
            panel = haritaveri.pano(self.ayar, Harita.yukle(self.ayar))["kosu_sonu"]
        self.assertEqual(len(beklenen), 4)  # 2 commit + sorun + ret
        for ln in beklenen:
            self.assertIn(ln, rapor)
            self.assertIn(ln, durum)
        ortak = panel["satirlar"][: len(ozet["satirlar"])]
        self.assertEqual(ortak, ozet["satirlar"])
        self.assertEqual(panel["sayi"], len(panel["satirlar"]))
        self.assertTrue(all(s["tur"] in ("acik_sorun", "bekleyen_soru") for s in panel["satirlar"][len(ortak) :]))
