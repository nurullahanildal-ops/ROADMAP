from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import sorgu_paket, sorgu_tara

AGAC = """# proje — tasarım

- **Durum:** tasarım onaylı; motor çalışıyor.
  Güncel ilerleme `yol-haritasi/` haritasındadır.
- **Tek kaynak:** bu dosya; `yok/olan.md` burada aranmaz.

## 2. Amaç

```
  hayal/yol.md                   §3 dışı, sayılmaz
```

## 3. Parçalar

```
proje-koku/
  docs/TASARIM.md                bu dosya
  motor/                         paket
    cekirdek.py                  alt girinti üst dizine eklenir
  sablonlar/yazilim|donanim/     kategori seti, `hayal/aciklama.md` açıklamada sayılmaz
  commands/yh*.md                komutlar
  a.py · b.py                    başlatıcılar
  belgeler/                      uzun açıklama,
                                 devam/satiri.md yol değil, açıklama devamı
  <ad>/                          yer tutucu
  {id}-{kisa}.md                 yer tutucu
  …/                             yer tutucu
  tests                          yol olmayan sözcük
```

`.yolharitasi.toml` örneği:

```toml
harita = "docs/yol-haritasi"
```

## 4. Sonraki

```
  hayal/dort.md                  §3 dışı
```
"""

VAR_OLAN = ["motor/cekirdek.py", "commands/yh.md", "a.py", "b.py"]
VAR_OLAN_DIZIN = ["motor", "sablonlar/yazilim", "sablonlar/donanim", "belgeler"]


class SorguTaraJTesti(KasaTesti):
    def kur_agac(self, metin: str = AGAC, eksik: str = "") -> Path:
        dosya = self.kok / sorgu_tara.TASARIM
        dosya.parent.mkdir(parents=True, exist_ok=True)
        dosya.write_text(metin, encoding="utf-8")
        for d in VAR_OLAN_DIZIN:
            if d != eksik:
                (self.kok / d).mkdir(parents=True, exist_ok=True)
        for f in VAR_OLAN:
            if f != eksik:
                (self.kok / f).parent.mkdir(parents=True, exist_ok=True)
                (self.kok / f).write_text("", encoding="utf-8")
        return dosya

    def j(self) -> list[dict[str, object]]:
        return sorgu_tara.gecis_j(self.ayar, self.harita(), [])

    def test_agac_yollari_ilk_sutun_ve_acilim(self) -> None:
        yollar = [y for _, y in sorgu_tara.agac_yollari(AGAC.splitlines())]
        self.assertEqual(
            yollar,
            ["docs/TASARIM.md", "motor/", "motor/cekirdek.py", "sablonlar/yazilim/", "sablonlar/donanim/",
             "commands/yh*.md", "a.py", "b.py", "belgeler/"],
        )

    def test_her_sey_varsa_bulgu_yok(self) -> None:
        self.kur_agac()
        self.assertEqual(self.j(), [])  # yer tutucu, açıklama, kök satırı, toml örneği, §3 dışı yanlış pozitif vermez

    def test_eksik_yol_dosya_satir_kanitli(self) -> None:
        dosya = self.kur_agac(eksik="motor/cekirdek.py")
        b = self.j()
        self.assertEqual(len(b), 1, b)
        self.assertEqual(b[0]["gecis"], "J")
        self.assertIn("motor/cekirdek.py", str(b[0]["ozet"]))
        yol, _, no = str(b[0]["kanit"]).rpartition(":")
        self.assertEqual(yol, sorgu_tara.TASARIM)
        self.assertIn("cekirdek.py", dosya.read_text(encoding="utf-8").splitlines()[int(no) - 1])
        self.assertTrue(sorgu_paket.kanit_gecerli(self.ayar, str(b[0]["kanit"])))

    def test_secenekli_dizin_tek_tek_denetlenir(self) -> None:
        self.kur_agac(eksik="sablonlar/donanim")
        self.assertEqual([str(b["ozet"]).rsplit(": ", 1)[1] for b in self.j()], ["sablonlar/donanim/"])

    def test_dizin_yerine_dosya_varsa_bulgu(self) -> None:
        self.kur_agac(eksik="belgeler")
        (self.kok / "belgeler").write_text("", encoding="utf-8")
        self.assertEqual(len(self.j()), 1)

    def test_glob_eslesmezse_bulgu(self) -> None:
        self.kur_agac(eksik="commands/yh.md")
        self.assertTrue(any("commands/yh*.md" in str(b["ozet"]) for b in self.j()))

    def test_durum_satiri_olmayan_yol(self) -> None:
        metin = AGAC.replace("`yol-haritasi/` haritasındadır", "`yok-dizin/` ve `docs/eksik.md` haritasındadır")
        dosya = self.kur_agac(metin)
        b = self.j()
        self.assertEqual(sorted(str(x["ozet"]).rsplit(": ", 1)[1] for x in b), ["docs/eksik.md", "yok-dizin/"])
        self.assertEqual({x["kanit"] for x in b}, {f"{sorgu_tara.TASARIM}:4"})
        self.assertIn("Güncel ilerleme", dosya.read_text(encoding="utf-8").splitlines()[3])

    def test_durum_kod_yok_derken_kod_var(self) -> None:
        self.kur_agac(AGAC.replace("motor çalışıyor", "Kod yok"))  # a.py, b.py kökte var
        b = self.j()
        self.assertEqual(len(b), 1, b)
        self.assertIn("Kod yok", str(b[0]["ozet"]))
        self.assertEqual(b[0]["kanit"], f"{sorgu_tara.TASARIM}:3")

    def test_kod_var_test_ve_gizli_dizini_saymaz(self) -> None:
        with tempfile.TemporaryDirectory() as g:
            kok = Path(g)
            for yol in ("tests/t.py", ".git/k.py", "node_modules/x.js", "docs/a.md"):
                (kok / yol).parent.mkdir(parents=True, exist_ok=True)
                (kok / yol).write_text("", encoding="utf-8")
            self.assertFalse(sorgu_tara._kod_var(kok))
            (kok / "src").mkdir()
            (kok / "src" / "m.py").write_text("", encoding="utf-8")
            self.assertTrue(sorgu_tara._kod_var(kok))

    def test_belgeye_dokunmaz(self) -> None:
        dosya = self.kur_agac(eksik="a.py")
        once = dosya.read_bytes()
        self.assertTrue(self.j())
        self.assertEqual(dosya.read_bytes(), once)
        self.assertFalse((self.kok / "a.py").exists())  # eksik yol yaratılmaz

    def test_belge_yoksa_bos(self) -> None:
        self.assertEqual(self.j(), [])


if __name__ == "__main__":
    unittest.main()
