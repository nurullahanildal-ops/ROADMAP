"""MOT-KOS-71d: çok yuvada limit, dur ve istek kancası: limitte yeni iş açılmaz, eldekiler biter, hepsi birlikte bekler;
`yh kos dur` ve istek kancası bütün yuvaları durdurur (sahte saatle)."""

from __future__ import annotations

import os
import time
from unittest import mock

from tests.test_esdongu_71c import EsDonguTesti as _Taban
from yolharitasi import kanca, kos, yuva
from yolharitasi.ayar import Ayar


class LimitDurTesti(_Taban):
    def setUp(self) -> None:
        super().setUp()
        self.a.ham["kos"]["paralel"] = 2
        self.saat_t = time.time()  # gerçek zamandan başlar: kanca canlı kaydı bayat saymasın
        self.uykular: list[float] = []
        self.olaylar: list[tuple[str, str]] = []  # (olay, kod) sırayla

    def kaydet(self, olay: str, kod: str) -> None:
        with self.kilit:
            self.olaylar.append((olay, kod))

    def uyku(self, sn: float) -> None:
        self.uykular.append(sn)
        self.kaydet("uyku", "-")
        self.saat_t += sn

    def yurut(self, is_fn, bekle: bool = False, kip: str = "gece") -> str:  # type: ignore[no-untyped-def]
        def calistir(a: Ayar, istem: str, mdl: str, efr: str, k: int) -> tuple[int, str]:
            m = next(x for x in self.harita().maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
            self.kaydet("basla", m.kod)
            is_fn(a, m)
            dosya = m.alanlar["dosyalar"][0].split(",")[0].strip()
            (a.kod_kok / dosya).parent.mkdir(parents=True, exist_ok=True)
            with (a.kod_kok / dosya).open("a", encoding="utf-8") as f:
                f.write(f"{m.kod}\n")
            from yolharitasi import islem

            islem.bitti(a, m.id, "test 1/1")
            self.kaydet("bitti", m.kod)
            return 0, "durum: bitti\nkanıt: test 1/1"

        with mock.patch.object(kos, "claude_calistir", calistir):
            return kos._sur(
                self.a, calistir=kos.claude_calistir, azami=10, uyku=self.uyku, saat=lambda: self.saat_t,
                bekle=bekle, iz=lambda: "a", kip=kip,
            )

    def test_limitte_yeni_is_acilmaz_eldekiler_biter_hepsi_birlikte_bekler(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")
        kx, ky, kz = (self.harita().madde(i).kod for i in (x, y, z))

        def is_fn(a: Ayar, m: object) -> None:
            if m.kod == kx:  # type: ignore[attr-defined]
                time.sleep(0.3)  # öbür yuva da başlasın
                kos.limit_yaz(self.a, {"five_hour": {"utilization": 100.0, "resetsAt": self.saat_t + 1000}}, self.saat_t)
            else:
                time.sleep(0.9)  # limit yazıldığında hâlâ yürüyor

        son = self.yurut(is_fn, bekle=True)
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y, z)], ["x", "x", "x"], son)
        o = self.olaylar
        self.assertLess(o.index(("bitti", ky)), o.index(("uyku", "-")))  # eldeki iş bitti, sonra bekleme
        self.assertLess(o.index(("uyku", "-")), o.index(("basla", kz)))  # üçüncü iş ancak sıfırlanınca açıldı
        self.assertNotIn(("basla", kz), o[: o.index(("bitti", ky))])  # limit varken yeni iş açılmadı
        self.assertEqual(len(self.uykular), 1)
        self.assertGreaterEqual(self.uykular[0], 1000)  # sıfırlanmaya kadar bekledi (sahte saat)

    def test_limitte_beklemeyen_kip_durur_eldekiler_biter(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")

        def is_fn(a: Ayar, m: object) -> None:
            if m.alanlar["dosyalar"][0].startswith("motor/zz_a"):  # type: ignore[attr-defined]
                time.sleep(0.3)
                kos.limit_yaz(self.a, {"five_hour": {"utilization": 100.0, "resetsAt": self.saat_t + 1000}}, self.saat_t)
            else:
                time.sleep(0.9)

        son = self.yurut(is_fn, kip="kos")
        self.assertTrue(son.startswith("DUR limit"), son)
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"])
        self.assertNotEqual(h.madde(z).kutu, "x")
        self.assertEqual(self.uykular, [])
        self.assertEqual(yuva.liste(self.a), [])

    def test_kos_dur_butun_yuvalari_durdurur(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")
        t = self.ekle("motor/zz_d.py")

        def is_fn(a: Ayar, m: object) -> None:
            if m.alanlar["dosyalar"][0].startswith("motor/zz_a"):  # type: ignore[attr-defined]
                time.sleep(0.2)
                kos.dur_iste(self.a)  # `yh kos dur`: öbür yuva hâlâ yürürken
            time.sleep(0.6)

        son = self.yurut(is_fn, kip="kos")
        self.assertTrue(son.startswith("DUR dur isteği"), son)
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"])  # yürüyenler bitti
        self.assertNotIn("x", [h.madde(i).kutu for i in (z, t)])  # yeni iş açılmadı
        self.assertEqual(sum(1 for e, _ in self.olaylar if e == "basla"), 2)

    def test_istek_kancasi_yuvalarla_calisan_surucuyu_durdurur(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")
        kok = str(self.a.kok)

        def is_fn(a: Ayar, m: object) -> None:
            if m.alanlar["dosyalar"][0].startswith("motor/zz_a"):  # type: ignore[attr-defined]
                time.sleep(0.2)
                with mock.patch.dict(os.environ, {}, clear=False):
                    os.environ.pop("YH_KOS_SURUCU", None)
                    os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
                    cikti = kanca.istek({"cwd": kok, "prompt": "dur bakalım"})  # kişi yazdı
                self.assertIn("dur isteği", str(cikti))
            time.sleep(0.6)

        son = self.yurut(is_fn, kip="kos")
        self.assertTrue(son.startswith("DUR dur isteği"), (son, self.olaylar))
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"])
        self.assertNotEqual(h.madde(z).kutu, "x")

    def test_yuva_oturumunun_istemi_dur_istegi_yazmaz(self) -> None:
        kos.canli_surucu(self.a, os.getpid(), kip="kos")
        x = self.ekle("motor/zz_a.py")
        from yolharitasi import islem

        islem.basla(self.a, x, oturum=yuva.oturum_adi(1))
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("YH_KOS_SURUCU", None)
            self.assertIsNone(kanca.istek({"cwd": str(self.a.kok), "prompt": "x", "session_id": yuva.oturum_adi(1)}))
        self.assertFalse(kos.dur_isareti(self.a).exists())


for _ad in ("test_iki_yuva_ayni_anda_cakisan_beklemede", "test_birlesim_cakismasi_seri_yeniden_dener", "test_paralel_1_eski_yol"):
    setattr(LimitDurTesti, _ad, None)  # 71c testleri burada yinelenmesin
del _Taban
