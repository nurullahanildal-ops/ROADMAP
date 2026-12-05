"""MOT-BAS-33a: kalem başına öneri; ölü ve kopya kod haritaya madde olur."""

from __future__ import annotations

import json
import unittest
from typing import Any

from tests.ornek import KasaTesti
from yolharitasi import toplama, toplama_olu, toplama_oneri
from yolharitasi.hata import YhHata
from yolharitasi.toplama_git import DOSYA_SINIRI


def kalem(tur: str, **ayrinti: Any) -> dict[str, Any]:
    return {"id": f"{tur}-1", "tur": tur, "ad": f"{tur}-ad", "ozet": "", "oneri": "", "neden": "", "ayrinti": ayrinti}


def o(tur: str, **ayrinti: Any) -> str:
    return toplama_oneri.oneri(kalem(tur, **ayrinti))[0]


class KuralTesti(unittest.TestCase):
    def test_dal(self) -> None:
        self.assertEqual(o("dal", birlesme="birlesmis"), "arsivle_sil")
        self.assertEqual(o("dal", birlesme="icerik_anada"), "arsivle_sil")
        self.assertEqual(o("dal", birlesme="birlesmemis", onde=2, geride=0, yas_gun=3), "birlestir")
        self.assertEqual(o("dal", birlesme="birlesmemis", onde=2, geride=5, yas_gun=3), "birlestir")
        self.assertEqual(o("dal", birlesme="birlesmemis", onde=2, geride=5, yas_gun=400), "dondur")
        self.assertEqual(o("dal", birlesme="birlesmemis", onde=2, geride=900, yas_gun=10), "kisiye")
        self.assertEqual(o("dal", birlesme="birlesmemis", onde=1, geride=0, yas_gun=None, yer="ayrik"), "birlestir")
        self.assertEqual(o("dal", birlesme=""), "kisiye")

    def test_stash_worktree_commitsiz(self) -> None:
        self.assertEqual(o("stash", dosya_sayisi=2, taban_anada=True), "tasi")
        self.assertEqual(o("stash", dosya_sayisi=2, taban_anada=False), "kisiye")
        self.assertEqual(o("stash", dosya_sayisi=0, taban_anada=True), "arsivle_sil")
        self.assertEqual(o("worktree", kilitli=True, commitsiz=3), "kisiye")
        self.assertEqual(o("worktree", kilitli=False, commitsiz=3, onde=0), "tasi")
        self.assertEqual(o("worktree", kilitli=False, commitsiz=0, onde=2), "birlestir")
        self.assertEqual(o("worktree", kilitli=False, commitsiz=0, onde=0, budanabilir=True), "arsivle_sil")
        self.assertEqual(o("commitsiz", dosya_sayisi=1), "tasi")

    def test_olu_envanterden_oneriye_kesik_listede_de(self) -> None:
        """İz, kalemde saklanan bulgu sınırının ötesinde kalsa da öneri `kisiye` olur."""
        b: list[dict[str, Any]] = [
            {"dosya": "a.py", "satir": i, "tur": "kullanılmayan işlev", "ad": f"f{i}", "guven": 90}
            for i in range(DOSYA_SINIRI + 1)
        ]
        self.assertEqual(toplama_oneri.oneri(toplama_olu.kalemler({"bulgular": b})[0])[0], "arsivle_sil")
        b[-1].update(iz=["x.toml:1"], guven=50)
        on, neden = toplama_oneri.oneri(toplama_olu.kalemler({"bulgular": b})[0])
        self.assertEqual(on, "kisiye")
        self.assertIn("metin olarak", neden)

    def test_kopya_klasor(self) -> None:
        self.assertEqual(o("kopya_klasor", dosya_sayisi=0), "arsivle_sil")
        self.assertEqual(o("kopya_klasor", dosya_sayisi=4, ayni=4, farkli=0, yok=0), "arsivle_sil")
        self.assertEqual(o("kopya_klasor", dosya_sayisi=4, ayni=3, farkli=0, yok=1), "tasi")
        self.assertEqual(o("kopya_klasor", dosya_sayisi=4, ayni=2, farkli=1, yok=1), "kisiye")

    def test_olu_kopya_ve_bilinmeyen(self) -> None:
        self.assertEqual(o("olu_kod", izli=0, en_az_guven=80), "arsivle_sil")
        self.assertEqual(o("olu_kod", izli=0, en_az_guven=79), "kisiye")
        self.assertEqual(o("olu_kod", izli=1, en_az_guven=100), "kisiye")
        self.assertEqual(o("olu_kod"), "kisiye")  # güven bilgisi yok: silme önerilmez
        self.assertEqual(o("kopya_kod"), "kisiye")
        self.assertEqual(o("yeni_tur"), "kisiye")
        self.assertEqual(toplama_oneri.oneri({"tur": "dal", "ayrinti": "bozuk"})[0], "kisiye")

    def test_her_oneri_gecerli_ve_nedenli(self) -> None:
        for tur in ("dal", "stash", "worktree", "commitsiz", "kopya_klasor", "olu_kod", "kopya_kod", "x"):
            on, neden = toplama_oneri.oneri(kalem(tur))
            self.assertIn(on, toplama.ONERILER)
            self.assertTrue(neden)


class DosyaTesti(KasaTesti):
    def yaz(self, kalemler: list[dict[str, Any]]) -> None:
        yol = toplama.veri_yolu(self.ayar)
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps({"uretildi": "x", "envanter": {}, "kalemler": kalemler}), encoding="utf-8", newline="\n")

    def test_oner_yazar_karar_dokunulmaz(self) -> None:
        self.yaz([kalem("dal", birlesme="birlesmis"), kalem("olu_kod", izli=0, en_az_guven=90)])
        onay = toplama.onay_yolu(self.ayar)
        onay.write_text('{"dal-1": {"karar": "onay"}}', encoding="utf-8")
        sonuc = toplama_oneri.oner(self.ayar)
        self.assertEqual(sonuc["sayi"], {"arsivle_sil": 2})
        veri = json.loads(toplama.veri_yolu(self.ayar).read_text(encoding="utf-8"))
        self.assertEqual([k["oneri"] for k in veri["kalemler"]], ["arsivle_sil", "arsivle_sil"])
        self.assertTrue(all(k["neden"] for k in veri["kalemler"]))
        self.assertEqual(onay.read_text(encoding="utf-8"), '{"dal-1": {"karar": "onay"}}')

    def test_veri_yoksa_hata(self) -> None:
        with self.assertRaises(YhHata):
            toplama_oneri.oner(self.ayar)

    def test_panel_oneriyi_okur(self) -> None:
        self.yaz([kalem("dal", birlesme="birlesmemis", onde=1, geride=0, yas_gun=1)])
        toplama_oneri.oner(self.ayar)
        self.assertEqual(toplama.panel(self.ayar)["kalemler"][0]["oneri"], "birlestir")

    def test_maddeler_olu_ve_kopya_kod_bir_kez(self) -> None:
        self.yaz([kalem("dal", birlesme="birlesmis"), kalem("olu_kod"), kalem("kopya_kod")])
        acilan = toplama_oneri.maddeler(self.ayar, "BE-SES")
        self.assertEqual(len(acilan), 2)
        self.assertEqual(toplama_oneri.maddeler(self.ayar, "BE-SES"), [])  # ikinci kez açılmaz
        veri = json.loads(toplama.veri_yolu(self.ayar).read_text(encoding="utf-8"))
        kodlar = {k["tur"]: k.get("madde") for k in veri["kalemler"]}
        self.assertIsNone(kodlar["dal"])
        self.assertTrue(kodlar["olu_kod"] and kodlar["kopya_kod"])
        h = self.harita()
        self.assertEqual(h.madde(kodlar["olu_kod"]).baslik[:9], "Ölü kod t")


if __name__ == "__main__":
    unittest.main()
