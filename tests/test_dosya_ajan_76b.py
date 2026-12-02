"""MOT-KOS-76b: ucuz ajan turu dosyasız hazır işlere dosya listesi çıkarır; çıktı tahmin dosyasına, notlara değil.
Koşu başında (esdongu) ve `yh ice` sonrasında çalışır."""

from __future__ import annotations

import os
import shutil
import subprocess
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import dosya_ajan, dosya_tahmin, esdongu, ice, islem
from yolharitasi.ayar import Ayar


def g(kok: object, *a: str) -> None:
    subprocess.run(["git", "-C", str(kok), *a], check=True, capture_output=True)


class DosyaAjanTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        kok = self.ayar.kok
        g(kok, "init", "-q", "-b", "main")
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        for y in ("motor/zz_alfa.py", "motor/zz_beta.py"):
            (kok / y).parent.mkdir(parents=True, exist_ok=True)
            (kok / y).write_text("x\n", encoding="utf-8")
        g(kok, "add", "motor")
        g(kok, "commit", "-q", "-m", "ilk")
        self.cagri: list[tuple[str, str]] = []
        self.yanit = ""

    def sahte(self, a: Ayar, istem: str, model: str) -> str:
        self.cagri.append((istem, model))
        return self.yanit

    def notlar(self) -> str:
        return "".join(p.read_text(encoding="utf-8") for p in (self.ayar.harita / "alanlar").rglob("*.md"))

    def test_dosyasiz_hazir_ise_tahmin_yazar_notlara_degil(self) -> None:
        x = islem.ekle(self.ayar, "BE-YUV", "Bir iş")
        islem.ekle(self.ayar, "BE-YUV", "Listeli iş", alanlar={"dosyalar": "motor/zz_beta.py"})
        kod = self.harita().madde(x).kod
        once = self.notlar()
        self.yanit = f'tamam {{"{kod}": ["motor/zz_alfa.py", "yok/dosya.py", "tests/t.py"], "XX-YY-9": ["motor/zz_beta.py"]}}'
        r = dosya_ajan.tur(self.ayar, calistir=self.sahte)
        self.assertEqual(r, {kod: ["motor/zz_alfa.py"]})  # yalnız izlenen dosya, bilinmeyen kod atıldı
        self.assertEqual(len(self.cagri), 1)
        istem, model = self.cagri[0]
        self.assertEqual(model, "haiku")
        self.assertIn(kod, istem)
        self.assertNotIn("Listeli iş", istem)  # kesin listesi olan aday değil
        self.assertIn("motor/zz_alfa.py", istem)
        self.assertEqual(dosya_tahmin.tahmin_oku(self.ayar), {kod: ["motor/zz_alfa.py"]})
        self.assertEqual(self.notlar(), once)
        # metin değişmedikçe yeniden sorulmaz
        dosya_ajan.tur(self.ayar, calistir=self.sahte)
        self.assertEqual(len(self.cagri), 1)

    def test_bozuk_cikti_ve_kapali(self) -> None:
        islem.ekle(self.ayar, "BE-YUV", "Bir iş")
        self.yanit = "anlamadım"
        self.assertEqual(dosya_ajan.tur(self.ayar, calistir=self.sahte), {})
        self.assertEqual(dosya_tahmin.tahmin_oku(self.ayar), {})
        with mock.patch.dict(os.environ, {"YH_DOSYA_AJAN": "0"}):
            self.assertEqual(dosya_ajan.tur(self.ayar, calistir=self.sahte), {})
        self.assertEqual(len(self.cagri), 1)

    def test_sezgisel_yeniden_uretim_ajani_korur(self) -> None:
        x = islem.ekle(self.ayar, "BE-YUV", "Bir iş")
        kod = self.harita().madde(x).kod
        self.yanit = f'{{"{kod}": ["motor/zz_beta.py"]}}'
        dosya_ajan.tur(self.ayar, calistir=self.sahte)
        dosya_tahmin.calistir(self.ayar, uygula_=True, olc_=False)
        self.assertEqual(dosya_tahmin.tahmin_oku(self.ayar)[kod], ["motor/zz_beta.py"])

    def test_kosu_basinda_cagrilir(self) -> None:
        cagri: list[int] = []
        self.ayar.ham.setdefault("kos", {})["paralel"] = 2
        son = esdongu.surdur(
            self.ayar, lambda *a: (0, ""), 0, lambda s: None, lambda: 0.0, False, False, False, lambda: False,
            dosya_ajani=lambda a: cagri.append(1),
        )
        self.assertTrue(son.startswith("DUR"), son)
        self.assertEqual(cagri, [1])

    def test_ice_sonrasi_cagrilir(self) -> None:
        cagri: list[str] = []
        with (
            mock.patch.object(ice, "_ice_aktar", return_value={"eklenen": 2, "yeni_alan": 0}),
            mock.patch.object(dosya_ajan, "tur", side_effect=lambda a, neden="": cagri.append(neden) or {"A": ["b"]}),
        ):
            self.assertEqual(ice.ice_aktar(self.ayar)["dosya_tahmini"], 1)
            ice.ice_aktar(self.ayar, kuru=True)
            ice.ice_aktar(self.ayar, dosya_ajani=False)
        self.assertEqual(cagri, ["ice"])
