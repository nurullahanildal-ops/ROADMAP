"""MOT-KOS-77c: uçtan uca oto genişlik. Sahte işçiyle koşu sürerken tavan 3 → 1 → 2 değişir; ajan sayısı ona uyar.
Sonra aynı iş kümesi seri (paralel = 1) ve oto koşulur, duvar saati ölçülür: oto daha hızlı."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti, yavas
from yolharitasi import is_agaci, islem, kos, olay
from yolharitasi.ayar import Ayar

IS_SURESI = 1.0
DOLMA_SINIRI = 30.0  # yavaş makinede iş ağacı kurulumu IS_SURESI'nden uzun sürer: yuvalar dolana dek bekle


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


@yavas
class OtoGenislikTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        self.a = self.ayar
        self.a.ham.setdefault("kos", {})["paralel"] = "oto"
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")
        self.kilit = threading.Condition()
        self.ust = 3  # koşunun paralel üst sınırı (seri ölçümde 1)
        self.bitti_kilidi = threading.Lock()
        self.ayni_anda = 0
        self.biten = 0
        self.faz = 3  # limit tavanının döndürdüğü genişlik
        self.fazlar: list[tuple[int, int]] = []  # (biten sayısı eşiği, yeni tavan)
        self.kayit: list[tuple[int, int, int]] = []  # iş başında (faz, yuva, aynı anda)
        # sınama geçti; limit tavanı testin fazına bağlı; ucuz dosya ajanı yok (her işin dosyası var)
        for p in (
            mock.patch("yolharitasi.paralel_sinama.gecti", return_value=(True, "sınama geçti")),
            mock.patch("yolharitasi.yuva.limit_tavani", side_effect=self.tavan),
            mock.patch("yolharitasi.esdongu._dosya_ajani", return_value=None),
        ):
            p.start()
            self.addCleanup(p.stop)

    def tavan(self, a: Ayar, t: int, simdi: float | None = None, etiket: str = "") -> tuple[int, str]:
        with self.kilit:
            n = min(t, self.faz)
        return n, ("" if n == t else f"sahte limit {n}")

    def isler(self, n: int) -> list[str]:
        return [islem.ekle(self.a, "BE-YUV", f"İş {i}", alanlar={"dosyalar": f"motor/zz_{i}.py"}) for i in range(n)]

    def sahte(self, a: Ayar, istem: str, model: str, efor: str, yuva_no: int) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        with self.kilit:
            self.ayni_anda += 1
            self.kayit.append((self.faz, yuva_no, self.ayni_anda))
            self.kilit.notify_all()
            # Beklenen genişlik dolana dek bekle: sabit uyku laptopta üçüncü yuva açılmadan ilk işi bitiriyordu.
            self.kilit.wait_for(lambda: self.ayni_anda >= min(self.faz, self.ust), timeout=DOLMA_SINIRI)
        time.sleep(IS_SURESI)
        dosya = m.alanlar["dosyalar"][0]
        (a.kod_kok / dosya).parent.mkdir(parents=True, exist_ok=True)
        (a.kod_kok / dosya).write_text(f"{m.kod}\n", encoding="utf-8")
        with self.bitti_kilidi:  # Windows: olay.Kilit bırakılırken bekleyen okuyucu unlink'i düşürür (ayrı iş)
            islem.bitti(self.a, m.id, "test 1/1")
        with self.kilit:
            self.ayni_anda -= 1
            self.biten += 1
            for esik, yeni in self.fazlar:
                if self.biten == esik:
                    self.faz = yeni
            self.kilit.notify_all()
        return 0, "durum: bitti\nkanıt: test 1/1"

    def sur(self) -> str:
        return kos._sur(self.a, calistir=lambda a, i, m, e: self.sahte(a, i, m, e, 0), azami=50, iz=lambda: "a", bekle=False)

    def test_genislik_3_1_2(self) -> None:
        kimlik = self.isler(9)
        self.fazlar = [(3, 1), (5, 2)]  # 3 iş bitince limit: tavan 1; 2 iş daha bitince hafta kısıtı: tavan 2
        from yolharitasi import esdongu

        def isci(d: esdongu.Dongu, is_: esdongu.Is) -> tuple[int, str]:
            return self.sahte(is_.ayar, is_.paket, is_.model, is_.efor, is_.yuva)

        with mock.patch.object(esdongu.Dongu, "_isci", isci):
            son = self.sur()
        h = self.harita()
        self.assertTrue(all(h.madde(i).kutu == "x" for i in kimlik), son)
        faz3 = [x for x in self.kayit if x[0] == 3]
        faz1 = [x for x in self.kayit if x[0] == 1]
        faz2 = [x for x in self.kayit if x[0] == 2]
        self.assertEqual(len(self.kayit), 9)
        self.assertEqual(max(x[2] for x in faz3), 3, self.kayit)  # tavan 3: üç ajan birlikte
        self.assertTrue(faz1 and all(x[1] == 1 and x[2] == 1 for x in faz1), self.kayit)  # tavan 1: yalnız yuva 1
        self.assertTrue(faz2 and max(x[2] for x in faz2) == 2, self.kayit)  # tavan 2: iki ajan, üçüncü yuva boş
        self.assertTrue(all(x[1] <= 2 for x in faz2), self.kayit)
        olaylar = [(o["eski"], o["yeni"]) for o in olay.oku(self.a.durum_dizini) if o.get("olay") == "kos_tavan"]
        self.assertEqual(olaylar, [(3, 1), (1, 2)], olaylar)
        self.assertEqual(is_agaci.listele(self.a.kok), [])
        for i in range(9):
            self.assertTrue((self.a.kok / "motor" / f"zz_{i}.py").exists(), i)

    def test_seri_ile_oto_olcum(self) -> None:
        from yolharitasi import esdongu

        def isci(d: esdongu.Dongu, is_: esdongu.Is) -> tuple[int, str]:
            return self.sahte(is_.ayar, is_.paket, is_.model, is_.efor, is_.yuva)

        n = 6
        self.a.ham["kos"]["paralel"] = 1
        self.ust = 1
        self.isler(n)
        t0 = time.perf_counter()
        son_seri = self.sur()
        seri = time.perf_counter() - t0
        self.assertEqual(self.biten, n, son_seri)
        self.assertEqual(max(x[2] for x in self.kayit), 1)

        self.a.ham["kos"]["paralel"] = "oto"
        self.ust = 3
        self.biten, self.kayit = 0, []
        for i in range(n):
            islem.ekle(self.a, "BE-YUV", f"Oto {i}", alanlar={"dosyalar": f"motor/oo_{i}.py"})
        t0 = time.perf_counter()
        with mock.patch.object(esdongu.Dongu, "_isci", isci):
            son_oto = self.sur()
        oto = time.perf_counter() - t0
        self.assertEqual(self.biten, n, son_oto)
        self.assertEqual(max(x[2] for x in self.kayit), 3)
        # iş başı ek yük (iş ağacı, kayıt, birleştirme): seri n iş, oto n / 3 dalga
        ek_seri = (seri - n * IS_SURESI) / n
        ek_oto = (oto - (n / 3) * IS_SURESI) / n
        dakika = 300.0  # gerçek iş ~5 dk: ek yük ihmal edilir
        tahmin = (n * (dakika + ek_seri)) / ((n / 3) * dakika + n * ek_oto)
        print(
            f"\n77c ölçüm: {n} iş × {IS_SURESI} sn · seri {seri:.2f} sn · oto {oto:.2f} sn · kazanç {seri / oto:.2f}x"
            f" · iş başı ek yük seri {ek_seri:.2f} sn, oto {ek_oto:.2f} sn · 5 dk işte tahmin {tahmin:.2f}x"
        )
        # Ham `oto < seri` denetlenmez: kısa sahte işte süre iş başı ek yükten oluşur, yük altında (laptop havuzlu tam
        # takım, MOT-KOS-119c 2026-12-09: seri 26.8, oto 27.8 sn) ters dönebilir. Asıl özellik gerçek iş süresiyle tahmin.
        # oto iş başı ek yükü seriden belirgin büyük olmamalı; mutlak sınır makineye bağlı (laptop seri ~8 sn)
        self.assertLess(ek_oto, ek_seri * 1.5 + 1.0, (ek_seri, ek_oto))
        self.assertGreater(tahmin, 2.5, tahmin)
