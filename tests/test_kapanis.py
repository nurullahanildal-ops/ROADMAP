from __future__ import annotations

from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import ag, islem, kapanis, suzgec
from yolharitasi.bicim import not_ayristir

AJ = "alanlar/UI-UX/Ajanlar ekranı.md"


class KapanisTesti(KasaTesti):
    def _yaz(self, goreli: str, metin: str) -> Path:
        y = self.kok / "yol-haritasi" / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")
        return y

    def _on(self, y: Path, ad: str) -> str:
        return not_ayristir(y).on_str(ad)

    def test_tabloda_kapanis_bitti_ve_iptalde(self) -> None:
        for olay in ("bitti", "iptal"):
            self.assertIn(ag.KAPANIS, ag.tuketiciler(olay))
        self.assertIn(ag.KAPANIS, ag.TUKETICILER)

    def test_fikir_ilerlemesi(self) -> None:
        f = self._yaz(
            "fikirler/F-0001 deneme.md",
            "---\ntur: fikir\nid: F-0001\ndurum: yerlesti\nmaddeler: ui-ajn-1b, ui-ajn-2b\n---\n# F-0001 deneme\n",
        )
        ayar = self.ayar
        kapanis.guncelle(ayar)
        self.assertEqual(self._on(f, "ilerleme"), "0/2")
        self.assertEqual(self._on(f, "uygulandi"), "")
        self.assertEqual(kapanis.guncelle(ayar), 0, "tekrar aynı sonuç, dosyaya dokunmaz")
        islem.iptal(ayar, "ui-ajn-1b", "gereksiz")  # iptal sayıdan düşer
        kapanis.guncelle(ayar)
        self.assertEqual(self._on(f, "ilerleme"), "0/1")
        islem.bitti(ayar, "ui-ajn-2b", "test 1/1")
        kapanis.guncelle(ayar)
        self.assertEqual(self._on(f, "ilerleme"), "1/1")
        self.assertNotEqual(self._on(f, "uygulandi"), "")
        self.assertEqual(self._on(f, "durum"), "yerlesti", "durum alanına dokunulmaz")

    def test_kilometre_biter(self) -> None:
        km = self._yaz("kilometre/Deneme.md", "---\ntur: kilometre\n---\n# Deneme\n")
        self.not_yaz(AJ, self.not_metni(AJ).replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - kilometre:: Deneme\n"))
        ayar = self.ayar
        kapanis.guncelle(ayar)
        self.assertEqual(self._on(km, "ilerleme"), "0/1")
        self.assertEqual(self._on(km, "durum"), "")
        islem.bitti(ayar, "ui-ajn-2b", "test 1/1")
        kapanis.guncelle(ayar)
        self.assertEqual((self._on(km, "ilerleme"), self._on(km, "durum")), ("1/1", "bitti"))

    def test_karar_uygulandi(self) -> None:
        k = self._yaz("kararlar/K-0001 deneme.md", "---\ntur: karar\nid: K-0001\n---\n# K-0001 deneme\n\n- Cevap: evet\n")
        self.not_yaz(AJ, self.not_metni(AJ).replace("^ui-ajn-2b\n", "^ui-ajn-2b\n    - karar:: K-0001\n"))
        ayar = self.ayar
        kapanis.guncelle(ayar)
        self.assertEqual(self._on(k, "uygulandi"), "")
        islem.bitti(ayar, "ui-ajn-2b", "test 1/1")
        kapanis.guncelle(ayar)
        self.assertNotEqual(self._on(k, "uygulandi"), "")

    def test_bulundu_kaynagi(self) -> None:
        ayar = self.ayar
        islem.ekle(ayar, "UI-AJN", "bulunan iş", bulundu="ui-ajn-1b")
        kapanis.guncelle(ayar)
        kaynak = self.harita().madde("ui-ajn-1b")
        self.assertEqual(kaynak.deger("bulunan"), "0/1")
        yeni = next(m for m in self.harita().maddeler.values() if m.deger("bulundu"))
        islem.bitti(ayar, yeni.id, "test 1/1")
        kapanis.guncelle(ayar)
        self.assertEqual(self.harita().madde("ui-ajn-1b").deger("bulunan"), "1/1")

    def test_ayni_soru_tek_cevapla_kapanir(self) -> None:
        metin = self.not_metni(AJ).replace(
            "  - [ ] **2b**",
            "  - [?] **2c** Başka yerde aynı soru [id:: ui-ajn-2c] ^ui-ajn-2c\n"
            "    - soru:: düğme her ajanda mı, yalnız çalışan işte mi?\n  - [ ] **2b**",
        )
        self.not_yaz(AJ, metin)
        r = suzgec.cevap(self.ayar, "ui-ajn-2a", "yalnız çalışan işte")
        self.assertEqual(len(r["ayni_soru"]), 1)
        h = self.harita()
        self.assertEqual((h.madde("ui-ajn-2a").kutu, h.madde("ui-ajn-2c").kutu), (" ", " "))
        self.assertEqual(h.madde("ui-ajn-2c").deger("karar"), r["karar"])
