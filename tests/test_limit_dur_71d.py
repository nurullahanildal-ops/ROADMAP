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

    def limit_doldur(self) -> None:
        kos.limit_yaz(self.a, {"five_hour": {"utilization": 100.0, "resetsAt": self.saat_t + 1000}}, self.saat_t)

    def olay_bekle(self, olay: str, haric: str, sure: float = 60.0) -> None:
        """Sabit uyku yerine (MOT-KOS-119c: laptop tam takımında yük altında öbür yuva 0,3 sn'de başlamadı):
        `haric` dışındaki bir işin `olay` kaydı düşene dek bekler."""
        son = time.monotonic() + sure
        while time.monotonic() < son:
            with self.kilit:
                if any(e == olay and k != haric for e, k in self.olaylar):
                    return
            time.sleep(0.02)
        raise AssertionError(f"{sure} sn içinde `{olay}` yok: {self.olaylar}")

    def tetik_fn(self, tetik):  # type: ignore[no-untyped-def]
        """x işi öbür yuva başlayınca `tetik`i (limit / dur) çeker; öbür iş tetik çekilene dek yürür (eldeki iş)."""

        def is_fn(a: Ayar, m: object) -> None:
            kod = m.kod  # type: ignore[attr-defined]
            if m.alanlar["dosyalar"][0].startswith("motor/zz_a"):  # type: ignore[attr-defined]
                self.olay_bekle("basla", kod)  # öbür yuva da başlasın
                tetik()
                self.kaydet("tetik", kod)
            else:
                self.olay_bekle("tetik", kod)  # tetik çekildiğinde hâlâ yürüyor
            time.sleep(0.1)

        return is_fn

    def yurut(self, is_fn, bekle: bool = False, kip: str = "gece") -> str:  # type: ignore[no-untyped-def]
        def calistir(a: Ayar, istem: str, mdl: str, efr: str, k: int) -> tuple[int, str]:
            m = next(x for x in self.harita().maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
            self.kaydet("basla", m.kod)
            try:
                is_fn(a, m)
            except BaseException as e:  # düşen yuvanın nedeni test iletisinde görünsün
                self.kaydet("hata", f"{m.kod}: {e!r}"[:300])
                raise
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
        t = self.a.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\nmotor = "claude"\n', encoding="utf-8", newline="\n")
        self.a.ham.setdefault("kos", {})["motor"] = "claude"
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")
        _, ky, kz = (self.harita().madde(i).kod for i in (x, y, z))

        son = self.yurut(self.tetik_fn(self.limit_doldur), bekle=True)
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y, z)], ["x", "x", "x"], (son, self.olaylar))
        o = self.olaylar
        self.assertLess(o.index(("bitti", ky)), o.index(("uyku", "-")))  # eldeki iş bitti, sonra bekleme
        self.assertLess(o.index(("uyku", "-")), o.index(("basla", kz)))  # üçüncü iş ancak sıfırlanınca açıldı
        self.assertNotIn(("basla", kz), o[: o.index(("bitti", ky))])  # limit varken yeni iş açılmadı
        self.assertEqual(len(self.uykular), 1)
        self.assertGreaterEqual(self.uykular[0], 1000)  # sıfırlanmaya kadar bekledi (sahte saat)

    def test_limitte_beklemeyen_kip_durur_eldekiler_biter(self) -> None:
        t = self.a.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + '\nmotor = "claude"\n', encoding="utf-8", newline="\n")
        self.a.ham.setdefault("kos", {})["motor"] = "claude"
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")

        son = self.yurut(self.tetik_fn(self.limit_doldur), kip="kos")
        self.assertTrue(son.startswith("DUR limit"), son)
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], (son, self.olaylar))
        self.assertNotEqual(h.madde(z).kutu, "x")
        self.assertEqual(self.uykular, [])
        self.assertEqual(yuva.liste(self.a), [])

    def test_kos_dur_butun_yuvalari_durdurur(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")
        t = self.ekle("motor/zz_d.py")

        son = self.yurut(self.tetik_fn(lambda: kos.dur_iste(self.a)), kip="kos")  # `yh kos dur`: öbür yuva yürürken
        self.assertTrue(son.startswith("DUR dur isteği"), son)
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], (son, self.olaylar))  # yürüyenler bitti
        self.assertNotIn("x", [h.madde(i).kutu for i in (z, t)])  # yeni iş açılmadı
        self.assertEqual(sum(1 for e, _ in self.olaylar if e == "basla"), 2)

    def test_istek_kancasi_yuvalarla_calisan_surucuyu_durdurur(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_c.py")
        kok = str(self.a.kok)

        def kisi_yazdi() -> None:
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("YH_KOS_SURUCU", None)
                os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
                cikti = kanca.istek({"cwd": kok, "prompt": "dur bakalım"})
            self.assertIn("dur isteği", str(cikti))

        son = self.yurut(self.tetik_fn(kisi_yazdi), kip="kos")
        self.assertTrue(son.startswith("DUR dur isteği"), (son, self.olaylar))
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], (son, self.olaylar))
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
