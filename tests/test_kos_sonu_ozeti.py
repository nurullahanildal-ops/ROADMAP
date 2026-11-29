from __future__ import annotations

import shutil
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos


class SonuOzetiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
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

    def test_yolda_cikanlar_sorun_ret_commit_hatasi_soru(self) -> None:
        k = [
            {"olay": "sorun", "id": self.bir, "neden": "test kırık"},
            {"olay": "bitti_reddi", "id": self.bir, "neden": "kanıt yok"},
            {"olay": "kos_commit_hata", "id": self.bir, "hata": "kilit"},
            {"olay": "kos_kaydet", "id": self.bir, "sonuc": "soru"},
            {"olay": "kos_kaydet", "id": self.bir, "sonuc": "soru"},
        ]
        o = self.ozet([], k)
        self.assertEqual([s["tur"] for s in o["yolda"]], ["sorun", "ret", "commit_hata", "soru"])  # type: ignore[attr-defined]
        for s in o["yolda"]:  # type: ignore[attr-defined]
            self.assertTrue(s["ne_yapmali"])
            self.assertTrue(s["kod"])
        self.assertEqual(o["commit"]["sayi"], 0)  # type: ignore[index]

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
