"""Yarım proje ağacı: büyük dal alt klasörlerine bölünür (MOT-BAS-16).

İkinci projenin (quest3_kask) biçimi: tek `src/` altında 173 kod dosyası; doğrudan betikler + sürüm / bölüm klasörleri
(`ironman/`, `k16/`, `k17/`). Tek dal olarak ağaca dökülünce yarım iş ve geçmiş tek yığına düşüyordu.
"""

from __future__ import annotations

import shutil
import subprocess
import unittest
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import bosluk, yarim
from yolharitasi.dogrula import dogrula


@unittest.skipIf(shutil.which("git") is None, "git yok")
class BolmeTesti(KasaTesti):
    def git(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
            cwd=self.kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return r.stdout

    def yaz(self, goreli: str, metin: str = "X = 1\n") -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        for i in range(20):
            self.yaz(f"src/im_k{i:02}.py")
        for i in range(40):
            self.yaz(f"src/ironman/parca_{i:02}.py")
        for i in range(10):
            self.yaz(f"src/ironman/v2/kenar_{i:02}.py")
        for k in ("k16", "k17"):
            for i in range(10):
                self.yaz(f"src/{k}/adim_{i:02}.py")
        self.yaz("src/az/tek.py")
        self.yaz("src/az/iki.py")  # 2 dosya < BOL_EN_AZ: src'de kalır
        for i in range(5):
            self.yaz(f"motor/m{i}.py")
        self.yaz("motor/alt/a.py")  # küçük dal bölünmez
        self.git("init", "-q", "-b", "ana")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "ilk: kask")
        self.yaz("src/k16/adim_00.py", "X = 2\n")
        self.git("commit", "-q", "-am", "k16: adım düzeltme")
        self.yaz("src/k17/adim_01.py", "X = 3\n")
        self.yaz("src/k17/adim_02.py", "X = 3\n")
        self.yaz("src/im_k00.py", "X = 4\n")

    def dal(self, t: yarim.Taslak, yol: str) -> yarim.Dal:
        return next(d for d in t.dallar if d.yol == yol)

    def test_buyuk_dal_alt_klasorlere_bolunur(self) -> None:
        t = yarim.taslak(self.ayar)
        yollar = [d.yol for d in t.dallar]
        self.assertEqual(yollar, ["motor", "src", "src/ironman", "src/ironman/v2", "src/k16", "src/k17"])
        sayi = {d.yol: d.dosya for d in t.dallar}
        self.assertEqual(sayi["src"], 22, "doğrudan betikler + 2 dosyalı az/ üst dalda")
        self.assertEqual(sayi["src/ironman"], 40, "40 eşik: üstü bölünür; v2 iç içe bölündü")
        self.assertEqual((sayi["src/ironman/v2"], sayi["src/k16"], sayi["motor"]), (10, 10, 6))
        self.assertEqual(sum(sayi.values()), 98, "kayıpsız: her dosya tek dalda (20+2+40+10+10+10+6)")
        self.assertEqual(self.dal(t, "src/k16").ad, "k16")
        kodlar = [d.kod for d in t.dallar]
        self.assertEqual(len(set(kodlar)), len(kodlar), kodlar)
        self.assertTrue(self.dal(t, "src/k17").kod.endswith("-K17"), kodlar)

    def test_gecmis_ve_degisen_kendi_dalinda(self) -> None:
        t = yarim.taslak(self.ayar)

        def biten(yol: str) -> str:
            return next(y.baslik for y in self.dal(t, yol).yapraklar if y.kutu == "x")

        self.assertTrue(biten("src/k16").startswith("Biten: 2 commit"), biten("src/k16"))
        self.assertTrue(biten("src").startswith("Biten: 1 commit"), "alt dalın commit'i üst dala sayılmaz")
        self.assertTrue(biten("src/k17").startswith("Biten: 1 commit"))

        def degisen(yol: str) -> list[str]:
            return [y.baslik for y in self.dal(t, yol).yapraklar if y.anahtar.startswith("yarim:degisen:")]

        self.assertEqual(degisen("src/k17"), ["Commit'lenmemiş iş: 2 dosya"])
        self.assertEqual(degisen("src"), ["Commit'lenmemiş iş: 1 dosya"])
        self.assertEqual(degisen("src/k16"), [])
        self.assertEqual([y.kutu for y in self.dal(t, "src/k17").yapraklar if y.anahtar.startswith("yarim:degisen:")], ["/"])

    def test_uygula_alt_dal_notu_yeniden_eklemez(self) -> None:
        r = yarim.uygula(self.ayar)
        self.assertEqual(r["yeni_alan"], 6)
        h = self.harita()
        notlar = {n.on_str("yol"): n for n in h.notlar if n.on_str("kaynak_tur") == "yarim"}
        self.assertIn("src/ironman/v2", notlar)
        self.assertEqual(notlar["src/k16"].yol.name, "src · k16.md")
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])
        ikinci = yarim.uygula(self.ayar)
        self.assertEqual((ikinci["yeni_alan"], ikinci["madde"]), (0, 0))

    def test_bolunmeden_yazilmis_dal_korunur(self) -> None:
        with mock.patch.object(yarim, "BOL_ESIGI", 10**6):
            yarim.uygula(self.ayar)
        self.assertEqual(sorted(d.yol for d in yarim.taslak(self.ayar).dallar), ["motor", "src"])
        r = yarim.uygula(self.ayar)
        self.assertEqual((r["yeni_alan"], r["madde"]), (0, 0), "eski tek dal bölünmez, yaprak ikilenmez")

    def test_tek_sarici_klasor_atlanir(self) -> None:
        shutil.rmtree(self.kok / "src")
        for i in range(45):
            self.yaz(f"lib/paket/m{i:02}.py")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "lib")
        t = yarim.taslak(self.ayar)
        self.assertEqual([d.yol for d in t.dallar], ["lib/paket", "motor"], "dosyasız sarıcı (lib) dal olmaz")

    def test_bosluk_duzen_sorusu_ust_klasore_bakar(self) -> None:
        shutil.rmtree(self.kok / "src")
        for i in range(30):
            self.yaz(f"kask/b{i:02}.py")
        for i in range(15):
            self.yaz(f"kask/k16/a{i:02}.py")
        self.assertIn("kask/k16", yarim.dal_yollari(self.ayar, yarim.kod_dosyalari(self.ayar))[0])
        yollar, _ = yarim.dal_yollari(self.ayar, yarim.kod_dosyalari(self.ayar), bol=False)
        self.assertEqual(yollar, ["kask", "motor"])
        duzen = [c.mevcut for c in bosluk.celiskiler(self.ayar, {}) if c.asama == "duzen"]
        self.assertTrue(duzen, "src yok: kod klasörü eşdeğer")
        self.assertFalse([m for m in duzen if "kask/k16" in m], f"alt dal düzen sorusuna girmez: {duzen}")


if __name__ == "__main__":
    unittest.main()
