"""YAY-HER-16b: uçtan uca durum sınaması betiği (`tests/e2e/durum_sina.py`), Claude çağırmadan sahte çağrıcıyla sınanır."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

KOK = Path(__file__).resolve().parents[1]
_YOL = KOK / "tests" / "e2e" / "durum_sina.py"
_SPEC = importlib.util.spec_from_file_location("durum_sina", _YOL)
assert _SPEC and _SPEC.loader
ds = importlib.util.module_from_spec(_SPEC)
sys.modules["durum_sina"] = ds
_SPEC.loader.exec_module(ds)


def _akis(*araclar: tuple[str, dict[str, Any]], hata: bool = False) -> list[str]:
    satirlar = [json.dumps({"type": "system", "subtype": "init", "skills": ["yh"]})]
    for ad, girdi in araclar:
        satirlar.append(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "bakıyorum"}, {"type": "tool_use", "name": ad, "input": girdi}]}}))
    satirlar.append("bozuk satır {")
    satirlar.append(json.dumps({"type": "result", "is_error": hata, "result": "tamam", "total_cost_usd": 0.0123,
                                "usage": {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 5}}))
    return satirlar


class SahteClaude:
    """İsteğe göre gerçek yh komutunu koşar (Claude'un yapacağı gibi) ve stream-json bilgisini döndürür."""

    def __init__(self, bozuk: bool = False) -> None:
        self.bozuk = bozuk
        self.istemler: list[str] = []

    def __call__(self, metin: str, proje: Path) -> dict[str, Any]:
        self.istemler.append(metin)
        yh = ".claude/yh.py"
        if "Nerede" in metin:
            ds._yh(proje, "simdi")
            komut = f"py -3 {yh} simdi"
        elif "ekleyelim" in metin:
            ds._yh(proje, "fikir", "Karanlık tema")
            komut = f'py -3 {yh} fikir "Karanlık tema"'
        else:
            if not self.bozuk:
                ds._yh(proje, "basla")
            komut = f"py -3 {yh} basla"
        return ds.akis_coz(_akis(("Bash", {"command": komut})))


class DurumSinamaTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self._gecici.cleanup)
        self.proje = ds.kasa_kur(Path(self._gecici.name) / "deneme")

    def test_kasa_kurulur_iki_madde_skill_ve_baslatici(self) -> None:
        d = ds.durum_oku(self.proje)
        self.assertEqual({k: v["durum"] for k, v in d["maddeler"].items()}, {"UI-GIR-1": " ", "UI-GIR-2": " "})
        self.assertEqual(d["fikirler"], [])
        self.assertIn("init", d["olaylar"])
        self.assertTrue((self.proje / ".claude" / "skills" / "yh" / "SKILL.md").is_file())
        # skill'in `<iki üst klasör>/yh.py` başlatıcısı geçici projede çalışır.
        import subprocess
        cikti = subprocess.run([sys.executable, ".claude/yh.py", "simdi"], cwd=self.proje, capture_output=True,
                               text=True, encoding="utf-8", check=True).stdout
        self.assertIn("UI-GIR-1", cikti)

    def test_uc_istek_gecer_jeton_raporlanir(self) -> None:
        sahte = SahteClaude()
        sonuclar = ds.kos(self.proje, sahte)
        self.assertEqual(len(sahte.istemler), 3)
        self.assertEqual([s.ad for s in sonuclar], ["nerede", "ekle", "sira"])
        self.assertTrue(all(s.gecti for s in sonuclar), [s.hatalar for s in sonuclar])
        metin = ds.rapor(sonuclar)
        self.assertIn("Sonuç: 3/3 geçti", metin)
        self.assertIn("input_tokens 300", metin)
        self.assertIn("$0.0369", metin)

    def test_yanlis_durum_ve_yh_cagrilmamasi_yakalanir(self) -> None:
        sonuclar = ds.kos(self.proje, SahteClaude(bozuk=True))
        self.assertFalse(sonuclar[2].gecti)
        self.assertIn("UI-GIR-1 başlamadı", " ".join(sonuclar[2].hatalar))

        bos = ds.kos(self.proje, lambda metin, proje: ds.akis_coz(_akis(("Read", {"file_path": "x"}))),
                     ds.ISTEKLER[:1])
        self.assertEqual(bos[0].hatalar, ["yh çağrılmadı"])
        self.assertIn("KALDI", ds.rapor(bos))

    def test_degismedi_yeni_fikri_yakalar(self) -> None:
        once = ds.durum_oku(self.proje)
        ds._yh(self.proje, "fikir", "Başka bir şey")
        self.assertTrue(ds.degismedi(once, ds.durum_oku(self.proje)))
        self.assertTrue(ds.tema_eklendi(once, ds.durum_oku(self.proje)))


class AkisCozTesti(unittest.TestCase):
    def test_skill_ya_da_bash_yh_izi(self) -> None:
        self.assertTrue(ds.akis_coz(_akis(("Skill", {"skill": "yh"})))["yh"])
        self.assertTrue(ds.akis_coz(_akis(("Bash", {"command": "py -3 -m yolharitasi sira"})))["yh"])
        b = ds.akis_coz(_akis(("Bash", {"command": "git status"}), hata=True))
        self.assertFalse(b["yh"])
        self.assertTrue(b["sonuc"]["hata"])
        self.assertEqual(b["jeton"]["output_tokens"], 20)
        self.assertEqual(b["jeton"]["cache_creation_input_tokens"], 0)

    def test_cevapsiz_akis_hata_olur(self) -> None:
        with tempfile.TemporaryDirectory() as g:
            proje = ds.kasa_kur(Path(g) / "p")
            s = ds.kos(proje, lambda metin, proje: ds.akis_coz([]), ds.ISTEKLER[:1])
        self.assertIn("Claude cevap vermedi (oturum / ağ / süre)", s[0].hatalar)


if __name__ == "__main__":
    unittest.main()
