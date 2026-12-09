"""Canlı koşu "Kontrol et" (`ajan_denetle`, panel eylemi `denetle`): sessiz ajan durmuş mu, takılmış mı, sessizce mi
çalışıyor; aksiyon bulguya göre (durmuş: yuva boşalır; takılmış: yalnız işçi kapanır; çalışıyor / bekliyor: dokunulmaz)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from tests.test_operasyon import SIMDI, canli_yaz, es_onbellegi, iso, op_ozeti, yuva
from yolharitasi import ajan_denetle, ekip, kos, olay, operasyon

SURUCU, ISCI = 77, 500


class Sahte:
    """Süreç listesi ve CPU sayacı: `cpu` her okumada `artis` kadar ilerler (iş yapan süreç)."""

    def __init__(self, liste: list[tuple[int, int, str]], artis: dict[int, float] | None = None) -> None:
        self.liste, self.artis, self.sayac = liste, artis or {}, {p: 10.0 for p, _, _ in liste}
        self.olen: list[int] = []

    def cpu(self, pid: int) -> float | None:
        if pid not in self.sayac:
            return None
        self.sayac[pid] += self.artis.get(pid, 0.0)
        return self.sayac[pid]


def ajan(**ek: Any) -> dict[str, Any]:
    return {"kod": "MOT-A-1", "yuva": 1, "pid": ISCI, "durum": "sessiz", "sessiz_sn": 900, "makine": "", **ek}


def yerel(*ajanlar: dict[str, Any], surucu: bool = True) -> dict[str, Any]:
    return {"surucu": {"var": surucu, "pid": SURUCU if surucu else 0}, "ajanlar": list(ajanlar)}


class AgacTesti(KasaTesti):
    def test_torunlar_ve_kok_yoksa_bos(self) -> None:
        liste = [(1, 0, "a"), (2, 1, "b"), (3, 2, "c"), (4, 9, "d")]
        self.assertEqual([s[0] for s in ajan_denetle.agac(liste, 1)], [1, 2, 3])
        self.assertEqual(ajan_denetle.agac(liste, 42), [])

    def test_gercek_surec_listesi_bu_sureci_icerir(self) -> None:
        import os

        self.assertTrue(any(p == os.getpid() for p, _, _ in ajan_denetle.surecler()))
        self.assertIsNotNone(ajan_denetle.cpu_sn(os.getpid()))


class DenetleTesti(KasaTesti):
    def denetle(self, y: dict[str, Any], s: Sahte, yasiyor: bool = True) -> list[dict[str, str]]:
        return ajan_denetle.denetle(self.ayar, y, liste=lambda: s.liste, cpu=s.cpu, bekle=lambda _: None,
                                    oldur=s.olen.append, yasiyor=lambda p: yasiyor)

    def test_surucu_yoksa_durmus(self) -> None:
        r = self.denetle(yerel(surucu=False), Sahte([]))
        self.assertEqual(r[0]["karar"], "durmus")
        self.assertIn("Başlat", r[0]["eylem"])

    def test_saglikli_ajana_dokunulmaz(self) -> None:
        s = Sahte([(SURUCU, 1, "python.exe"), (ISCI, SURUCU, "claude.exe")])
        r = self.denetle(yerel(ajan(durum="calisiyor", sessiz_sn=10)), s)
        self.assertEqual(r[0]["karar"], "saglikli")
        self.assertEqual(s.olen, [])

    def test_uzun_test_calisiyor_dokunulmaz(self) -> None:
        s = Sahte([(SURUCU, 1, "python.exe"), (ISCI, SURUCU, "claude.exe"), (600, ISCI, "bash.exe"), (601, 600, "python.exe")],
                  artis={601: 1.5})
        r = self.denetle(yerel(ajan(sessiz_sn=5000)), s)
        self.assertEqual(r[0]["karar"], "calisiyor", r)
        self.assertIn("uzun komut / test", r[0]["metin"])
        self.assertIn("python.exe", r[0]["metin"])
        self.assertEqual(s.olen, [])

    def test_bosta_kisa_sessizlik_bekler(self) -> None:
        s = Sahte([(SURUCU, 1, "python.exe"), (ISCI, SURUCU, "claude.exe")])
        r = self.denetle(yerel(ajan(sessiz_sn=700)), s)
        self.assertEqual(r[0]["karar"], "bekliyor", r)
        self.assertIn("daha sessiz kalırsa", r[0]["eylem"])
        self.assertEqual(s.olen, [])

    def test_bosta_uzun_sessizlik_isci_kapanir(self) -> None:
        s = Sahte([(SURUCU, 1, "python.exe"), (ISCI, SURUCU, "claude.exe"), (601, ISCI, "python.exe")])
        r = self.denetle(yerel(ajan(sessiz_sn=ajan_denetle.TAKILI_SN + 60)), s)
        self.assertEqual(r[0]["karar"], "takildi", r)
        self.assertEqual(s.olen, [ISCI], "yalnız işçi kapanır, sürücüye dokunulmaz")
        son = olay.oku(self.ayar.durum_dizini)[-1]
        self.assertEqual((son["olay"], son["karar"], son["id"]), ("op_denetle", "takildi", "mot-a-1"))

    def test_esik_ayardan(self) -> None:
        from types import SimpleNamespace

        self.assertEqual(ajan_denetle.takili_sn(SimpleNamespace(ham={"kos": {"takili_sn": 300}})), 300)  # type: ignore[arg-type]
        self.assertEqual(ajan_denetle.takili_sn(SimpleNamespace(ham={"kos": {"takili_sn": "x"}})), ajan_denetle.TAKILI_SN)  # type: ignore[arg-type]
        s = Sahte([(SURUCU, 1, "python.exe"), (ISCI, SURUCU, "claude.exe")])
        with mock.patch.object(ajan_denetle, "takili_sn", return_value=300):
            self.assertEqual(self.denetle(yerel(ajan(sessiz_sn=400)), s)[0]["karar"], "takildi")

    def test_yeni_dogan_alt_surec_is_sayilir(self) -> None:
        s = Sahte([(SURUCU, 1, "python.exe"), (ISCI, SURUCU, "claude.exe")])
        ilk = list(s.liste)
        sira = iter([ilk, [*ilk, (700, ISCI, "git.exe")]])
        s.sayac[700] = 0.5
        r = ajan_denetle.denetle(self.ayar, yerel(ajan(sessiz_sn=5000)), liste=lambda: next(sira), cpu=s.cpu,
                                 bekle=lambda _: None, oldur=s.olen.append, yasiyor=lambda p: True)
        self.assertEqual(r[0]["karar"], "calisiyor", r)
        self.assertEqual(s.olen, [])

    def test_olu_isci_yuva_bosalir_madde_kuyruga(self) -> None:
        canli_yaz(self.ayar, {"surucu": {"pid": SURUCU}, "guncelleme": SIMDI, "yuvalar": {"1": yuva(1, "MOT-A-1", pid=ISCI)}})
        with mock.patch("yolharitasi.denetci._kuyruga_al", return_value=True) as kuyruk:
            r = self.denetle(yerel(ajan(durum="surec_yok")), Sahte([]), yasiyor=False)
        self.assertEqual(r[0]["karar"], "durmus", r)
        self.assertIn("kuyruğa döndü", r[0]["eylem"])
        kuyruk.assert_called_once_with(self.ayar, "MOT-A-1")
        self.assertNotIn("yuvalar", kos.canli_oku(self.ayar))
        self.assertIn("saglik_temizlendi", [o["olay"] for o in olay.oku(self.ayar.durum_dizini)])

    def test_tek_madde_kipi_yalniz_claude_cocugu_kapanir(self) -> None:
        s = Sahte([(SURUCU, 1, "python.exe"), (ISCI, SURUCU, "claude.exe"), (900, SURUCU, "python.exe")], artis={900: 3.0})
        r = self.denetle(yerel(ajan(pid=0, yuva=0, sessiz_sn=ajan_denetle.TAKILI_SN + 1)), s)
        self.assertEqual(r[0]["karar"], "takildi", "sürücünün arka plan testi işçinin CPU'su sayılmaz")
        self.assertEqual(s.olen, [ISCI])


class OperasyonBagTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        canli_yaz(self.ayar, {"surucu": {"pid": SURUCU}, "guncelleme": SIMDI,
                              "yuvalar": {"1": yuva(1, "MOT-A-1", pid=ISCI, arac_zaman=time.time() - 2000,
                                                    arac_bitti=time.time() - 1990, baslangic=time.time() - 2500)}})
        self.cagri: list[dict[str, Any]] = []

    def denetci(self, ayar: Any, y: dict[str, Any]) -> list[dict[str, str]]:
        self.cagri.append(y)
        return [{"kod": "MOT-A-1", "karar": "takildi", "metin": "33 dk sessiz", "eylem": "işçi kapatıldı"}]

    def test_ajan_modeli_pid_tasir_ve_sorun(self) -> None:
        y = operasyon.yerel(self.ayar, yasiyor=lambda p: p in (SURUCU, ISCI), olcum=False, git=False)
        self.assertEqual((y["durum"], y["ajanlar"][0]["pid"], y["ajanlar"][0]["durum"]), ("sorun", ISCI, "sessiz"))

    def test_denetle_eski_durumda_da_calisir_bu_kapsami(self) -> None:
        r = operasyon.kontrol(self.ayar, "denetle", "bu", gordugu="calisiyor", yasiyor=lambda p: p in (SURUCU, ISCI),
                              denetle=self.denetci)
        self.assertTrue(r["ok"], r)
        self.assertIn("işçi kapatıldı", r["metin"])
        self.assertEqual(len(self.cagri), 1)
        self.assertEqual(r["sonuclar"][0]["makine"], ekip.makine_adi(self.ayar.kok))

    def test_ese_denetle_gider(self) -> None:
        es_onbellegi(self.ayar, {"laptop": {"makine": "laptop", "zaman": iso(time.time() - 30), "kosu": True,
                                            "op": op_ozeti([{"kod": "MOT-B-1", "durum": "sessiz"}])}}, time.time())
        giden: list[tuple[str, str]] = []

        def gonder(kok: Path, hedef: str, ey: str) -> tuple[bool, str]:
            giden.append((hedef, ey))
            return True, "gönderildi"

        r = operasyon.kontrol(self.ayar, "denetle", "laptop", yasiyor=lambda p: True, gonder=gonder, denetle=self.denetci)
        self.assertTrue(r["ok"], r)
        self.assertEqual(giden, [("laptop", "denetle")])
        self.assertEqual(self.cagri, [])

    def test_uzaktan_gelen_denetle_uygulanir(self) -> None:
        sonuc = operasyon.uzak_uygula(self.ayar, "denetle", "masaustu", denetle=self.denetci)
        self.assertIn("denetle", sonuc)
        kayit = json.loads((self.ayar.durum_dizini / operasyon.KONTROL_SON).read_text(encoding="utf-8"))
        self.assertTrue(kayit["ok"])
        self.assertIn("işçi kapatıldı", kayit["sonuc"])

    def test_gunluk_satiri(self) -> None:
        s = operasyon.olay_satiri({"olay": "op_denetle", "karar": "takildi", "neden": "33 dk sessiz", "id": "mot-a-1"}, "")
        assert s is not None
        self.assertEqual((s["tur"], s["metin"]), ("hata", "takılmıştı, işçi kapatıldı"))
        s = operasyon.olay_satiri({"olay": "op_denetle", "karar": "calisiyor", "neden": "test sürüyor"}, "")
        assert s is not None
        self.assertEqual(s["tur"], "kontrol")


class DurmayanSurucuTesti(KasaTesti):
    def denetle(self, yas: float) -> tuple[list[dict[str, str]], list[int]]:
        isaret = kos.dur_isareti(self.ayar)
        isaret.parent.mkdir(parents=True, exist_ok=True)
        isaret.write_text("kisi", encoding="utf-8")
        import os

        os.utime(isaret, (time.time() - yas, time.time() - yas))
        olen: list[int] = []
        y = {**yerel(), "dur_istegi": True, "asama": {"metin": "ekip dalı sınanıyor: yh/laptop/x"}}
        return ajan_denetle.denetle(self.ayar, y, liste=lambda: [], oldur=olen.append), olen

    def test_yeni_istek_beklenir(self) -> None:
        r, olen = self.denetle(30)
        self.assertEqual(r[0]["karar"], "bekliyor", r)
        self.assertEqual(olen, [])
        self.assertTrue(kos.dur_isareti(self.ayar).exists())

    def test_eski_istek_is_yokken_surucu_kapanir(self) -> None:
        r, olen = self.denetle(2000)
        self.assertEqual(r[0]["karar"], "takildi", r)
        self.assertIn("ekip dalı sınanıyor", r[0]["metin"])
        self.assertEqual(olen, [SURUCU])
        self.assertFalse(kos.dur_isareti(self.ayar).exists())
        bitti = [o for o in olay.oku(self.ayar.durum_dizini) if o["olay"] == "kos_sur_bitti"]
        self.assertTrue(bitti and "dur isteği" in bitti[-1]["neden"], "bekçi yeniden başlatmasın: neden kişi durdurması")
        self.assertFalse(kos.yeniden_baslanir(self.ayar))
