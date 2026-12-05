"""MOT-BAS-46: `yh yarim --hepsi` yarım hattın adımlarını `yarim.SIRA` sırasıyla tek komutla koşar; takılınca adımı ve nedeni
yazar; kayıtlı adımı atlar; biten adımın `hat:: yarim` maddesini kapatır; kos paketi bu yolu gösterir."""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, yavas
from yolharitasi import bitis, devir, kos, kurulum, onaytur, yarim, yarim_hepsi, zincir
from yolharitasi.ayar import yukle
from yolharitasi.cli import main
from yolharitasi.dosya import gecici_sil
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata

KODLAR = [k for k, _, _ in yarim.SIRA]


class ArgvTesti(unittest.TestCase):
    def test_yer_tutucular(self) -> None:
        self.assertEqual(
            yarim_hepsi.argv("yh yarim taban --tur --uygula --dugum <ID>", "BE-SES-3", "C:/p q"),
            ["yarim", "taban", "--tur", "--uygula", "--dugum", "BE-SES-3"],
        )
        self.assertEqual(yarim_hepsi.argv("yh kur --kesif --yarim <yol>", "", "C:/p q"), ["kur", "--kesif", "--yarim", "C:/p q"])
        self.assertEqual(
            yarim_hepsi.argv("yh yarim amac --sor --tur --dugum <ID>", "", "x"),
            ["yarim", "amac", "--sor", "--tur"],
            "düğüm yoksa --dugum çifti düşer",
        )


class SahteKosuTesti(KasaTesti):
    """Gerçek komutlar yerine sahte koşucu: sıra, takılma, atlama, kayıt denetimi."""

    def setUp(self) -> None:
        super().setUp()
        self.dugum = yarim.kurulum_dugumu(self.ayar)
        self.kosulan: list[list[str]] = []

    def kosucu(self, bozuk: str = "", kayitsiz: str = "") -> yarim_hepsi.Calistir:
        komutlar = {tuple(yarim_hepsi.argv(c, self.dugum, str(self.ayar.kok))): k for k, c, _ in yarim.SIRA}

        def kos_(arg: list[str]) -> int:
            self.kosulan.append(arg)
            kod = komutlar[tuple(arg)]
            if kod == bozuk:
                raise YhHata(f"{kod} bozuk: dosya yok")
            print(f"çıktı {kod}")
            if kod not in yarim_hepsi.KAYITSIZ and kod != kayitsiz:
                zincir.kaydet(self.ayar, kod, " ".join(arg), f"çıktı {kod}")
            return 0

        return kos_

    def test_hepsi_sirayla_kosar_ve_maddeleri_kapatir(self) -> None:
        s = yarim_hepsi.yurut(self.ayar, self.kosucu())
        self.assertIsNone(s.takilan)
        self.assertEqual([a.kod for a in s.adimlar], KODLAR, "belgedeki sıra")
        self.assertTrue(all(a.durum == "tamam" for a in s.adimlar))
        self.assertEqual(len(self.kosulan), len(KODLAR))
        h = Harita.yukle(self.ayar)
        acik = [c.kod for c in h.madde(self.dugum).cocuklar if c.deger("hat") == "yarim" and c.kutu != "x"]
        self.assertEqual(acik, [], "biten adımın maddesi kapandı")
        self.assertIn("hat bitti", yarim_hepsi.metin(s))

    def test_takilinca_adimi_ve_nedeni_yazar_sonra_kaldigi_yerden(self) -> None:
        s = yarim_hepsi.yurut(self.ayar, self.kosucu(bozuk="MOT-BAS-10b"))
        assert s.takilan is not None
        self.assertEqual((s.takilan.kod, s.takilan.durum), ("MOT-BAS-10b", "takıldı"))
        self.assertEqual([a.kod for a in s.adimlar], KODLAR[: KODLAR.index("MOT-BAS-10b") + 1], "takılınca durur")
        m = yarim_hepsi.metin(s)
        self.assertIn("takıldı: backend (MOT-BAS-10b): MOT-BAS-10b bozuk: dosya yok", m)
        self.assertEqual(m.count("dosya yok"), 1, "neden bir kez")
        self.kosulan.clear()
        s = yarim_hepsi.yurut(self.ayar, self.kosucu())
        self.assertIsNone(s.takilan)
        atlanan = [a.kod for a in s.adimlar if a.durum == "atlandı"]
        self.assertEqual(atlanan, [k for k in KODLAR[: KODLAR.index("MOT-BAS-10b")] if k not in yarim_hepsi.KAYITSIZ])
        self.assertEqual(self.kosulan[1][:2], ["yarim", "backend"], "keşiften sonra ilk koşan takılan adım")

    def test_kayit_yazilmazsa_takilir(self) -> None:
        s = yarim_hepsi.yurut(self.ayar, self.kosucu(kayitsiz="MOT-BAS-10a"))
        assert s.takilan is not None
        self.assertEqual(s.takilan.kod, "MOT-BAS-10a")
        self.assertIn("zincir kaydı yazılmadı", s.takilan.not_)

    def test_onay_turu_kiside_iken_durur(self) -> None:
        onaytur.ertele(self.ayar, "amac", "Amaç bu mu?", ["evet"], "evet", "", "amac")
        s = yarim_hepsi.yurut(self.ayar, self.kosucu())
        assert s.takilan is not None
        self.assertEqual(s.takilan.kod, "MOT-BAS-26c")
        self.assertIn("kişi onayı bekliyor (1 konu)", s.takilan.not_)
        self.assertIn("yh cevap", s.sonra)

    def test_kos_paketi_yolu_gosterir(self) -> None:
        h = Harita.yukle(self.ayar)
        adim = next(c for c in h.madde(self.dugum).cocuklar if c.deger("hat") == "yarim")
        self.assertIn("yarım hat: yh yarim --hepsi", kos.paket(self.ayar, h, adim))
        baska = next(m for m in h.maddeler.values() if m.yaprak and not m.deger("hat") and not m.alanlar.get("ice"))
        self.assertNotIn("yh yarim --hepsi", kos.paket(self.ayar, h, baska))


class DerinlikTesti(KasaTesti):
    """MOT-DVR-13a: profil SIRA'nın alt kümesini koşar; öneri proje boyutundan, seçim onay turunda."""

    dugum: str
    kosulan: list[list[str]]
    kosucu = SahteKosuTesti.kosucu

    def setUp(self) -> None:
        super().setUp()
        self.dugum = yarim.kurulum_dugumu(self.ayar)
        self.kosulan = []

    def kutular(self) -> dict[str, str]:
        h = Harita.yukle(self.ayar)
        return {c.deger("asama"): c.kutu for c in h.madde(self.dugum).cocuklar if c.deger("hat") == "yarim"}

    def kodla(self, sayi: int) -> None:
        d = self.ayar.kod_kok / "src"
        d.mkdir(parents=True, exist_ok=True)
        for i in range(sayi):
            (d / f"m{i}.py").write_text("X = 1\n", encoding="utf-8")

    def test_profiller_sira_alt_kumesi(self) -> None:
        for ad, kodlar in yarim.PROFILLER.items():
            with self.subTest(profil=ad):
                self.assertEqual(list(kodlar), [k for k in KODLAR if k in kodlar])
        self.assertEqual(list(yarim.PROFILLER["tam"]), KODLAR)
        self.assertLess(set(yarim.PROFILLER["hizli"]), set(yarim.PROFILLER["standart"]))

    def test_her_profil_kendi_adimlarini_kosar(self) -> None:
        for ad in ("hizli", "standart", "tam"):
            with self.subTest(profil=ad):
                zincir.yaz(self.ayar, {"adimlar": {}})
                s = yarim_hepsi.yurut(self.ayar, self.kosucu(), ad)
                self.assertIsNone(s.takilan)
                self.assertEqual([a.kod for a in s.adimlar], list(yarim.PROFILLER[ad]))
                self.assertNotIn(zincir.siradaki(self.ayar), set(yarim.PROFILLER[ad]) - set(yarim_hepsi.KAYITSIZ))

    def test_secilen_profil_disi_madde_iptal_ve_kayit_kalici(self) -> None:
        yarim_hepsi.yurut(self.ayar, self.kosucu(), "hizli")
        kutu = self.kutular()
        for k in KODLAR:
            self.assertEqual(kutu[k.lower()], "x" if k in yarim.PROFILLER["hizli"] else "-", k)
        s = yarim_hepsi.yurut(self.ayar, self.kosucu())
        self.assertEqual(s.derinlik, "hizli", "bayraksız koşu kayıtlı profili sürdürür")
        self.assertIn("derinlik hizli", yarim_hepsi.metin(s))
        self.assertTrue(bitis.bitti_mi(zincir.oku(self.ayar)), "kısa profilde zincir kendi son adımıyla biter")

    def test_kucuk_projede_oneri_onay_turuna(self) -> None:
        self.kodla(2)
        s = yarim_hepsi.yurut(self.ayar, self.kosucu())
        self.assertEqual(s.derinlik, "hizli")
        assert s.takilan is not None
        self.assertEqual(s.takilan.kod, "MOT-BAS-26c")
        konu = [k for _, k in onaytur.bekleyenler(self.ayar)]
        self.assertEqual([(k["konu"], k["oneri"]) for k in konu], [("derinlik", "hizli")])
        self.assertNotIn("-", self.kutular().values(), "seçim kesinleşmeden madde iptal edilmez")

    def test_turda_buyuk_profil_secilirse_eksikler_kosar(self) -> None:
        self.kodla(2)
        yarim_hepsi.yurut(self.ayar, self.kosucu())
        onaytur._derinlik_cevapla(self.ayar, {}, "tam")
        self.assertEqual(zincir.oku(self.ayar)["derinlik"], "tam")
        self.assertEqual(zincir.siradaki(self.ayar), "MOT-BAS-2a")
        with self.assertRaises(YhHata):
            onaytur._derinlik_cevapla(self.ayar, {}, "belki")

    def test_oneri_boyuttan(self) -> None:
        self.assertEqual(yarim.derinlik_onerisi(self.ayar)[0], "tam", "ölçülemeyen boyut")
        self.kodla(yarim.HIZLI_SINIR + 1)
        self.assertEqual(yarim.derinlik_onerisi(self.ayar)[0], "standart")
        self.kodla(yarim.STANDART_SINIR + 1)
        self.assertEqual(yarim.derinlik_onerisi(self.ayar)[0], "tam")


@unittest.skipIf(shutil.which("git") is None, "git yok")
@yavas
class GercekKomutTesti(unittest.TestCase):
    """Gerçek komutlarla, yeni kurulmuş (alanı olmayan) yarım projede: amaç ağaçtan önce düğümsüz ertelenir, ajan çıktısı
    gereken sorgu bulgusunda takılır; çıktı verilince onay turunda durur, cevapla biter."""

    def setUp(self) -> None:
        import tempfile

        self.d = Path(tempfile.mkdtemp(prefix="yh-hepsi-"))
        self.addCleanup(gecici_sil, self.d)
        self.kok = self.d / "proje"
        (self.kok / "src").mkdir(parents=True)
        (self.kok / "README.md").write_text("# Sayaç\n\nKomut satırında gün sayan küçük araç.\n", encoding="utf-8")
        (self.kok / "src" / "sayac.py").write_text("# TODO: hafta sonu say\nX = 1\n", encoding="utf-8")
        (self.kok / "src" / "araclar.py").write_text("Y = 2\n", encoding="utf-8")
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run([*g, "init", "-q", "-b", "main"], cwd=self.kok, check=True)
        subprocess.run([*g, "add", "."], cwd=self.kok, check=True)
        subprocess.run([*g, "commit", "-q", "-m", "sayaç: ilk"], cwd=self.kok, check=True)
        kurulum.init(self.kok, "Sayaç", "SAY")
        ev = self.d / "ev"
        for ad, deger in {"USERPROFILE": str(ev), "HOME": str(ev), "CLAUDE_CODE_SESSION_ID": "", "YH_KOS_SURUCU": ""}.items():
            y = mock.patch.dict(os.environ, {ad: deger})
            y.start()
            self.addCleanup(y.stop)

    def cli(self, *arg: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            kod = main(["--kok", str(self.kok), *arg])
        return kod, out.getvalue()

    def test_bayraksiz_kucuk_proje_hizli_biter(self) -> None:
        kod, cikti = self.cli("yarim", "--hepsi")
        self.assertEqual(kod, 1, cikti)
        self.assertIn("derinlik hizli", cikti)
        ayar = yukle(self.kok)
        tur = onaytur.tur_maddesi(Harita.yukle(ayar), yarim.kurulum_dugumu(ayar))
        self.assertEqual(self.cli("cevap", tur.kod, "hepsi")[0], 0)
        kod, cikti = self.cli("yarim", "--hepsi")
        self.assertEqual(kod, 0, cikti)
        n = len(yarim.PROFILLER["hizli"])
        self.assertIn(f"{n}/{n} adım", cikti)
        self.assertIn("BİTİŞ KARTI", cikti)
        h = Harita.yukle(ayar)
        cocuk = h.madde(yarim.kurulum_dugumu(ayar)).cocuklar
        self.assertEqual([c.kod for c in cocuk if c.deger("hat") == "yarim" and c.kutu not in "x-"], [])

    def test_tek_komut_hattin_sonuna(self) -> None:
        ayar = yukle(self.kok)
        self.assertFalse([n for n in Harita.yukle(ayar).notlar if n.kod], "yeni kurulum: alan yok")
        kod, cikti = self.cli("yarim", "--hepsi", "--derinlik", "tam")  # küçük proje: öneri hızlı olurdu
        self.assertEqual(kod, 1, cikti)
        self.assertIn("amaç (MOT-BAS-2b): tamam · onay turuna ertelendi", cikti, "ağaçtan önce düğümsüz")
        self.assertIn("takıldı: sorgu bulguları (MOT-BAS-26d)", cikti)
        self.assertIn("sorgu_ajan.md yok", cikti)
        bekleyen = onaytur.bekleyenler(ayar)
        amac = [k for _, k in bekleyen if k["konu"] == "amac"]
        self.assertTrue(amac and amac[0]["hedef"], "ağaçtan sonra amaç sorusu kuruluma bağlandı")

        (ayar.durum_dizini / "sorgu_ajan.md").write_text("[]\n", encoding="utf-8")
        kod, cikti = self.cli("yarim", "--hepsi")
        self.assertEqual(kod, 1, cikti)
        self.assertIn("ağaç (MOT-BAS-2d): atlandı · kayıtlı", cikti)
        self.assertIn("takıldı: onay turu (MOT-BAS-26c): kişi onayı bekliyor", cikti)

        for _ in range(3):  # cevap sonrası yeniden koşan adımlar yeni konu açabilir: sonraki tur
            tur = onaytur.tur_maddesi(Harita.yukle(ayar), yarim.kurulum_dugumu(ayar))
            if tur.kutu != "?":
                break
            self.assertEqual(self.cli("cevap", tur.kod, "hepsi")[0], 0)
            kod, cikti = self.cli("yarim", "--hepsi")
            if kod == 0:
                break
        self.assertEqual(kod, 0, cikti)
        self.assertIn("hat bitti", cikti)
        self.assertIn(f"{len(yarim.SIRA)}/{len(yarim.SIRA)} adım", cikti)
        self.assertEqual(zincir.bayatlar(ayar), [])
        self.assertEqual(onaytur.bekleyenler(ayar), [])


if __name__ == "__main__":
    unittest.main()


class ZincirTazelikKaydiTesti(KasaTesti):
    """MOT-DVR-11a: adım kaydında HEAD sha ve adımın okuduğu yollar var."""

    def commit(self, ad: str) -> str:
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        (self.ayar.kok / ad).parent.mkdir(parents=True, exist_ok=True)
        (self.ayar.kok / ad).write_text(ad, encoding="utf-8")
        subprocess.run([*g, "add", ad], cwd=self.ayar.kok, check=True)
        subprocess.run([*g, "commit", "-q", "-m", ad], cwd=self.ayar.kok, check=True)
        c = subprocess.run(
            [*g, "rev-parse", "HEAD"], cwd=self.ayar.kok, check=True,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        return c.stdout.strip()

    def kayit(self, kod: str, girdi: str = "g", cikti: str = "c") -> dict[str, object]:
        zincir.kaydet(self.ayar, kod, girdi, cikti)
        return zincir.oku(self.ayar)["adimlar"][kod]

    def test_head_ve_yollar(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=self.ayar.kok, check=True)
        ilk = self.commit("a.txt")
        amac = self.kayit("MOT-BAS-2b")
        self.assertEqual(amac["head"], ilk)
        self.assertIn("README.md", amac["yollar"])  # type: ignore[arg-type]
        self.assertNotIn(".", amac["yollar"])  # type: ignore[arg-type]
        self.assertEqual(self.kayit("MOT-BAS-10a")["yollar"], ["."])
        self.assertEqual(self.kayit("MOT-BAS-2g")["yollar"], [])
        ikinci = self.commit("b.txt")
        self.assertEqual(self.kayit("MOT-BAS-2b", "onay turu K-0001", "cevap")["head"], ilk, "cevap projeyi okumaz")
        self.assertEqual(self.kayit("MOT-BAS-2b")["head"], ikinci, "yeniden koşan adım tazelenir")

    def test_kesisen_adim_bayat_olur_devirde_tek_satir(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=self.ayar.kok, check=True)
        self.commit("a.txt")
        for kod in ("MOT-BAS-2b", "MOT-BAS-10a", "MOT-BAS-2g"):
            self.kayit(kod)
        self.assertEqual(zincir.kod_bayatlari(self.ayar), {})

        harita = self.ayar.harita.relative_to(self.ayar.kok).as_posix()
        self.commit(f"{harita}/not.txt")
        self.assertEqual(zincir.kod_bayatlari(self.ayar), {}, "harita commit'i analizi eskitmez")

        self.commit("b.txt")
        self.assertEqual(zincir.kod_bayatlari(self.ayar), {"MOT-BAS-10a": ["b.txt"]}, "amaç b.txt okumaz")
        kart = devir.kart(self.ayar, yaz=False)
        self.assertEqual(zincir.bayatlar(self.ayar), [], "yaz=False kayda dokunmaz")
        satir = [s for s in kart.splitlines() if s.startswith("Analiz")]
        self.assertEqual(len(satir), 1)
        self.assertIn("1 yarım adım bayat", satir[0])
        self.assertIn("b.txt", satir[0])

        devir.kart(self.ayar)
        self.assertEqual(zincir.bayatlar(self.ayar), ["MOT-BAS-10a"], "yalnız o adım; sonrakiler zincirlenmez")
        self.assertIn("Analiz", devir.kart(self.ayar, yaz=False), "işaretlenen adım koşana kadar görünür")
        self.kayit("MOT-BAS-10a")
        self.assertEqual(zincir.kod_bayatlari(self.ayar), {})
        self.assertNotIn("Analiz", devir.kart(self.ayar, yaz=False))

        self.commit("README.md")
        self.assertEqual(list(zincir.tazele(self.ayar)), ["MOT-BAS-2b", "MOT-BAS-10a"])

    def test_bulunamayan_head_bayat_sayilir(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=self.ayar.kok, check=True)
        self.commit("a.txt")
        self.kayit("MOT-BAS-10a")
        v = zincir.oku(self.ayar)
        v["adimlar"]["MOT-BAS-10a"]["head"] = "0" * 40
        zincir.yaz(self.ayar, v)
        self.assertEqual(zincir.tazele(self.ayar), {"MOT-BAS-10a": []})

    def test_git_yoksa_bos_head(self) -> None:
        with mock.patch.object(zincir.git, "_git", return_value=None):
            self.assertEqual(self.kayit("MOT-BAS-10a")["head"], "")


class KurulmamisKokTesti(unittest.TestCase):
    """MOT-BAS-67: ayarsız kökte `--hepsi` tek satır hata vermez; keşif yapar, `yh init` komutunu söyler, projeye yazmaz."""

    def test_kesif_ve_init_komutu(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as ev:
            (Path(d) / "a.py").write_text("x = 1\n", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with (
                mock.patch.dict(os.environ, {"USERPROFILE": ev, "HOME": ev}),
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(err),
            ):
                kod = main(["--kok", d, "yarim", "--hepsi"])
            self.assertEqual(kod, 1)
            self.assertEqual(err.getvalue(), "")
            self.assertIn("kurulmamış", out.getvalue())
            self.assertIn("init --sablon", out.getvalue())
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ["a.py"])
