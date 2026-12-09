"""Canlı operasyon paneli (iki bilgisayar): model `operasyon.model` ve kontrol `operasyon.kontrol`.

Senaryolar: iki makine ayrı görünür; eşin verisi eskiyse aktif sayılmaz; test yalnız gerçekten çalışırken "çalışıyor";
durdurma doğrulanmadan "durdu" yazılmaz; makine kontrolü öteki makineye dokunmaz; aynı anda tek kontrol; eski durumla
işlem yapılmaz; eşe kontrol isteği nabızla döner; kısmi test sınaması tam takım gibi gösterilmez.
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_ekip_kos import EkipKurulum, git
from yolharitasi import duraklat, ekip_uzak, islem, kos, olay, operasyon

SIMDI = 1_800_000_000.0


def iso(sn: float) -> str:
    return datetime.fromtimestamp(sn).astimezone().isoformat(timespec="seconds")


def canli_yaz(ayar: Any, v: dict[str, Any]) -> None:
    kos.canli_yolu(ayar).parent.mkdir(parents=True, exist_ok=True)
    kos.canli_yolu(ayar).write_text(json.dumps(v), encoding="utf-8")


def yuva(k: int, kod: str, **ek: Any) -> dict[str, Any]:
    return {"yuva": k, "id": kod.lower(), "kod": kod, "model": "sonnet", "efor": "medium", "yer": "sürücü",
            "baslangic": SIMDI - 300, "adim": 4, "arac": "Read", "ayrinti": "a.py", "arac_zaman": SIMDI - 20,
            "arac_bitti": SIMDI - 19, **ek}


def es_onbellegi(ayar: Any, esler: dict[str, dict[str, Any]], saat: float = SIMDI) -> None:
    yol = ayar.durum_dizini / ekip_uzak.ESLER
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps({"saat": saat, "esler": esler}), encoding="utf-8")


def op_ozeti(ajanlar: list[dict[str, Any]], **ek: Any) -> dict[str, Any]:
    return {"surum": 1, "durum": "calisiyor", "bekliyor": "", "surucu": {"var": True, "kip": "gece"}, "asama": None,
            "dur_istegi": False, "duraklatilan": [], "ajanlar": ajanlar, "tam_test": {"calisiyor": False},
            "testler": None, "vekil": {"acik": True, "etkin": True}, "dal": "yh/laptop/x", "sha": "abc1234",
            "kosu": {"biten": ["mot-x-1"]}, "son_cikis": None, "kontrol_son": None, "olaylar": [], **ek}


class TestDurumuTesti(KasaTesti):
    def test_bitmis_arac_test_sayilmaz(self) -> None:
        self.assertFalse(operasyon.test_durumu("Bash", "py -m unittest tests.test_a", SIMDI - 30, SIMDI - 5, SIMDI)["calisiyor"])

    def test_suren_test_adi_ve_komutu(self) -> None:
        t = operasyon.test_durumu("Bash", "py -3.12 -m unittest tests.test_kos tests.test_ekip_al", SIMDI - 30, 0, SIMDI)
        self.assertTrue(t["calisiyor"])
        self.assertEqual((t["tur"], t["ad"]), ("test", "test_ekip_al, test_kos"))
        self.assertIn("unittest", t["komut"])
        self.assertFalse(t["uzun"])

    def test_denetim_ve_okuma_ayri(self) -> None:
        self.assertEqual(operasyon.test_durumu("Bash", "uvx ruff check .", SIMDI - 3, 0, SIMDI)["tur"], "denetim")
        self.assertFalse(operasyon.test_durumu("Read", "tests/test_a.py", SIMDI - 3, 0, SIMDI)["calisiyor"])

    def test_sonucu_gelmeyen_uzun_test_isaretlenir(self) -> None:
        self.assertTrue(operasyon.test_durumu("Bash", "pytest", SIMDI - 900, 0, SIMDI)["uzun"])


class YerelTesti(KasaTesti):
    def yerel(self, canli: bool = True) -> dict[str, Any]:
        return operasyon.yerel(self.ayar, lambda: SIMDI, lambda p: canli and p == 77, olcum=False, git=False)

    def test_iki_ajan_yalniz_biri_test(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77, "kip": "gece"}, "guncelleme": SIMDI, "yuvalar": {
            "1": yuva(1, "MOT-A-1"),
            "2": yuva(2, "MOT-A-2", arac="Bash", ayrinti="py -m unittest tests.test_a", arac_zaman=SIMDI - 40, arac_bitti=0),
        }})
        y = self.yerel()
        self.assertEqual(y["durum"], "calisiyor")
        self.assertEqual([a["kod"] for a in y["ajanlar"]], ["MOT-A-1", "MOT-A-2"])
        self.assertEqual([a["test"]["calisiyor"] for a in y["ajanlar"]], [False, True])

    def test_olu_surucunun_ajani_aktif_gorunmez(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, "MOT-A-1")}})
        y = self.yerel(canli=False)
        self.assertEqual((y["durum"], y["ajanlar"], y["surucu"]["var"]), ("durdu", [], False))

    def test_durdurma_dogrulanmadan_durdu_yazilmaz(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, "MOT-A-1")}})
        kos.dur_iste(self.ayar, kisi=True)
        self.assertEqual(self.yerel()["durum"], "durduruluyor")
        self.assertEqual(self.yerel(canli=False)["durum"], "durdu")

    def test_duraklatma_once_suruyor_sonra_duraklatildi(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, "MOT-A-1")}})
        p = duraklat.isaret_yolu(self.ayar, "mot-a-1")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"id": "mot-a-1", "kod": "MOT-A-1"}), encoding="utf-8")
        y = self.yerel()
        self.assertEqual((y["durum"], y["ajanlar"][0]["durum"]), ("duraklatiliyor", "duraklatiliyor"))
        self.assertEqual(self.yerel(canli=False)["durum"], "duraklatildi")

    def test_sessiz_ajan_sorun(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {
            "1": yuva(1, "MOT-A-1", arac_zaman=SIMDI - 2000, arac_bitti=SIMDI - 1999, baslangic=SIMDI - 3000)}})
        y = self.yerel()
        self.assertEqual((y["durum"], y["ajanlar"][0]["durum"]), ("sorun", "sessiz"))

    def test_son_testler_ve_kismi_kapsam(self) -> None:
        d = self.ayar.durum_dizini
        olay.yaz(d, "kos_tam_takim", sonuc="geçti", sha="aaaa111", sure=500, test=3800, basarisiz=0)
        olay.yaz(d, "kos_tam_takim", sonuc="kırık", sha="bbbb222", sure=500, test=3800, basarisiz=2, dusen=["x"])
        olay.yaz(d, "ekip_oto_al_red", dal="yh/laptop/x", neden="ekip al: test KIRIK · 160 test, 1 başarısız")
        ayar = self.ayar
        ayar.ham.setdefault("ekip", {}).update(sina="etkilenen", her_zaman=["tests/test_bekci.py"])
        t = operasyon._son_testler(ayar, olay.oku(d))
        self.assertEqual((t["tam"]["sonuc"], t["gecen_sha"]), ("kırık", "aaaa111"))
        self.assertEqual(t["dal"]["sonuc"], "geçmedi")
        self.assertEqual(t["dal"]["kapsam"], "kısmi: etkilenen testler + 1 bekçi")

    def test_vekil_acik_ama_islem_yok(self) -> None:
        v = self.yerel()["vekil"]
        self.assertFalse(v["etkin"])
        self.assertIn("yh vekil ac", v["neden"])
        self.assertIsNone(v["son"])


class EsGorunumTesti(KasaTesti):
    def test_eski_nabiz_cevrimdisi_son_bilinen(self) -> None:
        e = operasyon.es({"makine": "laptop", "zaman": iso(SIMDI - 3600), "acik": False, "kosu": True,
                          "op": op_ozeti([{"kod": "MOT-X-1", "durum": "calisiyor"}])}, SIMDI, SIMDI)
        self.assertEqual((e["durum"], e["son_bilinen_durum"]), ("cevrimdisi", "calisiyor"))
        self.assertEqual(e["yas_sn"], 3600)
        g = operasyon.genel([e], {"calisan": [], "test": [], "sirada_toplam": 0, "basarisiz": []})
        self.assertEqual((g["ajan"], g["cevrimici"], g["eski"]), (0, 0, ["laptop"]))

    def test_eski_motor_ayrinti_uydurmaz(self) -> None:
        e = operasyon.es({"makine": "laptop", "zaman": iso(SIMDI - 60), "acik": True, "kosu": True, "madde": "MOT-X-1",
                          "adim": 3}, SIMDI, SIMDI)
        self.assertFalse(e["ayrinti"])
        self.assertEqual(e["ajanlar"][0]["kod"], "MOT-X-1")
        self.assertIsNone(e["ajanlar"][0]["test"]["calisiyor"])
        self.assertIsNone(e["vekil"])

    def test_bir_makinenin_sorunu_otekini_bozmaz(self) -> None:
        a = {"makine": "ana", "bu": True, "acik": True, "durum": "sorun", "ajanlar": [{"kod": "A"}]}
        eb = {"makine": "laptop", "zaman": iso(SIMDI - 30), "acik": True, "op": op_ozeti([{"kod": "B"}])}
        b = operasyon.es(eb, SIMDI, SIMDI)
        g = operasyon.genel([a, b], {"calisan": [], "test": [], "sirada_toplam": 0, "basarisiz": []})
        self.assertEqual((g["durum"], b["durum"], g["ajan"]), ("sorun", "calisiyor", 2))


class ModelTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        islem.alan_ac(self.ayar, "BE-OP", "Operasyon", "BE")
        self.k1 = islem.ekle(self.ayar, "BE-OP", "Bir")
        self.k2 = islem.ekle(self.ayar, "BE-OP", "İki")
        h = __import__("yolharitasi.harita", fromlist=["Harita"]).Harita.yukle(self.ayar)
        self.kod1, self.kod2 = h.madde(self.k1).kod, h.madde(self.k2).kod

    def model(self) -> dict[str, Any]:
        with mock.patch("yolharitasi.haritaveri.olcum_al", return_value=None):
            return operasyon.model(self.ayar, lambda: SIMDI, lambda p: p == 77)

    def test_iki_makine_ayri_ve_kod_haritadan(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, self.kod1.upper())}})
        test = {"calisiyor": True, "ad": "test_x", "baslangic": SIMDI - 10}
        ajan = {"kod": self.kod2.lower(), "durum": "calisiyor", "dal": "yh/laptop/x", "test": test}
        es_onbellegi(self.ayar, {"laptop": {"makine": "laptop", "zaman": iso(SIMDI - 90), "kosu": True, "op": op_ozeti([ajan])}})
        m = self.model()
        ana, lap = m["makineler"]
        self.assertEqual((ana["makine"], lap["makine"]), (ekip_adi(self.ayar), "laptop"))
        self.assertEqual([a["kod"] for a in ana["ajanlar"]], [self.kod1])
        self.assertEqual([a["kod"] for a in lap["ajanlar"]], [self.kod2])  # küçük harf nabız kimliği koda döner
        self.assertTrue(lap["acik"])
        self.assertEqual(m["genel"]["test"], 1)
        self.assertEqual({c["makine"] for c in m["kuyruk"]["calisan"]}, {ana["makine"], "laptop"})
        self.assertEqual(m["kuyruk"]["test"][0]["makine"], "laptop")

    def test_ayni_is_iki_makinede_cakisma(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, self.kod1)}})
        es_onbellegi(self.ayar, {"laptop": {"makine": "laptop", "zaman": iso(SIMDI - 30), "kosu": True,
                                            "op": op_ozeti([{"kod": self.kod1, "durum": "calisiyor"}])}})
        c = self.model()["kuyruk"]["calisan"]
        self.assertEqual(len(c), 1, "aynı iş iki satır olmaz")
        self.assertEqual(sorted(c[0]["cakisma"]), sorted([ekip_adi(self.ayar), "laptop"]))

    def test_uzak_yuva_ese_gider(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, self.kod1, makine="laptop")}})
        m = self.model()
        self.assertEqual(m["makineler"][0]["ajanlar"], [])
        self.assertEqual([a["kod"] for a in m["makineler"][1]["ajanlar"]], [self.kod1])


def ekip_adi(ayar: Any) -> str:
    from yolharitasi import ekip

    return ekip.makine_adi(ayar.kok)


class KontrolTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        canli_yaz(self.ayar, {"surucu": {"pid": 77}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, "MOT-A-1")}})
        es_onbellegi(self.ayar, {"laptop": {"makine": "laptop", "zaman": iso(time.time() - 30), "kosu": True,
                                            "op": op_ozeti([{"kod": "MOT-B-1", "durum": "calisiyor"}])}}, time.time())
        self.giden: list[tuple[str, str]] = []

    def kontrol(self, eylem: str, kapsam: str, gordugu: str = "", canli: bool = True) -> dict[str, Any]:
        def gonder(kok: Path, hedef: str, ey: str) -> tuple[bool, str]:
            self.giden.append((hedef, ey))
            return True, f"{hedef}: {ey} gönderildi"

        with mock.patch("yolharitasi.duraklat.duraklat", side_effect=lambda a, k: f"duraklatıldı: {k}") as d:
            self.dkl = d
            return operasyon.kontrol(self.ayar, eylem, kapsam, gordugu, yasiyor=lambda p: canli and p == 77,
                                     baslat=lambda a: "DEVREDİLDİ pid 5", gonder=gonder)

    def test_makine_duraklatma_otekine_dokunmaz(self) -> None:
        r = self.kontrol("duraklat", ekip_adi(self.ayar))
        self.assertTrue(r["ok"], r)
        self.dkl.assert_called_once()
        self.assertEqual(self.giden, [])

    def test_es_duraklatma_yalniz_ese_gider(self) -> None:
        r = self.kontrol("duraklat", "laptop")
        self.assertTrue(r["ok"], r)
        self.assertEqual(self.giden, [("laptop", "duraklat")])
        self.dkl.assert_not_called()
        self.assertEqual(json.loads((self.ayar.durum_dizini / operasyon.GIDEN).read_text("utf-8"))["laptop"]["eylem"], "duraklat")

    def test_hepsi_iki_makineye(self) -> None:
        r = self.kontrol("dur", "hepsi")
        self.assertEqual([s["makine"] for s in r["sonuclar"]], [ekip_adi(self.ayar), "laptop"])
        self.assertTrue(kos.dur_isareti(self.ayar).is_file())
        self.assertEqual(self.giden, [("laptop", "dur")])

    def test_eski_durumla_islem_yapilmaz(self) -> None:
        r = self.kontrol("dur", ekip_adi(self.ayar), gordugu="durdu")
        self.assertFalse(r["ok"])
        self.assertTrue(r["eski"])
        self.assertFalse(kos.dur_isareti(self.ayar).is_file())

    def test_duran_kosu_yeniden_durdurulmaz(self) -> None:
        r = self.kontrol("dur", ekip_adi(self.ayar), canli=False)
        self.assertFalse(r["ok"])
        self.assertIn("zaten durmuş", r["metin"])
        self.assertFalse(kos.dur_isareti(self.ayar).is_file())

    def test_ayni_anda_tek_kontrol(self) -> None:
        with olay.Kilit(self.ayar.durum_dizini, ad=operasyon.KONTROL_KILIT):
            r = self.kontrol("dur", ekip_adi(self.ayar))
        self.assertFalse(r["ok"])
        self.assertIn("başka bir kontrol", r["metin"])
        self.assertFalse(kos.dur_isareti(self.ayar).is_file())

    def test_ikinci_durdurma_yinelenmez(self) -> None:
        self.assertTrue(self.kontrol("dur", ekip_adi(self.ayar))["ok"])
        r = self.kontrol("dur", ekip_adi(self.ayar))
        self.assertFalse(r["ok"])
        self.assertIn("zaten", r["metin"])

    def test_ayrintisiz_ese_uzak_durdurma_gitmez(self) -> None:
        es_onbellegi(self.ayar, {"laptop": {"makine": "laptop", "zaman": iso(time.time() - 30), "kosu": True, "madde": "X"}},
                     time.time())
        r = self.kontrol("dur", "laptop")
        self.assertFalse(r["ok"])
        self.assertIn("uzaktan kontrolü tanımıyor", r["metin"])
        self.assertEqual(self.giden, [])

    def test_kontrol_olaya_yazilir(self) -> None:
        self.kontrol("dur", ekip_adi(self.ayar))
        self.assertEqual(olay.oku(self.ayar.durum_dizini)[-1]["olay"], "op_kontrol")


class EkipKontrolTesti(EkipKurulum):
    """Gerçek git: kontrol isteği `refs/yh/kontrol/<makine>`; laptop `ekip dinle` ile uygular, sonucu nabızla döner."""

    def test_uzak_durdurma_uygulanir_nabizla_doner(self) -> None:
        canli_yaz(self.lap, {"surucu": {"pid": 4242, "kip": "gece"}, "guncelleme": time.time(),
                             "yuvalar": {"1": yuva(1, "MOT-L-1", baslangic=time.time() - 60, arac_zaman=time.time() - 5,
                                                   arac_bitti=time.time() - 4)}})
        olay.yaz(self.lap.durum_dizini, "kos_devret", pid=4242, kip="gece")
        with mock.patch("yolharitasi.kos.yasiyor", side_effect=lambda p: p == 4242):
            ekip_uzak.dinle(self.lap, canli=lambda p: p == 4242)  # ilk nabız: op ayrıntısıyla
        ekip_uzak.dinle(self.ayar, canli=lambda p: False)
        es = ekip_uzak.esler(self.kok)["laptop"]
        self.assertEqual(es["op"]["ajanlar"][0]["kod"], "MOT-L-1")
        tamam, metin = ekip_uzak.kontrol_gonder(self.kok, "laptop", "dur")
        self.assertTrue(tamam, metin)
        self.assertFalse(ekip_uzak.kontrol_gonder(self.kok, "laptop", "dur")[0], "bekleyen istek varken ikincisi gitmez")
        with mock.patch("yolharitasi.kos.yasiyor", side_effect=lambda p: p == 4242):
            satir = ekip_uzak.dinle(self.lap, canli=lambda p: p == 4242)
        self.assertIn("kontrol (ana): dur", satir)
        self.assertTrue(kos.dur_isareti(self.lap).is_file())
        self.assertNotIn("refs/yh/kontrol/laptop", git(self.uzak, "for-each-ref", "--format=%(refname)"))
        self.assertFalse(kos.dur_isareti(self.ayar).is_file(), "ana etkilenmez")
        ekip_uzak.dinle(self.ayar, canli=lambda p: False)
        op = ekip_uzak.esler(self.kok)["laptop"]["op"]
        self.assertEqual(op["kontrol_son"]["eylem"], "dur")
        self.assertTrue(op["dur_istegi"])
        self.assertEqual(op["durum"], "durduruluyor")

    def test_eski_motor_kontrol_refini_baslatma_sanmaz(self) -> None:
        ekip_uzak.kontrol_gonder(self.kok, "laptop", "dur")
        cagri: list[str] = []
        ekip_uzak.dinle(self.lap, baslat=lambda a, k: cagri.append(k) or "", canli=lambda p: False, bekci=lambda a: "")
        self.assertEqual(cagri, [], "dur isteği koşu başlatmaz")

    def test_es_baglanti_degisimi_olaya_yazilir(self) -> None:
        ekip_uzak.dinle(self.lap, canli=lambda p: False)
        ekip_uzak.dinle(self.ayar, canli=lambda p: False)
        ileri = time.time() + 3600
        ekip_uzak.dinle(self.ayar, canli=lambda p: False, saat=lambda: ileri)
        o = [x for x in olay.oku(self.ayar.durum_dizini) if x.get("olay") == "ekip_es_degisti"]
        self.assertEqual([(x["makine"], x["acik"]) for x in o], [("laptop", False)])
