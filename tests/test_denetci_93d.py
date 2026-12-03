"""MOT-KOS-93d: açılış kapısı ve rapor. Paralel sınaması geçmediyse (düştü / eskidi) ikinci yuva açılmaz, kişinin açık
`[kos] paralel` sayısı da kapıdan geçer; sınama hiç yoksa açık sayı açılır ama uyarı düşer. Denetleyici son koşunun ilk
paralel işlerini ve yaptıklarını `yh kos durum` çıktısına tek satır yazar."""

from __future__ import annotations

from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import denetci, esdongu, kos, olay, paralel_sinama


class AcilisKapisiTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.a = self.ayar
        self.a.ham.setdefault("kos", {})["paralel"] = 2

    def sinama(self, gecti: bool, komut: str | None = None) -> None:
        paralel_sinama._yaz(self.a, paralel_sinama.SINAMA, {
            "tarih": "2026-12-03", "gecti": gecti, "n": 2, "neden": "" if gecti else "test düştü", "sure": 1,
            "komut": paralel_sinama.test_komutu(self.a) if komut is None else komut,
            "hazirla": paralel_sinama.hazirla_komutu(self.a), "kalan": [],
        })

    def test_sinama_gecti_iki_yuva(self) -> None:
        self.sinama(True)
        self.assertEqual(denetci.acilis_genisligi(self.a)[0], 2)

    def test_sinama_dustu_tek_yuva(self) -> None:
        self.sinama(False)
        n, neden = denetci.acilis_genisligi(self.a)
        self.assertEqual(n, 1)
        self.assertTrue(neden.startswith("açılış kapısı:"), neden)
        self.assertIn("geçmedi", neden)

    def test_sinama_eski_tek_yuva(self) -> None:
        self.sinama(True, komut="eski komut")
        n, neden = denetci.acilis_genisligi(self.a)
        self.assertEqual(n, 1)
        self.assertIn("eski", neden)

    def test_sinama_yok_acik_secim_uyariyla(self) -> None:
        n, neden = denetci.acilis_genisligi(self.a)
        self.assertEqual(n, 2)
        self.assertTrue(neden.startswith(denetci.SINAMASIZ), neden)

    def test_kapi_ayarla_kapanir(self) -> None:
        self.sinama(False)
        self.a.ham["kos"]["acilis_kapisi"] = False
        self.assertEqual(denetci.acilis_genisligi(self.a)[0], 2)

    def test_tek_yuvaya_dokunmaz(self) -> None:
        self.a.ham["kos"]["paralel"] = 1
        self.sinama(False)
        self.assertEqual(denetci.acilis_genisligi(self.a), (1, "kişinin seçimi"))

    def test_surucu_kapida_esdongu_acmaz(self) -> None:
        self.sinama(False)
        with mock.patch.object(esdongu, "surdur", side_effect=AssertionError("paralel açıldı")):
            kos._sur(self.a, calistir=lambda *_: (0, ""), azami=1, iz=lambda: "a", bekle=False, dal_ac=False, kip="kos")
        kapi = [x for x in olay.oku(self.a.durum_dizini) if x.get("olay") == "acilis_kapisi"]
        self.assertEqual(len(kapi), 1)
        self.assertIn("denetçi: açılış kapısı kapalı", kos.durum_metni(self.a))

    def test_surucu_sinamasiz_acar_uyari_yazar(self) -> None:
        with mock.patch.object(esdongu, "surdur", return_value="DUR test") as s:
            kos._sur(self.a, calistir=lambda *_: (0, ""), azami=1, iz=lambda: "a", bekle=False, dal_ac=False, kip="kos")
        s.assert_called_once()
        self.assertIn("uyarı: paralel sınamasız açıldı", denetci.rapor_satiri(self.a))


class RaporTesti(KasaTesti):
    def test_kosu_yoksa_bos(self) -> None:
        self.assertEqual(denetci.rapor_satiri(self.ayar, []), "")
        self.assertEqual(denetci.rapor_satiri(self.ayar, [{"olay": "kos_sur_tur", "yuva": 1, "sonuc": "TAMAM"}]), "")

    def test_seri_kosu_satir_yok(self) -> None:
        kayit = [{"olay": "kos_sur_basla"}, {"olay": "kos_sur_tur", "id": "x", "sonuc": "TAMAM"}]
        self.assertEqual(denetci.rapor_satiri(self.ayar, kayit), "")

    def test_ilk_paralel_isler_ve_sayilar(self) -> None:
        eski = [{"olay": "kos_sur_basla"}, {"olay": "canli_cakisma_seri"}]  # önceki koşu sayılmaz
        kayit = [
            *eski,
            {"olay": "kos_sur_basla"},
            *({"olay": "kos_sur_tur", "id": f"m{i}", "sonuc": "TAMAM" if i != 2 else "DUR", "yuva": 1 + i % 2}
              for i in range(7)),
            {"olay": "canli_cakisma_seri"}, {"olay": "yazma_cakisma"},
            {"olay": "saglik_temizlendi"}, {"olay": "onarim_siniri"}, {"olay": "saglik_hata"},
        ]
        s = denetci.rapor_satiri(self.ayar, kayit)
        self.assertTrue(s.startswith("denetçi: "), s)
        self.assertIn("ilk paralel işler 5/5 izlendi, 4 tamam (2 yuva)", s)
        self.assertIn("çakışma 2 · sağlık onarımı 1 · onarım sınırı 1 · tur hatası 1", s)

    def test_izle_ayardan(self) -> None:
        a = self.ayar
        a.ham.setdefault("kos", {})["acilis_izle"] = 2
        kayit = [{"olay": "kos_sur_basla"}, *({"olay": "kos_sur_tur", "sonuc": "TAMAM", "yuva": 1} for _ in range(4))]
        self.assertIn("ilk paralel işler 2/2 izlendi, 2 tamam (1 yuva)", denetci.rapor_satiri(a, kayit))

    def test_durum_metninde_satir(self) -> None:
        olay.yaz(self.ayar.durum_dizini, "kos_sur_basla", kip="kos")
        olay.yaz(self.ayar.durum_dizini, "kos_sur_tur", id="x", sonuc="TAMAM", yuva=1)
        self.assertIn("denetçi: ilk paralel işler 1/5", kos.durum_metni(self.ayar))
