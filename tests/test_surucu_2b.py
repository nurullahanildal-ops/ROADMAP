from __future__ import annotations

import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import fikir, kutu, surucu
from yolharitasi.hata import YhHata

SAHTE = r'''
import json, os, sys
sys.stdin.buffer.read()
gunluk, merdiven = sys.argv[1], sys.argv[2]
arac = sys.argv[sys.argv.index("--tools") + 1]
with open(gunluk, "a", encoding="utf-8") as f:
    f.write(json.dumps({"arac": arac, "kok": os.getcwd()}) + "\n")
if "WebSearch" in arac:
    metin = "## Dış tarama\n| depo | yıldız | son güncelleme | lisans | dil | uyum (0–3) | karar | not |\n" \
        "|---|---|---|---|---|---|---|---|\n| a/b | 1 | 2026-01-01 | MIT | Python | 2 | ilham | serbest |\n" \
        "## Seçilen yol\ndış yol"
else:
    metin = f"merdiven: {merdiven}\n## İç tarama\nprojede yok\n## Seçilen yol\niç yol\n## Kabul\nalınmaz"
kul = {"input_tokens": 10, "output_tokens": 5}
for o in ({"type": "assistant", "message": {"id": "1", "content": [], "usage": kul}},
          {"type": "result", "result": metin, "usage": kul}):
    sys.stdout.buffer.write((json.dumps(o) + "\n").encode())
'''


class ArastirmaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kutu.dosya().unlink(missing_ok=True)
        self.addCleanup(lambda: kutu.dosya().unlink(missing_ok=True))
        self.betik = self.kok / "sahte_claude.py"
        self.betik.write_text(SAHTE, encoding="utf-8")
        self.gunluk = self.kok / "sahte.jsonl"

    def _ag_yaz(self, ag: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        metin = t.read_text(encoding="utf-8")
        if "[arastirma]" in metin:
            metin = re.sub(r'(?m)^ag = .*$', f'ag = "{ag}"', metin)
        else:
            metin += f'\n[arastirma]\nag = "{ag}"\n'
        t.write_text(metin, encoding="utf-8", newline="\n")
        self.assertEqual(self.ayar.ham["arastirma"]["ag"], ag)

    def _hazir(self, ag: str, merdiven: str = "5") -> str:
        self._ag_yaz(ag)
        komut = f'"{sys.executable}" "{self.betik}" "{self.gunluk}" {merdiven}'
        yama = mock.patch.dict(os.environ, {"YH_CLAUDE": komut})
        yama.start()
        self.addCleanup(yama.stop)
        kimlik = str(surucu.baslat(self.ayar, "site yap")["kimlik"])
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["adim"], "arastir")
        return kimlik

    def _cagrilar(self) -> list[dict[str, str]]:
        if not self.gunluk.is_file():
            return []
        return [json.loads(s) for s in self.gunluk.read_text(encoding="utf-8").splitlines()]

    def test_izinli_iki_ayri_oturum_karta_yazar(self) -> None:
        kimlik = self._hazir("izinli")
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c["adim"], "kart")
        k = fikir.kart_bul(self.ayar, c["arastir"]["fikir"])
        self.assertEqual(k.on.get("merdiven"), "5")
        self.assertEqual([d.ad for d in k.depolar()], ["a/b"])
        self.assertEqual(k.secilen_yol(), "dış yol")
        self.assertTrue(k.dolu("İç tarama"))
        self.assertFalse(k.dolu("Kabul"))  # araştırma bölümü olmayan başlık karta girmez
        ic, dis = self._cagrilar()
        self.assertEqual((ic["arac"], dis["arac"]), (surucu.IC_ARACLAR, surucu.DIS_ARACLAR))
        self.assertNotEqual(Path(dis["kok"]).resolve(), self.kok.resolve())
        self.assertEqual((c["arastir"]["token"], c["arastir"]["cikti"]), (20, 10))
        self.assertGreater(c["arastir"]["sure_sn"], 0)

    def test_kapali_aga_cikmaz(self) -> None:
        kimlik = self._hazir("kapali")
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual([x["arac"] for x in self._cagrilar()], [surucu.IC_ARACLAR])
        k = fikir.kart_bul(self.ayar, c["arastir"]["fikir"])
        self.assertIn(surucu.AG_KAPALI_NOTU, "\n".join(k.bolumler["Dış tarama"]))
        self.assertEqual(k.depolar(), [])

    def test_merdiven_erken_durursa_dis_tarama_yok(self) -> None:
        kimlik = self._hazir("izinli", "1")
        surucu.surdur(self.ayar, kimlik)
        self.assertEqual(len(self._cagrilar()), 1)

    def test_sor_kutudan_sorar_hayir_agi_acmaz(self) -> None:
        kimlik = self._hazir("sor")
        c = surucu.surdur(self.ayar, kimlik)
        self.assertEqual(c["bekliyor"], "kutu")
        self.assertEqual(self._cagrilar(), [])
        kutu.kapat(c["sorular"][0]["kutu"], surucu.AG_HAYIR)
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["arastir"]["ag"], "kapali")
        self.assertEqual(len(self._cagrilar()), 1)

    def test_sor_evet_agi_acar(self) -> None:
        kimlik = self._hazir("sor")
        c = surucu.surdur(self.ayar, kimlik)
        kutu.kapat(c["sorular"][0]["kutu"], surucu.AG_EVET)
        self.assertEqual(surucu.surdur(self.ayar, kimlik)["arastir"]["ag"], "izinli")
        self.assertEqual(len(self._cagrilar()), 2)

    def test_hata_adimda_kalir_ikinci_kart_acmaz(self) -> None:
        kimlik = self._hazir("kapali", "x")  # merdiven satırı geçersiz
        for _ in range(2):
            with self.assertRaises(YhHata):
                surucu.surdur(self.ayar, kimlik)
        self.assertEqual(surucu.oku(self.ayar, kimlik)["adim"], "arastir")
        self.assertEqual(len(fikir.kartlar(self.ayar)), 1)


if __name__ == "__main__":
    unittest.main()
