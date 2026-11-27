from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import ice
from yolharitasi.dogrula import dogrula
from yolharitasi.islem import ekle

DEFTER = """# Defter

## Açık istekler

### R-108 (2026-11-25) — Ses: uyandırma ve söz kesme
- [x] 1: ilk iş bitti
- [x] 2: ikinci iş bitti
- [ ] 7-soğuk: açılışta ısıtma
- [~] 9: alkış eşiği
- KİŞİYE SORULACAK: ısıtma ağ geçidinde mi?

### R-102 (2026-11-24) — U3 arayüz planı
- [ ] taşıma listesi gözden geçir

## Kapalı istekler (sıkıştırılmış)

- **R-106 (2026-11-25, DEV-0022)** — Eski karar yolu kapalı (`af9de72`)
- **R-103 (2026-11-24)** — Proje envanteri
"""

PLAN = """# R-200 Plan

## Taşıma

- [ ] 1. Mikrofon düğmesi
- [x] 2. Bitmiş satır

## 7. Temizlik planı

| adım | ne |
|---|---|
| 1 | eski dosyaları kopyala |
| 2 | çöpü boşalt |

## Fazlar

- **Faz listesi:** F0 keşif ✅ · F1 karar ✅ · F2 koruma · F3 standart.
"""

VIZYON = "# Belge\n\n## alt\n\n# Bölüm iki\n\n```\n# kod içi\n```\n\n# Bölüm üç\n"

AYAR_EK = """
[ice_kategori]
UI = ["arayuz", "mikrofon"]
BE = ["ses"]

[[ice]]
tur = "defter"
yol = "docs/PROGRESS.md"
kapali_kategori = "GUV"

[[ice]]
tur = "kutucuk"
desen = "docs/plans/*.md"

[[ice]]
tur = "dizin"
yol = "docs/dev-inbox"
desen = "DEV-*.md"
kategori = "BE"
alan = "BE-DEV"
alan_baslik = "Geliştirme istekleri"

[[ice]]
tur = "bolum"
yol = "docs/plans/R-200-plan.md"
baslik = "7. Temizlik planı"
kisi = "karar"
kategori = "BE"
alan = "BE-TMZ"
alan_baslik = "Temizlik"

[[ice]]
tur = "ayir"
yol = "docs/plans/R-200-plan.md"
desen = "^- \\\\*\\\\*Faz listesi:\\\\*\\\\*"
bitti = "✅"
zincir = true
kategori = "GUV"
alan = "GUV-FAZ"
alan_baslik = "Fazlar"

[[ice]]
tur = "basliklar"
yol = "VIZYON.md"
kategori = "GUV"
bolum_boyu = 2

[[ice]]
tur = "kod"
kategori = "BE"
alan = "BE-NODE"
alan_baslik = "Node taşıma"
baslik = "Taşı: {ad}"
oncelik = "P2"
dosyalar = ["src/wake.ts"]
"""


class IceTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        (self.kok / "docs" / "plans").mkdir(parents=True)
        (self.kok / "docs" / "dev-inbox" / "done").mkdir(parents=True)
        (self.kok / "src").mkdir()
        (self.kok / "docs" / "PROGRESS.md").write_text(DEFTER, encoding="utf-8")
        (self.kok / "docs" / "plans" / "R-200-plan.md").write_text(PLAN, encoding="utf-8")
        (self.kok / "docs" / "dev-inbox" / "DEV-0030.md").write_text("# DEV-0030 — Arayüze sayaç\n\nistek\n", encoding="utf-8")
        (self.kok / "docs" / "dev-inbox" / "done" / "DEV-0001.md").write_text("# eski\n", encoding="utf-8")
        (self.kok / "VIZYON.md").write_text(VIZYON, encoding="utf-8")
        (self.kok / "src" / "wake.ts").write_text("export const a = 1\n", encoding="utf-8")
        yol = self.kok / ".yolharitasi.toml"
        yol.write_text(yol.read_text(encoding="utf-8") + AYAR_EK, encoding="utf-8", newline="\n")

    def test_kapsam_ice_sonra_bos_ve_yeniden_calisir(self) -> None:
        once = ice.kapsam(self.ayar)
        self.assertGreater(len(once), 10)
        r = ice.ice_aktar(self.ayar)
        self.assertEqual(r["eklenen"], len(once))
        self.assertEqual(ice.kapsam(self.ayar), [], "kayıp iş 0")
        self.assertEqual(ice.ice_aktar(self.ayar)["eklenen"], 0, "yeniden çalışınca var olana dokunmaz")
        self.assertEqual([b.mesaj for b in dogrula(self.ayar) if b.seviye == "hata"], [])

    def test_bagdastiricilar(self) -> None:
        ice.ice_aktar(self.ayar)
        h = self.harita()
        ses = h.alan_bul("BE-R108")

        def kutu(bas: str) -> str:
            return next(m.kutu for m in ses.maddeler if m.baslik.startswith(bas))

        self.assertEqual(kutu("Biten: 2 satır"), "x")
        self.assertEqual(kutu("7-soğuk"), " ")
        self.assertEqual(kutu("Kişi kararı:"), "?")
        self.assertEqual(next(m for m in ses.maddeler if m.baslik.startswith("9:")).deger("not"), "defterde [~] yarım")
        self.assertEqual(len(h.alan_bul("GUV-KAPALI1").maddeler), 2)
        self.assertEqual([m.baslik for m in h.alan_bul("UI-R200P").maddeler], ["1. Mikrofon düğmesi"])
        self.assertEqual([m.baslik for m in h.alan_bul("BE-DEV").maddeler], ["DEV-0030 — Arayüze sayaç"])
        tmz = h.alan_bul("BE-TMZ").maddeler
        self.assertEqual([m.baslik for m in tmz], ["1 — eski dosyaları kopyala", "2 — çöpü boşalt"])
        self.assertEqual(tmz[0].deger("kisi"), "karar")
        faz = h.alan_bul("GUV-FAZ").maddeler
        self.assertEqual([m.kutu for m in faz], ["x", "x", " ", " "])
        self.assertEqual(faz[3].bagimli, [faz[2].id], "zincir")
        vz = [m for m in h.maddeler.values() if m.deger("onay") == "havuz" and m.deger("ice")]
        self.assertEqual(sorted(m.baslik for m in vz), ["Belge", "Bölüm iki", "Bölüm üç"], "kod içi başlık alınmaz")
        self.assertEqual(len({m.alan.kod for m in vz}), 2, "bolum_boyu = 2")
        node = h.alan_bul("BE-NODE").maddeler[0]
        self.assertEqual((node.baslik, node.deger("oncelik"), node.deger("dosyalar")), ("Taşı: wake.ts", "P2", "src/wake.ts"))

    def test_yeni_satir_kapsamda_gorunur(self) -> None:
        ice.ice_aktar(self.ayar)
        p = self.kok / "docs" / "PROGRESS.md"
        p.write_text(
            p.read_text(encoding="utf-8").replace("- [ ] taşıma listesi", "- [ ] yeni iş\n- [ ] taşıma listesi"), encoding="utf-8"
        )
        eksik = ice.kapsam(self.ayar)
        self.assertEqual([b.baslik for b in eksik], ["yeni iş"])


if __name__ == "__main__":
    unittest.main()


class KaynagiKapananTesti(IceTesti):
    def test_kaynakta_kapanan_madde_gorunur(self) -> None:
        ice.ice_aktar(self.ayar)
        p = self.kok / "docs" / "PROGRESS.md"
        p.write_text(
            p.read_text(encoding="utf-8").replace("- [ ] taşıma listesi gözden geçir", "- [x] taşıma listesi gözden geçir"),
            encoding="utf-8",
        )
        self.assertEqual([b for _, b in ice.kaynagi_kapanan(self.ayar)], ["taşıma listesi gözden geçir"])

    def test_baska_ureticinin_anahtari_sayilmaz(self) -> None:
        """MOT-BAS-12: `yarim:` / `denetim:` anahtarlı maddeler [[ice]] kaynağından gelmez; 'kaynakta yok' sayılmaz."""
        ice.ice_aktar(self.ayar)
        alan = "GUV-FAZ"
        for anahtar in ("yarim:todo:src/a.py:1234abcd", "denetim:backend:x", "ayikla:borc:y", "bosluk:amac"):
            ekle(self.ayar, alan, f"başka üretici {anahtar}", alanlar={"ice": anahtar})
        self.assertEqual(ice.kaynagi_kapanan(self.ayar), [])
        ekle(self.ayar, alan, "silinmiş kaynak birimi", alanlar={"ice": "defter:yok:00000000"})
        self.assertEqual([b for _, b in ice.kaynagi_kapanan(self.ayar)], ["silinmiş kaynak birimi"])
