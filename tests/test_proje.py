"""Çok proje: `[[motor]]` ayarı ve `yh proje liste` (MOT-PRJ-1a); `yh proje tara` / `yh proje ekle` (MOT-PRJ-1b)."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from tests import ornek
from tests.ornek import KasaTesti
from yolharitasi import cli, islem, proje
from yolharitasi.ayar import motorlar, yukle
from yolharitasi.hata import YhHata


class ProjeListeTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.motor = ornek.kur(self._gecici / "modelleyici")
        (self._gecici / "yalniz claude").mkdir()
        (self._gecici / "yalniz claude" / "CLAUDE.md").write_text("# x\n", encoding="utf-8")

    def _motor_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n" + metin, encoding="utf-8", newline="\n")

    def _uc_motor(self) -> None:
        self._motor_ekle(
            '[[motor]]\nad = "Modelleyici"\nkok = "../modelleyici"\ntakma = ["model"]\n\n'
            f'[[motor]]\nad = "Yalın"\nkok = "{(self._gecici / "yalniz claude").as_posix()}"\n\n'
            '[[motor]]\nad = "Kayıp"\nkok = "../yok"\n'
        )

    def test_ayar_motor_listesi(self) -> None:
        self.assertEqual(motorlar(self.ayar), [])
        self._uc_motor()
        ms = motorlar(self.ayar)
        self.assertEqual([m.ad for m in ms], ["Modelleyici", "Yalın", "Kayıp"])
        self.assertEqual(ms[0].kok.resolve(), self.motor.resolve(), "göreli kök sürücü köküne göre")
        self.assertEqual(ms[0].takma, ("model",))
        self.assertTrue(ms[1].kok.is_absolute())

    def test_bozuk_motor_ayari_hata(self) -> None:
        self._motor_ekle('[[motor]]\nad = "Eksik"\n')
        with self.assertRaises(YhHata):
            motorlar(self.ayar)

    def test_ayni_ad_iki_kez_hata(self) -> None:
        self._motor_ekle('[[motor]]\nad = "A"\nkok = "x"\n\n[[motor]]\nad = "a"\nkok = "y"\n')
        with self.assertRaises(YhHata):
            motorlar(self.ayar)

    def test_liste_durumlari(self) -> None:
        self._uc_motor()
        islem.basla(yukle(self.motor), "be-ses-2")
        ds = {d["ad"]: d for d in proje.liste(self.ayar)}
        m = ds["Modelleyici"]
        self.assertTrue(m["kurulu"])
        self.assertEqual(m["yarim"], ["BE-SES-2"])
        self.assertEqual(m["imlec"], "BE-SES-2")
        self.assertGreater(m["toplam"], 0)
        self.assertIn("soru", m)
        self.assertFalse(ds["Yalın"]["kurulu"])
        self.assertIn("/yh-kur", ds["Yalın"]["hata"])
        self.assertEqual(ds["Kayıp"]["hata"], "klasör yok")
        self.assertFalse((self._gecici / "yalniz claude" / ".yolharitasi.toml").exists(), "kurulu olmayana yazılmaz")

    def test_liste_motora_yazmaz(self) -> None:
        self._uc_motor()
        once = {p: p.stat().st_mtime_ns for p in self.motor.rglob("*") if p.is_file()}
        proje.liste(self.ayar)
        sonra = {p: p.stat().st_mtime_ns for p in self.motor.rglob("*") if p.is_file()}
        self.assertEqual(once, sonra)

    def test_cli_metin_ve_json(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "proje", "liste"]), 0)
        self.assertIn("motor yok", cikti.getvalue())
        self._uc_motor()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "proje", "liste"]), 0)
        metin = cikti.getvalue()
        self.assertIn("Modelleyici (model) · %", metin)
        self.assertIn("açık soru", metin)
        self.assertIn("Yalın · yh kurulu değil", metin)
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "proje", "--json"]), 0)
        veri = json.loads(cikti.getvalue())
        self.assertEqual([d["ad"] for d in veri], ["Modelleyici", "Yalın", "Kayıp"])


class ProjeTaraEkleTesti(KasaTesti):
    """MOT-PRJ-1b: projeler klasörü taranır (salt okuma); motor yalnız sürücü ayarına eklenir."""

    def setUp(self) -> None:
        super().setUp()
        self.motor = ornek.kur(self._gecici / "modelleyici")
        (self.motor / ".git").mkdir()
        self.yalin = self._gecici / "yalniz claude"
        self.yalin.mkdir()
        (self.yalin / "CLAUDE.md").write_text("# x\n", encoding="utf-8")
        (self._gecici / ".gizli").mkdir()

    def _cli(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "proje", *arg])
        return kod, cikti.getvalue()

    def _anlik(self) -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in self._gecici.rglob("*") if p.is_file()}

    def test_tara_durumlar_ve_yazmaz(self) -> None:
        once = self._anlik()
        ds = {d["ad"]: d for d in proje.tara(self.ayar)}
        self.assertEqual(self._anlik(), once, "tarama hiçbir dosyaya yazmaz")
        self.assertEqual(sorted(ds), ["modelleyici", "proje kökü", "yalniz claude"], "gizli klasör atlanır")
        m = ds["modelleyici"]
        self.assertTrue(m["git"] and m["yh"])
        self.assertIsNone(m["motor"])
        self.assertTrue(ds["proje kökü"]["surucu"])
        y = ds["yalniz claude"]
        self.assertEqual((y["git"], y["claude"], y["yh"]), (False, True, False))

    def test_tara_klasor_yok_hata(self) -> None:
        with self.assertRaises(YhHata):
            proje.tara(self.ayar, self._gecici / "yok")

    def test_tara_bozuk_motor_ayari_durdurmaz(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\n[[motor]]\nad = "Eksik"\n', encoding="utf-8", newline="\n")
        self.assertEqual(len(proje.tara(self.ayar)), 3)

    def test_ekle_goreli_takma_ve_motora_yazmaz(self) -> None:
        once = {p: p.read_bytes() for p in self.motor.rglob("*") if p.is_file()}
        d = proje.ekle(self.ayar, self.motor, "Modelleyici", ["model", 'tırnak"lı'])
        self.assertEqual(d["kok"], "../modelleyici")
        self.assertTrue(d["yh"])
        self.assertEqual({p: p.read_bytes() for p in self.motor.rglob("*") if p.is_file()}, once, "motora yazılmaz")
        ms = motorlar(self.ayar)
        self.assertEqual([(m.ad, m.takma) for m in ms], [("Modelleyici", ("model", 'tırnak"lı'))])
        self.assertEqual(ms[0].kok.resolve(), self.motor.resolve())
        self.assertEqual(proje.tara(self.ayar)[0]["motor"], "Modelleyici")
        self.assertNotIn("\r", (self.kok / ".yolharitasi.toml").read_bytes().decode("utf-8"))

    def test_ekle_ad_varsayilan_klasor_ve_kurulu_degil(self) -> None:
        d = proje.ekle(self.ayar, self.yalin)
        self.assertEqual(d["ad"], "yalniz claude")
        self.assertFalse(d["yh"])
        self.assertIn("/yh-kur", proje.ekle_satir(d))
        self.assertFalse((self.yalin / ".yolharitasi.toml").exists(), "kurulu olmayana yazılmaz")

    def test_ekle_baska_ust_klasor_mutlak(self) -> None:
        uzak = self._gecici / "derin" / "uzak"
        uzak.mkdir(parents=True)
        d = proje.ekle(self.ayar, uzak, "Uzak")
        self.assertEqual(d["kok"], uzak.resolve().as_posix())
        self.assertEqual(motorlar(self.ayar)[0].kok.resolve(), uzak.resolve())

    def test_ekle_reddeder(self) -> None:
        proje.ekle(self.ayar, self.motor, "Modelleyici")
        metin = (self.kok / ".yolharitasi.toml").read_text(encoding="utf-8")
        for yol, ad in ((self.motor, "Başka"), (self.yalin, "modelleyici"), (self.kok, "Ben"), (self._gecici / "yok", "")):
            with self.subTest(yol=yol.name, ad=ad), self.assertRaises(YhHata):
                proje.ekle(self.ayar, yol, ad)
        self.assertEqual((self.kok / ".yolharitasi.toml").read_text(encoding="utf-8"), metin, "reddedilen yazmaz")

    def test_cli_tara_ve_ekle(self) -> None:
        kod, metin = self._cli("tara")
        self.assertEqual(kod, 0)
        self.assertIn("modelleyici · git · CLAUDE.md yok · yh kurulu", metin)
        self.assertIn("proje kökü · git yok · CLAUDE.md yok · yh kurulu · sürücü (bu proje)", metin)
        self.assertIn("yh proje ekle <yol>", metin)
        kod, metin = self._cli("tara", str(self._gecici), "--json")
        self.assertEqual(len(json.loads(metin)), 3)
        kod, metin = self._cli("ekle", str(self.motor), "--ad", "Modelleyici", "--takma", "model")
        self.assertEqual(kod, 0)
        self.assertIn("motor eklendi: Modelleyici · ../modelleyici · takma: model", metin)
        _, metin = self._cli("liste")
        self.assertIn("Modelleyici (model) · %", metin)
        _, metin = self._cli("tara")
        self.assertIn("motor: Modelleyici", metin)
        hata = io.StringIO()
        with contextlib.redirect_stderr(hata), contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(cli.main(["--kok", str(self.kok), "proje", "ekle"]), 0)
        self.assertIn("yh proje ekle <yol>", hata.getvalue())


class ProjeKaydolTesti(KasaTesti):
    """EKO-CKR-7a: `yh proje kaydol` ekosistem proje kaydına yazar; projeye yazmaz."""

    def setUp(self) -> None:
        super().setUp()
        self.hedef = self._gecici / "yeni proje"
        self.hedef.mkdir()

    def test_kaydol_kayda_yazar_projeye_yazmaz(self) -> None:
        d = proje.kaydol(self.ayar, self.hedef, tur="uygulama", aciklama="deneme")
        self.assertEqual((d["ad"], d["yh"]), ("yeni proje", False))
        metin = (self.ayar.harita / "eko" / "projeler.toml").read_text(encoding="utf-8")
        self.assertIn('ad = "yeni proje"', metin)
        self.assertNotIn(str(self.hedef.parent), metin, "kayıtta yol yok")
        self.assertEqual(list(self.hedef.iterdir()), [], "projeye yazılmaz")
        self.assertIn("/yh-kur", proje.kaydol_satir(d))

    def test_ayni_ad_ve_olmayan_klasor_hata(self) -> None:
        proje.kaydol(self.ayar, self.hedef)
        with self.assertRaises(YhHata):
            proje.kaydol(self.ayar, self.hedef)
        with self.assertRaises(YhHata):
            proje.kaydol(self.ayar, self._gecici / "yok")

    def test_tam_harita_varsa_durur_gecisi_soyler(self) -> None:
        ayar_dosyasi = self.hedef / ".yolharitasi.toml"
        ayar_dosyasi.write_text('[proje]\nad = "Eski"\nharita = "plan"\n', encoding="utf-8")
        (self.hedef / "plan").mkdir()
        once = ayar_dosyasi.read_bytes()
        with self.assertRaisesRegex(YhHata, "FAZ 6"):
            proje.kaydol(self.ayar, self.hedef)
        self.assertFalse((self.ayar.harita / "eko" / "projeler.toml").exists(), "kayıt yazılmaz")
        self.assertEqual(ayar_dosyasi.read_bytes(), once, "eski proje bozulmaz")

    def test_hafif_kimlik_kaydolur(self) -> None:
        (self.hedef / ".yolharitasi.toml").write_text('[baglanti]\nharita = "projeler/yeni"\n', encoding="utf-8")
        self.assertTrue(proje.kaydol(self.ayar, self.hedef)["yh"])

    def test_cli(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "proje", "kaydol", str(self.hedef), "--ad", "Takma"])
        self.assertEqual(kod, 0)
        self.assertIn("proje kaydedildi: Takma", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()


class KokOnerTesti(KasaTesti):
    def _ayar_yaz(self, ek: str) -> None:
        d = self.kok / ".yolharitasi.toml"
        d.write_text(d.read_text(encoding="utf-8") + "\n" + ek, encoding="utf-8", newline="\n")

    def test_ayar_yoksa_ust_klasor(self) -> None:
        d = proje.kok_oner(self.ayar, "yeni")
        self.assertFalse(d["ayardan"])
        self.assertEqual(Path(d["kok"]), self.kok.resolve().parent / "yeni")
        self.assertFalse(d["var"])

    def test_ayardan_projeler_koku(self) -> None:
        hedef = self._gecici / "projeler"
        self._ayar_yaz(f'[eko]\nprojeler_koku = "{hedef.as_posix()}"\n')
        d = proje.kok_oner(self.ayar, " yeni ")
        self.assertTrue(d["ayardan"])
        self.assertEqual(Path(d["kok"]), hedef.resolve() / "yeni")
        self.assertFalse(hedef.exists(), "öneri klasör açmaz")
        self.assertIn("ayardan", proje.kok_oner_satir(d))

    def test_var_olan_klasor_isaretlenir(self) -> None:
        (self.kok.parent / "mevcut").mkdir(exist_ok=True)
        d = proje.kok_oner(self.ayar, "mevcut")
        self.assertTrue(d["var"])
        self.assertIn("zaten var", proje.kok_oner_satir(d))

    def test_gecersiz_ad(self) -> None:
        for kotu in ("", "..", "a/b", "a\\b", "x:y", "son."):
            with self.assertRaises(YhHata, msg=kotu):
                proje.kok_oner(self.ayar, kotu)

    def test_bos_ayar_degeri_hata(self) -> None:
        self._ayar_yaz('[eko]\nprojeler_koku = ""\n')
        with self.assertRaises(YhHata):
            proje.kok_oner(self.ayar, "yeni")
