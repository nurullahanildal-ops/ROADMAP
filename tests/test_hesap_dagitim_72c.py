"""MOT-KOS-72c: yuvalar `[kos] hesaplar` arasında dağılır; limiti dolan hesabın yuvası öbürüne geçer (sahte limit olayı)."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay, yuva
from yolharitasi.ayar import Ayar
from yolharitasi.dosya import gecici_sil


def g(kok: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(kok), *a], capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


class HesapDagitimTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-HSP", "Hesap", "BE")
        self.a = self.ayar
        self.tmp = Path(tempfile.mkdtemp(prefix="yh72c-"))
        self.addCleanup(gecici_sil, self.tmp)
        self.hd = []
        for ad in (".claude-a72c", ".claude-b72c"):
            d = self.tmp / ad
            d.mkdir()
            (d / ".credentials.json").write_text("{}", encoding="utf-8")
            self.hd.append(d)
        self.a.ham.setdefault("kos", {}).update({"paralel": 2, "hesaplar": [str(d) for d in self.hd]})
        self.et = [kos._etiket(d.name) for d in self.hd]
        kok = self.a.kok
        subprocess.run(["git", "init", "-q", "-b", "main", str(kok)], check=True)
        g(kok, "config", "user.email", "t@t")
        g(kok, "config", "user.name", "t")
        (kok / ".gitignore").write_text(".yh-is/\n.yh-yuva\n", encoding="utf-8")
        g(kok, "add", ".")
        g(kok, "commit", "-q", "-m", "ilk")

    def dolu_yaz(self, etiket: str) -> None:
        simdi = time.time()
        kos.limit_yaz(self.a, {"five_hour": {"utilization": 100.0, "resetsAt": simdi + 3600}}, simdi, etiket)

    def test_yuvalar_hesaplara_dagilir(self) -> None:
        self.assertEqual(yuva.hesap_ata(self.a, 1, time.time()), self.hd[0])
        self.assertEqual(yuva.hesap_ata(self.a, 2, time.time()), self.hd[1])
        self.assertEqual(yuva.hesap_ata(self.a, 3, time.time()), self.hd[0])
        self.assertEqual(yuva.hesap_al(2), self.hd[1])

    def test_dolu_hesabin_yuvasi_oburune_gecer(self) -> None:
        self.dolu_yaz(self.et[0])
        self.assertEqual(yuva.hesap_ata(self.a, 1, time.time()), self.hd[1])
        self.assertEqual(yuva.baska_hesap_var(self.a, self.et[1], time.time()), None)
        self.assertEqual(yuva.baska_hesap_var(self.a, self.et[0], time.time()), self.et[1])
        self.dolu_yaz(self.et[1])  # hepsi dolu: tercih edilen kalır
        self.assertEqual(yuva.hesap_ata(self.a, 1, time.time()), self.hd[0])

    def test_hesap_listesi_yoksa_tek_hesap(self) -> None:
        self.a.ham["kos"].pop("hesaplar")
        self.assertIsNone(yuva.hesap_ata(self.a, 1, time.time()))

    def test_surucu_limitte_oburune_gecer(self) -> None:
        self.a.ham["kos"]["paralel"] = 2
        x = islem.ekle(self.a, "BE-HSP", "İş a", alanlar={"dosyalar": "motor/zz_h.py"})
        hesaplar: list[Path | None] = []

        def sahte(a: Ayar, istem: str, model: str, efor: str) -> tuple[int, str]:
            h = yuva.hesap_al(1)
            hesaplar.append(h)
            if len(hesaplar) == 1:
                self.dolu_yaz(self.et[0])  # ilk hesap sahte limite takıldı
                return 1, "You've hit your limit"
            m = self.harita().madde(x)
            (a.kod_kok / "motor").mkdir(parents=True, exist_ok=True)
            (a.kod_kok / "motor" / "zz_h.py").write_text("x\n", encoding="utf-8")
            islem.bitti(a, m.id, "test 1/1")
            return 0, "durum: bitti\nkanıt: test 1/1"

        son = kos._sur(self.a, calistir=sahte, azami=5, iz=lambda: "a", bekle=False)
        self.assertEqual(hesaplar, [self.hd[0], self.hd[1]], son)
        self.assertEqual(self.harita().madde(x).kutu, "x", son)
        gecis = [k for k in olay.oku(self.a.durum_dizini) if k.get("olay") == "kos_hesap_gecis"]
        self.assertEqual([(k["kimden"], k["kime"]) for k in gecis], [(self.et[0], self.et[1])])

    def harita(self):  # noqa: ANN201
        from yolharitasi.harita import Harita

        return Harita.yukle(self.a)


if __name__ == "__main__":
    unittest.main()
