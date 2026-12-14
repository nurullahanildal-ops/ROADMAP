"""P27: iş maliyeti kaydı (motor, model, madde, token, süre, TL), `yh maliyet [--gun] [--json]`, günlük bütçe kapısı."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
from datetime import date, datetime, timedelta
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, islem, katman, kos, kutu
from yolharitasi.hata import YhHata

FIYAT = """
[butce.fiyat]
"claude-opus-5-5" = { girdi = 100.0, cikti = 500.0 }
sonnet = { girdi = 20.0, cikti = 100.0 }
"""


def _zaman(gun: date, saat: int = 12) -> str:
    return datetime(gun.year, gun.month, gun.day, saat, 0, 0).astimezone().isoformat(timespec="seconds")


class MaliyetTaban(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = self._gecici / "yh-ev"
        ev.mkdir()
        yama = mock.patch.dict(os.environ, {"YH_EV": str(ev)})
        yama.start()
        self.addCleanup(yama.stop)
        self.bugun = datetime.now().astimezone().date()

    def ayar_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + metin, encoding="utf-8", newline="\n")

    def yaz(self, model: str, madde: str, girdi: int, cikti: int, gun: date | None = None, **kw: object) -> dict:
        k = katman.is_maliyeti_yaz(
            self.ayar, model, madde, girdi, cikti, zaman=_zaman(gun or self.bugun), **kw  # type: ignore[arg-type]
        )
        assert k is not None
        return k


class IsKaydi(MaliyetTaban):
    def test_alanlar_ve_fiyat(self) -> None:
        self.ayar_ekle(FIYAT)
        k = self.yaz("claude-opus-5-5", "x1", 1_000_000, 200_000, sure=12.34)
        self.assertEqual(
            {a: k[a] for a in ("tur", "motor", "model", "madde", "girdi", "cikti", "sure")},
            {"tur": "is", "motor": "claude", "model": "claude-opus-5-5", "madde": "x1", "girdi": 1_000_000,
             "cikti": 200_000, "sure": 12.3},
        )
        self.assertEqual(k["ucret"], 200.0)  # 1 M × 100 + 0,2 M × 500
        # tam ad yoksa adda geçen anahtar
        self.assertEqual(self.yaz("claude-sonnet-5-5", "x2", 500_000, 0)["ucret"], 10.0)
        # bilinmeyen model, yerel motor, opencode
        self.assertEqual(self.yaz("gpt-bilinmez", "x3", 10, 10)["ucret"], "bilinmiyor")
        yerel = self.yaz("qwen-coder", "x4", 9_000_000, 9_000_000, motor="yerel")
        self.assertEqual((yerel["motor"], yerel["ucret"]), ("yerel", 0.0))
        self.assertEqual(katman.motor_bul("opencode/kimi-k2"), "opencode")
        self.assertEqual(katman.motor_bul("lmstudio/qwen"), "yerel")
        self.assertEqual(katman.motor_bul("", "opencode"), "opencode")

    def test_fiyat_ayari_yoksa_bilinmiyor_ve_bozuk_fiyat_kullanilmaz(self) -> None:
        self.assertEqual(self.yaz("claude-opus-5-5", "x", 10, 10)["ucret"], "bilinmiyor")
        self.ayar_ekle('\n[butce.fiyat]\nopus = { girdi = -1, cikti = 5 }\nhaiku = 4\n')
        self.assertEqual(self.yaz("claude-opus-5-5", "x", 10, 10)["ucret"], "bilinmiyor")
        self.assertEqual(self.yaz("claude-haiku-5-5", "x", 1_000_000, 1_000_000)["ucret"], 8.0)

    def test_ayni_deneme_iki_kez_yazilmaz(self) -> None:
        self.assertIsNotNone(katman.is_maliyeti_yaz(self.ayar, "m", "x", 1, 1, anahtar="x:1"))
        self.assertIsNone(katman.is_maliyeti_yaz(self.ayar, "m", "x", 1, 1, anahtar="x:1"))
        self.assertEqual(len([k for k in katman.maliyet_kayitlari(self.ayar) if k.get("tur") == "is"]), 1)

    def test_eski_kayitlar_okunur(self) -> None:
        katman.maliyet_yaz(self.ayar, 720_000, "o1")  # Stop kancasının eski satırı
        yol = katman.onbellek_dizini(self.ayar) / "maliyet.jsonl"
        with yol.open("a", encoding="utf-8") as f:
            f.write("bozuk satır\n[1, 2]\n")
        self.yaz("claude-opus-5-5", "x", 10, 10)
        self.assertEqual(katman.maliyet_ozet(self.ayar)["oturum"], 1)  # iş satırı oturum sayılmaz
        r = katman.maliyet_raporu(self.ayar)
        self.assertEqual((r["eski_kayit"], r["toplam"]["is"]), (1, 1))
        self.assertIn("eski oturum kaydı: 1", katman.maliyet_metni(r))


class Rapor(MaliyetTaban):
    def kayitlar(self) -> None:
        self.ayar_ekle(FIYAT)
        dun = self.bugun - timedelta(days=1)
        self.yaz("claude-opus-5-5", "a", 1_000_000, 0)  # 100 TL
        self.yaz("claude-opus-5-5", "a", 0, 100_000, gun=dun)  # 50 TL (aynı iş, ikinci deneme)
        self.yaz("claude-sonnet-5-5", "b", 1_000_000, 1_000_000)  # 120 TL
        self.yaz("qwen", "c", 5_000_000, 0, motor="yerel")  # 0 TL
        self.yaz("opencode/kimi", "d", 10, 0)  # bilinmiyor
        for i in range(3):
            self.yaz("claude-sonnet-5-5", f"e{i}", 100_000 * (i + 1), 0)  # 2, 4, 6 TL
        self.yaz("claude-opus-5-5", "eski", 9_000_000, 0, gun=self.bugun - timedelta(days=7))  # pencere dışı

    def test_json_dogru_toplar(self) -> None:
        self.kayitlar()
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = cli.main(["--kok", str(self.kok), "maliyet", "--gun", "7", "--json"])
        self.assertEqual(kod, 0)
        r = json.loads(cikti.getvalue())
        self.assertEqual(r["toplam"], {"is": 8, "girdi": 7_600_010, "cikti": 1_100_000, "token": 8_700_010,
                                       "tl": 282.0, "bilinmiyor": 1})
        self.assertEqual(r["son"], self.bugun.isoformat())
        gunler = {g["tarih"]: g for g in r["gunler"]}
        self.assertEqual(len(gunler), 7)
        self.assertEqual(gunler[(self.bugun - timedelta(days=1)).isoformat()]["tl"], 50.0)
        self.assertEqual(gunler[self.bugun.isoformat()]["tl"], 232.0)
        self.assertEqual({m["motor"]: m["tl"] for m in r["motorlar"]}, {"claude": 282.0, "opencode": 0.0, "yerel": 0.0})
        self.assertEqual({m["motor"]: m["bilinmiyor"] for m in r["motorlar"]}["opencode"], 1)
        pahali = r["en_pahali"]
        self.assertEqual([p["madde"] for p in pahali], ["a", "b", "e2", "e1", "e0"])
        self.assertEqual((pahali[0]["tl"], pahali[0]["deneme"]), (150.0, 2))

    def test_gun_penceresi_ve_metin(self) -> None:
        self.kayitlar()
        r = katman.maliyet_raporu(self.ayar, gun=1)
        self.assertEqual((r["toplam"]["is"], r["toplam"]["tl"]), (7, 232.0))
        r8 = katman.maliyet_raporu(self.ayar, gun=8)
        self.assertEqual(r8["toplam"]["tl"], 282.0 + 900.0)
        metin = katman.maliyet_metni(katman.maliyet_raporu(self.ayar))
        self.assertIn("toplam: 8 iş · 8 700 010 token · 282,00 TL (+1 iş fiyatı bilinmiyor)", metin)
        self.assertIn("1. a · claude · 2 deneme", metin)
        with self.assertRaises(YhHata):
            katman.maliyet_raporu(self.ayar, gun=0)

    def test_kayit_yoksa_bos_rapor_ve_bayt_cagrisi_aynen(self) -> None:
        r = katman.maliyet_raporu(self.ayar)
        self.assertEqual(r["toplam"]["is"], 0)
        self.assertIn("bu aralıkta iş kaydı yok", katman.maliyet_metni(r))
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            cli.main(["--kok", str(self.kok), "maliyet", "--bayt", "720000", "--oturum", "o1"])
        self.assertEqual(cikti.getvalue().strip(), "bağlam %60")


class ButceKapisi(MaliyetTaban):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.ayar_ekle(FIYAT)

    def sorular(self) -> list[dict]:
        return [k for k in kutu.oku() if k.get("soru") == katman.BUTCE_SORU]

    def test_ayarsiz_davranis_ayni(self) -> None:
        self.yaz("claude-opus-5-5", "x", 50_000_000, 50_000_000)  # büyük harcama, ama sınır yok
        self.assertIsNone(katman.butce_kapisi(self.ayar))
        self.assertTrue(kos.sonraki(self.ayar).startswith("PAKET "))
        self.assertEqual(self.sorular(), [])

    def test_asimda_yeni_is_yok_ve_gunde_tek_soru(self) -> None:
        self.ayar_ekle("\n[butce]\ngunluk_tl = 100\n")
        self.yaz("claude-opus-5-5", "x", 999_999, 0)  # 99,99 TL: sınırın altı
        self.assertTrue(kos.sonraki(self.ayar, baslat=False).startswith("PAKET "))
        self.yaz("claude-opus-5-5", "x", 1, 0)  # tam 100 TL
        p = kos.sonraki(self.ayar)
        self.assertTrue(p.startswith("DUR bütçe: bugünkü bütçe doldu"), p)
        self.assertNotEqual(self.harita().madde(self.bir).kutu, "/")  # iş başlamadı
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR bütçe"))
        soru = self.sorular()
        self.assertEqual(len(soru), 1)
        self.assertEqual((soru[0]["secenekler"], soru[0]["tur"], soru[0]["serbest"]), (["Devam", "Yarın"], "bitmis_hal", False))
        self.assertIn(soru[0]["kimlik"], p)
        kutu.kapat(soru[0]["kimlik"], "Yarın")
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR bütçe"))
        self.assertEqual(len(self.sorular()), 1)  # cevaplandı ama bugün yeniden sorulmaz

    def test_devam_cevabi_bugunu_acar(self) -> None:
        self.ayar_ekle("\n[butce]\ngunluk_token = 1000\n")
        self.yaz("bilinmez-model", "x", 600, 400)  # ücret bilinmese de token sınırı sayar
        self.assertTrue(kos.sonraki(self.ayar).startswith("DUR bütçe"))
        kutu.kapat(self.sorular()[0]["kimlik"], "Devam")
        self.assertTrue(kos.sonraki(self.ayar).startswith("PAKET "))

    def test_ertesi_gun_yeni_soru(self) -> None:
        self.ayar_ekle("\n[butce]\ngunluk_tl = 10\n")
        dun = self.bugun - timedelta(days=1)
        self.yaz("claude-opus-5-5", "x", 1_000_000, 0, gun=dun)
        self.assertIsNotNone(katman.butce_kapisi(self.ayar, dun.isoformat()))
        kayitlar = kutu.oku()  # soru dün sorulmuş olsun (kapı gerçek kullanımda aşım günü sorar)
        for k in kayitlar:
            k["zaman"] = _zaman(dun, 23)
        kutu._yaz(kayitlar)
        self.assertIsNotNone(katman.butce_kapisi(self.ayar, dun.isoformat()))  # dün: cevap yok, kapalı
        kutu.kapat(self.sorular()[0]["kimlik"], "Devam")  # dünkü soruya bugün "Devam"
        self.assertIsNone(katman.butce_kapisi(self.ayar, dun.isoformat()))  # dünü açar
        self.assertIsNone(katman.butce_kapisi(self.ayar, self.bugun.isoformat()))  # bugün harcama yok
        self.yaz("claude-opus-5-5", "x", 1_000_000, 0)
        self.assertIsNotNone(katman.butce_kapisi(self.ayar))  # dünkü "Devam" bugünü açmaz
        self.assertEqual(len(self.sorular()), 2)

    def harita(self):  # type: ignore[no-untyped-def]
        from yolharitasi.harita import Harita

        return Harita.yukle(self.ayar)


class KosKaydi(MaliyetTaban):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.ayar.harita / "alanlar")
        islem.alan_ac(self.ayar, "BE-KOS", "Yürütücü", "BE")
        self.bir = islem.ekle(self.ayar, "BE-KOS", "Birinci iş", alanlar={"kabul": "çıktı doğru"})
        self.ayar_ekle(FIYAT)

    def test_olculen_deneme_yazilir_olculemeyen_yazilmaz(self) -> None:
        kos.sonraki(self.ayar)
        kos.kaydet(self.ayar, self.bir, "kapanmadı", {"arac": 3, "token": 1_000_000, "cikti": 0, "model": "claude-opus-5-5"})
        isler = [k for k in katman.maliyet_kayitlari(self.ayar) if k.get("tur") == "is"]
        self.assertEqual([(k["motor"], k["model"], k["madde"], k["girdi"], k["ucret"]) for k in isler],
                         [("claude", "claude-opus-5-5", self.bir, 1_000_000, 100.0)])
        kos.kaydet(self.ayar, self.bir, "kapanmadı", {})  # ölçüm yok
        self.assertEqual(len([k for k in katman.maliyet_kayitlari(self.ayar) if k.get("tur") == "is"]), 1)

    def test_ayni_baslangicli_ikinci_kayit_sayilmaz(self) -> None:
        olcum = {"token": 10, "cikti": 5, "model": "claude-opus-5-5", "sure": 3}
        kos._maliyet_kaydet(self.ayar, self.bir, olcum, {}, 1700000000.0)
        kos._maliyet_kaydet(self.ayar, self.bir, olcum, {}, 1700000000.0)
        kos._maliyet_kaydet(self.ayar, self.bir, olcum, {}, 1700000099.0)
        self.assertEqual(len([k for k in katman.maliyet_kayitlari(self.ayar) if k.get("tur") == "is"]), 2)


class KutuTuru(MaliyetTaban):
    def test_tur_istege_bagli(self) -> None:
        a = kutu.ekle("p", self.kok, "Soru A?", ["1", "2"], "1")
        b = kutu.ekle("p", self.kok, "Soru B?", ["1", "2"], "1", tur="bitmis_hal")
        self.assertEqual(a["tur"], "bitmis_hal")  # P23 ile: tur her yeni kayıtta yazılır, boşsa bitmis_hal
        self.assertEqual(kutu.bul(b["kimlik"])["tur"], "bitmis_hal")  # type: ignore[index]
