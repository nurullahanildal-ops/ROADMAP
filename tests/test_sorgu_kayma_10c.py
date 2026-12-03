from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, sorgu, sorgu_kayma
from yolharitasi.harita import Harita
from yolharitasi.hata import YhHata

TASARIM = """# proje — tasarım

- **Durum:** tasarım onaylı.

## 3. Parçalar

```
proje/
  docs/TASARIM.md                bu dosya
  motor/var.py                   var
  motor/eksik.py                 yok
  motor/ikinci.py                yok
```
"""


class SorguKaymaTesti(KasaTesti):
    def _yaz(self, goreli: str, metin: str) -> Path:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")
        return y

    def setUp(self) -> None:
        super().setUp()
        self._yaz("docs/TASARIM.md", TASARIM)
        self._yaz("motor/var.py", "X = 1\n")

    def _kos(self, cevaplar: list[str] | None = None) -> str:
        return sorgu_kayma.calistir(self.ayar, Harita.yukle(self.ayar), cevaplar)

    def _no(self, yol: str) -> str:
        return sorgu_kayma.fark_no(f"TASARIM §3 ağacı var olmayan yolu anıyor: {yol}")

    def test_ilk_rapor_fark_basina_soru_sorar(self) -> None:
        m = self._kos()
        self.assertIn("kayma: 2 fark · yeni 2 · süren 0 · kapanan 0 (ilk rapor)", m)
        self.assertIn(f"? {self._no('motor/eksik.py')}:", m)
        self.assertIn(f"? {self._no('motor/ikinci.py')}:", m)
        self.assertIn("belge mi yanlış, kod mu eksik?", m)
        self.assertIn("docs/TASARIM.md:", m)  # kanıt dosya:satır
        kayit = json.loads((self.ayar.durum_dizini / "kayma.json").read_text(encoding="utf-8"))
        self.assertEqual(len(kayit["farklar"]), 2)

    def test_donemsel_kiyas_yeni_suren_kapanan(self) -> None:
        self._kos()
        self._yaz("motor/eksik.py", "Y = 2\n")  # bir fark kapandı
        yeni = TASARIM.replace("  motor/ikinci.py ", "  motor/ucuncu.py                yok\n  motor/ikinci.py ")
        self._yaz("docs/TASARIM.md", yeni)  # bir fark eklendi
        m = self._kos()
        self.assertIn("kayma: 2 fark · yeni 1 · süren 1 · kapanan 1 (önceki rapor 0 gün önce)", m)
        self.assertIn(f"{self._no('motor/ucuncu.py')} [yeni]", m)

    def test_cevapli_fark_yeniden_sorulmaz_kapaninca_duser(self) -> None:
        self._kos()
        eksik = self._no("motor/eksik.py")
        m = self._kos([f"{eksik}=kod"])
        self.assertIn(f"{eksik} = kod: kod eksik", m)
        self.assertIn(f"- {eksik} [kod]", m)
        self.assertNotIn(f"? {eksik}:", m)
        self.assertIn(f"? {self._no('motor/ikinci.py')}:", m)
        m = self._kos()
        self.assertNotIn(f"? {eksik}:", m)  # sonraki raporda da sorulmaz
        self._yaz("motor/eksik.py", "Y = 2\n")
        self._kos()
        kayit = sorgu_kayma.oku(self.ayar)
        self.assertNotIn(eksik, kayit["cevaplar"])

    def test_yanlis_cevap_reddedilir(self) -> None:
        self._kos()
        with self.assertRaises(YhHata):
            self._kos([f"{self._no('motor/eksik.py')}=belki"])
        with self.assertRaises(YhHata):
            self._kos(["KY-000000=belge"])

    def test_uyumlu_belge(self) -> None:
        self._yaz("motor/eksik.py", "")
        self._yaz("motor/ikinci.py", "")
        m = self._kos()
        self.assertIn("kayma: 0 fark", m)
        self.assertIn("Belge ve kod uyumlu.", m)

    def test_donem_onerisi(self) -> None:
        h = Harita.yukle(self.ayar)
        self.assertEqual(sorgu_kayma.donem_oneri(self.ayar), "")  # hiç rapor yoksa önermez
        self._kos()
        self.assertEqual(sorgu_kayma.donem_oneri(self.ayar), "")
        veri = sorgu_kayma.oku(self.ayar)
        veri["zaman"] = (datetime.now().astimezone() - timedelta(days=sorgu_kayma.DONEM_GUN + 1)).isoformat()
        (self.ayar.durum_dizini / "kayma.json").write_text(json.dumps(veri), encoding="utf-8")
        self.assertIn("`yh sorgula kayma` önerilir", sorgu_kayma.donem_oneri(self.ayar))
        self.assertIn("`yh sorgula kayma` önerilir", sorgu.oneri(self.ayar, h))

    def test_cli(self) -> None:
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "sorgula", "kayma"])
        self.assertEqual(kod, 0)
        self.assertIn("kayma: 2 fark", cikti.getvalue())
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            cli.main(["--kok", str(self.kok), "sorgula", "kayma", "--cevap", f"{self._no('motor/ikinci.py')}=belge"])
        self.assertIn("= belge: belge yanlış", cikti.getvalue())


if __name__ == "__main__":
    unittest.main()
