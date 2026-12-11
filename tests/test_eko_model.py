"""EKO-VRZ-3a: model tarayıcı, sahte LM Studio / Ollama / klasörlere karşı."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi.ayar import AYAR_ADI, yukle
from yolharitasi.eko import model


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


if __name__ == "__main__":
    unittest.main()
