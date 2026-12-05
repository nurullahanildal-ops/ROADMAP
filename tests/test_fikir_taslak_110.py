"""MOT-BAS-110a / 110c: fikir taslağında dosya listesi ve sıra; yerleşen maddelere `dosyalar::` ve dependsOn."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from tests.test_fikir import IKI_DEPO, kart_doldur, sahte_github
from yolharitasi import fikir

TASLAK = (
    "## Yapı taslağı\n\nalan: UI-AJN\n"
    "- 4 Kartta canlı durum\n"
    "  - 4a Durum rengi | sade: Kart rengi durumu gösterir. | dosyalar: ui/renk.py, `ui/tema/`\n"
    "  - 4b Durum metni | dosyalar: ui/metin.py\n"
    "  - 4c Durum simgesi | paralel | dosyalar: ui/simge.py\n"
    "- 5 Kayıt | sonra: 4\n"
    "  - 5a Günlük | sonra: 4c | dosyalar: kayit.py\n"
    "  - 5b Özet\n"
)


def taslak_koy(yol, taslak: str = TASLAK) -> None:  # type: ignore[no-untyped-def]
    t = yol.read_text(encoding="utf-8")
    bas = t.index("## Yapı taslağı")
    son = t.index("## Etki")
    yol.write_text(t[:bas] + taslak + "\n" + t[son:], encoding="utf-8", newline="\n")


class TaslakSatiriTesti(unittest.TestCase):
    def test_isaretler_ayrisir(self) -> None:
        b, a = fikir.taslak_satiri("Başlık | sade: Düz cümle. | dosyalar: a.py, b/ | sonra: 1a, 2 | paralel")
        self.assertEqual(b, "Başlık")
        self.assertEqual(a, {"sade": "Düz cümle.", "dosyalar": "a.py, b/", "sonra": "1a, 2", "paralel": "evet"})

    def test_bilinmeyen_parca_geri_eklenir(self) -> None:
        b, a = fikir.taslak_satiri("A | B | sade: x | y")
        self.assertEqual(b, "A | B")
        self.assertEqual(a["sade"], "x | y")

    def test_eski_bicim_degismez(self) -> None:
        b, a = fikir.taslak_satiri("Durum rengi | sade: Kart rengi durumu gösterir.")
        self.assertEqual((b, a), ("Durum rengi", {"sade": "Kart rengi durumu gösterir."}))


class SiraTesti(unittest.TestCase):
    def madde(self, numara: str, alt: list[fikir.TaslakMadde] | None = None, **k: object) -> fikir.TaslakMadde:
        return fikir.TaslakMadde(numara, f"m{numara}", alt=alt or [], **k)  # type: ignore[arg-type]

    def test_kardes_varsayilan_sirali_paralel_ve_acik(self) -> None:
        m = [
            self.madde("1", [self.madde("1a"), self.madde("1b"), self.madde("1c", paralel=True)]),
            self.madde("2", [self.madde("2a", sonra=["1c"]), self.madde("2b")], sonra=["1"]),
        ]
        baglar, sorun = fikir.taslak_sirasi(m)
        self.assertEqual(sorun, [])
        self.assertEqual(
            sorted(baglar),
            sorted([("1b", "1a", "kardeş"), ("2", "1", "açık"), ("2a", "1c", "açık"), ("2b", "2a", "kardeş")]),
        )

    def test_olmayan_soy_ve_dongu_sorun(self) -> None:
        m = [self.madde("1", [self.madde("1a", sonra=["9z"]), self.madde("1b", sonra=["1"])])]
        sorun = fikir.taslak_sirasi(m)[1]
        self.assertTrue(any("`9z` taslakta yok" in s for s in sorun), sorun)
        self.assertTrue(any("`1b` sonra: `1` kendisi ya da soyu" in s for s in sorun), sorun)
        d = [self.madde("1", [self.madde("1a", sonra=["1b"]), self.madde("1b", sonra=["1a"])])]
        self.assertTrue(any("döngü" in s for s in fikir.taslak_sirasi(d)[1]))


class YerlestirmeTesti(KasaTesti):
    def hazirla(self, taslak: str = TASLAK) -> None:
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + '\n[arastirma]\nag = "izinli"\n', encoding="utf-8", newline="\n")
        k = fikir.ac(self.ayar, "Ajan kartlarına canlı durum", boyut="S")
        kart_doldur(k.yol, IKI_DEPO)
        taslak_koy(k.yol, taslak)

    def test_dosyalar_ve_sira_yazilir(self) -> None:
        self.hazirla()
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertEqual((r["durum"], r["eksik"]), ("kanitli", []))
        r = fikir.yerlestir(self.ayar, "F-0001")
        self.assertEqual(r["sira"], {"kardeş": 2, "açık": 2, "atlanan": 0})
        h = self.harita()
        kod = {m.baslik.split(" |")[0]: m for m in h.maddeler.values() if m.alan.kod == "UI-AJN"}
        renk, metin, simge = kod["Durum rengi"], kod["Durum metni"], kod["Durum simgesi"]
        self.assertEqual(renk.deger("dosyalar"), "ui/renk.py, ui/tema/")
        self.assertEqual(renk.deger("sade"), "Kart rengi durumu gösterir.")
        self.assertEqual(metin.bagimli, [renk.id], "kardeş sırası")
        self.assertEqual(simge.bagimli, [], "paralel işaretli: kardeş sırası yok")
        gunluk, ozet, kayit = kod["Günlük"], kod["Özet"], kod["Kayıt"]
        self.assertEqual(gunluk.bagimli, [simge.id], "açık sonra kardeş sırasının yerine geçer")
        self.assertEqual(ozet.bagimli, [gunluk.id])
        self.assertEqual(kayit.bagimli, [kod["Kartta canlı durum"].id], "üst madde yalnız açık sonra ile")
        self.assertEqual(gunluk.deger("dosyalar"), "kayit.py")

    def test_ust_dosyalari_listesiz_yapraga_gecer(self) -> None:
        self.hazirla(
            "## Yapı taslağı\n\nalan: UI-AJN\n"
            "- 4 Kartta canlı durum | dosyalar: ui/ortak.py, `ui/tema/`\n"
            "  - 4a Durum rengi\n"
            "  - 4b Durum metni | dosyalar: ui/metin.py\n"
        )
        fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        fikir.yerlestir(self.ayar, "F-0001")
        kod = {m.baslik: m for m in self.harita().maddeler.values() if m.alan.kod == "UI-AJN"}
        self.assertEqual(kod["Durum rengi"].deger("dosyalar"), "ui/ortak.py, ui/tema/")
        self.assertEqual(kod["Durum metni"].deger("dosyalar"), "ui/metin.py")
        self.assertEqual(kod["Kartta canlı durum"].deger("dosyalar"), "ui/ortak.py, ui/tema/")

    def test_bozuk_sira_dogrulamada_eksik(self) -> None:
        self.hazirla("## Yapı taslağı\n\nalan: UI-AJN\n- 4 Kart\n  - 4a A | sonra: 7x\n  - 4b B\n")
        r = fikir.dogrula(self.ayar, "F-0001", getir=sahte_github)
        self.assertEqual(r["durum"], "arastiriliyor")
        self.assertTrue(any("`7x` taslakta yok" in e for e in r["eksik"]), r["eksik"])


if __name__ == "__main__":
    unittest.main()
