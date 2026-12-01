"""MOT-VRM-2a (K-0179): madde ölçümü bileşenlere ayrılır; token iki kez sayılmaz; eski olaylar okunur."""

from __future__ import annotations

import json
import os
import tempfile
import time
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import islem, kos, olay


def _ileti(kimlik: str, usage: dict[str, object], model: str = "claude-opus-5-5", arac: str = "") -> dict[str, object]:
    icerik: list[dict[str, object]] = [{"type": "tool_use", "id": arac, "name": "Read"}] if arac else [{"type": "text"}]
    return {"type": "assistant", "message": {"id": kimlik, "model": model, "content": icerik, "usage": usage}}


# Gerçek oturum kaydındaki alan şekli: cache_creation alt sözlüğü ve output_tokens_details döküm, toplam değil.
U1 = {
    "input_tokens": 2,
    "cache_creation_input_tokens": 28772,
    "cache_read_input_tokens": 0,
    "output_tokens": 262,
    "output_tokens_details": {"thinking_tokens": 24},
    "cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 28772},
}
U2 = {"input_tokens": 5, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 28772, "output_tokens": 40}


class KullanimToplaTesti(KasaTesti):
    def test_bilesenler_ayri_ve_alt_dokum_sayilmaz(self) -> None:
        o = kos._kullanim_topla(iter([_ileti("a", U1, arac="t1"), _ileti("b", U2, arac="t2")]), ayrinti=True)
        assert o is not None
        self.assertEqual((o["girdi"], o["cache_okuma"], o["cache_yazma"], o["cikti"]), (7, 28772, 28872, 302))
        self.assertEqual(o["token"], 7 + 28772 + 28872)  # eski anlam: çıktı hariç
        self.assertEqual(o["arac"], 2)
        self.assertEqual(o["model"], "claude-opus-5-5")

    def test_ayni_ileti_kimligi_tek_sayilir_son_satir_gecerli(self) -> None:
        ilk = dict(U2, output_tokens=1)
        o = kos._kullanim_topla(iter([_ileti("a", ilk, arac="t1"), _ileti("a", U2, arac="t1")]), ayrinti=True)
        assert o is not None
        self.assertEqual((o["girdi"], o["cikti"], o["arac"]), (5, 40, 1))

    def test_result_usage_varsa_toplam_odur(self) -> None:
        sonuc = {"type": "result", "usage": {**U2, "output_tokens": 999}, "modelUsage": {"claude-sonnet-5-5": {}}}
        o = kos.kullanim_ayikla("\n".join(json.dumps(x) for x in (_ileti("a", U1), _ileti("b", U2), sonuc)), ayrinti=True)
        assert o is not None
        self.assertEqual((o["girdi"], o["cache_okuma"], o["cache_yazma"], o["cikti"]), (5, 28772, 100, 999))
        self.assertEqual(o["model"], "claude-sonnet-5-5")

    def test_sentetik_model_sayilmaz_asistan_yoksa_none(self) -> None:
        o = kos._kullanim_topla(iter([_ileti("a", U2, model="<synthetic>")]), ayrinti=True)
        assert o is not None
        self.assertNotIn("model", o)
        self.assertIsNone(kos._kullanim_topla(iter([{"type": "user"}])))

    def test_eski_olay_metni_degismez_yeni_olay_dokum_verir(self) -> None:
        self.assertEqual(kos.olcum_metni({"arac": 15, "token": 420891}), "15 araç çağrısı · 420891 girdi token'ı")
        self.assertEqual(kos.olcum_metni({"olcum": kos.OLCULEMEDI}), kos.OLCULEMEDI)
        yeni = kos.olcum_metni({"arac": 2, "token": 10, "girdi": 1, "cache_okuma": 5, "cache_yazma": 4, "cikti": 3, "model": "m"})
        self.assertEqual(yeni, "2 araç çağrısı · 10 girdi token'ı (yeni 1 · önbellek okuma 5 · önbellek yazma 4 · çıktı 3 · m)")

    def test_ayrintisiz_cagri_eski_bicimi_korur(self) -> None:
        olaylar = [_ileti("a", U1, arac="t1"), _ileti("b", U2)]
        self.assertEqual(kos._kullanim_topla(iter(olaylar)), {"arac": 1, "token": 7 + 28772 + 28872})

    def test_olcum_alani_eksik_sozlukte_olculemedi(self) -> None:
        self.assertEqual(kos._olcum_alani({"arac": 1}), {"olcum": kos.OLCULEMEDI})
        self.assertEqual(kos._olcum_alani(None), {"olcum": kos.OLCULEMEDI})


class KaydetOlcumTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = tempfile.TemporaryDirectory()
        self.addCleanup(ev.cleanup)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ev.name})
        yama.start()
        self.addCleanup(yama.stop)
        islem.alan_ac(self.ayar, "BE-OLC", "Ölçüm", "BE")
        self.m = islem.ekle(self.ayar, "BE-OLC", "Ölçülen iş")

    def _son(self, ad: str) -> dict[str, object]:
        return [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == ad and k.get("id") == self.m][-1]

    def test_tamam_olayi_bilesen_kademe_deneme_sure_tasir(self) -> None:
        islem.basla(self.ayar, self.m)
        kos._canli_kaydet(self.ayar, {"madde": {"id": self.m, "baslangic": time.time() - 30}}, time.time())
        islem.bitti(self.ayar, self.m, "test 1/1")
        kullanim = {"arac": 3, "token": 12, "girdi": 2, "cache_okuma": 6, "cache_yazma": 4, "cikti": 9, "model": "x"}
        self.assertTrue(kos.kaydet(self.ayar, self.m, "bitti", kullanim).startswith("TAMAM"))
        k = self._son("kos_kaydet")
        self.assertEqual(k["sonuc"], "tamam")
        self.assertEqual((k["girdi"], k["cache_okuma"], k["cache_yazma"], k["cikti"], k["model"]), (2, 6, 4, 9, "x"))
        self.assertEqual(k["deneme"], 1)
        self.assertIn(k["kademe"], self.ayar.kademe.sira)
        self.assertGreaterEqual(int(str(k["sure"])), 29)

    def test_kapanmayan_deneme_sonuc_ve_sira_yazar(self) -> None:
        islem.basla(self.ayar, self.m)
        kos.kaydet(self.ayar, self.m, "olmadı", {"arac": 1, "token": 2})
        k = self._son("kos_deneme")
        self.assertEqual((k["sonuc"], k["deneme"], k["arac"], k["token"]), ("kapanmadi", 1, 1, 2))
        self.assertNotIn("sure", k)  # canlı kayıt yok: süre uydurulmaz
        kos.kaydet(self.ayar, self.m, "yine olmadı", {"arac": 1, "token": 2})
        self.assertEqual(self._son("kos_deneme")["deneme"], 2)
