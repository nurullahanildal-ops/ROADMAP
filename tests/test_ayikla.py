"""Yarım iş ayıklama (MOT-BAS-2f): bitir · dondur · at önerisi tek turda; eski bağımlılık ve borç sorun olur."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import unittest
from datetime import date, datetime, timedelta
from typing import Any

from tests.ornek import KasaTesti
from yolharitasi import ayikla, islem, suzgec, yarim
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata

ESKI = "2024-01-01T10:00:00+03:00"
DAHA_ESKI = "2023-06-01T10:00:00+03:00"
# Desenler bu test dosyasının kendisinde eşleşmesin diye parçalı (motor bu depoda da çalışır).
SKIP = "    @unittest." + "skip('yavaş')\n"
HACK = "// HA" + "CK: geçici yol\n"
KALKAN = "import dist" + "utils\n"


@unittest.skipIf(shutil.which("git") is None, "git yok")
class AyiklaTesti(KasaTesti):
    def git(self, *a: str, tarih: str = "") -> str:
        env = dict(os.environ)
        if tarih:
            env.update(GIT_AUTHOR_DATE=tarih, GIT_COMMITTER_DATE=tarih)
        r = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a],
            cwd=self.kok,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
            env=env,
        )
        return r.stdout

    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("motor/ana.py", "# FIXME bellek sızıntısı\n# TODO: eski fikir\nX = 1\n")
        self.yaz("motor/yardim.py", "def f():\n    return 1\n")
        self.yaz("web/app.js", "export const a = 1;\n")
        self.yaz("web/package-lock.json", "{}\n")
        self.git("init", "-q", "-b", "ana")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "ilk", tarih=DAHA_ESKI)
        self.yaz("motor/ana.py", "# FIXME bellek sızıntısı\n# TODO: eski fikir\nX = 1\n# TODO: yeni iş\n")
        self.git("commit", "-q", "-am", "yeni iş")
        for ad, tarih, dosya in (("eski", ESKI, "motor/yardim.py"), ("taze", "", "web/app.js"), ("birlesecek", "", "web/b.js")):
            self.git("checkout", "-q", "-b", ad)
            self.yaz(dosya, f"// {ad}\n")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", f"{ad} dalı", tarih=tarih)
            self.git("checkout", "-q", "ana")
        self.yaz("motor/yardim.py", "def f():\n    return 2\n")  # commit'lenmemiş iş
        yarim.uygula(self.ayar)
        self.git("merge", "-q", "--no-edit", "birlesecek")  # ağaca döküldükten sonra birleşti

    def is_(self, baslik_parca: str, liste: list[ayikla.Is] | None = None) -> ayikla.Is:
        liste = liste if liste is not None else ayikla.isler(self.ayar, self.harita(), "be-ses-2")
        return next(x for x in liste if baslik_parca in x.baslik)

    def test_oneriler_gerekceli(self) -> None:
        liste = ayikla.isler(self.ayar, self.harita(), "be-ses-2")
        turler = sorted({x.tur for x in liste})
        self.assertEqual(turler, ["dal", "degisen", "todo"])
        eski, taze, bir = self.is_("dalı: eski", liste), self.is_("dalı: taze", liste), self.is_("birlesecek", liste)
        self.assertEqual((eski.oneri, taze.oneri, bir.oneri), ("at", "bitir", "at"))
        self.assertIn("gündür commit yok", eski.neden)
        self.assertIn("birleşmemiş: silmeden önce bak", eski.neden, "commit kaybı uyarısı")
        self.assertIn("birleşmiş", bir.neden)
        self.assertIn("git branch -D eski", eski.ipucu, "motor dalı silmez, kişiye komut yazar")
        degisen = next(x for x in liste if x.tur == "degisen")
        self.assertEqual(degisen.oneri, "bitir")
        fixme, eski_todo, yeni_todo = self.is_("FIXME", liste), self.is_("eski fikir", liste), self.is_("yeni iş", liste)
        self.assertEqual((fixme.oneri, eski_todo.oneri, yeni_todo.oneri), ("dondur", "at", "bitir"))
        self.assertGreater(fixme.yas or 0, 365, "yaş git blame'den: satırın yazıldığı commit")
        self.assertEqual(yeni_todo.yas, 0)
        self.yaz("motor/ana.py", "# FIXME bellek sızıntısı\nX = 1\n# TODO: yeni iş\n")
        self.assertEqual(self.is_("eski fikir").neden, "kodda artık yok")
        self.git("checkout", "-q", "--", "motor/yardim.py")
        d = next(x for x in ayikla.isler(self.ayar, self.harita(), "be-ses-2") if x.tur == "degisen")
        self.assertEqual((d.oneri, d.neden), ("at", "dosyalar artık temiz (commit'lendi ya da geri alındı)"))

    def test_eski_degisen_atilmaz_dondurulur(self) -> None:
        eski = (datetime.now() - timedelta(days=60)).timestamp()
        os.utime(self.kok / "motor/yardim.py", (eski, eski))
        d = next(x for x in ayikla.isler(self.ayar, self.harita(), "be-ses-2") if x.tur == "degisen")
        self.assertEqual(d.oneri, "dondur", "kişinin commit'lenmemiş işi hiçbir zaman 'at' önerilmez")

    def test_tek_tur_cevap_onay(self) -> None:
        dallar_once = self.git("branch", "--list")
        kod_once = (self.kok / "motor/ana.py").read_text(encoding="utf-8")
        c = ayikla.calistir(self.ayar, "be-ses-2", None, True, False, False)
        self.assertIn("[?] tek soru kişiye", c)
        h = self.harita()
        km = ayikla.karar_maddesi(h, "be-ses-2")
        self.assertEqual((km.kutu, km.deger("kisi")), ("?", "karar"))
        self.assertIn("Yarım iş ayıklama", km.deger("soru") or "")
        self.assertEqual(sum(1 for m in h.maddeler.values() if str(m.deger("ice") or "").startswith(ayikla.KARAR_ON)), 1)
        c2 = ayikla.calistir(self.ayar, "be-ses-2", None, True, False, False)
        self.assertIn("zaten soruldu", c2, "ikinci --uygula yeni soru açmaz")
        self.assertIn("0 borç sorunu", c2.replace("Yazıldı: 0", "0").split("\n")[-4] + c2, "borç yeniden yazılmaz")
        with self.assertRaises(YhHata):
            ayikla.onay(self.ayar, "be-ses-2")  # cevap yok
        taze = self.is_("dalı: taze")
        suzgec.cevap(self.ayar, km.id, f"Öneri; {taze.kod} dondur")
        sonuc = ayikla.onay(self.ayar, "be-ses-2")
        self.assertIn("kapandı", sonuc)
        self.assertIn("git branch -D eski", sonuc)
        h = self.harita()

        def bul(p: str) -> Any:
            return next(m for m in h.maddeler.values() if p in m.baslik and not m.baslik.startswith("Yarım iş"))

        self.assertEqual(bul("dalı: eski").kutu, "-")
        self.assertIn("git branch -D eski", bul("dalı: eski").deger("iptal") or "")
        tz = bul("dalı: taze")
        self.assertEqual(tz.kutu, "!", "kişinin değişikliği öneriyi ezer: dondur")
        self.assertIn("donduruldu", tz.deger("bekle") or "")
        self.assertEqual(bul("FIXME").kutu, "!")
        self.assertTrue(str(bul("TODO: yeni iş").deger("not")).startswith("ayıklama: bitir"))
        self.assertEqual(h.madde(km.id).kutu, "x")
        self.assertEqual(self.git("branch", "--list"), dallar_once, "motor git dalına dokunmaz")
        self.assertEqual((self.kok / "motor/ana.py").read_text(encoding="utf-8"), kod_once, "motor koda dokunmaz")
        self.assertEqual(ayikla.isler(self.ayar, h, "be-ses-2"), [], "karar verilen yeniden sorulmaz")
        with self.assertRaises(YhHata):
            ayikla.sor(self.ayar, "be-ses-2")
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])
        dondurma = next(s for s in h.sorunlar.values() if s.madde == tz.id)
        self.assertEqual(dondurma.tur, "dis")
        islem.kapat(self.ayar, dondurma.id)
        self.assertEqual(self.harita().madde(tz.id).kutu, " ", "dondurulan iş sorun kapanınca açılır")

    def test_liste_degisti_kisinin_gordugu_uygulanir(self) -> None:
        """MOT-BAS-60: öneri soru ile cevap arasında değişti (FIXME silindi: dondur → at): kişinin gördüğü kaleme kişinin
        kararı uygulanır; eskiden 'liste değişti' hatası konuyu sonsuza dek bekletirdi."""
        ayikla.sor(self.ayar, "be-ses-2")
        km = ayikla.karar_maddesi(self.harita(), "be-ses-2")
        suzgec.cevap(self.ayar, km.id, "hiçbiri")
        self.yaz("motor/ana.py", "# TODO: eski fikir\nX = 1\n# TODO: yeni iş\n")
        self.assertIn("0 bitir, 0 dondur, 0 at", ayikla.onay(self.ayar, "be-ses-2"))
        h = self.harita()
        self.assertEqual(ayikla.isler(self.ayar, h, "be-ses-2"), [], "hiçbiri: olduğu gibi kalır, yeniden sorulmaz")
        self.assertFalse(any(m.kutu == "-" for m in h.maddeler.values() if str(m.deger("ice") or "").startswith("yarim:")))

    def test_sonradan_cikan_is_yeniden_sorulur(self) -> None:
        ayikla.sor(self.ayar, "be-ses-2")
        km = ayikla.karar_maddesi(self.harita(), "be-ses-2")
        gorulen = set(ayikla.gosterilen_oku(km))
        suzgec.cevap(self.ayar, km.id, "öneri")
        self.yaz("motor/yeni.py", "Y = 2\n")  # soru sonrası çıkan commit'lenmemiş iş
        yeni = islem.ekle(
            self.ayar, "BE-SES", "Commit'lenmemiş iş: yeni", alanlar={"ice": "yarim:degisen:yeni", "dosyalar": "motor/yeni.py"}
        )
        m = ayikla.onay(self.ayar, "be-ses-2")
        self.assertIn("[?]", m, "kişinin görmediği iş yeniden sorulur, karar uydurulmaz")
        h = self.harita()
        km2 = ayikla.karar_maddesi(h, "be-ses-2")
        self.assertIsNotNone(km2)
        self.assertEqual(set(ayikla.gosterilen_oku(km2)), {h.madde(yeni).id})
        self.assertFalse(gorulen & set(ayikla.gosterilen_oku(km2)))

    def test_eski_kayit_gosterilensiz_hata_verir(self) -> None:
        from yolharitasi.bulgular import _alanlari_sil

        ayikla.sor(self.ayar, "be-ses-2")
        km = ayikla.karar_maddesi(self.harita(), "be-ses-2")
        suzgec.cevap(self.ayar, km.id, "hiçbiri")
        _alanlari_sil(self.ayar, km.id, {"gosterilen"})
        self.yaz("motor/ana.py", "# TODO: eski fikir\nX = 1\n")
        with self.assertRaisesRegex(YhHata, "liste sorulduktan sonra değişti"):
            ayikla.onay(self.ayar, "be-ses-2")


class SecimTesti(unittest.TestCase):
    def setUp(self) -> None:
        self.liste = [
            ayikla.Is("a-1", "UI-A-1", "bir", "dal", "bitir", ""),
            ayikla.Is("a-2", "UI-A-2", "iki", "todo", "at", ""),
            ayikla.Is("a-3", "UI-A-3", "üç", "todo", "dondur", ""),
        ]

    def test_cevap_bicimleri(self) -> None:
        s = ayikla.secimler
        oneri = {"a-1": "bitir", "a-2": "at", "a-3": "dondur"}
        self.assertEqual(s(self.liste, "Öneri"), oneri)
        self.assertEqual(s(self.liste, "evet, öneriyle"), oneri)
        self.assertEqual(s(self.liste, "Hiçbiri"), {})
        self.assertEqual(s(self.liste, "hepsi dondur"), dict.fromkeys(oneri, "dondur"))
        self.assertEqual(s(self.liste, "ui-a-2 bitir, UI-A-1 at"), {**oneri, "a-2": "bitir", "a-1": "at"})
        self.assertEqual(s(self.liste, "at: UI-A-1 UI-A-3; bitir: UI-A-2"), {"a-1": "at", "a-3": "at", "a-2": "bitir"})
        self.assertEqual(s(self.liste, "UI-A-1 ve UI-A-3 dondur"), {**oneri, "a-1": "dondur"})
        for kotu in ("belki sonra", "UI-A-9 at", ""):
            with self.assertRaises(YhHata):
                s(self.liste, kotu)


class MaddeYasiTesti(KasaTesti):
    def test_yarim_madde_son_olaydan(self) -> None:
        self.not_yaz(
            "alanlar/Backend-Çekirdek/Ses yolu.md",
            self.not_metni("alanlar/Backend-Çekirdek/Ses yolu.md").replace("- [ ] **3** Çekirdek", "- [/] **3** Çekirdek"),
        )
        olaylar = self.kok / "yol-haritasi" / "_durum" / "olaylar.jsonl"
        eski = (datetime.now().astimezone() - timedelta(days=40)).isoformat(timespec="seconds")
        olaylar.write_text(json.dumps({"zaman": eski, "olay": "basla", "id": "be-ses-3"}) + "\n", encoding="utf-8")
        liste = ayikla.isler(self.ayar, self.harita(), "be-ses-2")
        self.assertEqual([(x.kod, x.tur, x.oneri) for x in liste], [("BE-SES-3", "madde", "dondur")])
        self.assertEqual(ayikla.isler(self.ayar, self.harita(), "be-ses-3"), [], "düğümün kendisi ayıklanmaz")
        with olaylar.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"zaman": datetime.now().astimezone().isoformat(), "olay": "basla", "id": "be-ses-3"}) + "\n")
        self.assertEqual(ayikla.isler(self.ayar, self.harita(), "be-ses-2")[0].oneri, "bitir")


@unittest.skipIf(shutil.which("git") is None, "git yok")
class BorcTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("pyproject.toml", '[project]\nname = "x"\nrequires-python = ">=3.8"\ndependencies = ["nose>=1", "requests"]\n')
        self.yaz("web/package.json", '{"engines": {"node": ">=14"}, "dependencies": {"request": "^2", "react": "^18"}}')
        self.yaz("web/package-lock.json", "{}\n")
        self.yaz("web/app.js", HACK + "export const a = 1;\n")
        self.yaz("pkg/eski.py", KALKAN + "X = 1  # noqa\n" * 10)
        self.yaz(
            "tests/test_x.py",
            "import unittest\n\n\nclass T(unittest.TestCase):\n" + SKIP + "    def test_a(self):\n        pass\n",
        )
        self.yaz("pkg/temiz.py", "Y = 'import dist" + "utils'\n")
        env = dict(os.environ, GIT_AUTHOR_DATE=DAHA_ESKI, GIT_COMMITTER_DATE=DAHA_ESKI)
        for a in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "ilk"]):
            subprocess.run(
                ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=self.kok, check=True, env=env, capture_output=True
            )

    def test_bulgular(self) -> None:
        bl = {
            b.anahtar.removeprefix(ayikla.BORC_ON).split(":")[0] + ":" + b.baslik
            for b in ayikla.borclar(self.ayar, date(2026, 11, 27))
        }
        anahtarlar = sorted(x.split(":")[0] for x in bl)
        self.assertEqual(
            anahtarlar,
            ["atlanan-test", "bastirma", "hack", "kilit", "modul", "node", "paket", "paket", "python"],
        )
        metin = "\n".join(sorted(bl))
        self.assertIn("Python 3.8 desteği bitti", metin)
        self.assertIn("Node 14 desteği bitti", metin)
        self.assertIn("nose", metin)
        self.assertIn("request (", metin)
        self.assertNotIn("requests", metin, "benzer adlı paket karışmaz")
        self.assertIn("`distutils` Python 3.12'te kaldırıldı", metin)
        self.assertIn("1 atlanan test", metin)
        self.assertIn("10 lint / tip bastırma", metin)
        self.assertEqual(sum("distutils" in x for x in bl), 1, "dize içindeki import sayılmaz")
        yeni = {b.anahtar for b in ayikla.borclar(self.ayar, date(2023, 1, 1))}
        self.assertFalse(any(":python:" in a or ":node:" in a for a in yeni), "destek bitmeden borç değil")

    def test_borc_sorunu_bloklamaz(self) -> None:
        r = ayikla.borc_yaz(self.ayar, "be-ses-2", bugun=date(2026, 11, 27))
        self.assertEqual((r["sorun"], r["var"]), (9, 0))
        h = self.harita()
        dm = h.madde("be-ses-2")
        self.assertEqual(dm.kutu, " ", "borç düğümü engellemez")
        self.assertEqual(dm.bagimli, ["be-ses-1"], "düğüm çözüm maddesine bağlanmaz")
        cozumler = [m for m in h.maddeler.values() if str(m.deger("ice") or "").startswith(ayikla.BORC_ON)]
        self.assertEqual(len(cozumler), 9)
        self.assertEqual({m.deger("oncelik") for m in cozumler}, {"P2"})
        self.assertEqual({m.deger("bulundu") for m in cozumler}, {"be-ses-2"})
        self.assertEqual({s.tur for s in h.sorunlar.values()}, {"borc"})
        self.assertEqual(ayikla.borc_yaz(self.ayar, "be-ses-2", bugun=date(2026, 11, 27))["sorun"], 0, "yeniden yazılmaz")
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])
        c = cozumler[0]
        islem.bitti(self.ayar, c.id, "test 1/1")
        s = next(s for s in Harita.yukle(self.ayar).sorunlar.values() if s.cozum == c.id)
        self.assertEqual(s.durum, "kapali", "çözüm bitince borç sorunu kapanır")

    def test_cli(self) -> None:
        def kos(*argv: str) -> tuple[int, str]:
            c = io.StringIO()
            with contextlib.redirect_stdout(c), contextlib.redirect_stderr(io.StringIO()):
                kod = main(["--kok", str(self.kok), *argv])
            return kod, c.getvalue()

        kod, c = kos("yarim", "ayikla")
        self.assertEqual(kod, 0)
        self.assertIn("# Yarım iş ayıklama (MOT-BAS-2f)", c)
        self.assertIn("borç / eski bağımlılık:", c)
        self.assertEqual(self.harita().sorunlar, {}, "göster kipi yazmaz")
        self.assertEqual(kos("yarim", "ayikla", "--uygula")[0], 0, "--dugum yoksa kurulum maddesi")
        kod, c = kos("sorun", "be-ses-2", "--baslik", "elle borç", "--tur", "borc", "--cozum", "yeni")
        self.assertEqual(kod, 0)
        self.assertIn("(P2)", c)
        kod, c = kos("yarim", "ayikla", "--uygula", "--dugum", "be-ses-2")
        self.assertEqual(kod, 0)
        self.assertIn("Kişiye soru yok: ayıklanacak yarım iş yok", c)


if __name__ == "__main__":
    unittest.main()
