"""MOT-KOS-78a / 78b / 78c: paralel güvence. İş ağacı hazırlığı, paralel sınaması, çakışma sınırı (gerçek git ile)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import is_agaci, islem, kos, olay, paralel_sinama, paralel_sinir
from yolharitasi.ayar import Ayar

PY = f'"{sys.executable}" -c'


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class GitKasa(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-YUV", "Yuva", "BE")
        self.a = self.ayar
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\nbagimlilik/\n", encoding="utf-8")
        (kok / "a.py").write_text("a\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")

    def ekle(self, dosya: str) -> str:
        return islem.ekle(self.a, "BE-YUV", f"İş {dosya}", alanlar={"dosyalar": dosya})

    def olaylar(self, ad: str) -> list[dict]:  # type: ignore[type-arg]
        return [x for x in olay.oku(self.a.durum_dizini) if x.get("olay") == ad]

    def ara_izle(self):  # type: ignore[no-untyped-def]
        """`ara.ekle` çağrılarını izler. Ara kaydı madde KİMLİĞİYLE adlanır (paket `ara.oku(ayar, m.id)` ile okur); kodla
        yazılırsa Linux'ta okunmaz, Windows harf ayırmadığından görünmez. Kayıt madde kapanınca silinir: çağrı sınanır."""
        from unittest import mock

        from yolharitasi import ara

        return mock.patch.object(ara, "ekle", wraps=ara.ekle)

    def ara_kimlikleri(self, ekle) -> list[str]:  # type: ignore[no-untyped-def]
        return [c.args[1] for c in ekle.call_args_list]


class HazirlikTesti(GitKasa):
    def wt(self, kod: str = "BE-YUV-1") -> Path:
        return is_agaci.ac(self.a.kok, kod)

    def test_komut_yoksa_hazir(self) -> None:
        self.assertEqual(paralel_sinama.hazirla(self.a, self.wt(), "BE-YUV-1"), (True, "hazırlık yok"))

    def test_basarisiz_ve_kirli_hazirlik(self) -> None:
        self.a.ham["paralel"] = {"hazirla": f"{PY} \"import sys; sys.exit(3)\""}
        ok, _ = paralel_sinama.hazirla(self.a, self.wt(), "BE-YUV-1")
        self.assertFalse(ok)
        self.a.ham["paralel"] = {"hazirla": f"{PY} \"open('kirli.txt','w').write('x')\""}
        ok, neden = paralel_sinama.hazirla(self.a, self.wt("BE-YUV-2"), "BE-YUV-2")
        self.assertFalse(ok)
        self.assertIn("kirli.txt", neden)
        self.assertEqual([x["durum"] for x in self.olaylar("agac_hazirla")], ["hata", "hata"])

    def test_gitignore_icindeki_bagimlilik_temiz_ve_kayitli(self) -> None:
        self.a.ham["paralel"] = {"hazirla": f"{PY} \"import os; os.makedirs('bagimlilik'); open('bagimlilik/x','w')\""}
        wt = self.wt()
        self.assertTrue(paralel_sinama.hazirla(self.a, wt, "BE-YUV-1")[0])
        self.assertTrue((wt / "bagimlilik" / "x").exists())
        self.a.ham["paralel"] = {"hazirla": f"{PY} \"import sys; sys.exit(1)\""}
        self.assertEqual(paralel_sinama.hazirla(self.a, wt, "BE-YUV-1", yeni=False), (True, "hazır"), "var olan ağaç")
        self.assertFalse(paralel_sinama.hazirla(self.a, wt, "BE-YUV-1", yeni=True)[0])


class SinamaTesti(GitKasa):
    def test_gecer_ve_agaclar_kalkar(self) -> None:
        self.a.ham["tarif"] = {"test": f"{PY} \"import os; assert os.path.exists('a.py')\""}
        v = paralel_sinama.sina(self.a)
        self.assertTrue(v["gecti"], v)
        self.assertEqual((v["n"], v["kalan"]), (2, []))
        self.assertEqual(is_agaci.listele(self.a.kok), [])
        self.assertEqual(g(self.a.kok, "branch", "--list", "yh/is/*"), "")
        self.assertEqual(paralel_sinama.gecti(self.a)[0], True)
        self.a.ham["tarif"]["test"] = f"{PY} \"print(2)\""
        ok, neden = paralel_sinama.gecti(self.a)
        self.assertFalse(ok)
        self.assertIn("eski", neden)

    def test_test_yoksa_ya_da_kirlarsa_gecmez(self) -> None:
        self.a.ham["tarif"] = {}
        v = paralel_sinama.sina(self.a)
        self.assertFalse(v["gecti"])
        self.assertIn("test komutu yok", v["neden"])
        self.assertIn("sınaması geçmedi", paralel_sinama.gecti(self.a)[1])
        self.a.ham["tarif"] = {"test": f"{PY} \"import sys; sys.exit(1)\""}
        self.assertIn("aynı anda geçmedi", paralel_sinama.sina(self.a)["neden"])
        self.a.ham["tarif"] = {"test": f"{PY} \"open('artik.log','w').write('x')\""}
        v = paralel_sinama.sina(self.a)
        self.assertFalse(v["gecti"])
        self.assertIn("artik.log", v["neden"])
        self.assertEqual(len(v["kalan"]), 2, "kirli ağaç zorla silinmez, rapora yazılır")
        self.assertIn("kapatılamayan", paralel_sinama.metin(v))

    def test_paylasilan_kaynak_ayni_anda_yakalanir(self) -> None:
        """Sabit geçici dosyaya kilitle yazan test tek başına geçer, iki ağaçta aynı anda çakışır."""
        kilit = (self.a.kok.parent / "ortak.kilit").as_posix()
        self.a.ham["tarif"] = {
            "test": f"{PY} \"import os,sys,time; f=os.open('{kilit}', os.O_CREAT|os.O_EXCL); time.sleep(1.5);"
            f" os.close(f); os.remove('{kilit}')\""
        }
        v = paralel_sinama.sina(self.a)
        self.assertFalse(v["gecti"], v)
        self.assertIn("aynı anda geçmedi", v["neden"])


class DenetleTesti(GitKasa):
    def test_serbest_ihlal_genisleme(self) -> None:
        self.a.ham["paralel"] = {"ortak": ["CHANGELOG.md"]}
        ix, iy, iz = self.ekle("motor/x.py"), self.ekle("motor/y.py, web/"), islem.ekle(self.a, "BE-YUV", "Tahminli")
        h = self.harita()
        x, y, z = h.madde(ix), h.madde(iy), h.madde(iz)
        fark = [
            ("M", "motor/x.py"),
            ("A", "tests/test_yeni.py"),
            ("M", "tests/test_x.py"),
            ("M", "CHANGELOG.md"),
            ("M", "yol-haritasi/SIMDI.md"),
            ("M", "motor/y.py"),
            ("A", "web/sayfa.html"),
            ("M", "motor/z.py"),
            ("M", "docs/not.md"),
        ]
        genis, ihlal = paralel_sinir.denetle(self.a, x, fark, [y, z], {z.kod: ["motor/z.py"]})
        self.assertEqual(genis, ["docs/not.md"])
        self.assertEqual(ihlal, [("motor/y.py", y.kod), ("web/sayfa.html", y.kod), ("motor/z.py", z.kod)])

    def test_dal_farki(self) -> None:
        wt = is_agaci.ac(self.a.kok, "BE-YUV-1")
        (wt / "a.py").write_text("b\n", encoding="utf-8")
        (wt / "yeni.py").write_text("y\n", encoding="utf-8")
        g(wt, "add", "a.py", "yeni.py")
        g(wt, "commit", "-q", "-m", "is")
        self.assertEqual(sorted(paralel_sinir.dal_farki(self.a.kok, "BE-YUV-1") or []), [("A", "yeni.py"), ("M", "a.py")])
        self.assertIsNone(paralel_sinir.dal_farki(self.a.kok, "BE-YUV-9"))


class SurucuTesti(GitKasa):
    """Uçtan uca (sahte işçi): hazırlık tutmazsa seri; başkasının dosyasına yazan birleşmez; sahipsiz dosya genişler."""

    def setUp(self) -> None:
        super().setUp()
        self.a.ham.setdefault("kos", {})["paralel"] = 2
        self.kilit = threading.Lock()
        self.ayni_anda = 0
        self.en_cok = 0
        self.kosu: dict[str, int] = {}
        self.yabanci: dict[str, str] = {}  # kod → iş ağacındayken ek yazılacak dosya
        self.yavas: set[str] = set()

    def sahte(self, a: Ayar, istem: str, model: str, efor: str) -> tuple[int, str]:
        h = self.harita()
        m = next(x for x in h.maddeler.values() if f"PAKET {x.kod} " in istem or f"PAKET {x.kod}\n" in istem)
        with self.kilit:
            self.ayni_anda += 1
            self.en_cok = max(self.en_cok, self.ayni_anda)
            self.kosu[m.kod] = self.kosu.get(m.kod, 0) + 1
        time.sleep(1.5 if m.kod in self.yavas else 0.3)
        yollar = [m.alanlar["dosyalar"][0].split(",")[0].strip()]
        if a.is_agaci is not None and m.kod in self.yabanci:
            yollar.append(self.yabanci[m.kod])
        for y in yollar:
            (a.kod_kok / y).parent.mkdir(parents=True, exist_ok=True)
            with (a.kod_kok / y).open("a", encoding="utf-8") as f:
                f.write(f"{m.kod}\n")
        islem.bitti(a, m.id, "test 1/1")
        with self.kilit:
            self.ayni_anda -= 1
        return 0, "durum: bitti\nkanıt: test 1/1"

    def calistir(self) -> str:
        return kos._sur(self.a, calistir=lambda a, i, m, e: self.sahte(a, i, m, e), azami=10, iz=lambda: "a", bekle=False)

    def test_hazirlik_tutmazsa_isler_tek_tek(self) -> None:
        self.a.ham["paralel"] = {"hazirla": f"{PY} \"import sys; sys.exit(2)\""}
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        son = self.calistir()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertEqual(self.en_cok, 1, "hazırlığı tutmayan iş ana kökte, tek başına")
        self.assertTrue(self.olaylar("agac_hazirla"))
        self.assertEqual(is_agaci.listele(self.a.kok), [])

    def test_baskasinin_dosyasi_birlesmez_seri_doner(self) -> None:
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        kx, ky = self.harita().madde(x).kod, self.harita().madde(y).kod
        self.yabanci[kx] = "motor/zz_b.py"
        self.yavas.add(ky)
        with self.ara_izle() as ekle:
            son = self.calistir()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        c = self.olaylar("yazma_cakisma")
        self.assertEqual([(e["id"], e["sahipler"]) for e in c], [(x, [ky])])
        self.assertEqual(self.kosu[kx], 2, "ihlal eden iş ana kökte yeniden koştu")
        self.assertEqual(self.ara_kimlikleri(ekle), [x])
        self.assertEqual((self.a.kok / "motor" / "zz_b.py").read_text(encoding="utf-8"), f"{ky}\n", "ihlal birleşmedi")

    def test_dal_farki_okunamazsa_birlesmez(self) -> None:
        """MOT-BAS-116: denetim işi göremiyorsa (dal farkı yok) sessizce geçmez; iş birleşmez, seri yeniden koşar."""
        from unittest import mock

        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        kx, ky = self.harita().madde(x).kod, self.harita().madde(y).kod
        self.yavas.add(ky)
        asil = paralel_sinir.dal_farki
        with mock.patch.object(
            paralel_sinir, "dal_farki", side_effect=lambda k, kod: None if kod == kx else asil(k, kod)
        ), self.ara_izle() as ekle:
            son = self.calistir()
        h = self.harita()
        self.assertEqual([h.madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertEqual([e["id"] for e in self.olaylar("yazma_denetlenemedi")], [x])
        self.assertEqual(self.kosu[kx], 2, "denetlenemeyen iş birleşmedi, ana kökte yeniden koştu")
        self.assertEqual(self.ara_kimlikleri(ekle), [x])

    def test_sahipsiz_dosya_genisler_ve_birlesir(self) -> None:
        x, y = self.ekle("motor/zz_a.py"), self.ekle("motor/zz_b.py")
        kx = self.harita().madde(x).kod
        self.yabanci[kx] = "docs/not.md"
        self.yavas.add(self.harita().madde(y).kod)
        son = self.calistir()
        self.assertEqual([self.harita().madde(i).kutu for i in (x, y)], ["x", "x"], son)
        self.assertEqual([e["dosyalar"] for e in self.olaylar("yazma_genisledi")], [["docs/not.md"]])
        self.assertFalse(self.olaylar("yazma_cakisma"))
        self.assertTrue((self.a.kok / "docs" / "not.md").exists())
        self.assertEqual(self.kosu[kx], 1)


if __name__ == "__main__":
    unittest.main()
