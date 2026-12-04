from __future__ import annotations

import json
import os
import re
import sys
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import fikir, kutu, surucu

SAHTE = r'''
import json, sys
istem = sys.stdin.buffer.read().decode("utf-8")
kip = open(sys.argv[1], encoding="utf-8").read()
if istem.startswith("Fikir kartını"):
    metin = "## Kabul\nçalışır\n## Boyut gerekçesi\norta\n## Etki\naz\n## Neden hazırı değil\nyok\n"
    if kip != "eksik" or "Önceki doğrulama" in istem:
        metin += "## Yapı taslağı\nalan: " + ("YOK-ALAN" if kip == "alan" else "UI-AJN") + "\n- 1 Site\n  - 1a Ana sayfa\n"
else:
    metin = "merdiven: 1\n## İç tarama\nvar\n## Sorgular\nsite\n## Seçilen yol\nprojedeki yol"
sys.stdout.buffer.write((json.dumps({"type": "result", "result": metin}) + "\n").encode())
'''


class ZincirTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))
        betik = self.kok / "sahte_claude.py"
        betik.write_text(SAHTE, encoding="utf-8")
        self.kip = self.kok / "kip.txt"
        yama = mock.patch.dict(os.environ, {"YH_CLAUDE": f'"{sys.executable}" "{betik}" "{self.kip}"'})
        yama.start()
        self.addCleanup(yama.stop)
        ag = mock.patch.object(fikir, "github_getir", return_value=None)
        ag.start()
        self.addCleanup(ag.stop)

    def _karta_kadar(self, kip: str, ag: str = "izinli") -> str:
        self.kip.write_text(kip, encoding="utf-8")
        t = self.kok / ".yolharitasi.toml"
        metin = re.sub(r"(?ms)^\[arastirma\].*?(?=^\[|\Z)", "", t.read_text(encoding="utf-8"))
        t.write_text(f'{metin}\n[arastirma]\nag = "{ag}"\n', encoding="utf-8", newline="\n")
        kimlik = str(surucu.baslat(self.ayar, "site yap")["kimlik"])
        surucu.surdur(self.ayar, kimlik)  # soru
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["adim"], "kart")
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["adim"], "dogrula")
        return kimlik

    def _fikir(self, kimlik: str) -> fikir.Kart:
        return fikir.kart_bul(self.ayar, surucu.oku(self.ayar, kimlik)["fikir"])

    def test_zincir_yerlestirir(self) -> None:
        kimlik = self._karta_kadar("tam")
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["adim"], "yerlestir")
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual((c["adim"], c["yerlestir"]["alan"]), ("kos", "UI-AJN"))
        self.assertEqual(len(c["yerlestir"]["maddeler"]), 2)
        self.assertEqual(self._fikir(kimlik).durum, "yerlesti")
        self.assertEqual(kutu.bekleyenler(), [])

    def test_dogrulama_duserse_kutu_yeniden_dene_duzeltir(self) -> None:
        kimlik = self._karta_kadar("eksik")
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual((c["adim"], c["bekliyor"]), ("dogrula", "kutu"))
        self.assertIn("Yapı taslağı", c["sorular"][0]["soru"])
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["bekliyor"], "kutu")  # cevapsız ilerlemez
        kutu.kapat(c["sorular"][0]["kutu"], surucu.YENIDEN)
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["adim"], "kart")
        surucu.surdur(self.ayar, kimlik)
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["adim"], "yerlestir")
        biten = surucu.oku(self.ayar, kimlik)["biten"]
        self.assertEqual(len(biten), len(set(biten)))

    def test_havuz_cevabi_bitirir(self) -> None:
        kimlik = self._karta_kadar("eksik")
        c = surucu.surdur(self.ayar, kimlik)
        kutu.kapat(c["sorular"][0]["kutu"], surucu.HAVUZ)
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["durum"], "bitti")
        self.assertEqual(self._fikir(kimlik).durum, "havuz")

    def test_gecersiz_alan_kisiye_sorulur(self) -> None:
        kimlik = self._karta_kadar("alan")
        surucu.surdur(self.ayar, kimlik)  # dogrula
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual((c["adim"], c["bekliyor"]), ("yerlestir", "kutu"))
        self.assertEqual(self._fikir(kimlik).durum, "kanitli")
        kutu.kapat(c["sorular"][0]["kutu"], "ui-ajn")
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual((c["adim"], c["yerlestir"]["karar"]), ("kos", "KISI"))

    def test_ag_kapali_yerlestirme_onay_ister(self) -> None:
        kimlik = self._karta_kadar("tam", "kapali")
        kayit = surucu.oku(self.ayar, kimlik)
        surucu.surdur(self.ayar, kimlik)  # dogrula (merdiven 1: depo gerekmez)
        self.assertEqual(kayit["adim"], "dogrula")
        k = self._fikir(kimlik)
        fikir._durum_yaz(k, k.durum, dogrulandi="hayir")
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c["bekliyor"], "kutu")
        self.assertIn("doğrulanmadı", c["sorular"][0]["soru"])
        json.dumps(c)


if __name__ == "__main__":
    unittest.main()
