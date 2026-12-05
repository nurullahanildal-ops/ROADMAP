"""MOT-BAS-34a: onaylı toplama kalemleri sırayla; her adımdan sonra taban testleri, kırmızıda adım geri alınır, sorun açılır."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import (
    cli,
    toplama,
    toplama_geri,
    toplama_git,
    toplama_kopya,
    toplama_olu,
    toplama_olusil,
    toplama_oneri,
    toplama_uygula,
)
from yolharitasi.hata import YhHata

PY = sys.executable.replace("\\", "/")
TARIH = "2026-11-19T12:00:00+00:00"
# Taban testi: bozuk.txt varsa ya da zorunlu.txt'deki bir yol yoksa kırmızı (unittest biçiminde satır basar).
KONTROL = """import pathlib, sys
k = pathlib.Path(__file__).resolve().parent
eksik = [s for s in (k / "zorunlu.txt").read_text().split() if not (k / s).exists()] if (k / "zorunlu.txt").exists() else []
if (k / "bozuk.txt").exists():
    print("FAIL: test_bozuk (kontrol.Kontrol)")
    sys.exit(1)
if eksik:
    print("FAIL: test_zorunlu (kontrol.Kontrol)")
    sys.exit(1)
print("OK")
"""


@unittest.skipIf(shutil.which("git") is None, "git yok")
class UygulaTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        tarih = mock.patch.dict(os.environ, {"GIT_AUTHOR_DATE": TARIH, "GIT_COMMITTER_DATE": TARIH})
        tarih.start()
        self.addCleanup(tarih.stop)
        self.g("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("core.autocrlf", "false")):
            self.g("config", k, v)
        (self.kok / ".gitignore").write_text("_durum/\n", encoding="utf-8")
        (self.kok / "kontrol.py").write_text(KONTROL, encoding="utf-8", newline="\n")
        (self.kok / "src").mkdir()
        (self.kok / "src" / "a.py").write_text("A = 1\n", encoding="utf-8", newline="\n")
        (self.kok / "BENIOKU.md").write_text("proje\n", encoding="utf-8", newline="\n")
        with (self.kok / ".yolharitasi.toml").open("a", encoding="utf-8", newline="\n") as f:
            f.write(f"\n[tarif]\ntest = '''\"{PY}\" kontrol.py'''\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "ilk")

    def g(self, *a: str, cwd: Path | None = None) -> str:
        r = subprocess.run(["git", *a], cwd=cwd or self.kok, capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.strip()

    def yaz(self, yol: str, icerik: str) -> None:
        p = self.kok / yol
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")

    def dal(self, ad: str, yol: str, icerik: str) -> str:
        self.g("checkout", "-q", "-b", ad)
        self.yaz(yol, icerik)
        self.g("add", "--", yol)
        self.g("commit", "-q", "-m", ad)
        sha = self.g("rev-parse", "HEAD")
        self.g("checkout", "-q", "main")
        return sha

    def tara_onayla(self, *haric: str) -> dict[str, dict]:
        """Envanter (git + kopya klasör) + öneri; `haric` dışındaki her kalem onaylanır."""
        ayar = self.ayar
        toplama_git.yaz(ayar, toplama_git.envanter(ayar), "t")
        toplama_kopya.yaz(ayar, toplama_kopya.envanter(ayar), "t")
        toplama_oneri.oner(ayar)
        kalemler = {k["id"]: k for k in toplama.panel(ayar)["kalemler"]}
        for kid in kalemler:
            if kid not in haric:
                toplama.karar_yaz(ayar, kid, "onay")
        return kalemler

    def dallar(self) -> set[str]:
        return set(self.g("for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines())

    def sorunlar(self) -> list[Path]:
        return sorted((self.kok / "yol-haritasi" / "sorunlar").glob("S-*.md"))

    def adim(self, sonuc: dict, kalem: str) -> dict:
        return next(a for a in sonuc["adimlar"] if a["kalem"] == kalem)

    def test_dagınık_depo_sirayla_toplanir_kirmizi_adim_geri_alinir_sorun_acilir(self) -> None:
        self.g("branch", "eski")  # birleşmiş: arşivle ve sil
        self.dal("ozellik", "ozellik.txt", "yeni iş\n")  # benzersiz: birleştir, yeşil
        bozan = self.dal("bozan", "bozuk.txt", "testi kırar\n")  # birleştir, kırmızı: geri
        self.yaz("raf.txt", "raf\n")
        self.g("stash", "push", "-q", "--include-untracked", "-m", "raf")  # taşı
        self.yaz("src_yedek/a.py", "A = 1\n")
        self.yaz("src_yedek/yeni.py", "YENI = 2\n")  # kopya klasör, ana kodda yok: taşı
        self.yaz("BENIOKU.md", "proje değişti\n")
        self.yaz("not.txt", "izlenmeyen\n")  # commit'siz iş: taşı
        kalemler = self.tara_onayla()
        self.assertEqual(kalemler["dal.eski"]["oneri"], "arsivle_sil")
        self.assertEqual(kalemler["dal.ozellik"]["oneri"], "birlestir")
        kk = next(k for k in kalemler.values() if k["tur"] == "kopya_klasor")
        self.assertEqual(kk["oneri"], "tasi")
        sira = [s["kalem"] for s in toplama_uygula.plan(self.ayar) if s["durum"] == "sirada"]
        self.assertEqual(sira[0], "commitsiz", "önce ağaç temizlenir")
        self.assertLess(sira.index("dal.ozellik"), sira.index("dal.eski"), "silme birleştirmeden sonra")
        self.assertEqual(sira[-1], kk["id"])

        sonuc = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")

        self.assertEqual(sonuc["durdu"], "")
        cm = self.adim(sonuc, "commitsiz")
        self.assertEqual(cm["durum"], "yapildi")
        self.assertEqual(cm["test"], "yesil")
        tasinan = next(d for d in self.dallar() if d.startswith("yh-topla/commitsiz-"))
        self.assertEqual(set(self.g("diff", "--name-only", f"{tasinan}^", tasinan).splitlines()), {"not.txt", "BENIOKU.md"})
        self.assertFalse((self.kok / "not.txt").exists(), "ana ağaç temiz")
        self.assertEqual(self.g("stash", "list"), "", "stash dala alındı, düşürüldü")
        raf = next(d for d in self.dallar() if d.startswith("yh-topla/stash-"))
        self.assertEqual(self.g("show", f"{raf}:raf.txt"), "raf", "izlenmeyen dosya da dalda")
        self.assertEqual(self.adim(sonuc, "dal.ozellik")["test"], "yesil")
        self.assertTrue(self.g("merge-base", "--is-ancestor", "ozellik", "main") == "")
        b = self.adim(sonuc, "dal.bozan")
        self.assertEqual(b["durum"], "geri_alindi")
        self.assertIn("test_bozuk", b["neden"])
        self.assertFalse((self.kok / "bozuk.txt").exists())
        rc = subprocess.run(["git", "merge-base", "--is-ancestor", bozan, "main"], cwd=self.kok, check=False).returncode
        self.assertNotEqual(rc, 0, "kırmızı birleştirme geri alındı")
        self.assertIn("bozan", self.dallar(), "geri alınan dal yerinde")
        self.assertEqual(len(self.sorunlar()), 1)
        self.assertIn("Toplama adımı geri alındı", self.sorunlar()[0].read_text(encoding="utf-8"))
        self.assertEqual(b["sorun"], self.sorunlar()[0].name.split(" ")[0])
        self.assertEqual(self.adim(sonuc, "dal.eski")["durum"], "yapildi")
        self.assertNotIn("eski", self.dallar())
        k = self.adim(sonuc, kk["id"])
        self.assertEqual(k["durum"], "yapildi", k["neden"])
        self.assertEqual((self.kok / "src" / "yeni.py").read_text(encoding="utf-8"), "YENI = 2\n")
        self.assertIn("src/yeni.py", self.g("ls-files", "src"), "taşınan dosya commit'li")
        self.assertFalse((self.kok / "src_yedek").exists())
        arsiv = Path(self.g("rev-parse", "--path-format=absolute", "--git-common-dir")) / "yh-arsiv" / "klasor"
        self.assertTrue(any(p.name == "yeni.py" for p in arsiv.rglob("*")), "klasör git dışı arşivde")
        self.assertEqual(self.g("status", "--porcelain", "--", ".", ":(exclude)yol-haritasi", ":(exclude).yolharitasi"), "")
        self.assertTrue((self.kok / "yol-haritasi" / "_durum" / "toplama_uygulama.json").is_file())
        self.assertIn("GERİ ALINDI", toplama_uygula.metin(sonuc))

        # ikinci koşu: yapılan yeniden yapılmaz, geri alınan yeniden onaysız denenmez
        ikinci = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")
        self.assertEqual(ikinci["adimlar"], [])
        durum = {s["kalem"]: s["durum"] for s in ikinci["plan"]}
        self.assertEqual(durum["dal.ozellik"], "tamam")
        self.assertEqual(durum["dal.bozan"], "bekliyor")
        self.assertEqual(len(self.sorunlar()), 1)

    def test_duz_git_sorusuz_uzaksiz_birlestirir_ve_geri_alir(self) -> None:
        """MOT-BAS-30a (K-0211): dal işi düz git. Editör / parola sorusu açılırsa git düşer (GIT_EDITOR=false,
        GIT_MERGE_AUTOEDIT=yes); uzak depo yok; birleştirme ve dal silme yapılır, sonra tek komutla eski hâle döner."""
        sorusuz = {
            "GIT_EDITOR": "false",
            "GIT_SEQUENCE_EDITOR": "false",
            "GIT_MERGE_AUTOEDIT": "yes",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "false",
            "SSH_ASKPASS": "false",
        }
        with mock.patch.dict(os.environ, sorusuz):
            self.assertEqual(self.g("remote"), "", "uzak depo yok")
            self.g("branch", "eski")  # birleşmiş: arşivle ve sil
            oz = self.dal("ozellik", "ozellik.txt", "yeni iş\n")  # benzersiz: birleştir
            once = self.g("rev-parse", "main")
            self.tara_onayla()
            sonuc = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")
            self.assertEqual(sonuc["durdu"], "", toplama_uygula.metin(sonuc))
            self.assertEqual(self.adim(sonuc, "dal.ozellik")["durum"], "yapildi")
            self.assertEqual(self.adim(sonuc, "dal.eski")["durum"], "yapildi")
            self.g("merge-base", "--is-ancestor", oz, "main")  # check=True: birleşmemişse düşer
            self.assertEqual(len(self.g("rev-list", "--parents", "-n", "1", "main").split()), 3, "--no-ff birleştirme commit'i")
            self.assertNotIn("eski", self.dallar())
            geri = toplama_geri.geri(self.ayar)
        self.assertEqual(geri["atlandi"], 0, toplama_geri.metin(geri))
        self.assertEqual(self.g("rev-parse", "main"), once, "ana dal birleştirmeden önceki commit'e döndü")
        self.assertIn("eski", self.dallar(), "silinen dal yeniden açıldı")
        self.assertEqual(self.g("rev-parse", "ozellik"), oz)
        self.assertFalse((self.kok / "ozellik.txt").exists())

    def test_commitsiz_tasima_kirmizida_index_ve_izlenmeyen_eski_haline_doner(self) -> None:
        self.yaz("zorunlu.txt", "gerekli.txt\n")
        self.yaz("gerekli.txt", "taban bu dosyayla yeşil\n")
        self.g("add", "zorunlu.txt")
        self.g("commit", "-q", "-m", "zorunlu")
        self.yaz("src/a.py", "A = 2\n")
        self.g("add", "src/a.py")
        self.yaz("src/a.py", "A = 3\n")  # hazırlanmış + üstüne değişmiş
        once = self.g("status", "--porcelain", "-uall")
        index = self.g("write-tree")
        self.tara_onayla()
        sonuc = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")
        a = self.adim(sonuc, "commitsiz")
        self.assertEqual(a["durum"], "geri_alindi")
        self.assertIn("test_zorunlu", a["neden"])
        yh_disi = (".", ":(exclude)yol-haritasi", ":(exclude).yolharitasi")
        self.assertEqual(self.g("status", "--porcelain", "-uall", "--", *yh_disi), once)
        self.assertEqual(self.g("write-tree"), index, "index adım öncesi hâlde")
        self.assertEqual((self.kok / "src" / "a.py").read_text(encoding="utf-8"), "A = 3\n")
        self.assertFalse(any(d.startswith("yh-topla/") for d in self.dallar()), "geri alınan adımın dalı silinir")
        self.assertEqual(len(self.sorunlar()), 1)

    def test_kopya_klasor_kirmizida_klasor_geri_gelir(self) -> None:
        self.yaz("zorunlu.txt", "src_yedek/eski.py\n")
        self.g("add", "zorunlu.txt")
        self.g("commit", "-q", "-m", "zorunlu")
        self.yaz("src_yedek/a.py", "A = 1\n")
        self.yaz("src_yedek/eski.py", "E = 1\n")
        kalemler = self.tara_onayla("commitsiz")
        kk = next(k for k in kalemler.values() if k["tur"] == "kopya_klasor")
        sonuc = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")
        a = self.adim(sonuc, kk["id"])
        self.assertEqual(a["durum"], "geri_alindi")
        self.assertEqual((self.kok / "src_yedek" / "eski.py").read_text(encoding="utf-8"), "E = 1\n")
        self.assertFalse((self.kok / "src" / "eski.py").exists(), "kopyalanan dosya geri silinir")
        self.assertEqual(self.g("log", "-1", "--format=%s"), "zorunlu", "commit geri alındı")

    def test_catisma_birlestirme_iptal_sorun_acilir(self) -> None:
        self.dal("catisan", "src/a.py", "A = 'dal'\n")
        self.yaz("src/a.py", "A = 'ana'\n")
        self.g("commit", "-q", "-am", "ana değişti")
        once = self.g("rev-parse", "HEAD")
        self.tara_onayla()
        sonuc = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")
        a = self.adim(sonuc, "dal.catisan")
        self.assertEqual(a["durum"], "geri_alindi")
        self.assertIn("çatışma: src/a.py", a["neden"])
        self.assertEqual(self.g("rev-parse", "HEAD"), once)
        self.assertEqual(self.g("status", "--porcelain", "--", ".", ":(exclude)yol-haritasi", ":(exclude).yolharitasi"), "")
        self.assertFalse((self.kok / ".git" / "MERGE_HEAD").exists())
        self.assertEqual(len(self.sorunlar()), 1)

    def test_kapilar_dene_onay_dugum_okuma(self) -> None:
        self.dal("ozellik", "ozellik.txt", "x\n")
        self.tara_onayla()
        once = self.g("for-each-ref")
        d = toplama_uygula.uygula(self.ayar, onay=False, dene=True)
        self.assertTrue(d["dene"])
        self.assertIn("deneme", toplama_uygula.metin(d))
        self.assertEqual(self.g("for-each-ref"), once, "deneme hiçbir ref yazmaz")
        with self.assertRaises(PermissionError):
            toplama_uygula.uygula(self.ayar, onay=False, dugum="be-ses-2")
        with self.assertRaises(YhHata):
            toplama_uygula.uygula(self.ayar, onay=True)
        with self.assertRaises(YhHata):
            toplama_uygula.uygula(self.ayar, onay=True, dugum="yok-boyle-1")
        self.assertEqual(self.g("for-each-ref"), once, "kapıda durunca güvence de yazılmaz")
        self.assertFalse(toplama_uygula.kayit_yolu(self.ayar).exists())

    def test_onaysiz_kisiye_ve_oneri_degisen_kalem_uygulanmaz(self) -> None:
        self.dal("a", "a.txt", "a\n")
        self.dal("b", "b.txt", "b\n")
        self.g("branch", "c")
        kalemler = self.tara_onayla("dal.b")
        self.assertIn("dal.a", kalemler)
        veri = json.loads(toplama.veri_yolu(self.ayar).read_text(encoding="utf-8"))
        for k in veri["kalemler"]:
            if k["id"] == "dal.c":
                k["oneri"] = "kisiye"
        toplama.veri_yolu(self.ayar).write_text(json.dumps(veri), encoding="utf-8")
        p = {s["kalem"]: s for s in toplama_uygula.plan(self.ayar)}
        self.assertNotIn("dal.b", p, "onaylanmayan kalem planda yok")
        self.assertEqual(p["dal.c"]["durum"], "bekliyor")
        self.assertIn("öneri değişti", p["dal.c"]["neden"])
        self.assertEqual(p["dal.a"]["durum"], "sirada")

    def test_kirildi_onceden_kirik_sayilmaz(self) -> None:
        taban = {"test": {"ok": False, "kirmizi": ["t.a"]}, "lint": {"ok": True}}
        self.assertEqual(toplama_uygula.kirildi(taban, {"test": {"ok": False, "kirmizi": ["t.a"]}, "lint": {"ok": True}}), [])
        yeni = toplama_uygula.kirildi(taban, {"test": {"ok": False, "kirmizi": ["t.a", "t.b"]}, "lint": {"ok": False}})
        self.assertEqual(len(yeni), 2)
        self.assertIn("yeni kırmızı t.b", yeni[0] + yeni[1])

    def test_cli_kirmizida_cikis_1(self) -> None:
        self.dal("bozan", "bozuk.txt", "x\n")
        self.tara_onayla()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(["--kok", str(self.kok), "toplama-uygula", "--onay", "--dugum", "be-ses-2"])
        self.assertEqual(rc, 1)
        self.assertIn("GERİ ALINDI", out.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = cli.main(["--kok", str(self.kok), "toplama-uygula", "--dugum", "be-ses-2"])
        self.assertEqual(rc, 2)

    def olu_onayla(self, bulgular: list[dict]) -> str:
        """Ölü kod envanteri (sahte araç çıktısı) + öneri; yalnız ölü kod kalemi onaylanır. Kalem no döner."""
        toplama_olu.yaz(self.ayar, {"bulgular": bulgular, "araclar": []}, "t")
        toplama_oneri.oner(self.ayar)
        kid = next(k["id"] for k in toplama.panel(self.ayar)["kalemler"] if k["tur"] == "olu_kod")
        toplama.karar_yaz(self.ayar, kid, "onay")
        return str(kid)

    def test_olu_kod_tek_commit_mesajda_geri_yolu_revert_geri_getirir(self) -> None:
        """MOT-BAS-34b: dosya başına tek commit; silinebilen gider, değişken kişide kalır; mesajdaki yolla geri alınır."""
        ozgun = (
            "import os, sys\nimport json\n\nX = 1\n\n\n@staticmethod\ndef eski():\n    return 1\n\n\n"
            "def kullan():\n    return sys.argv\n"
        )
        self.yaz("src/b.py", ozgun)
        self.g("add", "src/b.py")
        self.g("commit", "-q", "-m", "b")
        once = self.g("rev-parse", "HEAD")
        b = {"dosya": "src/b.py", "guven": 90, "arac": "vulture"}
        kid = self.olu_onayla([
            b | {"satir": 1, "tur": "kullanılmayan içe aktarma", "ad": "os"},
            b | {"satir": 2, "tur": "kullanılmayan içe aktarma", "ad": "json"},
            b | {"satir": 4, "tur": "kullanılmayan değişken", "ad": "X"},
            b | {"satir": 8, "tur": "kullanılmayan işlev", "ad": "eski"},
        ])
        self.assertEqual([s["kalem"] for s in toplama_uygula.plan(self.ayar) if s["durum"] == "sirada"], [kid])
        sonuc = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")
        a = self.adim(sonuc, kid)
        self.assertEqual((a["durum"], a["test"]), ("yapildi", "yesil"), a["neden"])
        self.assertEqual(self.g("rev-list", "--count", f"{once}..HEAD"), "1", "grup başına tek commit")
        govde = (self.kok / "src" / "b.py").read_text(encoding="utf-8")
        self.assertEqual(govde, "import sys\n\nX = 1\n\n\n\n\ndef kullan():\n    return sys.argv\n")
        mesaj = self.g("log", "-1", "--format=%B")
        self.assertIn(f"yh-olu: {kid}", mesaj)
        self.assertIn("git revert", mesaj)
        self.assertIn("kullanılmayan değişken X", mesaj, "dokunulmayan bulgu mesajda")
        sha = self.g("rev-parse", "HEAD")
        self.assertEqual(a["geri_yolu"], f"git revert {sha}")
        self.assertEqual(self.g("log", "-1", "--format=%H", f"--grep=yh-olu: {kid}"), sha, "mesajdaki iz commit'i bulur")
        self.g("revert", "--no-edit", sha)
        self.assertEqual((self.kok / "src" / "b.py").read_text(encoding="utf-8"), ozgun)

    def test_olu_kod_kirmizida_commit_geri_alinir(self) -> None:
        self.yaz("eski.js", "module.exports = 1\n")
        self.yaz("zorunlu.txt", "eski.js\n")
        self.g("add", "eski.js", "zorunlu.txt")
        self.g("commit", "-q", "-m", "js")
        once = self.g("rev-parse", "HEAD")
        kid = self.olu_onayla(
            [{"dosya": "eski.js", "satir": 0, "tur": "kullanılmayan dosya", "ad": "eski.js", "guven": 100, "arac": "knip"}]
        )
        sonuc = toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2")
        a = self.adim(sonuc, kid)
        self.assertEqual(a["durum"], "geri_alindi")
        self.assertEqual(sonuc["durdu"], "")
        self.assertEqual(self.g("rev-parse", "HEAD"), once, "kırmızıda commit kalmaz")
        self.assertTrue((self.kok / "eski.js").is_file())
        self.assertEqual(len(self.sorunlar()), 1)

    def test_olu_kod_silinemeyen_atlanir(self) -> None:
        self.yaz("src/c.py", "X = 1\n")
        self.g("add", "src/c.py")
        self.g("commit", "-q", "-m", "c")
        once = self.g("rev-parse", "HEAD")
        kid = self.olu_onayla(
            [{"dosya": "src/c.py", "satir": 1, "tur": "kullanılmayan değişken", "ad": "X", "guven": 90, "arac": "vulture"}]
        )
        a = self.adim(toplama_uygula.uygula(self.ayar, onay=True, dugum="be-ses-2"), kid)
        self.assertEqual(a["durum"], "atlandi")
        self.assertIn("kişiye", a["neden"])
        self.assertEqual(self.g("rev-parse", "HEAD"), once)


class PySilTesti(unittest.TestCase):
    def test_yontem_dekorator_kismi_ice_aktarma(self) -> None:
        k = (
            "from a import b, c as d\n\n\nclass K:\n    @property\n    def x(self):\n        return 1\n\n"
            "    def y(self):\n        return d\n"
        )
        y = [
            {"satir": 1, "tur": "kullanılmayan içe aktarma", "ad": "b"},
            {"satir": 6, "tur": "kullanılmayan özellik", "ad": "x"},
            {"satir": 6, "tur": "kullanılmayan yöntem", "ad": "x"},
        ]
        metin, silinen, kalan = toplama_olusil.py_sil(k, y)
        self.assertEqual(metin, "from a import c as d\n\n\nclass K:\n\n    def y(self):\n        return d\n")
        self.assertEqual(len(silinen), 2)
        self.assertEqual(kalan, ["kullanılmayan özellik x"])

    def test_ic_ice_tanim_ve_bozuk_kaynak(self) -> None:
        k = "class K:\n    def m(self):\n        pass\n\n\nZ = 2\n"
        y = [{"satir": 1, "tur": "kullanılmayan sınıf", "ad": "K"}, {"satir": 2, "tur": "kullanılmayan yöntem", "ad": "m"}]
        self.assertEqual(toplama_olusil.py_sil(k, y)[0], "\n\nZ = 2\n")
        self.assertEqual(toplama_olusil.py_sil("def (:\n", y)[1], [])



if __name__ == "__main__":
    unittest.main()
