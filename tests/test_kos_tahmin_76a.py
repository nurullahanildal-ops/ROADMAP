"""MOT-KOS-76a: paralel koşuda kesin liste yoksa seçim tahmini dosya bilgisi sayılır; tahminle başlayan iş başkasının
dosyasına yazarsa yazma sınırı ihlal verir (sürücü birleştirmez, seri sıraya döndürür)."""

from __future__ import annotations

import json

from tests.ornek import KasaTesti
from yolharitasi import dosya_tahmin, islem, paralel_sinir, sahiplik
from yolharitasi.hata import YhHata


class KosTahminTesti(KasaTesti):
    def ekle(self, alan: str, **alanlar: str) -> str:
        return islem.ekle(self.ayar, alan, "Deneme işi", alanlar=dict(alanlar))

    def paralel_ac(self) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[kos]\nparalel = 3\n", encoding="utf-8", newline="\n")

    def tahmin_yaz(self, v: dict[str, list[str]]) -> None:
        y = self.ayar.durum_dizini / dosya_tahmin.CIKTI
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(json.dumps(v), encoding="utf-8")

    def kod(self, i: str) -> str:
        return self.harita().madde(i).kod

    def test_tahmin_oku_bozuk_bos(self) -> None:
        self.assertEqual(dosya_tahmin.tahmin_oku(self.ayar), {})
        y = self.ayar.durum_dizini / dosya_tahmin.CIKTI
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text("{bozuk", encoding="utf-8")
        self.assertEqual(dosya_tahmin.tahmin_oku(self.ayar), {})

    def test_cakisma_tahmini_kullanir(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("UI-AJN")
        h = self.harita()
        ma, mb = h.madde(a), h.madde(b)
        self.assertIn("dosya bilgisi yok", sahiplik.cakisma(ma, mb, paralel=True) or "")
        self.assertIsNone(sahiplik.cakisma(ma, mb, paralel=True, tahmin={mb.kod: ["motor/b.py"]}))
        self.assertIn("aynı dosya", sahiplik.cakisma(ma, mb, paralel=True, tahmin={mb.kod: ["motor/a.py"]}) or "")
        # kesin liste tahminden üstündür
        self.assertIsNone(sahiplik.cakisma(ma, mb, paralel=True, tahmin={ma.kod: ["motor/b.py"], mb.kod: ["motor/c.py"]}))

    def test_kosuda_tahminli_is_birlikte_baslar(self) -> None:
        self.paralel_ac()
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("UI-AJN")
        islem.basla(self.ayar, a, oturum="A")
        with self.assertRaises(YhHata):  # tahmin yokken dosyasız iş öteki işi bekler
            islem.basla(self.ayar, b, oturum="B")
        self.tahmin_yaz({self.kod(b): ["motor/b.py"]})
        islem.basla(self.ayar, b, oturum="B")
        self.assertEqual(self.harita().madde(b).kutu, "/")

    def test_tahmin_cakisirsa_baslamaz(self) -> None:
        self.paralel_ac()
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("UI-AJN")
        self.tahmin_yaz({self.kod(b): ["motor/a.py"]})
        islem.basla(self.ayar, a, oturum="A")
        with self.assertRaises(YhHata):
            islem.basla(self.ayar, b, oturum="B")

    def test_paralel_kapaliyken_eski_kural(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("BE-SES")
        self.tahmin_yaz({self.kod(b): ["motor/b.py"]})
        islem.basla(self.ayar, a, oturum="A")
        with self.assertRaises(YhHata):  # aynı alan
            islem.basla(self.ayar, b, oturum="B")

    def test_tahminli_is_baskasinin_dosyasina_yazarsa_ihlal(self) -> None:
        a = self.ekle("BE-SES", dosyalar="motor/a.py")
        b = self.ekle("UI-AJN")
        h = self.harita()
        tahmin = {self.kod(b): ["motor/b.py"]}
        _, ihlal = paralel_sinir.denetle(self.ayar, h.madde(b), [("M", "motor/a.py")], [h.madde(a)], tahmin)
        self.assertEqual(ihlal, [("motor/a.py", self.kod(a))])
        genis, ihlal = paralel_sinir.denetle(self.ayar, h.madde(b), [("M", "motor/b.py")], [h.madde(a)], tahmin)
        self.assertEqual((genis, ihlal), ([], []))
