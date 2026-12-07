"""MOT-KOS-128 (kişi isteği 2026-12-07): tek komutlu koşu kişi durdurana kadar sürer; soru, sorgu, hazır iş yokken çıkmaz,
bekleyip yeniden seçer; yalnız `dur --kisi` ve sert hata durdurur. Her seçimden sonra eski yh kurulumu tazelenir."""

from __future__ import annotations

import subprocess
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import esdongu, kos, olay, sira, suzgec

SORU = "DUR kişi: 2 soru bekliyor · 0 madde atlandı (yh sor bekleyen_sorular)"
BOS = "DUR sırada hazır madde yok (8 açık yaprak kapı / bekleme arkasında)"


class SinifTest(unittest.TestCase):
    def test_beklenen_ve_sert_cikislar(self) -> None:
        for p in (SORU, BOS, "DUR sorgu: 1 KRİTİK sorgu bulgusu açık (S-1)", "DUR plan bitti",
                  "DUR MOT-BAS-153 başka oturumda sürüyor (oturum laptop-y)", "DUR MOT-BAS-157 başlatılamaz: x"):
            self.assertTrue(kos.bosta_bekler_mi(p), p)
        for p in ("DUR git ihlali: X işçisi sırasında HEAD hareket etti", "DUR paket maddesi bulunamadı: X",
                  "DUR duraklatıldı: X", "DUR limit: 5 saat", "DUR dur isteği (kişi döndü)",
                  "DUR başlatılamadı: YhHata", "PAKET MOT-1 x"):
            self.assertFalse(kos.bosta_bekler_mi(p), p)


class SurekliSurTest(KasaTesti):
    def _sur(self, cevaplar: list[str], surekli: bool, durdur_sonra: int = 0, tazele: object = None) -> tuple[str, list[float]]:
        """`sonraki` sırayla cevaplar verir; bitince "DUR plan bitti". `durdur_sonra` uykudan sonra kişi dur isteği yazılır."""
        kalan = list(cevaplar)
        uykular: list[float] = []

        def sonraki(*_a: object, **_k: object) -> str:
            return kalan.pop(0) if kalan else "DUR plan bitti"

        def uyku(sn: float) -> None:
            uykular.append(sn)
            if durdur_sonra and len(uykular) >= durdur_sonra:
                kos.dur_iste(self.ayar, kisi=True)

        with mock.patch.object(kos, "sonraki", side_effect=sonraki):
            son = kos._sur(
                self.ayar, calistir=lambda *a: (0, ""), azami=3, uyku=uyku, dal_ac=False, kip="gece",
                surekli=surekli, tazele=tazele,  # type: ignore[arg-type]
            )
        return son, uykular

    def test_surekli_soruda_ve_bos_sirada_bekler_kisi_durdurunca_durur(self) -> None:
        son, uykular = self._sur([SORU, BOS], surekli=True, durdur_sonra=3)
        self.assertEqual(son, "DUR dur isteği (kişi döndü)")
        self.assertEqual(uykular, [kos.EKIP_BEKLE_SN] * 3)  # soru, boş sıra, plan bitti: hepsinde bekledi
        olaylar = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_bosta_bekle"]
        self.assertEqual(len(olaylar), 3)  # neden her değiştiğinde bir olay; aynı neden yinelenmez

    def test_ayni_neden_tek_olay(self) -> None:
        self._sur([BOS, BOS, BOS], surekli=True, durdur_sonra=3)
        olaylar = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kos_bosta_bekle"]
        self.assertEqual(len(olaylar), 1)

    def test_sert_hata_bekletmeden_durdurur(self) -> None:
        son, uykular = self._sur(["DUR git ihlali: HEAD hareket etti"], surekli=True)
        self.assertTrue(son.startswith("DUR git ihlali"))
        self.assertEqual(uykular, [])

    def test_surekli_kapaliyken_eski_sozlesme(self) -> None:
        son, uykular = self._sur([SORU], surekli=False)
        self.assertEqual(son, SORU)
        self.assertEqual(uykular, [])

    def test_beklerken_tazele_cagrilir_hata_kosuyu_dusurmez(self) -> None:
        cagri: list[int] = []

        def tazele(_a: object) -> None:
            cagri.append(1)
            raise RuntimeError("kur_kullanici çöktü")

        son, _ = self._sur([BOS], surekli=True, durdur_sonra=2, tazele=tazele)
        self.assertEqual(son, "DUR dur isteği (kişi döndü)")
        self.assertEqual(len(cagri), 2)
        hatalar = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "kurulum_tazele_hata"]
        self.assertEqual(len(hatalar), 2)


class EngeldeSurerTest(KasaTesti):
    def test_sorunla_kapanan_madde_kosuyu_durdurmaz_sert_cikis_durdurur(self) -> None:
        a = self.ayar
        kimlik = next(iter(self.harita().maddeler))
        m = self.harita().madde(kimlik)
        k = f"DUR {m.kod}: 2 deneme kapanmadı, teşhis satırı tanınmadı; sorun açıldı (yh sorunlar)"
        self.assertFalse(kos.engelde_surer(a, kimlik, k))  # madde [!] değil: eski davranış
        from yolharitasi import islem

        islem.sorun(a, kimlik, "yh kos: 2 deneme kapanmadı", "engel", belirti="deneme")
        self.assertEqual(self.harita().madde(kimlik).kutu, "!")
        self.assertTrue(kos.engelde_surer(a, kimlik, k))
        self.assertTrue(any(o.get("olay") == "kos_engel_atla" for o in olay.oku(a.durum_dizini)))
        self.assertFalse(kos.engelde_surer(a, kimlik, f"DUR git ihlali: {m.kod} işçisi sırasında HEAD hareket etti"))

    def test_git_birlesim_gecici_dosyasi_denetim_disi(self) -> None:
        self.assertTrue(any(s in "/.merge_file_C7KLVq" for s in kos.DENETIM_DISI))
        self.assertFalse(any(s in "/motor/yolharitasi/kos.py" for s in kos.DENETIM_DISI))


class EsDonguSurekliTest(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        kok = self.ayar.kok
        for argv in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
            subprocess.run(["git", "-C", str(kok), *argv], check=True)
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(kok), "add", "."], check=True)
        subprocess.run(["git", "-C", str(kok), "commit", "-q", "-m", "ilk"], check=True)
        self.ayar.ham.setdefault("kos", {})["paralel"] = 2

    def test_paralel_dongu_de_bekler_kisi_durdurunca_durur(self) -> None:
        kalan = [SORU, BOS]
        uykular: list[float] = []
        dur = {"var": False}

        def sonraki(*_a: object, **_k: object) -> str:
            return kalan.pop(0) if kalan else "DUR plan bitti"

        def uyku(sn: float) -> None:
            uykular.append(sn)
            if len(uykular) >= 3:
                dur["var"] = True

        with mock.patch.object(kos, "sonraki", side_effect=sonraki):
            son = esdongu.surdur(
                self.ayar, lambda *a: (0, ""), 3, uyku, time.time, True, False, True, lambda: dur["var"], surekli=True
            )
        self.assertEqual(son, "DUR dur isteği (kişi döndü)")
        self.assertEqual(uykular.count(kos.EKIP_BEKLE_SN), 3)


class KurulumTazeleTest(KasaTesti):
    def test_yalniz_eski_hesap_guncellenir(self) -> None:
        eski = Path(self.ayar.kok) / "hesap-eski"
        uyarilar = [
            f"hesapta yh eksik / eski ({eski}): 0 eksik, 3 eski (py -3 kur_kullanici.py --hesap {eski} --guncelle)",
            "hesapta yh kurulu değil (/yok): py -3 kur_kullanici.py --hesap /yok",
        ]
        with mock.patch.object(kos, "kurulum_uyarilari", return_value=uyarilar), mock.patch(
            "yolharitasi.surum._kullanici_adimi", return_value={"ad": "k", "durum": "tamam", "ayrinti": "3 dosya değişti"}
        ) as adim:
            satirlar = kos.kurulum_tazele(self.ayar)
        adim.assert_called_once()
        self.assertEqual(adim.call_args[0][1], eski)  # kurulmamış hesaba kurmaz
        self.assertEqual(satirlar, ["tamam: 3 dosya değişti"])
        self.assertTrue(any(o.get("olay") == "kurulum_tazele" for o in olay.oku(self.ayar.durum_dizini)))

    def test_ayarla_kapanir_ve_temizse_bir_sey_yapmaz(self) -> None:
        with mock.patch.object(kos, "kurulum_uyarilari", return_value=[]), mock.patch(
            "yolharitasi.surum._kullanici_adimi"
        ) as adim:
            self.assertEqual(kos.kurulum_tazele(self.ayar), [])
        adim.assert_not_called()
        a = self.ayar  # `ayar` her erişimde yeniden yüklenir; ayar tek nesnede değişir
        a.ham.setdefault("kos", {})["kurulum_tazele"] = False
        with mock.patch.object(kos, "kurulum_uyarilari", side_effect=AssertionError("çağrılmamalı")):
            self.assertEqual(kos.kurulum_tazele(a), [])


class BenYaparimTest(KasaTesti):
    """MOT-KOS-128e (K-0423): "ben uygularım / ben yaparım" cevabı maddeyi işçiye açmaz."""

    def test_kalip(self) -> None:
        for c in ("Depo açılınca kartı laptopta ben uygularım", "Ben yaparım", "Ben kendim kuracağım"):
            self.assertTrue(sira.elle_oturum_mu(c), c)
        for c in ("evet yap", "Onay: yap", "Uygula (öneri)", "ben de istiyorum, yapılsın", "ben yapmayacağım"):
            self.assertFalse(sira.elle_oturum_mu(c), c)

    def test_cevap_oturum_elle_yazar_surucu_almaz(self) -> None:
        suzgec.suz(self.ayar, "Kartı kim uygulasın?", dugum="be-ses-2", geri_donussuz=True,
                   secenekler=["Sürücü uygulasın", "Kartı ben uygularım"], oneri="Sürücü uygulasın")
        suzgec.cevap(self.ayar, "be-ses-2", "Depo açılınca kartı laptopta ben uygularım")
        h = self.harita()
        m = h.madde("be-ses-2")
        self.assertEqual(m.kutu, " ")
        self.assertEqual(m.deger("oturum"), "elle")
        self.assertTrue(m.deger("karar"))
        self.assertEqual(sira.kapi(h, m, otomatik=True), "kapı: kişi (elle oturum)")


class CliBaglantiTest(unittest.TestCase):
    def test_cli_sureklı_ve_tazele_verir(self) -> None:
        metin = (Path(__file__).resolve().parent.parent / "motor" / "yolharitasi" / "cli.py").read_text(encoding="utf-8")
        self.assertIn('tazele=kos.kurulum_tazele, surekli=a.kip == "gece"', metin)
        self.assertIn("default=10000", metin)


if __name__ == "__main__":
    unittest.main()
