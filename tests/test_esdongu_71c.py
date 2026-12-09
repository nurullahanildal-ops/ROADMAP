"""MOT-KOS-71c: eşzamanlı döngü: N yuva aynı anda, biten yuva kaydedilir / birleştirilir / yeniden dolar, çakışan başlamaz."""

from __future__ import annotations

import shutil
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import esdongu, is_agaci, is_birlestir, islem, kos, olay, yuva
from yolharitasi.ayar import Ayar


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class EsDonguTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        self.a = self.ayar
        self.a.ham.setdefault("kos", {})["paralel"] = 2
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")
        self.kilit = threading.Lock()
        self.yurumus: set[str] = set()
        self.ayni_anda = 0
        self.en_cok = 0
        self.birlikte: list[tuple[str, str]] = []
        self.oturumlar: dict[str, str] = {}
        self.seride: set[str] = set()
        self.ortak = False
        self.kosu: dict[str, int] = {}
        # MOT-KOS-80: aynı anda yürümesi beklenen işler uyku ile değil buluşmayla örtüşür. Yükte sürücü ikinci yuvayı
        # (sonraki + iş ağacı + hazırlık) 0.4 sn'den geç doldurursa ilk iş çoktan bitmiş olur: en_cok 1, yanlış kırmızı.
        self.bulus: set[str] = set()
        self.bulus_bariyer = threading.Barrier(2, timeout=60)
        self.tut: dict[str, threading.Event] = {}  # kod: `yh bitti`den sonra işçi bu olay gelene dek dönmez
        self.donen: set[str] = set()

    def ekle(self, dosya: str) -> str:
        return islem.ekle(self.a, "BE-YUV", f"İş {dosya}", alanlar={"dosyalar": dosya})

    def sahte(self, a: Ayar, istem: str, model: str, efor: str, yuva_no: int) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        with self.kilit:
            for d in self.yurumus:
                self.birlikte.append((d, m.kod))
            self.yurumus.add(m.kod)
            self.ayni_anda += 1
            self.en_cok = max(self.en_cok, self.ayni_anda)
            self.oturumlar[m.kod] = f"yuva {yuva_no}"
        if m.kod not in self.seride:
            self.assertIsNotNone(a.is_agaci)  # iş kendi iş ağacında
        else:
            self.assertIsNone(a.is_agaci)  # çakışmış iş tek başına ana kökte
        self.kosu[m.kod] = self.kosu.get(m.kod, 0) + 1
        self.seride.add(m.kod)
        if self.ortak:
            (a.kod_kok / "ortak.txt").write_text(f"{m.kod}\n", encoding="utf-8")
        if m.kod in self.bulus:  # sürücü ötekini başlatmazsa 60 sn sonra BrokenBarrierError: işçi hatası, test kırmızı
            self.bulus_bariyer.wait()
        time.sleep(0.4)
        dosya = m.alanlar["dosyalar"][0].split(",")[0].strip()
        (a.kod_kok / dosya).parent.mkdir(parents=True, exist_ok=True)
        with (a.kod_kok / dosya).open("a", encoding="utf-8") as f:
            f.write(f"{m.kod}\n")
        islem.bitti(a, m.id, "test 1/1")
        if (e := self.tut.get(m.kod)) is not None and not e.wait(60):
            raise AssertionError(f"{m.kod}: sürücü öbür yuvayı yeniden doldurmayı denemedi")
        with self.kilit:
            self.yurumus.discard(m.kod)
            self.ayni_anda -= 1
            self.donen.add(m.kod)
        return 0, "durum: bitti\nkanıt: test 1/1"

    def calistir(self) -> str:
        return kos._sur(self.a, calistir=lambda a, i, m, e: self.sahte(a, i, m, e, 0), azami=10, iz=lambda: "a", bekle=False)

    def test_iki_yuva_ayni_anda_cakisan_beklemede(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_a.py")  # x ile aynı dosya
        kod = {i: self.harita().madde(i).kod for i in (x, y, z)}
        self.bulus = {kod[x], kod[y]}  # çakışmasız ikili mutlaka aynı anda yürür
        son = self.calistir()
        self.assertTrue(son.startswith("DUR"), son)
        h = self.harita()
        for i in (x, y, z):
            self.assertEqual(h.madde(i).kutu, "x", (kod[i], h.madde(i).kutu, son))
        self.assertEqual(self.en_cok, 2)
        self.assertNotIn(frozenset((kod[x], kod[z])), [frozenset(p) for p in self.birlikte])  # çakışanlar aynı anda yürümedi
        self.assertIn(frozenset((kod[x], kod[y])), [frozenset(p) for p in self.birlikte])
        # biten yuva kaydedildi, birleştirildi, temizlendi
        kok = self.a.kok
        self.assertTrue((kok / "motor" / "zz_a.py").read_text(encoding="utf-8").count("\n") == 2)
        self.assertTrue((kok / "motor" / "zz_b.py").exists())
        self.assertEqual(is_agaci.listele(kok), [])
        self.assertEqual(g(kok, "branch", "--list", "yh/is/*"), "")
        self.assertEqual(yuva.liste(self.a), [])

    def test_birlesim_cakismasi_seri_yeniden_dener(self) -> None:
        self.ortak = True  # iki iş ortak (çakışma sayılmayan) dosyaya farklı yazar: ikinci birleşim çakışır
        self.a.ham["paralel"] = {"ortak": ["ortak.txt"]}
        x = self.ekle("motor/zz_a.py,ortak.txt")
        y = self.ekle("motor/zz_b.py,ortak.txt")
        son = self.calistir()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertTrue((self.a.kok / "ortak.txt").exists())
        self.assertEqual(sorted(self.kosu.values()), [1, 2])  # çakışan iş ana kökte seri yeniden koştu
        self.assertEqual(is_agaci.listele(self.a.kok), [])
        self.assertEqual(g(self.a.kok, "branch", "--list", "yh/is/*"), "")  # MOT-KOS-84: seri iş kapanınca dalı kalkar

    def test_paralel_1_eski_yol(self) -> None:
        self.a.ham["kos"]["paralel"] = 1
        self.ekle("motor/zz_a.py")
        cagri: list[int] = []

        def seri(a: Ayar, istem: str, m: str, e: str) -> tuple[int, str]:
            cagri.append(1)
            self.assertIsNone(a.is_agaci)
            return 0, ""

        kos._sur(self.a, calistir=seri, azami=1, iz=lambda: "a", bekle=False)
        self.assertEqual(len(cagri), 1)


class BirlesimYenidenTesti(EsDonguTesti):
    """MOT-KOS-134: öbür işçi harita notunu yazarken `git merge` başlamadan düşer; sürücü yeniden dener, iş yinelenmez."""

    test_iki_yuva_ayni_anda_cakisan_beklemede = None  # type: ignore[assignment]
    test_birlesim_cakismasi_seri_yeniden_dener = None  # type: ignore[assignment]
    test_paralel_1_eski_yol = None  # type: ignore[assignment]

    def test_gecici_birlesim_hatasi_yeniden_denenir(self) -> None:
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        ozgun = is_birlestir._g
        dusen: set[str] = set()

        def git(kok: Path, *argv: str) -> tuple[int, str]:
            if argv[0] == "merge" and argv[-1] not in dusen:  # her dalın ilk birleşimi düşer
                dusen.add(argv[-1])
                return 128, "error: short read while indexing Yuva.md; fatal: stash failed"
            return ozgun(kok, *argv)

        with mock.patch.object(is_birlestir, "_g", git):
            son = self.calistir()
        self.assertEqual(len(dusen), 2)
        self.assertEqual([self.harita().madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertEqual(sorted(self.kosu.values()), [1, 1])  # iş yeniden yapılmadı
        self.assertEqual(is_agaci.listele(self.a.kok), [])

    def test_kalici_hata_sinirli_denenir(self) -> None:
        hata = {"durum": "hata", "neden": "x"}
        with (
            mock.patch.object(is_birlestir, "birlestir", return_value=hata) as b,
            mock.patch.object(esdongu, "BIRLESIM_ARA", 0),
        ):
            self.assertEqual(esdongu._birlestir(self.a, "BE-YUV-1"), hata)
        self.assertEqual(b.call_count, esdongu.BIRLESIM_DENEME)


class BirlesmeyenCakismaTesti(EsDonguTesti):
    """MOT-KOS-80 ayrı sınıfta: EsDonguTesti'ni miras alan öteki dosyalar (77a) bu testi kendi sahte işçileriyle koşmasın."""

    test_iki_yuva_ayni_anda_cakisan_beklemede = None  # type: ignore[assignment]
    test_birlesim_cakismasi_seri_yeniden_dener = None  # type: ignore[assignment]
    test_paralel_1_eski_yol = None  # type: ignore[assignment]

    def test_kapanmis_birlesmemis_isle_cakisan_beklemede(self) -> None:
        """MOT-KOS-80: x `yh bitti` dedi ama işçisi sürüyor (sürücü x'i henüz birleştirmedi); y biter, yuvası yeniden
        dolarken x ile aynı dosyalı z başlamaz. Eskiden sahiplik kapalı x'i görmüyordu: z, x'siz tabandan dallanıyor,
        birleşim çakışıyor, deneme boşa gidiyordu (yük altında 12 koşuda 2 kırmızı)."""
        x = self.ekle("motor/zz_a.py")
        y = self.ekle("motor/zz_b.py")
        z = self.ekle("motor/zz_a.py")
        kod = {i: self.harita().madde(i).kod for i in (x, y, z)}
        self.bulus = {kod[x], kod[y]}
        dolduruldu = threading.Event()
        self.tut = {kod[x]: dolduruldu}
        ozgun = esdongu.Dongu._yeni
        sonuclar: list[str | None] = []

        def yeni(d: esdongu.Dongu, k: int) -> str | None:
            r = ozgun(d, k)
            y_kayitli = kod[y] in self.donen and kod[y] not in {i.madde.kod for i in d.calisan.values()}
            if y_kayitli and not dolduruldu.is_set():  # y kaydedildi, yuvası yeniden dolmayı denedi; x hâlâ yürüyor
                sonuclar.append(r)
                dolduruldu.set()
            return r

        with mock.patch.object(esdongu.Dongu, "_yeni", yeni):
            son = self.calistir()
        self.assertTrue(sonuclar and (sonuclar[0] or "").startswith("BEKLE"), (sonuclar, son))
        self.assertIn(kod[x], sonuclar[0] or "")
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y, z)], ["x", "x", "x"], son)
        self.assertEqual(self.kosu[kod[z]], 1)  # z tek denemede, x birleştikten sonra x'li tabandan
        self.assertNotIn("birlesim_cakisma", {o.get("olay") for o in olay.oku(self.a.durum_dizini)})
        self.assertEqual((self.a.kok / "motor" / "zz_a.py").read_text(encoding="utf-8").count("\n"), 2)
        self.assertEqual(g(self.a.kok, "branch", "--list", "yh/is/*"), "")


class SaglikTuruTesti(EsDonguTesti):
    """MOT-KOS-96: sağlık turu sürücü döngüsünde: başta ve iş sürerken aralıkla koşar; işçi pid'i yuvaya yazılır."""

    test_iki_yuva_ayni_anda_cakisan_beklemede = None  # type: ignore[assignment]
    test_birlesim_cakismasi_seri_yeniden_dener = None  # type: ignore[assignment]
    test_paralel_1_eski_yol = None  # type: ignore[assignment]

    def test_tur_basta_ve_is_surerken_yuruyen_korunur(self) -> None:
        self.a.ham["kos"]["saglik_sn"] = 0.05
        x = self.ekle("motor/zz_a.py")
        kx = self.harita().madde(x).kod
        turlar: list[set[str]] = []
        goruldu = threading.Event()

        def tur(a: Ayar, canli: set[str]) -> object:
            turlar.append(set(canli))
            if kx in canli:
                goruldu.set()
            return []

        ozgun = self.sahte

        def isci(a: Ayar, istem: str, m: str, e: str, k: int) -> tuple[int, str]:
            if not goruldu.wait(30):  # iş sürerken tur koşmadıysa kırmızı
                raise AssertionError("iş sürerken sağlık turu koşmadı")
            return ozgun(a, istem, m, e, k)

        self.sahte = isci  # type: ignore[method-assign]
        with mock.patch.object(esdongu, "_saglik", tur):
            son = self.calistir()
        self.assertEqual(self.harita().madde(x).kutu, "x", son)
        self.assertEqual(turlar[0], set())  # ilk tur yuvalar dolmadan
        self.assertTrue(any(kx in c for c in turlar))  # yürüyen iş tura korunan olarak verildi

    def test_kapali_iken_tur_yok(self) -> None:
        self.a.ham["kos"]["saglik_sn"] = 0
        x = self.ekle("motor/zz_a.py")
        cagri: list[int] = []
        with mock.patch.object(esdongu, "_saglik", lambda a, c: cagri.append(1)):
            son = self.calistir()
        self.assertEqual(self.harita().madde(x).kutu, "x", son)
        self.assertEqual(cagri, [])

    def test_tur_hatasi_kosuyu_dusurmez(self) -> None:
        x = self.ekle("motor/zz_a.py")

        def bozuk(a: Ayar, c: set[str]) -> object:
            raise RuntimeError("bozuk tur")

        with mock.patch.object(esdongu, "_saglik", bozuk):
            son = self.calistir()
        self.assertEqual(self.harita().madde(x).kutu, "x", son)
        self.assertIn("saglik_hata", {o.get("olay") for o in olay.oku(self.a.durum_dizini)})

    def test_onceki_kosunun_olu_yuvasi_temizlenir_is_yeniden_yurur(self) -> None:
        """Gerçek tur: önceki sürücünün ölü işçili yuvası (madde `[/]`) koşu başında boşalır, madde kuyruğa döner."""
        x = self.ekle("motor/zz_a.py")
        m = self.harita().madde(x)
        islem._kutu(self.a, x, "/")
        yuva.ac(self.a, 1, m, "sonnet", "medium", "iş ağacı")
        yuva.pid_yaz(self.a, 1, 2_000_000_000)
        with mock.patch.object(olay, "pid_canli", lambda p: p != 2_000_000_000):
            son = self.calistir()
        self.assertEqual(self.harita().madde(x).kutu, "x", son)
        turler = {o.get("tur") for o in olay.oku(self.a.durum_dizini) if o.get("olay") == "saglik_temizlendi"}
        self.assertIn("olu_isci", turler)

    def test_isci_pid_yuvaya_yazilir(self) -> None:
        x = self.ekle("motor/zz_a.py")
        yuva.ac(self.a, 1, self.harita().madde(x), "sonnet", "medium", "iş ağacı")
        betik = "import sys, json; sys.stdin.read(); print('durum: bitti')"
        gorulen: list[int] = []
        ozgun = subprocess.Popen

        def popen(*a: object, **k: object) -> subprocess.Popen[str]:
            p = ozgun(*a, **k)  # type: ignore[call-overload]
            gorulen.append(p.pid)
            return p  # type: ignore[no-any-return]

        with (
            mock.patch.object(kos, "oturum_komutu", lambda *a, **k: [sys.executable, "-c", betik]),
            mock.patch.object(kos.subprocess, "Popen", popen),
        ):
            rc, _ = kos.claude_calistir(self.a, "istem", "sonnet", "medium", 1)
        self.assertEqual(rc, 0)
        self.assertEqual([y.get("pid") for y in yuva.liste(self.a)], gorulen)


if __name__ == "__main__":
    unittest.main()
