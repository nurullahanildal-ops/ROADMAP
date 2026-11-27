"""Sinir ağı uçtan uca (MOT-AG-1g): örnek kasada bir iş bitince zincir, türetilmiş dosyalar güncel, `dogrula` temiz."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import geribag, yeniden
from yolharitasi.cli import calistir
from yolharitasi.dogrula import dogrula


class AgUctanUcaTesti(KasaTesti):
    def yh(self, *argv: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(calistir(["--kok", str(self.kok), *argv]), 0)
        return cikti.getvalue()

    def _alan(self) -> Path:
        return next(self.kok.rglob("Ajanlar ekranı.md"))

    def test_bitti_zinciri_ve_dogrula_temiz(self) -> None:
        ay = self.kok / ".yolharitasi.toml"
        ek = '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n'
        ay.write_text(ay.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")
        self.yh("ders", "ekle", "--baslik", "Zincir dersi", "--belirti", "b", "--sebep", "s", "--cozum", "c", "--yakala", "y")
        self.yh("karar", "Ajan kartı nasıl?", "--cevap", "Küçük kart", "--kapsam", "alan")
        karar = next((self.kok / "yol-haritasi" / "kararlar").glob("K-0001*.md"))
        # Kişi madde notuna düz kimlikle karar bağlar; `yeniden bagla` wikilinke çevirir.
        alan = self._alan()
        alan.write_text(
            alan.read_text(encoding="utf-8").replace("  - [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b\n",
                "  - [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b\n    - karar:: K-0001\n"),
            encoding="utf-8", newline="\n")
        self.assertEqual(self.yh("yeniden", "bagla").split(":")[0], "wikilink")
        self.assertIn("karar:: [[K-0001", alan.read_text(encoding="utf-8"))

        self.yh("basla", "ui-ajn-2b")
        self.yh("bitti", "ui-ajn-2b", "--kanit", "test 1/1")

        self.assertIn("[x] **2b**", alan.read_text(encoding="utf-8"))
        self.assertIn("ui-ajn-2b", (self.kok / "yol-haritasi" / "Roadmap.md").read_text(encoding="utf-8"))
        kt = karar.read_text(encoding="utf-8")
        self.assertIn(geribag.BASLA, kt)  # madde -> karar geri bağı
        self.assertIn("[[Ajanlar ekranı#^", kt)
        self.assertEqual(geribag.guncelle(self.ayar), 0)  # zincir sonrası her şey güncel
        self.assertIn("temiz", self.yh("ag", "durum"))
        self.assertEqual([b for b in dogrula(self.ayar) if b.seviye == "hata"], [])

    def test_bagla_kuru_kosu_yazmaz(self) -> None:
        alan = self._alan()
        metin = alan.read_text(encoding="utf-8").replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - sorun:: S-9999\n")
        alan.write_text(metin, encoding="utf-8", newline="\n")
        once = alan.read_bytes()
        sonuc = yeniden.yeniden_bagla(self.ayar, uygula=False)
        self.assertEqual(sonuc["cevrildi"], 0)
        self.assertEqual(sonuc["cozulmedi"], 1)
        self.assertEqual(alan.read_bytes(), once)
