"""MOT-BAS-136a: "site yap" notundan koşunun ilk maddeyi almasına kadar bütün yol, insansız.

Yalnız dış uçlar sahtedir: `claude` (YH_CLAUDE betiği), kanal komutu (`[kanal] motor`), koşu sürücüsünün süreci ve
koşudaki işçi. Fikir hattı `yh` komut yüzeyinden sürülür.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, fikir, islem, kos, kutu, surucu

CLAUDE = r'''
import json, sys
istem = sys.stdin.buffer.read().decode("utf-8")
if istem.startswith("Fikir kartını"):
    metin = "## Kabul\nsayfa açılır\n## Boyut gerekçesi\norta\n## Etki\naz\n## Neden hazırı değil\nyok\n" \
        "## Yapı taslağı\nalan: BE-SUR\n- 1 Site\n  - 1a Ana sayfa | sade: ilk sayfa açılır | dosyalar: site/\n"
else:
    metin = "merdiven: 1\n## İç tarama\nvar\n## Sorgular\nsite\n## Seçilen yol\nprojedeki yol"
sys.stdout.buffer.write((json.dumps({"type": "result", "result": metin}) + "\n").encode())
'''

KANAL = r'''
import sys
with open(sys.argv[1], "ab") as f:
    f.write(sys.stdin.buffer.read().strip() + b"\n")
'''


class UctanUcaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        for ad, metin in (("sahte_claude.py", CLAUDE), ("sahte_kanal.py", KANAL)):
            (self.kok / ad).write_text(metin, encoding="utf-8")
        self.giden = self.kok / "kanal.jsonl"
        ortam = mock.patch.dict(
            os.environ, {"YH_EV": ev.name, "YH_CLAUDE": f'"{sys.executable}" "{self.kok / "sahte_claude.py"}"'}
        )
        ortam.start()
        self.addCleanup(ortam.stop)
        kanal = f'"{sys.executable}" "{self.kok / "sahte_kanal.py"}" "{self.giden}"'
        toml = self.kok / ".yolharitasi.toml"
        toml.write_text(
            f"{toml.read_text(encoding='utf-8')}\n[kanal]\nmotor = '{kanal}'\n", encoding="utf-8", newline="\n"
        )
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-SUR", "Sürücü denemesi", "BE")
        self.suruculer: list[list[str]] = []

        def baslat(komut: list[str], gunluk: Path) -> int:
            self.suruculer.append(komut)
            return 4000000 + len(self.suruculer)

        # süreç açan ve süreç yoklayan en alt katman testte kapalı
        for ad, sahte in (("_surucu_baslat", baslat), ("yasiyor", lambda pid: True)):
            yama = mock.patch.object(kos, ad, sahte)
            yama.start()
            self.addCleanup(yama.stop)

    def yh(self, *arg: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), *arg])
        self.assertEqual(kod, 0, cikti.getvalue())
        return cikti.getvalue()

    def surdur(self, kimlik: str) -> dict[str, Any]:
        c: dict[str, Any] = json.loads(self.yh("fikir", "surdur", kimlik, "--json"))
        return c

    def kanaldan(self) -> list[dict[str, Any]]:
        if not self.giden.is_file():
            return []
        return [json.loads(s) for s in self.giden.read_text(encoding="utf-8").splitlines()]

    def test_site_yap_notundan_kosunun_ilk_maddesine(self) -> None:
        bas = json.loads(self.yh("fikir", "baslat", "site yap", "--json", "--ajan", "sesli"))
        kimlik = str(bas["kimlik"])
        self.assertEqual(self.surdur(kimlik)["adim"], "arastir")

        # kutuya soru: kanal komutu aynı kaydı alır, cevap gelmeden hat ilerlemez
        c = self.surdur(kimlik)
        self.assertEqual((c["adim"], c["bekliyor"]), ("arastir", "kutu"))
        (giden,) = self.kanaldan()
        self.assertEqual((giden["kimlik"], giden["soru"]), (c["sorular"][0]["kutu"], surucu.AG_SORUSU))
        self.assertEqual(self.surdur(kimlik)["bekliyor"], "kutu")
        self.assertEqual(len(self.kanaldan()), 1)

        # cevap telefondan şık numarasıyla gelir; kart araştırılır, yazılır, doğrulanır, yerleşir
        sira = giden["secenekler"].index(surucu.AG_HAYIR) + 1
        self.yh("cevap", giden["kimlik"], str(sira), "--kanal", "telefon")
        self.assertEqual(self.surdur(kimlik)["adim"], "kart")
        self.assertEqual(self.surdur(kimlik)["adim"], "dogrula")
        self.assertEqual(self.surdur(kimlik)["adim"], "yerlestir")
        c = self.surdur(kimlik)
        self.assertEqual((c["adim"], c["yerlestir"]["alan"]), ("kos", "BE-SUR"))
        fid = surucu.oku(self.ayar, kimlik)["fikir"]
        self.assertEqual(fikir.kart_bul(self.ayar, fid).durum, "yerlesti")
        maddeler = c["yerlestir"]["maddeler"]
        self.assertTrue(maddeler)
        self.assertEqual(kutu.bekleyenler(), [])

        # koşu devredilir ve ilk iş olarak fikrin maddesini alır
        c = self.surdur(kimlik)
        self.assertEqual(c["bekliyor"], "kos")
        self.assertEqual(len(self.suruculer), 1)
        paketler: list[str] = []

        def isci(ayar: Any, istem: str, model: str, efor: str) -> tuple[int, str]:
            paketler.append(istem)
            return 0, "durum: kapanmadı"

        with contextlib.redirect_stdout(io.StringIO()):
            kos.sur(self.ayar, calistir=isci, kip="kos")
        self.assertTrue(paketler, "koşu hiç madde almadı")
        self.assertTrue(any(f"PAKET {m}" in paketler[0] for m in maddeler), paketler[0][:200])


if __name__ == "__main__":
    unittest.main()
