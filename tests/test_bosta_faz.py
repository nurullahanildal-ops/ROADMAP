"""2026-12-11 (kişi: "bekleme olmasın"): makinede alınabilir iş kalmayınca faz kapısı esner (`[kos] bosta_faz_ac`).

Olay: masaüstünde 47 açık maddenin 9'u yalnız "FAZ 4 bitmedi" kapısında bekliyordu; FAZ 4'ün kalan işi laptopta ya da
bağımlılık arkasındaydı, masaüstü hazır iş varken boşta kaldı."""

from __future__ import annotations

from tests.ornek import KasaTesti
from yolharitasi import faz, islem, kos, olay, sahiplik, sira
from yolharitasi.harita import Harita

TASLAK = """Genel not: ses önce gelir.

## Faz 1 Ses yolu
- Mikrofon kaydı ağ geçidine gider.
- Node yolu kapanır.

## Faz 2 Ekran
- Ajan kartları görünür.
"""


class BostaFazTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        t = faz.taslak(TASLAK)
        for a, b in {
            f"- {faz.YOK}: Genel not: ses önce gelir. {{c1}}": "dışarıda: {c1} bağlam notu",
            f"- {faz.YOK}: Mikrofon": "- BE-SES: Mikrofon",
            f"- {faz.YOK}: Node yolu kapanır. {{c3}}": "  - Node yolu kapanır. | dosyalar: ag.py {c3}",
            f"- {faz.YOK}: Ajan kartları görünür. {{c4}}": "- UI-AJN: Ajan kartları görünür. | dosyalar: ekran.py {c4}",
        }.items():
            t = t.replace(a, b)
        (self.kok / "taslak.md").write_text(t, encoding="utf-8", newline="\n")
        self.ses, self.alt, self.ekran = faz.uygula(self.ayar, self.kok / "taslak.md")["eklenen"]
        # faz dışındaki örnek maddeler kapansın: alınabilir tek iş fazlarda kalsın
        h = Harita.yukle(self.ayar)
        for x in h.maddeler.values():
            if x.yaprak and x.id not in (self.alt, self.ekran):
                islem._kutu(self.ayar, x.id, "-")  # noqa: SLF001
        islem._kutu(self.ayar, self.alt, "!")  # noqa: SLF001  Faz 1'in tek işi engelli: faz bitmez

    def ac(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\nbosta_faz_ac = true\n", encoding="utf-8", newline="\n")

    def test_ayar_kapaliyken_faz_kapisi_bekletir(self) -> None:
        h = Harita.yukle(self.ayar)
        self.assertIn("faz kapısı", sira.faz_kapisi(h, h.madde(self.ekran)) or "")
        self.assertIsNone(sahiplik.faz_esnek_sec(self.ayar, h))
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR "))

    def test_bosta_sonraki_fazdan_alir_ve_isaretler(self) -> None:
        self.ac()
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith("PAKET "), p)
        h = Harita.yukle(self.ayar)
        self.assertEqual(h.madde(self.ekran).kutu, "/")
        olaylar = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == "kos_faz_esnek"]
        self.assertEqual([k["id"] for k in olaylar], [self.ekran])
        # başlamış iş sonraki seçimde kapıya takılıp geri bırakılmaz
        self.assertIsNone(sira.faz_kapisi(h, h.madde(self.ekran)))

    def test_bagimlilik_ve_kisi_kapisi_esnemez(self) -> None:
        self.ac()
        islem._kutu(self.ayar, self.alt, " ")  # noqa: SLF001
        yol = Harita.yukle(self.ayar).madde(self.ekran).alan.yol
        metin = yol.read_text(encoding="utf-8")
        yol.write_text(metin.replace(f"^{self.ekran}", f"[dependsOn:: {self.alt}] ^{self.ekran}"), encoding="utf-8")
        islem._kutu(self.ayar, self.alt, "!")  # noqa: SLF001
        self.assertIsNone(sahiplik.faz_esnek_sec(self.ayar, Harita.yukle(self.ayar)))
