"""EKO-VRZ-3a: model tarayıcı, sahte LM Studio / Ollama / klasörlere karşı."""

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli
from yolharitasi.ayar import AYAR_ADI, yukle
from yolharitasi.eko import model
from yolharitasi.hata import YhHata


def _yaz(yol: Path, veri: bytes) -> Path:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(veri)
    return yol


def _sha(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()


class ModelTaramaTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name).resolve() / "proje"
        self.ev = Path(gecici.name).resolve() / "ev"
        self.kok.mkdir()
        self.ev.mkdir()

    def _tara(self, ayar_metni: str = "", liste: str | None = None, **ek):
        (self.kok / AYAR_ADI).write_text(ayar_metni, encoding="utf-8")
        return model.tara(yukle(self.kok), makine="m1", ev=self.ev, listele=lambda: liste, ortam={}, **ek)

    def test_hicbir_kaynak_yoksa_bos_ve_hatasiz(self) -> None:
        self.assertEqual(self._tara('[eko]\nmodel_klasorleri = ["yok"]\n'), model.Tarama())

    def test_klasor_taramasi_yalniz_model_dosyalarini_alir(self) -> None:
        _yaz(self.kok / "ai" / "alt" / "flux.safetensors", b"abc")
        _yaz(self.kok / "ai" / "not.txt", b"x")
        _yaz(self.kok / "diger" / "tripo.ckpt", b"de")
        t = self._tara('[eko]\nmodel_klasorleri = ["ai", { yol = "diger", calistirici = "TripoSG" }]\n')
        self.assertEqual(
            [(m.ad, m.sha256, m.boyut, m.makine, m.calistirici) for m in t.modeller],
            [("flux", _sha(b"abc"), 3, "m1", "ai"), ("tripo", _sha(b"de"), 2, "m1", "TripoSG")],
        )

    def test_ozet_yalniz_dosya_degisince_hesaplanir(self) -> None:
        dosya = _yaz(self.kok / "ai" / "a.gguf", b"abc")
        ayar = '[eko]\nmodel_klasorleri = ["ai"]\n'
        ilk = self._tara(ayar).modeller
        with mock.patch.object(model, "_ozet") as ozet:
            self.assertEqual(self._tara(ayar, onceki=ilk).modeller, ilk)
        ozet.assert_not_called()
        dosya.write_bytes(b"abcd")
        self.assertEqual(self._tara(ayar, onceki=ilk).modeller[0].sha256, _sha(b"abcd"))

    def test_lm_studio_listesi_indirme_klasorunden_okunur_ve_tekrar_etmez(self) -> None:
        indirme = self.kok / "llm"
        _yaz(indirme / "yayinci" / "m" / "m-Q4.gguf", b"gg")
        _yaz(self.ev / ".lmstudio" / "settings.json", json.dumps({"downloadsFolder": str(indirme)}).encode())
        liste = json.dumps(
            [
                {"modelKey": "m", "path": "yayinci/m/m-Q4.gguf", "quantization": {"name": "Q4_0"}},
                {"modelKey": "kayip", "path": "yayinci/yok.gguf"},
            ]
        )
        t = self._tara('[eko]\nmodel_klasorleri = ["llm"]\n', liste)
        self.assertEqual([(m.ad, m.surum, m.calistirici) for m in t.modeller], [("m", "Q4_0", model.LMS)])
        self.assertEqual(len(t.hatalar), 1)
        self.assertIn("kayip", t.hatalar[0])

    def test_lm_studio_gomulu_modeli_de_bulunur(self) -> None:
        _yaz(self.ev / ".lmstudio" / ".internal" / "bundled-models" / "y" / "e.gguf", b"e")
        t = self._tara(liste=json.dumps([{"modelKey": "e", "path": "y/e.gguf"}]))
        self.assertEqual(([m.ad for m in t.modeller], t.hatalar), (["e"], ()))

    def test_bozuk_lm_studio_ciktisi_oteki_kaynaklari_dusurmez(self) -> None:
        _yaz(self.kok / "ai" / "a.gguf", b"a")
        t = self._tara('[eko]\nmodel_klasorleri = ["ai"]\n', "bozuk")
        self.assertEqual(len(t.modeller), 1)
        self.assertIn(model.LMS, t.hatalar[0])

    def test_ollama_manifestten_sunucusuz_okunur(self) -> None:
        kok = self.ev / ".ollama" / "models"
        ozet = _sha(b"ol")
        _yaz(kok / "blobs" / f"sha256-{ozet}", b"ol")
        manifest = {"layers": [{"mediaType": model.OLLAMA_KATMAN, "digest": f"sha256:{ozet}"}]}
        _yaz(kok / "manifests" / "registry" / "library" / "qwen" / "8b", json.dumps(manifest).encode())
        (m,) = self._tara().modeller
        self.assertEqual((m.ad, m.surum, m.sha256, m.boyut, m.calistirici), ("qwen", "8b", ozet, 2, model.OLLAMA))


class ModelKatalogTesti(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name).resolve() / "proje"
        self.ev = Path(gecici.name).resolve() / "ev"
        self.kok.mkdir()
        (self.kok / AYAR_ADI).write_text('[eko]\nmodel_klasorleri = ["ai"]\n', encoding="utf-8")
        self.ayar = yukle(self.kok)
        self.yol = model.katalog_yolu(self.ayar)

    def _yazdir(self, makine: str = "m1") -> model.Tarama:
        return model.kataloga_yaz(self.ayar, makine=makine, ev=self.ev, listele=lambda: None, ortam={})

    def test_katalog_alanlari_yazilir_ve_tam_yol_girmez(self) -> None:
        _yaz(self.kok / "ai" / "a.gguf", b"abc")
        self.assertEqual(self._yazdir().hatalar, ())
        (m,) = model.katalog_oku(self.yol)
        self.assertEqual(
            (m.ad, m.sha256, m.boyut, m.makine, m.calistirici, m.yol), ("a", _sha(b"abc"), 3, "m1", "ai", "a.gguf")
        )
        veri = self.yol.read_bytes()
        self.assertNotIn(b"\r", veri)
        self.assertNotIn(self.kok.name.encode() + b"/", veri.replace(b"\\", b"/"))

    def test_makine_yalniz_kendi_kayitlarini_degistirir(self) -> None:
        eski = _yaz(self.kok / "ai" / "a.gguf", b"a")
        self._yazdir("m1")
        self._yazdir("m2")
        eski.unlink()
        _yaz(self.kok / "ai" / "b.gguf", b"b")
        self._yazdir("m2")
        self.assertEqual([(m.makine, m.ad) for m in model.katalog_oku(self.yol)], [("m1", "a"), ("m2", "b")])

    def test_hatali_taramada_eski_kayit_silinmez(self) -> None:
        _yaz(self.kok / "ai" / "a.gguf", b"a")
        self._yazdir()
        model.katalog_yaz(self.yol, model.Tarama(hatalar=("okunamadı",)), "m1")
        self.assertEqual(len(model.katalog_oku(self.yol)), 1)
        model.katalog_yaz(self.yol, model.Tarama(), "m1")
        self.assertEqual(model.katalog_oku(self.yol), ())

    def test_ikinci_yazimda_ozet_onbellekten_gelir(self) -> None:
        _yaz(self.kok / "ai" / "a.gguf", b"abc")
        self._yazdir()
        with mock.patch.object(model, "_ozet") as ozet:
            self._yazdir()
        ozet.assert_not_called()

    def test_yineleme_raporu_ve_indirmeden_once_sorgu(self) -> None:
        _yaz(self.kok / "ai" / "bir" / "Qwen-8B.gguf", b"ayni")
        _yaz(self.kok / "ai" / "iki" / "kopya.gguf", b"ayni")
        _yaz(self.kok / "ai" / "tek.gguf", b"baska")
        self._yazdir()
        kayitlar = model.katalog_oku(self.yol)
        ((x, y),) = model.yinelenenler(kayitlar)
        self.assertEqual({x.yol, y.yol}, {"Qwen-8B.gguf", "kopya.gguf"})
        self.assertIn("kopya.gguf", model.yineleme_raporu(kayitlar))
        self.assertEqual(model.yineleme_raporu([x]), "Yinelenen model yok.")
        self.assertEqual([m.yol for m in model.sorgu(kayitlar, "qwen 8b")], ["Qwen-8B.gguf"])
        self.assertEqual(len(model.sorgu(kayitlar, sha256="sha256:" + _sha(b"ayni").upper())), 2)
        self.assertEqual(model.sorgu(kayitlar, "flux"), ())
        self.assertEqual(model.sorgu(kayitlar), ())

    def test_ayracli_ad_semaya_uyar_ve_bozuk_katalog_hata_verir(self) -> None:
        m = model.Model("yayinci/m:8b", "", "00", 1, "m1", "x", "d.gguf")
        self.assertEqual(model.katalog_yaz(self.yol, model.Tarama((m,)), "m1"), [])
        self.assertEqual(model.katalog_oku(self.yol)[0].ad, "yayinci-m-8b")
        self.yol.write_text("bozuk =", encoding="utf-8")
        with self.assertRaises(YhHata):
            model.katalog_oku(self.yol)

    def _komut(self, *argv: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "model", *argv])
        return kod, cikti.getvalue()

    def test_komut_katalogu_yeniler_ve_sorgular(self) -> None:
        _yaz(self.kok / "ai" / "Qwen-8B.gguf", b"abc")
        with (
            mock.patch.object(model.shutil, "which", return_value=None),  # lms kurulu değil
            mock.patch.object(Path, "home", return_value=self.ev),
            mock.patch.dict("os.environ", {"OLLAMA_MODELS": str(self.ev / "yok")}),
        ):
            kod, metin = self._komut("yenile", "--json")
        self.assertEqual((kod, json.loads(metin)["model"], json.loads(metin)["hatalar"]), (0, 1, []))
        once = self.yol.read_bytes()
        for aranan in ("qwen 8b", _sha(b"abc").upper(), "sha256:" + _sha(b"abc")):
            kod, metin = self._komut("sorgu", aranan, "--json")
            self.assertEqual((kod, [m["dosya"] for m in json.loads(metin)["bulunan"]]), (0, ["Qwen-8B.gguf"]))
        self.assertIn("Qwen-8B.gguf", self._komut("sorgu", "qwen")[1])
        self.assertIn("indirilebilir", self._komut("sorgu", "flux")[1])
        self.assertEqual(self.yol.read_bytes(), once)  # sorgu hiçbir şey yazmaz

    def test_komut_yanlis_kullanimda_hata_verir(self) -> None:
        for argv in ((), ("sil",), ("sorgu",), ("sorgu", "  "), ("yenile", "fazla")):
            kod, metin = self._komut(*argv)
            self.assertEqual(kod, 2, argv)
            self.assertIn("yh eko model", metin)
        self.assertFalse(self.yol.exists())


if __name__ == "__main__":
    unittest.main()
