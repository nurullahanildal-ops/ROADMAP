"""Proje sohbeti (`--resume` + kompakt yedek) ve çok projeli bildirim gelen kutusu sınamaları."""

from __future__ import annotations

import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

from yolharitasi import ayar as ayar_modulu
from yolharitasi import cli, proje_sohbet
from yolharitasi.dosya import gecici_sil
from yolharitasi.hata import YhHata


def _yanit(ok: bool = True, metin: str = "tamam", sid: str = "s-1") -> SimpleNamespace:
    return SimpleNamespace(ok=ok, ozet=metin, oturum_kimligi=sid, motor="claude", model="m", maliyet_usd=0.0, hata="olmadı")


class ProjeSohbetBildirimTest(unittest.TestCase):
    def setUp(self) -> None:
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(gecici_sil, self.d)
        self.ana = self.d / "ana"
        self.p1 = self.d / "p1"
        for p in (self.ana, self.p1):
            (p / "yol-haritasi" / "_durum").mkdir(parents=True)
        (self.ana / ".yolharitasi.toml").write_text(
            '[proje]\nad = "Ana"\nkod = "AN"\n\n[[motor]]\nad = "bir"\nkok = "../p1"\ngrup = "projeler"\n',
            encoding="utf-8",
        )
        self.a = ayar_modulu.yukle(self.ana)

    def _durum_yaz(self, kok: Path, ad: str, veri: dict[str, Any]) -> None:
        (kok / "yol-haritasi" / "_durum" / ad).write_text(json.dumps(veri), encoding="utf-8")

    def test_ilk_mesaj_kompakt_sonraki_resume(self) -> None:
        istekler: list[Any] = []

        def calistirici(istek: Any) -> SimpleNamespace:
            istekler.append(istek)
            return _yanit()

        ilk = proje_sohbet.sohbet_gonder(self.a, "selam", calistirici=calistirici)
        self.assertFalse(ilk["devam_edildi"])
        self.assertIn("Kullanıcı mesajı:", istekler[0].istem)
        ikinci = proje_sohbet.sohbet_gonder(self.a, "devam", calistirici=calistirici)
        self.assertTrue(ikinci["devam_edildi"])
        self.assertEqual((istekler[1].istem, istekler[1].oturum_kimligi, istekler[1].oturum_devam), ("devam", "s-1", True))
        self.assertEqual([m["rol"] for m in ikinci["mesajlar"]], ["kisi", "ajan", "kisi", "ajan"])
        self.assertEqual(ikinci["okunmamis"], 1)
        self.assertEqual(proje_sohbet.sohbet_okundu(self.a)["okunmamis"], 0)

    def test_resume_duserse_kompakt_yedek_o_da_duserse_hata(self) -> None:
        self._durum_yaz(self.ana, "sohbet.json", {"oturum_id": "eski", "motor": "claude"})
        cagri: list[bool] = []

        def calistirici(istek: Any) -> SimpleNamespace:
            cagri.append(istek.oturum_devam)
            return _yanit(ok=False)

        r = proje_sohbet.sohbet_gonder(self.a, "x", calistirici=calistirici)
        self.assertEqual(cagri, [True, False])
        self.assertEqual((r["durum"], r["son_hata"], r["oturum_id"]), ("hata", "olmadı", "eski"))
        with self.assertRaises(YhHata):
            proje_sohbet.sohbet_gonder(self.a, "  ", calistirici=calistirici)

    def test_gelen_kutusu_projeleri_toplar_bayat_calisani_saymaz(self) -> None:
        self._durum_yaz(self.ana, "sohbet.json", {"durum": "calisiyor", "guncelleme": time.time() - 7200})
        self._durum_yaz(self.p1, "harita.json", {"pano": {"kisiden": {"sorular": [{"kod": "B-1", "soru": "Renk?"}]}}})
        yanit = [{"id": "a-1", "rol": "ajan", "metin": "bitti"}]
        self._durum_yaz(self.p1, "sohbet.json", {"durum": "hazir", "guncelleme": time.time(), "okunmamis": 1, "mesajlar": yanit})
        r = proje_sohbet.bildirim_kutusu(self.a)
        self.assertEqual([(b["proje"], b["tur"]) for b in r["bildirimler"]], [("bir", "sohbet"), ("bir", "soru")])
        self.assertEqual(r["calisanlar"], [])

    def test_cli_tire_ile_baslayan_mesaj(self) -> None:
        # eklentinin argüman sırası: seçenekler, `--`, gonder, metin
        with mock.patch.object(proje_sohbet, "sohbet_gonder", return_value=proje_sohbet.sohbet_durum(self.a)) as g:
            kod = cli.main(["--kok", str(self.ana), "sohbet", "--json", "--motor", "claude", "--", "gonder", "--yeni değil"])
        self.assertEqual(kod, 0)
        self.assertEqual(g.call_args.args[1], "--yeni değil")
        self.assertEqual((g.call_args.kwargs["motor"], g.call_args.kwargs["yeni_oturum"]), ("claude", False))


if __name__ == "__main__":
    unittest.main()
