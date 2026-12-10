"""İç onarım (K-0232, MOT-KOS-90): koşucunun kendi bulduğu `bulundu::` işi P0 değil P3; açık iç onarım tavanı dolunca
yeni iş `kuyruk:: sonra` alır, tavanın altına inilene kadar sıraya girmez."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import ic_onarim, islem, onemsira
from yolharitasi.cli import main
from yolharitasi.sira import bekleme_nedeni

NOT = """---
tur: alan
kategori: "[[Backend-Çekirdek]]"
kod: BE-MOT
---
# Motor

- [ ] **1** Ana iş [id:: be-mot-1] ^be-mot-1
- [ ] **2** Koşucunun bulduğu kırık [id:: be-mot-2] ^be-mot-2
  - bulundu:: be-mot-1
  - sorun:: S-0001
- [ ] **3** Denetimin bulduğu iş [id:: be-mot-3] ^be-mot-3
  - bulundu:: be-mot-1
  - ice:: denetim:yapi:x
- [ ] **4** Kişinin P0 dediği iç onarım [id:: be-mot-4] ^be-mot-4
  - bulundu:: be-mot-1
  - oncelik:: P0
- [ ] **5** Kaynaklı iş [id:: be-mot-5] ^be-mot-5
  - bulundu:: be-mot-1
  - kaynak:: istek I-1
"""
YOL = "alanlar/Backend-Çekirdek/Motor.md"


class IcOnarimTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.not_yaz(YOL, NOT)

    def cli(self, *argv: str) -> str:
        c = io.StringIO()
        with contextlib.redirect_stdout(c), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--kok", str(self.kok), *argv]), 0)
        return c.getvalue()

    def tavan_yaz(self, n: int) -> None:
        t = self.kok / ".yolharitasi.toml"
        metin = t.read_text(encoding="utf-8")
        ek = f"ic_onarim_tavan = {n}\n"
        metin = metin.replace("[kos]\n", "[kos]\n" + ek) if "[kos]\n" in metin else metin + f"\n[kos]\n{ek}"
        t.write_text(metin, encoding="utf-8", newline="\n")

    def test_tanim(self) -> None:
        h = self.harita()
        self.assertTrue(ic_onarim.mi(h.madde("be-mot-2")))
        self.assertFalse(ic_onarim.mi(h.madde("be-mot-1")))
        self.assertFalse(ic_onarim.mi(h.madde("be-mot-3")))  # denetim bulgusu
        self.assertFalse(ic_onarim.mi(h.madde("be-mot-5")))  # dış kaynaklı

    def test_onem_sirasi_p3_yazar(self) -> None:
        k = {s.id: s for s in onemsira.siniflar(self.harita())}
        self.assertEqual(k["be-mot-2"].katman, "ic")  # sorun:: taşısa da P0 değil
        self.assertEqual(k["be-mot-2"].yazilacak, "P3")
        self.assertEqual(k["be-mot-4"].katman, "sorun")  # kişinin P0'ı korunur
        self.assertIsNone(k["be-mot-4"].yazilacak)

    def test_tavan_dolunca_sonra_kuyrugu(self) -> None:
        self.tavan_yaz(3)  # açık iç onarım: 2 ve 4
        self.cli("ekle", "BE-MOT", "Üçüncü kırık", "--bulundu", "be-mot-1", "--sade", "Yolda bulunan küçük bir kırık onarılır.")
        h = self.harita()
        ucuncu = next(m for m in h.maddeler.values() if m.baslik == "Üçüncü kırık")
        self.assertFalse(ic_onarim.kuyrukta(ucuncu))  # tavan dolmamıştı
        self.cli("ekle", "BE-MOT", "Dördüncü kırık", "--bulundu", "be-mot-1", "--sade", "Yolda bulunan ikinci kırık onarılır.")
        self.cli("ekle", "BE-MOT", "Beşinci kırık", "--bulundu", "be-mot-1", "--sade", "Yolda bulunan üçüncü kırık onarılır.")
        h = self.harita()
        dorduncu = next(m for m in h.maddeler.values() if m.baslik == "Dördüncü kırık")
        besinci = next(m for m in h.maddeler.values() if m.baslik == "Beşinci kırık")
        self.assertTrue(ic_onarim.kuyrukta(dorduncu))
        self.assertTrue(ic_onarim.kuyrukta(besinci))
        self.assertEqual(bekleme_nedeni(h, dorduncu), ic_onarim.NEDEN)
        self.assertEqual(bekleme_nedeni(h, besinci), ic_onarim.NEDEN)
        # dış kaynaklı iş tavana takılmaz
        self.cli(
            "ekle", "BE-MOT", "İstek işi", "--bulundu", "be-mot-1", "--kaynak", "istek I-2", "--sade", "Kişinin isteği yapılır."
        )
        istek = next(m for m in self.harita().maddeler.values() if m.baslik == "İstek işi")
        self.assertFalse(ic_onarim.kuyrukta(istek))
        # bir iç onarım bitince kuyruk başı (dördüncü) serbest, beşinci bekler
        islem.iptal(self.ayar, "be-mot-2", "test")
        h = self.harita()
        self.assertIsNone(bekleme_nedeni(h, h.madde(dorduncu.id)))
        self.assertEqual(bekleme_nedeni(h, h.madde(besinci.id)), ic_onarim.NEDEN)

    def test_takili_kuyruk_basi_yer_tutmaz(self) -> None:
        """2026-12-10: tavandaki boş yeri kişi onayı / [!] bekleyen kuyruk başı tuttu; hazır madde sıraya giremedi."""
        self.tavan_yaz(3)  # açık iç onarım: 2 ve 4; üçüncü yer aşağıda dolar
        adlar = ("Doldurucu kırık", "Kişi onaylı kırık", "Hazır kırık", "Sonraki kırık")
        for ad in adlar:
            self.cli("ekle", "BE-MOT", ad, "--bulundu", "be-mot-1", "--sade", "Yolda bulunan küçük bir kırık onarılır.")
        bul = {m.baslik: m for m in self.harita().maddeler.values()}
        self.assertTrue(all(ic_onarim.kuyrukta(bul[a]) for a in adlar[1:]))
        islem.iptal(self.ayar, "be-mot-2", "test")  # bir yer açılır
        kisi = bul["Kişi onaylı kırık"]
        islem._alan(self.ayar, kisi.id, "kisi", "onay")
        h = self.harita()
        self.assertEqual(bekleme_nedeni(h, h.madde(kisi.id), otomatik=True), "kapı: kişi (onay)")
        self.assertIsNone(bekleme_nedeni(h, h.madde(bul["Hazır kırık"].id), otomatik=True))  # boş yer ona geçer
        self.assertEqual(bekleme_nedeni(h, h.madde(bul["Sonraki kırık"].id), otomatik=True), ic_onarim.NEDEN)

    def test_takili_aktif_yer_tutmaz(self) -> None:
        self.tavan_yaz(2)  # açık iç onarım: 2 ve 4, tavan dolu
        self.cli("ekle", "BE-MOT", "Arka kırık", "--bulundu", "be-mot-1", "--sade", "Yolda bulunan küçük bir kırık onarılır.")
        arka = next(m for m in self.harita().maddeler.values() if m.baslik == "Arka kırık")
        self.assertTrue(ic_onarim.kuyrukta(arka))
        self.assertEqual(bekleme_nedeni(self.harita(), arka, otomatik=True), ic_onarim.NEDEN)
        islem._alan(self.ayar, "be-mot-2", "kisi", "elle")  # aktif iç onarım kişiye takıldı: yer açılır
        h = self.harita()
        self.assertIsNone(bekleme_nedeni(h, h.madde(arka.id), otomatik=True))

    def test_ontanim_tavan_bes(self) -> None:
        self.assertEqual(ic_onarim.tavan(self.ayar), ic_onarim.TAVAN)
        self.assertEqual(ic_onarim.TAVAN, 5)
