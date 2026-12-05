"""Yarım proje: var olanı ağaca dök (MOT-BAS-2d)."""

from __future__ import annotations

import shutil
import subprocess
import unittest

from tests.ornek import KasaTesti
from yolharitasi import bilgi, suzgec, yarim
from yolharitasi.dogrula import dogrula
from yolharitasi.metin import sade


@unittest.skipIf(shutil.which("git") is None, "git yok")
class AgacTesti(KasaTesti):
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

    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("web/package.json", '{"license": "MIT", "dependencies": {"react": "^18"}, "scripts": {"test": "vitest"}}')
        self.yaz("web/app.js", "// TODO: giriş ekranı\nexport const a = 1;\n")
        self.yaz("motor/ana.py", 'X = "# TODO: yorum değil"\n# FIXME bellek sızıntısı\n# HACK: gecici cozum\n# HACKATHON notu\n')
        self.yaz("motor/yardim.py", "def f():\n    return 1\n")
        self.yaz("kur.py", "print('kök')\n")
        self.yaz("paket/arac/pyproject.toml", '[project]\nname = "arac"\n')
        self.yaz("paket/arac/arac.py", "Y = 1\n")
        self.yaz("LICENSE", "MIT License\n\nPermission is hereby granted, free of charge\n")
        self.git("init", "-q", "-b", "ana")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "ilk: motor ve web")
        self.git("checkout", "-q", "-b", "deneme")
        self.yaz("web/app.js", "// TODO: giriş ekranı\nexport const a = 2;\n")
        self.git("commit", "-q", "-am", "web deneme")
        self.git("checkout", "-q", "ana")
        self.yaz("motor/yardim.py", "def f():\n    return 2\n")

    def dal(self, t: yarim.Taslak, yol: str) -> yarim.Dal:
        return next(d for d in t.dallar if d.yol == yol)

    def test_ayni_baslikli_kardes_acilmaz(self) -> None:
        """MOT-BAS-29: iki dosyada aynı TODO ve iki dalda aynı 'Commit'lenmemiş iş' başlığı ayrışır."""
        self.yaz("web/b.js", "// TODO: ortak is\n")
        self.yaz("web/c.js", "// TODO: ortak is\n")
        self.yaz("motor/d.py", "# TODO: ortak is\n")
        self.yaz("web/e.js", "export const e = 1;\n")
        t = yarim.taslak(self.ayar)
        basliklar = [sade(y.baslik) for d in t.dallar for y in d.yapraklar if y.kutu != "x"]
        self.assertEqual(len(basliklar), len(set(basliklar)), "açık yaprak başlıkları tekil")
        self.assertTrue(any(b.startswith("todo: ortak is") for b in basliklar))

    def test_taslak_dallar_biten_acik_karar(self) -> None:
        t = yarim.taslak(self.ayar)
        yollar = [d.yol for d in t.dallar]
        self.assertEqual(yollar, ["motor", "paket/arac", "web", "."], "manifest + kod klasörü + kök; dosyasız ata, kasa dışarıda")
        web, motor = self.dal(t, "web"), self.dal(t, "motor")
        self.assertEqual(web.manifest, "package.json")
        self.assertTrue(web.kod.startswith("UI-") and motor.kod != web.kod)
        for d in t.dallar:
            biten = [y for y in d.yapraklar if y.kutu == "x"]
            self.assertEqual(len(biten), 1, f"dal başına biten tek satır: {d.yol}")
            self.assertTrue(biten[0].alanlar["kanit"].startswith("commit "))
        self.assertIn("Commit'lenmemiş iş: 1 dosya", [y.baslik for y in motor.yapraklar if y.kutu == "/"])
        self.assertIn("Açık git dalı: deneme (1 commit önde)", [y.baslik for y in web.yapraklar])
        gitdal = next(y for y in web.yapraklar if y.anahtar == "yarim:gitdal:deneme")
        self.assertEqual(gitdal.kutu, " ", "tek [/]: en çok dosyalı commit'lenmemiş iş; öteki yarım iş not:: taşır")
        self.assertTrue(gitdal.alanlar["not"].startswith("yarım"))
        todo = [y.baslik for d in t.dallar for y in d.yapraklar if y.anahtar.startswith("yarim:todo:")]
        beklenen = ["FIXME: bellek sızıntısı", "HACK: gecici cozum", "TODO: giriş ekranı"]
        self.assertEqual(sorted(todo), beklenen, "tırnak içi TODO sayılmaz")
        konular = {k.konu: k.cevap for k in t.kararlar}
        self.assertEqual(konular["altyapi"], "React")
        self.assertIn("Python", konular["dil"])
        self.assertIn("JavaScript", konular["dil"])
        self.assertEqual(konular["lisans"], "MIT")
        self.assertIn("npm --prefix web run test", konular["test"])
        self.assertIn("taslak, yazılmadı", yarim.metin(t))
        self.assertFalse(list((self.kok / "yol-haritasi").rglob("motor.md")), "taslak yazmaz")

    def test_uygula_yazar_tekrar_eklemez_karar_sorulmaz(self) -> None:
        kisi = bilgi.karar_yaz(self.ayar, "Hangi dil?", "Python 3.12", "proje", "", "dil", "kisi")
        r = yarim.uygula(self.ayar)
        self.assertEqual(r["yeni_alan"], 4)
        self.assertEqual(r["karar"], 3, "altyapi, test, lisans; dil kişinin")
        self.assertIn(kisi.id, r["karar_durum"]["dil"])
        h = self.harita()
        web = next(n for n in h.notlar if n.on_str("yol") == "web")
        self.assertEqual(web.on_str("kaynak_tur"), "yarim")
        self.assertEqual(sorted(m.kutu for m in web.maddeler), [" ", " ", "x"])
        yarim_is = [m for m in h.maddeler.values() if m.kutu == "/"]
        self.assertEqual([m.baslik for m in yarim_is], ["Commit'lenmemiş iş: 1 dosya"], "kaldığımız yer tek [/]")
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])
        ikinci = yarim.uygula(self.ayar)
        self.assertEqual((ikinci["yeni_alan"], ikinci["madde"], ikinci["karar"]), (0, 0, 0), "yeniden çalışınca yalnız eksik")
        self.yaz("web/yeni.js", "// TODO: çıkış\n")
        ucuncu = yarim.uygula(self.ayar)
        self.assertEqual(ucuncu["madde"], 2, "yeni TODO + web'de commit'lenmemiş iş, var olan dal notuna")
        self.assertEqual(
            len([m for m in self.harita().maddeler.values() if m.kutu == "/"]), 1, "haritada [/] varken yeni [/] yok"
        )
        self.assertEqual(len([n for n in self.harita().notlar if n.on_str("yol") == "web"]), 1)
        s = suzgec.suz(self.ayar, "Altyapı ne olsun?", konu="altyapi", secenekler=["React", "Vue"])
        self.assertEqual((s.karar, s.metin), ("CEVAP", "React"), "koddan okunan karar kişiye sorulmaz")
        self.assertEqual(suzgec.suz(self.ayar, "Hangi dil?", konu="dil").metin, "Python 3.12", "kişinin kararı önde")
        kaynaklar = {k.konu: k.kaynak for k in bilgi.kararlar(self.ayar)}
        self.assertEqual(kaynaklar["altyapi"], "kod")


if __name__ == "__main__":
    unittest.main()
