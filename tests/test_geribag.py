from __future__ import annotations

from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import ag, geribag
from yolharitasi.ayar import yukle


class GeriBagTesti(KasaTesti):
    def _not(self, klasor: str, ad: str, metin: str) -> Path:
        y = self.kok / "yol-haritasi" / klasor / ad
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")
        return y

    def _kur(self) -> tuple[Path, Path, Path]:
        ay = self.kok / ".yolharitasi.toml"
        ek = '\n[baglayicilar]\nhafiza = "yol-haritasi/hafiza"\n'
        ay.write_text(ay.read_text(encoding="utf-8") + ek, encoding="utf-8", newline="\n")
        on_s = "---\ntur: sorun\nid: S-0001\n---\n# S-0001 deneme\n\n"
        on_k = "---\ntur: karar\nid: K-0001\n---\n# K-0001 deneme karar\n\n"
        s = self._not("sorunlar", "S-0001 deneme sorunu.md", on_s + "gövde [[K-0001 deneme karar]]\n")
        k = self._not("kararlar", "K-0001 deneme karar.md", on_k + "- Cevap: evet\n")
        d = self._not("hafiza", "Deneme dersi.md", "# Deneme dersi\n\nbkz [[S-0001 deneme sorunu]]\n")
        return s, k, d

    def test_iki_yonlu_blok_govde_ayni(self) -> None:
        s, k, d = self._kur()
        once = {y: y.read_text(encoding="utf-8") for y in (s, k, d)}
        self.assertGreaterEqual(geribag.guncelle(yukle(self.kok)), 2)
        kt = k.read_text(encoding="utf-8")
        self.assertIn(geribag.BASLA, kt)
        self.assertIn("[[S-0001 deneme sorunu]]", kt)  # sorun -> karar geri bağı
        self.assertIn("[[Deneme dersi]]", s.read_text(encoding="utf-8"))  # ders -> sorun geri bağı
        self.assertNotIn(geribag.BASLA, d.read_text(encoding="utf-8"))  # bağı olmayan notta blok yok
        for y, eski in once.items():  # blok dışı gövde birebir aynı
            simdi = geribag._blok_disi(y.read_text(encoding="utf-8").split("\n"))
            self.assertEqual(simdi.rstrip("\n"), eski.rstrip("\n"))

    def test_tekrar_ayni_ve_bag_kalkinca_blok_kalkar(self) -> None:
        s, k, _ = self._kur()
        ayar = yukle(self.kok)
        geribag.guncelle(ayar)
        self.assertEqual(geribag.guncelle(ayar), 0)
        yeni = s.read_text(encoding="utf-8").replace("[[K-0001 deneme karar]]", "")
        s.write_text(yeni, encoding="utf-8", newline="\n")
        geribag.guncelle(ayar)
        kt = k.read_text(encoding="utf-8")
        self.assertNotIn(geribag.BASLA, kt)
        self.assertNotIn("\n\n\n", kt)

    def test_madde_alani_karar_notuna_baglanir(self) -> None:
        _, k, _ = self._kur()
        alan = next(self.kok.rglob("Ajanlar ekranı.md"))
        eski = alan.read_text(encoding="utf-8")
        yeni = eski.replace("    - boyut:: M\n", "    - boyut:: M\n    - karar:: K-0001\n", 1)
        alan.write_text(yeni, encoding="utf-8", newline="\n")
        geribag.guncelle(yukle(self.kok))
        self.assertIn("- Maddeler: [[Ajanlar ekranı#^", k.read_text(encoding="utf-8"))

    def test_tabloda_ve_bagsiz_kasada_yazmaz(self) -> None:
        self.assertIn(ag.GERIBAG, ag.tuketiciler("bitti"))
        self.assertIn(ag.GERIBAG, ag.tuketiciler("ders"))
        self.assertEqual(geribag.guncelle(yukle(self.kok)), 0)


class DenetimTesti(GeriBagTesti):
    def test_yetim_tek_yonlu_kopuk_ve_durum_boyutu(self) -> None:
        self._kur()
        ayar = yukle(self.kok)
        self._not("hafiza", "Yalniz ders.md", "# Yalnız ders\n\nbağsız\n")
        once = {(t, y) for t, y, _ in geribag.denetle(ayar, yetim_bekleme=0)}
        self.assertIn(("yetim", "Yalniz ders"), once)
        self.assertIn(("tek yönlü", "K-0001 deneme karar"), once)  # blok henüz yazılmadı
        geribag.guncelle(ayar)
        sonra = {(t, y) for t, y, _ in geribag.denetle(ayar, yetim_bekleme=0)}
        self.assertNotIn(("tek yönlü", "K-0001 deneme karar"), sonra)
        self.assertIn(("yetim", "Yalniz ders"), sonra)
        self.assertFalse([x for x in sonra if x[0] == "kopuk"])

    def test_durum_en_cok_1kb(self) -> None:
        self._kur()
        for i in range(60):
            self._not("hafiza", f"Yetim {i} " + "u" * 80 + ".md", "# x\n")
        m = geribag.durum_metni(yukle(self.kok), yetim_bekleme=0)
        self.assertLessEqual(len(m.encode("utf-8")), 1024)
        self.assertIn("yetim", m)
