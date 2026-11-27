"""Uçtan uca yarım proje (MOT-BAS-2i): büyük çalışma alanının alt klasöründe, hiç commit'lenmemiş 3B / donanım projesi.

İkinci projenin (quest3_kask) biçimi: depo kökü başka projelerle dolu, proje klasörünün kendi commit'i yok, kişinin
defteri STATE.md (`## Amaç`, `## Kesinleşmiş kararlar`, `## SIRADAKİ ADIM`) + JOURNAL.md. Hat 2a..2h sırayla koşar; kabul:
sorulan soru yeni projeden az, ilk devir kaldığımız yerden.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, kur
from yolharitasi import amac, bak, bosluk, git, kesif, yarim, yenisira
from yolharitasi.ayar import yukle
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.harita import Harita

STATE = """# kask — STATE

## Amaç
- Quest başlığını taşıyan, yükü başa eşit dağıtan kapalı kask; baş çevresi 60 cm.

## Kesinleşmiş kararlar (kullanıcı)
- Kapalı kask; sensör kapatılmaz.
- Alt plaka şekli bozulmaz,
  tuşlara değmez.

## Aşama
- v1 reddedildi; şimdiki yol v2.

## SIRADAKİ ADIM
- k33: göz kenarı özgünden kur, dikiş izi kalmasın.
- sonra: ped yuvaları.
"""

JOURNAL = "# kask — JOURNAL\n\n- 2026-11-16 proje oluşturuldu\n- 2026-11-20 [KARAR] göz kenarı R1.5\n"


@unittest.skipIf(shutil.which("git") is None, "git yok")
class UctanUcaTesti(KasaTesti):
    def git_(self, *a: str) -> str:
        r = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
            cwd=self.ws,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return r.stdout

    def yaz(self, kok: Path, goreli: str, metin: str = "X = 1\n") -> None:
        y = kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.ws = self._gecici  # çalışma alanı deposu; proje kökü onun alt klasörü ("proje kökü")
        self.yaz(self.ws, "baska/ana.py")
        self.git_("init", "-q", "-b", "main")
        self.git_("add", "baska")
        self.git_("commit", "-q", "-m", "ws: başka proje duraklatıldı")
        self.yaz(self.ws, "baska/ana.py", "X = 2\n")  # başka projenin commit'lenmemiş işi
        self.yaz(self.kok, "STATE.md", STATE)
        self.yaz(self.kok, "JOURNAL.md", JOURNAL)
        self.yaz(self.kok, "src/govde.py")
        self.yaz(self.kok, "src/göz_kenarı.py")
        ev = self._gecici / "ev"
        yama = mock.patch.dict(os.environ, {"USERPROFILE": str(ev), "HOME": str(ev)})
        yama.start()
        self.addCleanup(yama.stop)

    def cli(self, kok: Path, *arg: str) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["--kok", str(kok), *arg])
        return out.getvalue()

    def test_alt_klasor_gecmisi_yalniz_bu_klasor(self) -> None:
        self.assertEqual(git.onek(self.kok), "proje kökü/")
        self.assertEqual(git.onek(self.ws), "", "depo kökünde önek yok")
        self.assertIsNone(git.son_commit(self.kok), "başka projenin commit'i bu projenin son commit'i değil")
        degisen = git.commitlenmemis(self.kok)
        self.assertIn("src/göz_kenarı.py", degisen, "Türkçe ad kaçışsız, yol proje köküne göreli")
        self.assertIn("STATE.md", degisen)
        self.assertFalse(any(y.startswith(("baska/", "proje kökü/")) for y in degisen), degisen)
        k = kesif.kesif(self.kok)
        self.assertIn("bu klasörde commit yok", k)
        self.assertIn("alt klasör: proje kökü", k)
        self.assertNotIn("başka proje duraklatıldı", k)
        y = bak.yarim_bolumu(self.kok, self._gecici / "ev" / "onbellek")
        self.assertIn("**Son commit:** yok", y)
        self.assertNotIn("baska/", y)

    def test_alt_klasorun_kendi_commitleri_sayilir(self) -> None:
        self.git_("add", "proje kökü/src")
        self.git_("commit", "-q", "-m", "kask: gövde ilk")
        self.git_("commit", "-q", "-am", "ws: başka proje yeniden")
        self.assertEqual(git.son_commit(self.kok)["konu"], "kask: gövde ilk")  # type: ignore[index]
        k = kesif.kesif(self.kok)
        self.assertIn("**Durum:** 1 commit", k)
        self.assertIn("kask: gövde ilk", k)
        self.assertNotIn("ws: başka proje", k)
        self.assertNotIn("src/govde.py", git.commitlenmemis(self.kok))

    def test_commitlenmemis_bosluklu_turkce_ad_degisimi(self) -> None:
        self.git_("add", "proje kökü/src")
        self.git_("commit", "-q", "-m", "kask: gövde ilk")
        self.git_("mv", "proje kökü/src/göz_kenarı.py", "proje kökü/src/yeni göz ğ.py")
        self.yaz(self.kok, "notlar/çene ş.md", "x\n")
        degisen = git.commitlenmemis(self.kok)
        self.assertIn("src/yeni göz ğ.py", degisen, "ad değişiminde yeni yol, kaçışsız")
        self.assertNotIn("src/göz_kenarı.py", degisen, "eski yol ayrı kayıt sayılmaz")
        self.assertIn("notlar/çene ş.md", degisen)
        self.assertFalse(any('"' in y or "\\" in y for y in degisen), degisen)

    def test_amac_defter_basligindan(self) -> None:
        a = amac.adaylar(self.kok)
        self.assertTrue(a)
        self.assertIn("yükü başa eşit dağıtan", a[0].cumle)
        self.assertEqual(a[0].kaynaklar, ["STATE.md:4"])
        self.yaz(self.kok, "STATE.md", "# x\n\n## Amaç\n\n## Girdiler\n- Quest STL dosyası girdi olarak\n")
        self.assertFalse(any("Quest STL" in x.cumle for x in amac.adaylar(self.kok)), "boş başlık sonraki bölümü almaz")

    def test_defter_bolumu(self) -> None:
        b = bak.defter_bolumu(self.kok, bak.KARAR_BOLUM_RE)
        assert b is not None
        self.assertEqual(b.kaynak, "STATE.md:7")
        self.assertEqual(b.maddeler, ["Kapalı kask; sensör kapatılmaz.", "Alt plaka şekli bozulmaz, tuşlara değmez."])
        k = bak.defter_bolumu(self.kok, bak.KALDIK_RE)
        assert k is not None
        self.assertEqual((k.baslik, k.kaynak, len(k.maddeler)), ("SIRADAKİ ADIM", "STATE.md:15", 2), "Türkçe İ eşleşir")
        self.yaz(self.kok, "STATE.md", "# x\n\n## Sıradaki adımlar\n\n## Başka\n- y\n")
        self.assertIsNone(bak.defter_bolumu(self.kok, bak.KALDIK_RE), "boş bölüm yok sayılır")

    def test_hat_sirayla_kaldigimiz_yerden(self) -> None:
        once = subprocess.run(["git", "status", "--porcelain"], cwd=self.ws, capture_output=True, text=True).stdout
        t = yarim.taslak(self.ayar)
        kokdal = next(d for d in t.dallar if d.yol == yarim.KOK)
        kaldik = next(y for y in kokdal.yapraklar if y.anahtar.startswith("yarim:kaldik:"))
        self.assertEqual(kaldik.kutu, "/", "tek [/] = kişinin sıradaki adımı, commit'lenmemiş yığın değil")
        self.assertTrue(kaldik.baslik.startswith("Kaldığımız yer: k33: göz kenarı"))
        self.assertIn("STATE.md:15", kaldik.alanlar["kaynak"])
        degisen = [y for d in t.dallar for y in d.yapraklar if y.anahtar.startswith("yarim:degisen:")]
        self.assertTrue(degisen and all(y.kutu == " " for y in degisen))
        self.assertFalse(any(".yolharitasi.toml" in y.alanlar.get("dosyalar", "") for y in degisen), "yh ayarı iş değil")
        self.assertEqual(
            subprocess.run(["git", "status", "--porcelain"], cwd=self.ws, capture_output=True, text=True).stdout,
            once,
            "taslak yazmaz",
        )
        yarim.uygula(self.ayar, t)
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])

        an = bosluk.analiz(self.ayar)
        kar = next(a for a in an.asamalar if a.kod == "kararlar")
        self.assertEqual(kar.konu, "", "kişi kararları notta: altyapı sorulmaz")
        self.assertIn("STATE.md:7", kar.ajan)
        sorular = [a.konu for a in an.sorulacak]
        self.assertEqual(sorular, ["amac", "test", "hesap"])

        bos = kur(self._gecici / "bos proje")
        bos_an = bosluk.analiz(yukle(bos))
        self.assertLess(len(sorular), len(bos_an.sorulacak), "yarım projede soru yeni projeden az")

        h = Harita.yukle(self.ayar)
        sira = yenisira.siniflar(h)
        self.assertTrue(sira[0].baslik.startswith("Kaldığımız yer"), [s.baslik for s in sira])
        devir = self.cli(self.kok, "devir")
        satir = next(s for s in devir.splitlines() if s.startswith("Sırada"))
        self.assertIn("Kaldığımız yer: k33", satir, "ilk devir kaldığımız yerden")

    def test_defter_yoksa_eski_davranis(self) -> None:
        (self.kok / "STATE.md").unlink()
        self.assertIsNone(yarim.kaldigimiz_yer(self.ayar))
        t = yarim.taslak(self.ayar)
        yarimlar = [y for d in t.dallar for y in d.yapraklar if y.kutu == "/"]
        self.assertEqual(len(yarimlar), 1)
        self.assertTrue(yarimlar[0].anahtar.startswith("yarim:degisen:"))
        kar = next(a for a in bosluk.analiz(self.ayar).asamalar if a.kod == "kararlar")
        self.assertEqual(kar.konu, "altyapi", "notta karar yoksa sorulur")


if __name__ == "__main__":
    unittest.main()
