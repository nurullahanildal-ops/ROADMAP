"""P31: `yh doktor [--json]` — her denetimin iyi / kötü hâli, tek satır öneri, eklenebilir liste, kritikte kanal bildirimi."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import time
from collections import namedtuple
from datetime import datetime
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, islem, kos, olay
from yolharitasi.ekip import BAYAT_SN
from yolharitasi.eko import saglik
from yolharitasi.katman import onbellek_dizini

Disk = namedtuple("Disk", "total used free")
GB = 1024**3


class DoktorTaban(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = self._gecici / "yh-ev"
        ev.mkdir()
        yama = mock.patch.dict(os.environ, {"YH_EV": str(ev)})
        yama.start()
        self.addCleanup(yama.stop)
        self.simdi = time.time()
        self.tum: list[saglik.Bulgu] = []

    def ayar_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + metin, encoding="utf-8", newline="\n")

    def olay(self, ad: str, once_sn: float = 0, **veri: object) -> None:
        z = datetime.fromtimestamp(self.simdi - once_sn).astimezone().isoformat(timespec="seconds")
        olay.yaz(self.ayar.durum_dizini, ad, zaman=z, **veri)

    def bak(self, denetim, durum: str, *parca: str) -> saglik.Bulgu:  # type: ignore[no-untyped-def]
        b = denetim(self.ayar, self.simdi)
        self.assertEqual(b.durum, durum, b)
        for p in parca:
            self.assertIn(p, b.satir())
        self.tum.append(b)
        return b

    def tearDown(self) -> None:
        for b in self.tum:  # her bulgu tek satır; sorunun tek satır önerisi var
            self.assertNotIn("\n", b.satir())
            if b.sorun:
                self.assertTrue(b.oneri and "\n" not in b.oneri, b)
                self.assertIn(" — Öneri: ", b.satir())
        super().tearDown()


class Denetimler(DoktorTaban):
    def test_testler(self) -> None:
        self.bak(saglik.test_denetimi, "yok", "henüz yok")
        self.olay("kos_tam_takim", 3600, sonuc="geçti", test=4391, basarisiz=0)
        self.bak(saglik.test_denetimi, "iyi", "4391 test, 0 başarısız", "1 saat önce")
        self.olay("kos_tam_takim", 8 * 86400, sonuc="geçti", test=10, basarisiz=0)
        self.bak(saglik.test_denetimi, "uyari", "Tam takımı yeniden koş")
        self.olay("kos_tam_takim", 60, sonuc="kaldı", test=10, basarisiz=2)
        self.bak(saglik.test_denetimi, "kritik", "2 başarısız", "Düşen testleri")

    def test_gece_kosusu(self) -> None:
        self.bak(saglik.gece_denetimi, "yok", "henüz yok")
        self.olay("kos_devret", 60, pid=os.getpid())
        self.bak(saglik.gece_denetimi, "iyi", "sürüyor")
        with mock.patch.object(olay, "pid_canli", return_value=False):
            self.bak(saglik.gece_denetimi, "uyari", "yaşamıyor", "yh kos devret")
        self.olay("kos_sur_bitti", 30, neden="DUR hazır madde yok")
        self.bak(saglik.gece_denetimi, "iyi", "hazır madde yok")
        self.olay("kos_sur_bitti", 10, neden="ölü sürücü: pid 5 takılmıştı, kapatıldı")
        self.bak(saglik.gece_denetimi, "uyari", "ölü sürücü", "yh kos durum")

    def test_takili_isler(self) -> None:
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.bak(saglik.takili_denetimi, "iyi", "yürüyen iş yok")
        self.assertTrue(kos.sonraki(self.ayar).startswith("PAKET "))  # [/] oldu, olay yazıldı
        self.bak(saglik.takili_denetimi, "iyi", "1 iş yürüyor, takılı yok")
        self.simdi += BAYAT_SN + 60
        self.bak(saglik.takili_denetimi, "uyari", "1 iş 24 saattir ilerlemiyor", "--zorla")

    def test_disk(self) -> None:
        for bos, durum in ((50, "iyi"), (5, "uyari"), (1, "kritik")):
            with mock.patch("shutil.disk_usage", return_value=Disk(100 * GB, 0, bos * GB)):
                self.bak(saglik.disk_denetimi, durum, f"{bos},0 GB boş")
        with mock.patch("shutil.disk_usage", side_effect=OSError("yok")):
            self.bak(saglik.disk_denetimi, "uyari", "okunamadı")

    def test_olay_gunlugu(self) -> None:
        self.olay("deneme")
        self.bak(saglik.gunluk_denetimi, "iyi", "canlı 0,0 MB")
        with (self.ayar.durum_dizini / olay.GUNLUK).open("a", encoding="utf-8") as f:
            f.write("x" * (saglik.GUNLUK_UYARI_KAT * olay.ARSIV_ESIK + 10) + "\n")
        self.bak(saglik.gunluk_denetimi, "uyari", "yazma iznini")
        (self.ayar.durum_dizini / olay.GUNLUK).write_text("{}\n", encoding="utf-8")
        (self.ayar.durum_dizini / "olay_arsiv").mkdir(exist_ok=True)
        (self.ayar.durum_dizini / "olay_arsiv" / "olaylar.000001.jsonl").write_text("y" * 2048, encoding="utf-8")
        with mock.patch.object(saglik, "GUNLUK_TOPLAM_UYARI", 1024):
            self.bak(saglik.gunluk_denetimi, "uyari", "arşivlerini")

    def test_araclar_henuz_yok_kurulu_calisiyor(self) -> None:
        with mock.patch("shutil.which", return_value=None), mock.patch.object(saglik, "port_acik", return_value=False):
            for d in (saglik.omniroute_denetimi, saglik.opencode_denetimi, saglik.lmstudio_denetimi):
                self.bak(d, "yok", "henüz yok")
        with mock.patch("shutil.which", return_value="C:/x/arac.cmd"), mock.patch.object(saglik, "port_acik", return_value=False):
            self.bak(saglik.omniroute_denetimi, "uyari", "port 20128 kapalı", "omniroute")
            self.bak(saglik.lmstudio_denetimi, "uyari", "port 1234 kapalı", "lms server start")
            self.bak(saglik.opencode_denetimi, "iyi", "kurulu")
        with mock.patch("shutil.which", return_value=None), mock.patch.object(saglik, "port_acik", return_value=True):
            self.bak(saglik.omniroute_denetimi, "iyi", "çalışıyor (port 20128)")
            self.bak(saglik.lmstudio_denetimi, "iyi", "çalışıyor (port 1234)")

    def test_port_acik_gercek_soket(self) -> None:
        import socket

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            s.listen()
            port = s.getsockname()[1]
            self.assertTrue(saglik.port_acik(port))
        self.assertFalse(saglik.port_acik(port))

    def yedek_kur(self, once_sn: float) -> Path:
        hedef = self._gecici / "hedef"
        klasor = hedef / "proje"
        klasor.mkdir(parents=True, exist_ok=True)
        z = datetime.fromtimestamp(self.simdi - once_sn).strftime("%Y%m%d-%H%M%S")
        (klasor / f"yh-yedek-proje-{z}.zip").write_bytes(b"PK")
        return hedef

    def deneme_yaz(self, sonuc: str, once_sn: float, neden: str = "") -> None:
        z = datetime.fromtimestamp(self.simdi - once_sn).astimezone().isoformat(timespec="seconds")
        yol = onbellek_dizini(self.ayar) / "yedek_deneme.json"
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps({"zaman": z, "sonuc": sonuc, "neden": neden}), encoding="utf-8")

    def test_yedek(self) -> None:
        self.bak(saglik.yedek_denetimi, "yok", "henüz yok")
        hedef = self._gecici / "hedef"
        self.ayar_ekle(f"\n[yedek]\nhedefler = [{json.dumps(str(hedef))}]\n")
        self.bak(saglik.yedek_denetimi, "kritik", "yedek yok", "yedek.py al")
        self.yedek_kur(3 * 3600)
        self.bak(saglik.yedek_denetimi, "uyari", "son yedek 3 saat önce · deneme henüz yok", "yedek.py dene")
        self.deneme_yaz("gecti", 3600)
        self.bak(saglik.yedek_denetimi, "iyi", "deneme gecti")
        self.deneme_yaz("kaldi", 60, "sha256 tutmadı: a.md")
        self.bak(saglik.yedek_denetimi, "kritik", "sha256 tutmadı", "yeni yedek al")

    def test_yedek_yasi(self) -> None:
        hedef = self.yedek_kur(3 * 86400)
        self.ayar_ekle(f"\n[yedek]\nhedefler = [{json.dumps(str(hedef))}]\n")
        self.deneme_yaz("gecti", 3600)
        self.bak(saglik.yedek_denetimi, "uyari", "3 gün önce", "zamanlanmış görev")
        shutil.rmtree(hedef)
        hedef = self.yedek_kur(8 * 86400)
        self.bak(saglik.yedek_denetimi, "kritik", "8 gün önce", "hemen")


def _iyi(ayar, saat):  # type: ignore[no-untyped-def]
    return saglik.Bulgu("iyi denetim", saglik.IYI, "tamam")


def _yok(ayar, saat):  # type: ignore[no-untyped-def]
    return saglik.Bulgu("araç", saglik.YOK, saglik.HENUZ_YOK)


def _kritik(ayar, saat):  # type: ignore[no-untyped-def]
    return saglik.Bulgu("disk", saglik.KRITIK, "0,5 GB boş", "Yer aç.")


def _coken(ayar, saat):  # type: ignore[no-untyped-def]
    raise RuntimeError("patladı")


class Doktor(DoktorTaban):
    def test_sorunsuzsa_her_sey_yolunda(self) -> None:
        b = saglik.doktor(self.ayar, denetimler=[_iyi, _yok])
        metin = saglik.doktor_metni(b)
        self.assertEqual(metin.splitlines()[0], "Her şey yolunda")
        self.assertIn("· araç: henüz yok", metin)
        self.assertEqual(saglik.doktor_json(b)["ozet"], "Her şey yolunda")

    def test_coken_denetim_raporu_dusurmez_ve_liste_eklenebilir(self) -> None:
        with mock.patch.object(saglik, "DENETIMLER", [_iyi, _coken]):
            b = saglik.doktor(self.ayar)
        self.assertEqual([x.durum for x in b], ["iyi", "uyari"])
        self.assertIn("denetlenemedi (RuntimeError: patladı)", b[1].satir())
        self.assertIn(saglik.yedek_denetimi, saglik.DENETIMLER)
        self.assertEqual(len(saglik.DENETIMLER), 9)

    def test_gercek_denetimler_kosar(self) -> None:
        b = saglik.doktor(self.ayar)
        self.assertEqual(
            [x.ad for x in b],
            ["testler", "gece koşusu", "takılı işler", "disk", "olay günlüğü", "OmniRoute", "OpenCode", "LM Studio", "yedek"],
        )
        for x in b:
            self.assertNotIn("\n", x.satir())

    def test_kritikte_kanal_bildirimi_gunde_bir(self) -> None:
        b = saglik.doktor(self.ayar, denetimler=[_iyi, _kritik])
        with mock.patch("yolharitasi.kanal.gonder", return_value=True) as gonder:
            self.assertTrue(saglik.kritik_bildir(self.ayar, b, self.simdi))
            self.assertFalse(saglik.kritik_bildir(self.ayar, b, self.simdi))  # aynı gün aynı küme
            self.assertTrue(saglik.kritik_bildir(self.ayar, b, self.simdi + 86400))  # ertesi gün
        self.assertEqual(gonder.call_count, 2)
        kayit = gonder.call_args.args[1]
        self.assertEqual(kayit["tur"], "doktor")
        self.assertIn("1 kritik sorun · ✗ disk: 0,5 GB boş — Öneri: Yer aç.", kayit["soru"])
        with mock.patch("yolharitasi.kanal.gonder") as gonder:
            self.assertFalse(saglik.kritik_bildir(self.ayar, saglik.doktor(self.ayar, denetimler=[_iyi]), self.simdi))
        gonder.assert_not_called()

    def test_gonderilemezse_sonra_yeniden_dener(self) -> None:
        b = saglik.doktor(self.ayar, denetimler=[_kritik])
        with mock.patch("yolharitasi.kanal.gonder", return_value=False) as gonder:
            self.assertFalse(saglik.kritik_bildir(self.ayar, b, self.simdi))
            self.assertFalse(saglik.kritik_bildir(self.ayar, b, self.simdi))
        self.assertEqual(gonder.call_count, 2)

    def komut(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "doktor", *arg])
        return kod, cikti.getvalue()

    def test_komut_json_ve_cikis_kodu(self) -> None:
        with mock.patch.object(saglik, "DENETIMLER", [_iyi, _yok]):
            kod, cikti = self.komut("--json")
        veri = json.loads(cikti)
        self.assertEqual((kod, veri["durum"], veri["ozet"], veri["bildirim"]), (0, "iyi", "Her şey yolunda", False))
        self.assertEqual([d["durum"] for d in veri["denetimler"]], ["iyi", "yok"])
        gonder = mock.patch("yolharitasi.kanal.gonder", return_value=True)
        with mock.patch.object(saglik, "DENETIMLER", [_iyi, _kritik]), gonder as g:
            kod, cikti = self.komut()
        self.assertEqual(kod, 1)
        self.assertTrue(cikti.startswith("1 sorun (1 kritik)\n  ✗ disk: 0,5 GB boş — Öneri: Yer aç."), cikti)
        self.assertIn("kritik sorun kanala bildirildi", cikti)
        g.assert_called_once()
        with mock.patch.object(saglik, "DENETIMLER", [_kritik]), mock.patch("yolharitasi.kanal.gonder") as g:
            kod, _ = self.komut("--bildirimsiz")
        g.assert_not_called()

