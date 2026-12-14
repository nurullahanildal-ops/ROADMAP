"""P22: cihaz başına yuva, puanla yerleştirme, nabzı kesik düğüm için devral önerisi, `yh is ac`. Sahte iki düğüm, üç iş;
gerçek ölçüm (`nvidia-smi`) ve gerçek `code` çağrılmaz."""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import time
from datetime import datetime
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, ekip, is_agaci, islem, kos, kutu, nabiz, yuva
from yolharitasi.eko import koordinator
from yolharitasi.harita import Harita

OLCUM = {"cpu_yuzde": 10, "ram": {"toplam_mb": 32768, "kullanilan_mb": 4096}, "gpu": []}


def _zaman(once_sn: float = 0) -> str:
    return datetime.fromtimestamp(time.time() - once_sn).astimezone().isoformat(timespec="seconds")


class YuvaTaban(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        for hedef, deger in (("yolharitasi.ekip.makine_adi", "laptop"), ("yolharitasi.haritaveri.olcum_al", OLCUM)):
            y = mock.patch(hedef, return_value=deger)
            y.start()
            self.addCleanup(y.stop)
        y = mock.patch.object(nabiz, "son_giris_sn", return_value=500.0)
        y.start()
        self.addCleanup(y.stop)
        ev = self._gecici / "yh-ev"
        ev.mkdir()
        y = mock.patch.dict(os.environ, {"YH_EV": str(ev)})
        y.start()
        self.addCleanup(y.stop)
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.agir = islem.ekle(self.ayar, "BE-KOS", "Ağır iş", alanlar={"kabul": "x", "boyut": "L", "dosyalar": "motor/a.py"})
        self.hafif = islem.ekle(self.ayar, "BE-KOS", "Hafif iş", alanlar={"kabul": "x", "dosyalar": "motor/b.py"})
        self.ucuncu = islem.ekle(self.ayar, "BE-KOS", "Üçüncü iş", alanlar={"kabul": "x", "dosyalar": "motor/c.py"})

    def ayar_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + metin, encoding="utf-8", newline="\n")

    def kod(self, kimlik: str) -> str:
        return str(Harita.yukle(self.ayar).madde(kimlik).kod)

    def dugum_yaz(self, ad: str, once_sn: float = 0, **alan: object) -> None:
        n = {"makine": ad, "zaman": _zaman(once_sn), "cpu_yuzde": 10, "bos_ram_mb": 16384, "gpu_bos_mb": None,
             "calisan_is": 0, "agir_isler": [], "gpu_isler": [], "kullanici_aktif": False, "yetenek": None, "depolar": []}
        n.update(alan)
        nabiz.kaydet(self.ayar, n)


class MakineYuvasi(YuvaTaban):
    def iki_yuvada_yurut(self) -> None:
        """Sürücünün iki yuvası iki işi yürütüyor (yuva-1, yuva-2 oturumları)."""
        islem.basla(self.ayar, self.agir, oturum="yuva-1")
        islem.basla(self.ayar, self.hafif, oturum="yuva-2")

    def test_yuva_ikiyken_ucuncu_is_baslamaz(self) -> None:
        self.ayar_ekle("\n[kos]\nparalel = 3\n\n[kos.makine.laptop]\nyuva = 2\n")
        self.assertEqual(yuva.makine_yuvasi(self.ayar), 2)
        self.assertEqual(yuva.genislik_taban(self.ayar), (2, "kişinin seçimi · makine yuvası 2"))  # sürücü 2 yuva açar
        self.iki_yuvada_yurut()
        ucuncu = kos.sonraki(self.ayar)
        self.assertTrue(ucuncu.startswith("DUR yuva dolu: bu makinede 2 iş yürüyor (yuva = 2)"), ucuncu)
        self.assertEqual(Harita.yukle(self.ayar).madde(self.ucuncu).kutu, " ")
        self.assertIsNone(yuva.yuva_dolu(self.ayar, Harita.yukle(self.ayar), "yuva-1"))  # süren işini soran yuva durmaz
        islem.bitti(self.ayar, self.agir, "test 1/1")  # bir yuva boşaldı
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.ucuncu)}"))

    def test_yuva_ayari_yoksa_bugunku_davranis(self) -> None:
        self.ayar_ekle("\n[kos]\nparalel = 3\n")
        self.assertIsNone(yuva.makine_yuvasi(self.ayar))
        self.assertEqual(yuva.genislik(self.ayar), 3)
        self.iki_yuvada_yurut()
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.ucuncu)}"))
        self.ayar_ekle("\n[kos.makine.laptop]\nyuva = 0\n")  # geçersiz: yok sayılır
        self.assertIsNone(yuva.makine_yuvasi(self.ayar))


class Yerlestirme(YuvaTaban):
    def test_agir_is_bostaki_dugume_onerilir_bu_makine_hafifi_alir(self) -> None:
        self.dugum_yaz("laptop", kullanici_aktif=True)  # kişi başında
        self.dugum_yaz("masaustu", cpu_yuzde=50)
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith(f"PAKET {self.kod(self.hafif)}"), p)
        self.assertEqual(Harita.yukle(self.ayar).madde(self.agir).kutu, " ")  # ağır iş masaüstüne kaldı
        with koordinator.yerlestirme(self.ayar):
            neden = koordinator.yerlestirme_engeli(self.ayar, Harita.yukle(self.ayar).madde(self.agir))
        self.assertIn("masaustu düğümüne önerildi", neden or "")

    def test_oteki_dugum_cevrim_disiysa_is_burada_alinir(self) -> None:
        self.dugum_yaz("laptop", kullanici_aktif=True)
        self.dugum_yaz("masaustu", 200)  # 120 sn'den eski
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.agir)}"))

    def test_tek_dugumde_yerlestirme_kapali(self) -> None:
        self.dugum_yaz("laptop", kullanici_aktif=True)
        self.assertIsNone(koordinator.dugum_tablosu(self.ayar))
        self.assertTrue(kos.sonraki(self.ayar).startswith(f"PAKET {self.kod(self.agir)}"))

    def test_bu_makinenin_nabzi_eskiyse_yeniden_olculur(self) -> None:
        self.dugum_yaz("laptop", 3600)
        self.dugum_yaz("masaustu")
        tablo = koordinator.dugum_tablosu(self.ayar)
        self.assertIsNotNone(tablo)
        self.assertLess(nabiz.yas(tablo["dugumler"]["laptop"]), 60)  # sahte ölçümle yeniden yazıldı


class KesikDugum(YuvaTaban):
    def sahip(self, kimlik: str, makine: str = "masaustu") -> ekip.Sahiplik:
        return ekip.Sahiplik(id=kimlik.lower(), makine=makine, zaman=_zaman(), dal="", sha="abc")

    def test_nabzi_kesilen_dugum_icin_devral_onerisi(self) -> None:
        h = Harita.yukle(self.ayar)
        sahiplikler = [self.sahip(self.agir), self.sahip(self.hafif, "laptop"), self.sahip(self.ucuncu, "eski-motor")]
        self.dugum_yaz("masaustu", 11 * 60)
        satirlar = koordinator.devral_onerisi(self.ayar, h, sahiplikler)
        self.assertEqual(len(satirlar), 1)
        sorular = kutu.bekleyenler()
        self.assertEqual(len(sorular), 1)
        self.assertEqual(sorular[0]["soru"],
                         f"masaustu düğümünün nabzı 11 dakikadır gelmiyor; {self.kod(self.agir)} işini bu makine devralsın mı?")
        self.assertEqual(sorular[0]["secenekler"], ["Devral", "Bekle"])
        koordinator.devral_onerisi(self.ayar, h, sahiplikler)  # aynı soru bekliyor: yenisi açılmaz
        self.assertEqual(len(kutu.bekleyenler()), 1)
        self.dugum_yaz("masaustu", 5 * 60)  # nabız geldi
        self.assertEqual(koordinator.kesik_dugumler(self.ayar, sahiplikler), [])

    def test_hizli_devral_acikken_devralinir(self) -> None:
        self.ayar_ekle('\n[ekip]\nhizli_devral = "acik"\n')
        self.dugum_yaz("masaustu", 11 * 60)
        with mock.patch.object(ekip, "devral") as devral:
            satirlar = koordinator.devral_onerisi(self.ayar, Harita.yukle(self.ayar), [self.sahip(self.agir)])
        devral.assert_called_once_with(self.ayar.kok, self.agir.lower(), zorla=True)
        self.assertIn("devralındı", satirlar[0])
        self.assertEqual(kutu.bekleyenler(), [])

    def test_kisi_devral_dediyse_devralinir(self) -> None:
        self.dugum_yaz("masaustu", 11 * 60)
        h = Harita.yukle(self.ayar)
        koordinator.devral_onerisi(self.ayar, h, [self.sahip(self.agir)])
        kutu.kapat(kutu.bekleyenler()[0]["kimlik"], "Devral")
        self.dugum_yaz("masaustu", 12 * 60)  # soru metni dakikayla değişse de cevap bulunur
        with mock.patch.object(ekip, "devral") as devral:
            koordinator.devral_onerisi(self.ayar, h, [self.sahip(self.agir)])
        devral.assert_called_once()

    def test_biten_is_icin_oneri_yok(self) -> None:
        islem.bitti(self.ayar, self.agir, "test 1/1")
        self.dugum_yaz("masaustu", 11 * 60)
        self.assertEqual(koordinator.devral_onerisi(self.ayar, Harita.yukle(self.ayar), [self.sahip(self.agir)]), [])


class IsAc(YuvaTaban):
    def komut(self, kimlik: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = cli.main(["--kok", str(self.kok), "is", "ac", kimlik])
        return kod, cikti.getvalue()

    def test_dogru_yol_ve_code_komutu(self) -> None:
        kod_ad = self.kod(self.agir)
        wt = is_agaci.yol(self.kok, kod_ad)
        wt.mkdir(parents=True)
        with mock.patch("subprocess.run") as calistir, mock.patch("subprocess.Popen") as ac:
            self.assertEqual(self.komut(self.agir), (0, f'code "{wt}"\n'))
            self.assertEqual(self.komut(kod_ad)[1], f'code "{wt}"\n')  # kodla da bulunur
        calistir.assert_not_called()
        ac.assert_not_called()

    def test_eski_klasor_ve_yok(self) -> None:
        kod_ad = self.kod(self.hafif)
        kod, cikti = self.komut(self.hafif)
        self.assertNotEqual(kod, 0)
        self.assertIn("iş ağacı yok", cikti)
        eski = self.kok / is_agaci.DIZIN / kod_ad.lower()
        eski.mkdir(parents=True)
        self.assertEqual(is_agaci.ac_komutu(self.kok, kod_ad), f'code "{eski}"')
