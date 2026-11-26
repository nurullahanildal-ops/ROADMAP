"""Yarım projede mimari denetim, 3. soru: dosya yapısı ↔ çekirdek (MOT-BAS-10c)."""

from __future__ import annotations

import contextlib
import io
import shutil
import subprocess
import unittest

from tests.ornek import KasaTesti
from yolharitasi import sira, yapi
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.hata import YhHata


class YapiTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str = "x = 1\n") -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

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

    def bul(self, d: yapi.Denetim, parca: str) -> yapi.Bulgu:
        x = [b for b in d.bulgular if parca in b.baslik]
        self.assertEqual(len(x), 1, f"{parca}: {[b.baslik for b in d.bulgular]}")
        return x[0]

    def cekirdek(self, d: yapi.Denetim) -> dict[str, tuple[str, list[str]]]:
        return {c.yol: (c.durum, c.karsilik) for c in d.cekirdek}

    def daginik(self) -> None:
        """Kökte dağınık kod + test + betik, iki test klasörü, README / CLAUDE.md yok, 21+ kod dosyası."""
        for i in range(6):
            self.yaz(f"modul{i}.py")
        self.yaz("setup.py")  # yapılandırma: kök kod sayılmaz
        self.yaz("test_a.py", "def test_a():\n    pass\n")
        self.yaz("test_b.py", "def test_b():\n    pass\n")
        self.yaz("test/test_c.py", "def test_c():\n    pass\n")
        self.yaz("tests/test_d.py", "def test_d():\n    pass\n")
        for ad in ("kur.sh", "derle.ps1", "temizle.bat"):
            self.yaz(ad, "echo x\n")
        for i in range(12):
            self.yaz(f"motor/m{i}.py")

    def test_temiz_proje_bulgu_yok(self) -> None:
        self.yaz("src/paket/__init__.py", "")
        self.yaz("src/paket/ana.py")
        self.yaz("tests/test_ana.py", "def test_x():\n    pass\n")
        self.yaz("docs/TASARIM.md", "# t\n")
        self.yaz("scripts/kur.sh", "echo\n")
        self.yaz("README.md", "# Örnek\n\nKısa amaç.\n")
        self.yaz(
            "CLAUDE.md",
            "# kurallar\n\n- Klasörler: `src/` kod, `tests/` test\n- Test: `python -m unittest`\n\n"
            "<!-- yh:basla -->\nx\n<!-- yh:bitir -->\n",
        )
        d = yapi.denetle(self.ayar)
        self.assertEqual(d.bulgular, [])
        hepsi_var = dict.fromkeys(("src", "tests", "docs", "scripts"), "var")
        self.assertEqual({k: v[0] for k, v in self.cekirdek(d).items()}, hepsi_var)
        self.assertTrue(all(s.endswith("· var") for s in d.iskelet))
        cikti = yapi.metin(d)
        for ad in ("Çekirdek klasörler", "Kök düzeni", "CLAUDE.md", "Üretilen dosyalar"):
            self.assertIn(f"**{ad}:** temiz", cikti)
        self.assertNotIn("yol-haritasi/", cikti, "harita kasası projenin klasörü sayılmaz")

    def test_daginik_proje_bulgular_ve_iskelet(self) -> None:
        self.daginik()
        d = yapi.denetle(self.ayar)
        c = self.cekirdek(d)
        self.assertEqual(c["src"], ("esdeger", ["motor"]), "kod taşıyan üst klasör src eşdeğeri")
        self.assertEqual(c["tests"], ("var", ["tests"]))
        self.assertEqual(c["docs"][0], "yok")
        kod = self.bul(d, "Kod kökte dağınık: 6 dosya")
        self.assertTrue(kod.buyuk, "kodu taşımak büyük değişiklik (kişi kararı)")
        self.assertIn("`motor/`", kod.oneri, "var olan eşdeğer hedef olur")
        self.assertNotIn("setup.py", kod.kanit)
        self.assertNotIn("test_a.py", kod.kanit)
        self.assertEqual(self.bul(d, "Testler kökte").kanit, ["test_a.py", "test_b.py"])
        self.assertEqual(self.bul(d, "Aynı işe iki klasör").kanit, ["test/", "tests/"])
        self.assertEqual(sorted(self.bul(d, "Betikler kökte").kanit), ["derle.ps1", "kur.sh", "temizle.bat"])
        self.assertEqual(self.bul(d, "Belge klasörü yok").konu, "cekirdek")
        self.bul(d, "README yok")
        self.assertEqual(self.bul(d, "CLAUDE.md yok").konu, "claude")
        self.assertFalse(any(b.buyuk for b in d.bulgular if b is not kod), "yalnız kod taşıma büyük")
        isk = "\n".join(d.iskelet)
        self.assertIn("src/ · kaynak kod · eşdeğer: motor/ (ad korunur)", isk)
        self.assertIn("docs/ · tasarım ve belgeler · aç", isk)
        self.assertIn("scripts/ · yardımcı komutlar (kurulum, derleme) · aç", isk)
        self.assertEqual(d.ozel, [], "test/ çekirdeğin eşdeğeri: projeye özgü değil")
        cikti = yapi.metin(d)
        self.assertIn("Çekirdek önerisi (klasör iskeleti taslağı)", cikti)
        self.assertIn("[büyük] Kod kökte dağınık", cikti)
        self.assertLessEqual(len(cikti), 3072)

    def test_kucuk_proje_docs_scripts_gerekmez_esdeger_adlar(self) -> None:
        self.yaz("lib/ana.py")
        self.yaz("spec/test_ana.py", "def test_x():\n    pass\n")
        self.yaz("README.md", "# x\n\ny\n")
        d = yapi.denetle(self.ayar)
        c = self.cekirdek(d)
        self.assertEqual((c["src"], c["tests"]), (("esdeger", ["lib"]), ("esdeger", ["spec"])))
        self.assertFalse(any(b.konu == "cekirdek" for b in d.bulgular), "küçük projede docs / scripts şart değil")
        self.assertIn("docs/ · tasarım ve belgeler · gerek yok (şimdilik)", d.iskelet)
        self.assertIn("tests/ · testler · eşdeğer: spec/ (ad korunur)", d.iskelet)

    def test_claude_md_eksikleri_ve_kalabalik_kok(self) -> None:
        self.yaz("src/ana.py")
        self.yaz("tests/test_ana.py", "def test_x():\n    pass\n")
        self.yaz("README.md", "# x\n\ny\n")
        self.yaz("CLAUDE.md", "# kurallar\n\nKısa.\n")
        for i in range(26):
            self.yaz(f"not{i}.txt", "x\n")
        d = yapi.denetle(self.ayar)
        b = self.bul(d, "CLAUDE.md eksik")
        self.assertEqual(b.baslik, "CLAUDE.md eksik: yh bloğu, komutlar, klasörler")
        self.assertEqual(b.kanit, ["CLAUDE.md"])
        self.assertEqual(self.bul(d, "Kök kalabalık").konu, "kok")

    def test_proje_duzen_listesi_sablonun_yerine(self) -> None:
        with (self.kok / ".yolharitasi.toml").open("a", encoding="utf-8", newline="\n") as f:
            f.write('\n[[duzen]]\nyol = "firmware"\namac = "mikrodenetleyici kodu"\n')
        self.yaz("README.md", "# x\n\ny\n")
        d = yapi.denetle(self.ayar)
        self.assertEqual([c.yol for c in d.cekirdek], ["firmware"])
        self.assertEqual(self.bul(d, "Çekirdek klasör yok: firmware/").kanit, ["(firmware/ yok)"])

    @unittest.skipIf(shutil.which("git") is None, "git yok")
    def test_git_uretilen_dosya_ve_gitignore(self) -> None:
        self.yaz("src/ana.py")
        self.yaz("src/__pycache__/ana.cpython-312.pyc", "x")
        self.yaz("README.md", "# x\n\ny\n")
        self.git("init", "-q")
        self.git("add", "-A")
        d = yapi.denetle(self.ayar)
        u = self.bul(d, "Üretilen dosya git'te")
        self.assertEqual((u.konu, u.kanit), ("uretilen", ["__pycache__/"]))
        self.bul(d, ".gitignore yok")
        self.yaz(".gitignore", "__pycache__/\n")
        self.assertFalse(any(".gitignore yok" in b.baslik for b in yapi.denetle(self.ayar).bulgular))

    def test_uygula_bulundu_buyuk_kisi_karar_tekrar_yazmaz(self) -> None:
        self.daginik()
        # MOT-BAS-2d dal notu: motor/ altındaki bulgu bu alana düşer
        self.yaz(
            "yol-haritasi/alanlar/Backend-Çekirdek/motor.md",
            '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: BE-MOT\nkaynak_tur: yarim\nyol: motor\n---\n# motor\n',
        )
        with self.assertRaises(YhHata):
            yapi.calistir(self.ayar, True, None, None)
        d = yapi.denetle(self.ayar)
        r = yapi.uygula(self.ayar, d, "be-ses-2")
        buyuk = [b for b in d.bulgular if b.buyuk]
        self.assertEqual((r["buyuk"], r["madde"], r["var"]), (len(buyuk), len(d.bulgular) - len(buyuk), 0))
        h = self.harita()
        yeni = [m for m in h.maddeler.values() if (m.deger("ice") or "").startswith(yapi.ANAHTAR_ON)]
        self.assertEqual(len(yeni), len(d.bulgular))
        self.assertTrue(all(m.deger("bulundu") == "be-ses-2" for m in yeni))
        kod = next(m for m in yeni if "Kod kökte dağınık" in m.baslik)
        self.assertEqual(kod.deger("kisi"), "karar")
        self.assertEqual(sira.kapi(h, kod), "kapı: kişi (karar)", "büyük değişiklik onaysız sıraya girmez")
        iki = next(m for m in yeni if "Aynı işe iki klasör" in m.baslik)
        self.assertIsNone(iki.deger("kisi"))
        self.assertEqual(iki.alan.kod, "BE-SES", "dalı olmayan bulgu: düğümün alanı")
        self.assertEqual(iki.deger("dosyalar"), "test, tests")
        self.assertEqual([s for s in dogrula(self.ayar) if s.seviye == "hata"], [])
        r2 = yapi.uygula(self.ayar, yapi.denetle(self.ayar), "be-ses-2")
        self.assertEqual((r2["buyuk"], r2["madde"], r2["var"]), (0, 0, len(d.bulgular)), "yeniden çalışınca eklemez")

    def test_alan_dal_notuna_duser(self) -> None:
        self.yaz("motor/a.py")
        self.yaz("CLAUDE.md", "# k\n\nKısa.\n")
        self.yaz(
            "yol-haritasi/alanlar/Backend-Çekirdek/kok.md",
            '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: BE-KOK\nkaynak_tur: yarim\nyol: .\n---\n# kök\n',
        )
        self.yaz(
            "yol-haritasi/alanlar/Backend-Çekirdek/motor.md",
            '---\ntur: alan\nkategori: "[[Backend-Çekirdek]]"\nkod: BE-MOT\nkaynak_tur: yarim\nyol: motor\n---\n# motor\n',
        )
        yapi.uygula(self.ayar, yapi.denetle(self.ayar), "be-ses-2")
        m = next(m for m in self.harita().maddeler.values() if "CLAUDE.md eksik" in m.baslik)
        self.assertEqual(m.alan.kod, "BE-KOK", "kök dosyası: kök dal notu (MOT-BAS-2d yol: .)")
        r = next(m for m in self.harita().maddeler.values() if m.baslik == "README yok")
        self.assertEqual(r.alan.kod, "BE-SES", "dosyasız bulgu: düğümün alanı")

    def test_cli(self) -> None:
        self.daginik()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = main(["--kok", str(self.kok), "yarim", "yapi", "--uygula", "--dugum", "be-ses-2", "--alan", "BE-SES"])
        self.assertEqual(kod, 0)
        self.assertIn("Mimari denetim 3/3: dosya yapısı", cikti.getvalue())
        self.assertIn("Yazıldı:", cikti.getvalue())
        self.assertIn("1 büyük (kisi:: karar)", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
