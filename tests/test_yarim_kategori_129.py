"""Yarım proje ağacı: dallar kategoriye dağılır, eşleşmeyen "Diğer"e, vendor dışarıda (MOT-BAS-129).

Gerçek denemede (kopya proje) `security`, `vendor` … dahil neredeyse bütün alanlar ilk kategoriye (UI-UX) düşüyordu:
eşleşmeyen dal ilk kategoriye gidiyordu, dışarıdan alınmış kod klasörü de ayrı alan oluyordu.
"""

from __future__ import annotations

import shutil
import subprocess
import tomllib
import unittest

from tests.ornek import KasaTesti
from yolharitasi import yarim


class _Ortak(KasaTesti):
    def yaz(self, goreli: str, metin: str = "X = 1\n") -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def toml_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n" + metin, encoding="utf-8", newline="\n")

    def kategoriler(self) -> dict[str, str]:
        t = yarim.taslak(self.ayar)
        return {d.yol: d.kategori for d in t.dallar}


class DalKategoriTesti(_Ortak):
    """`dal_kategori`: kural, sonra kategori adı, sonra "diğer"."""

    def test_kural_dal_adinda_once(self) -> None:
        self.toml_ekle('[ice_kategori]\nGUV = ["secur", "auth"]\nBE = ["api", "server"]\n')
        a = self.ayar
        self.assertEqual(yarim.dal_kategori(a, "security", "varez/security"), "GUV")
        self.assertEqual(yarim.dal_kategori(a, "auth", "server/auth"), "GUV", "dal adı yoldaki üst klasörden önce")
        self.assertEqual(yarim.dal_kategori(a, "routes", "server/routes"), "BE", "dal adında yoksa yol")

    def test_kategori_adi_ve_kodu_eslesir(self) -> None:
        a = self.ayar  # UI "UI / UX", BE "Backend / Çekirdek", GUV "Güvenlik ve onay"
        self.assertEqual(yarim.dal_kategori(a, "ui", "ui"), "UI")
        self.assertEqual(yarim.dal_kategori(a, "backend", "backend"), "BE")
        self.assertEqual(yarim.dal_kategori(a, "guvenlik", "guvenlik"), "GUV")
        self.assertEqual(yarim.dal_kategori(a, "ve", "ve"), yarim.DIGER_KOD, "bağlaç eşlemez")

    def test_eslesmeyen_ilk_kategoriye_degil_digere(self) -> None:
        a = self.ayar
        self.assertEqual(yarim.dal_kategori(a, "docs", "docs"), yarim.DIGER_KOD)
        self.assertNotEqual(yarim.dal_kategori(a, "scripts", "scripts"), "UI")

    def test_projenin_diger_kategorisi_kullanilir(self) -> None:
        self.toml_ekle('[[kategori]]\nkod = "GEN"\nad = "Diğer işler"\n')
        self.assertEqual(yarim.dal_kategori(self.ayar, "docs", "docs"), "GEN")

    def test_acik_varsayilan_korunur(self) -> None:
        t = self.kok / ".yolharitasi.toml"  # kök tablo anahtarı: [proje]'den önce
        bas = 'ice_varsayilan_kategori = "BE"\n'
        t.write_text(bas + t.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        self.assertEqual(yarim.dal_kategori(self.ayar, "docs", "docs"), "BE")

    def test_vendor_proje_dosyasi_degil(self) -> None:
        a = self.ayar
        for g in ("vendor/lib.py", "web/vendor/x.js", "third_party/a.go", "Vendor/b.py", "bower_components/c.js"):
            self.assertFalse(yarim._proje_dosyasi(a, g), g)
        self.assertTrue(yarim._proje_dosyasi(a, "vendorlar/a.py"))
        self.assertTrue(yarim._proje_dosyasi(a, "src/vendor.py"), "dosya adı vendor olabilir")


@unittest.skipIf(shutil.which("git") is None, "git yok")
class AgacDagilimTesti(_Ortak):
    """Uçtan uca: taslak dalları dağıtır, `--uygula` "Diğer" kategorisini açar."""

    def setUp(self) -> None:
        super().setUp()
        self.toml_ekle('[ice_kategori]\nGUV = ["secur"]\n')
        for d in ("security", "ui", "backend", "docs", "vendor", "web/vendor"):
            for i in range(2):
                self.yaz(f"{d}/m{i}.py")
        subprocess.run(["git", "init", "-q", "-b", "ana"], cwd=self.kok, check=True, capture_output=True)

    def test_taslak_dagitir_vendor_disarida(self) -> None:
        k = self.kategoriler()
        self.assertEqual(k["security"], "GUV")
        self.assertEqual(k["ui"], "UI")
        self.assertEqual(k["backend"], "BE")
        self.assertEqual(k["docs"], yarim.DIGER_KOD)
        self.assertNotIn("vendor", k)
        self.assertFalse(any("vendor" in y for y in k), k)
        self.assertLess(sum(1 for v in k.values() if v == "UI"), len(k) - 1, "hepsi ilk kategoriye yığılmaz")

    def test_uygula_diger_kategorisini_acar(self) -> None:
        sonuc = yarim.uygula(self.ayar)
        self.assertGreaterEqual(sonuc["yeni_alan"], 4)
        with (self.kok / ".yolharitasi.toml").open("rb") as f:
            kodlar = [k["kod"] for k in tomllib.load(f)["kategori"]]
        self.assertEqual(kodlar.count(yarim.DIGER_KOD), 1)
        self.assertEqual(kodlar[:3], ["UI", "BE", "GUV"], "var olan kategoriler korunur")
        self.assertTrue((self.kok / "yol-haritasi" / "kategoriler" / "Diğer.md").is_file())
        notlar = [n for n in self.harita().notlar if n.on_str("kaynak_tur") == "yarim"]
        self.assertTrue(any(n.on_str("yol") == "docs" and "Diğer" in "\n".join(n.satirlar) for n in notlar))
        # yeniden çalışınca kategori ikilenmez
        yarim.uygula(self.ayar)
        with (self.kok / ".yolharitasi.toml").open("rb") as f:
            self.assertEqual([k["kod"] for k in tomllib.load(f)["kategori"]].count(yarim.DIGER_KOD), 1)


if __name__ == "__main__":
    unittest.main()
