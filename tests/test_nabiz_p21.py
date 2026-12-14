"""P21: düğüm nabzı (`nabiz.py`), yerleştirme puanı (`koordinator.puan`), `yh dugum nabiz | durum`. Ölçümler sahte veriyle;
gerçek `nvidia-smi` çağrılmaz."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import time
import unittest
from datetime import datetime
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, ekip_uzak, islem, kos, nabiz
from yolharitasi.eko import koordinator

SIMDI = 1_800_000_000.0
_GERCEK_SON_GIRIS = nabiz.son_giris_sn  # yamadan önce
OLCUM = {"cpu_yuzde": 20, "ram": {"toplam_mb": 32768, "kullanilan_mb": 8192}, "gpu": [
    {"ad": "RTX", "yuzde": 5, "kullanilan_mb": 2048, "toplam_mb": 12288}]}


def _zaman(once_sn: float = 0) -> str:
    return datetime.fromtimestamp(SIMDI - once_sn).astimezone().isoformat(timespec="seconds")


def dugum(ad: str, once_sn: float = 0, **alan: object) -> dict:
    n = {"makine": ad, "zaman": _zaman(once_sn), "cpu_yuzde": 10, "bos_ram_mb": 16384, "gpu_bos_mb": None, "calisan_is": 0,
         "agir_isler": [], "gpu_isler": [], "kullanici_aktif": False, "yetenek": None, "depolar": []}
    n.update(alan)
    return n


AGIR = {"yetenek": [], "gpu": False, "agir": True, "depo": "proje"}
GPU_ISI = {"yetenek": ["gpu"], "gpu": True, "agir": True, "depo": ""}
HAFIF = {"yetenek": [], "gpu": False, "agir": False, "depo": ""}


class Puan(unittest.TestCase):
    def test_gereksinim_yoksa_ya_da_eski_nabizda_none(self) -> None:
        self.assertIsNone(koordinator.puan(None, dugum("a"), SIMDI))
        self.assertIsNotNone(koordinator.puan(HAFIF, dugum("a", 119), SIMDI))
        self.assertIsNone(koordinator.puan(HAFIF, dugum("a", 121), SIMDI))  # 120 sn'den eski: çevrim dışı
        self.assertIsNone(koordinator.puan(HAFIF, dugum("a", zaman="bozuk"), SIMDI))

    def test_gereksinimi_karsilamayan_secilmez(self) -> None:
        gpusuz, gpulu = dugum("laptop"), dugum("masaustu", cpu_yuzde=90, gpu_bos_mb=10000, kullanici_aktif=False)
        self.assertIsNone(koordinator.puan(GPU_ISI, gpusuz, SIMDI))
        self.assertEqual(koordinator.en_uygun(GPU_ISI, {"laptop": gpusuz, "masaustu": gpulu}, SIMDI)[0], "masaustu")
        self.assertIsNone(koordinator.puan({**GPU_ISI, "vram_mb": 12000}, gpulu, SIMDI))  # bellek yetmez
        yetenekli = dugum("x", yetenek=["blender"])
        self.assertIsNone(koordinator.puan({**HAFIF, "yetenek": ["cuda"]}, yetenekli, SIMDI))
        self.assertIsNotNone(koordinator.puan({**HAFIF, "yetenek": ["blender"]}, yetenekli, SIMDI))
        self.assertIsNotNone(koordinator.puan({**HAFIF, "yetenek": ["cuda"]}, dugum("y"), SIMDI))  # yetenek bilinmiyor

    def test_ayni_gpuda_baska_agir_is_varsa_none(self) -> None:
        dolu = dugum("m", gpu_bos_mb=20000, gpu_isler=["X-1"], calisan_is=1)
        self.assertIsNone(koordinator.puan(GPU_ISI, dolu, SIMDI))
        self.assertIsNotNone(koordinator.puan(HAFIF, dolu, SIMDI))  # GPU istemeyen iş alabilir

    def test_kullanicinin_basindakine_agir_is_verilmez_bostakine_verilir(self) -> None:
        basinda = dugum("laptop", cpu_yuzde=0, bos_ram_mb=32768, kullanici_aktif=True)  # daha boş ama kişi başında
        bosta = dugum("masaustu", cpu_yuzde=60, bos_ram_mb=8192, kullanici_aktif=False)
        d = {"laptop": basinda, "masaustu": bosta}
        self.assertEqual(koordinator.en_uygun(AGIR, d, SIMDI)[0], "masaustu")
        self.assertEqual(koordinator.en_uygun(HAFIF, d, SIMDI)[0], "laptop")  # hafif iş kişiyi rahatsız etmez
        self.assertLess(koordinator.puan(AGIR, basinda, SIMDI), 0)

    def test_bos_kapasite_is_sayisi_ve_depo(self) -> None:
        self.assertGreater(koordinator.puan(HAFIF, dugum("a", cpu_yuzde=10), SIMDI),
                           koordinator.puan(HAFIF, dugum("a", cpu_yuzde=90), SIMDI))
        self.assertEqual(koordinator.puan(HAFIF, dugum("a"), SIMDI) - koordinator.puan(HAFIF, dugum("a", calisan_is=2), SIMDI),
                         2 * koordinator.IS_EKSI)
        self.assertEqual(koordinator.puan(AGIR, dugum("a", depolar=["proje"]), SIMDI)
                         - koordinator.puan(AGIR, dugum("a"), SIMDI), koordinator.DEPO_ARTI)
        self.assertIsNone(koordinator.en_uygun(HAFIF, {"a": dugum("a", 500)}, SIMDI))
        self.assertEqual(koordinator.en_uygun(HAFIF, {"b": dugum("b"), "a": dugum("a")}, SIMDI)[0], "a")  # eşitlikte ad


class Nabiz(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        yama = mock.patch("yolharitasi.haritaveri.olcum_al", return_value=OLCUM)  # nvidia-smi çağrılmaz
        yama.start()
        self.addCleanup(yama.stop)
        yama2 = mock.patch.object(nabiz, "son_giris_sn", return_value=30.0)
        yama2.start()
        self.addCleanup(yama2.stop)

    def test_olc_alanlari_ve_atomik_yazim(self) -> None:
        n = nabiz.yaz(self.ayar)
        self.assertEqual((n["cpu_yuzde"], n["bos_ram_mb"], n["gpu_bos_mb"], n["calisan_is"], n["kullanici_aktif"]),
                         (20, 24576, 10240, 0, True))
        self.assertIn(self.ayar.ad.casefold(), n["depolar"])
        yol = nabiz.dizin(self.ayar) / f"{n['makine']}.json"
        self.assertEqual(json.loads(yol.read_text(encoding="utf-8")), n)
        self.assertEqual([p.name for p in nabiz.dizin(self.ayar).iterdir()], [yol.name])  # geçici dosya kalmadı

    def test_gpu_yoksa_none_ve_kullanici_bilinmiyor(self) -> None:
        with mock.patch.object(nabiz, "son_giris_sn", return_value=None):
            n = nabiz.olc(self.ayar, {"cpu_yuzde": None, "ram": None, "gpu": []})
        self.assertEqual((n["gpu_bos_mb"], n["bos_ram_mb"], n["cpu_yuzde"], n["kullanici_aktif"]), (None, None, None, None))
        self.assertTrue(nabiz.kullanici_aktif(119.0))
        self.assertFalse(nabiz.kullanici_aktif(121.0))

    @unittest.skipUnless(sys.platform == "win32", "GetLastInputInfo yalnız Windows'ta")
    def test_son_giris_gercek_windows(self) -> None:
        g = _GERCEK_SON_GIRIS()
        self.assertIsNotNone(g)
        self.assertGreaterEqual(g, 0.0)

    def test_yuruyen_isler_ve_agir_olanlar(self) -> None:
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        gpu = islem.ekle(self.ayar, "BE-KOS", "Render", alanlar={"kabul": "x", "gerek": "gpu"})
        self.assertTrue(kos.sonraki(self.ayar).startswith("PAKET "))
        v = kos.canli_oku(self.ayar)
        v["madde"] = {"id": gpu, "kod": "BE-KOS-1"}
        kos._canli_kaydet(self.ayar, v, time.time())
        n = nabiz.olc(self.ayar, OLCUM)
        self.assertEqual((n["calisan_is"], n["agir_isler"], n["gpu_isler"]), (1, ["BE-KOS-1"], ["BE-KOS-1"]))

    def test_surekli_aralikla_yazar(self) -> None:
        uykular: list[float] = []
        satirlar: list[str] = []
        self.assertEqual(nabiz.surekli(self.ayar, 30, tur=3, uyku=uykular.append, yazdir=satirlar.append), 3)
        self.assertEqual((uykular, len(satirlar)), ([30, 30], 3))

    def komut(self, *arg: str) -> str:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(cli.main(["--kok", str(self.kok), "dugum", *arg]), 0)
        return cikti.getvalue()

    def test_dugum_durum_tek_tablo(self) -> None:
        self.assertIn("düğüm nabzı yok", self.komut("durum"))
        biz = json.loads(self.komut("nabiz", "--json"))["makine"]
        eski = dugum("eski-pc", 3600, kullanici_aktif=None)
        eski["zaman"] = datetime.fromtimestamp(time.time() - 3600).astimezone().isoformat(timespec="seconds")
        nabiz.kaydet(self.ayar, eski)
        (nabiz.dizin(self.ayar) / "bozuk.json").write_text("{", encoding="utf-8")
        metin = self.komut("durum")
        satirlar = metin.splitlines()
        self.assertEqual(satirlar[0], "düğümler (2)")
        self.assertIn("eski-pc      çevrim dışı", metin)
        biz_satiri = next(s for s in satirlar if s.startswith(biz))
        self.assertIn("çevrim içi", biz_satiri)
        self.assertIn("GPU boş 10,0 GB", biz_satiri)
        self.assertIn("kullanıcı başında", biz_satiri)
        self.assertEqual(set(json.loads(self.komut("durum", "--json"))), {biz, "eski-pc"})
        with self.assertRaises(ValueError):
            nabiz.kaydet(self.ayar, dugum("../kaçak"))

    def test_es_nabzindaki_dugum_yansitilir(self) -> None:
        es = dugum("masaustu")
        ekip_uzak._dugum_yansit(self.ayar, "masaustu", es)
        ekip_uzak._dugum_yansit(self.ayar, "baska", dugum("masaustu-sahte"))  # ad tutmuyor: yazılmaz
        ekip_uzak._dugum_yansit(self.ayar, "eski", None)  # eski motorun nabzı
        self.assertEqual(set(nabiz.oku(self.ayar)), {"masaustu"})


class MaddeGerek(KasaTesti):
    def test_madde_gereksinimi(self) -> None:
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        a = islem.ekle(self.ayar, "BE-KOS", "Render", alanlar={"gerek": "gpu, blender"})
        b = islem.ekle(self.ayar, "BE-KOS", "Büyük", alanlar={"boyut": "L"})
        c = islem.ekle(self.ayar, "BE-KOS", "Küçük")
        from yolharitasi.harita import Harita

        h = Harita.yukle(self.ayar)
        g = [koordinator.madde_gerek(self.ayar, h.madde(x)) for x in (a, b, c)]
        self.assertEqual((g[0]["yetenek"], g[0]["gpu"], g[0]["agir"]), (["blender", "gpu"], True, True))
        self.assertEqual((g[1]["gpu"], g[1]["agir"], g[2]["agir"]), (False, True, False))
        self.assertEqual(g[2]["depo"], self.ayar.ad.casefold())
