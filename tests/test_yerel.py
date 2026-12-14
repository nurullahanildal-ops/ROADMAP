"""P38: yerel model yönlendiricisi (`yolharitasi.yerel`, `yh yerel`). LM Studio yerine sahte HTTP sunucusu."""

from __future__ import annotations

import dataclasses
import io
import json
import os
import re
import shutil
import socket
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, katman, saglik, yerel
from yolharitasi.hata import YhHata

_VRAM_MB = yerel.vram_mb  # YerelTabani setUp yamasından önceki gerçek işlev
KISISEL = re.compile(r"@|[A-Za-z]:[\\/]Users|/home/|\bUSER\b|nurullah|varez\.3d", re.IGNORECASE)


class _Sunucu:
    """OpenAI uyumlu sahte sunucu: `GET /v1/models`, `POST /v1/chat/completions`. Yanıtlar sırayla `yanitlar`dan;
    `yanitlayici` verilirse son kullanıcı iletisinden üretilir. Gelen gövdeler `istekler`de."""

    def __init__(self) -> None:
        self.yanitlar: list[Any] = []
        self.yanitlayici: Any = None
        self.istekler: list[dict[str, Any]] = []
        self.modeller = ["sahte-model-7b"]
        sunucu = self

        class Isleyici(BaseHTTPRequestHandler):
            def log_message(self, *a: object) -> None:
                pass

            def _yaz(self, kod: int, veri: Any) -> None:
                govde = (veri if isinstance(veri, str) else json.dumps(veri)).encode("utf-8")
                self.send_response(kod)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(govde)))
                self.end_headers()
                self.wfile.write(govde)

            def do_GET(self) -> None:  # noqa: N802
                self._yaz(200, {"data": [{"id": m} for m in sunucu.modeller]})

            def do_POST(self) -> None:  # noqa: N802
                g = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                sunucu.istekler.append(g)
                if sunucu.yanitlayici is not None:
                    icerik = sunucu.yanitlayici(g["messages"][-1]["content"])
                else:
                    icerik = sunucu.yanitlar.pop(0)
                if isinstance(icerik, tuple):  # (HTTP kodu, gövde)
                    self._yaz(*icerik)
                    return
                if not isinstance(icerik, str):
                    icerik = json.dumps(icerik, ensure_ascii=False)
                self._yaz(200, {"choices": [{"message": {"role": "assistant", "content": icerik}}]})

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Isleyici)
        self.adres = f"http://127.0.0.1:{self.http.server_address[1]}/v1"
        self.is_ = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.is_.start()

    def kapat(self) -> None:
        self.http.shutdown()
        self.http.server_close()


def _bos_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class YerelTabani(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.sunucu = _Sunucu()
        self.addCleanup(self.sunucu.kapat)
        ev = self._gecici / "ev"
        ev.mkdir()
        yama = mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: self.sunucu.adres, "YH_EV": str(ev)})
        yama.start()
        self.addCleanup(yama.stop)
        gpu = mock.patch.object(yerel, "vram_mb", return_value=None)  # testler gerçek nvidia-smi çağırmasın
        gpu.start()
        self.addCleanup(gpu.stop)
        self.ev = ev
        self.siniflar = self._gecici / "siniflar"
        shutil.copytree(yerel.SINIF_KOKU, self.siniflar)
        # Depodaki ölçüm (P39) sınıflara model yazar; testler ölçülmemiş sınıftan başlar, sahte sunucunun modeli seçilir.
        for ayar_md in self.siniflar.glob("*/ayar.md"):
            yerel.ayar_yaz(ayar_md, model=yerel.OLCULMEDI, dogruluk=yerel.OLCULMEDI)
        self.a = self.ayar

    def olc(self, sinif: str, dogruluk: str = "0.95", model: str = "sahte-model-7b") -> None:
        yerel.ayar_yaz(self.siniflar / sinif / "ayar.md", dogruluk=dogruluk, model=model)

    def calistir(self, sinif: str, girdi: str, **kw: Any) -> yerel.Sonuc:
        return yerel.calistir(self.a, sinif, girdi, kok=self.siniflar, **kw)


class VeriTesti(unittest.TestCase):
    """Depodaki sınıf verisi: her sınıfta 10 örnek + 50 sınav, şemaya uyar, kişisel veri yok."""

    def test_siniflar_ve_sayilar(self) -> None:
        adlar = {s.ad for s in yerel.siniflar()}
        self.assertEqual(adlar, set(yerel.SINIFLAR) | set(yerel.ISKELET))
        for ad in yerel.SINIFLAR:
            s = yerel.sinif_yukle(ad)
            self.assertEqual((len(s.ornekler), len(s.sinav)), (10, 50), ad)
            self.assertTrue(s.etkin and s.istem.strip() and s.sema, ad)
            for o in s.ornekler:
                self.assertIsNone(yerel.sema_hatasi(o["cikti"], s.sema), (ad, o))
            girdiler = [o["girdi"] for o in s.ornekler + s.sinav]
            self.assertEqual(len(set(girdiler)), 60, f"{ad}: yinelenen girdi")

    def test_basit_kod_iskelet(self) -> None:
        s = yerel.sinif_yukle("basit_kod")
        self.assertEqual(s.durum, "iskelet")
        self.assertFalse(s.ornekler or s.sinav)

    def test_kisisel_veri_yok(self) -> None:
        for yol in yerel.SINIF_KOKU.rglob("*"):
            if yol.is_file():
                metin = yol.read_text(encoding="utf-8")
                self.assertIsNone(KISISEL.search(metin), f"{yol.name}: {KISISEL.search(metin)}")

    def test_sinav_beklenenleri_puanlanabilir(self) -> None:
        for ad in yerel.SINIFLAR:
            s = yerel.sinif_yukle(ad)
            for o in s.sinav:
                if ad not in ("ozetle", "durum_anlat"):
                    self.assertIsNone(yerel.sema_hatasi(o["beklenen"], s.sema), (ad, o))
                    self.assertTrue(yerel.puanla(ad, o["beklenen"], o["beklenen"]), (ad, o))
                else:
                    self.assertTrue(o["beklenen"]["gerekli"], (ad, o))


class SemaTesti(unittest.TestCase):
    def test_alt_kume(self) -> None:
        sema = yerel.sinif_yukle("bilgi_cikar").sema
        iyi = {"kutu": "x", "no": "1", "id": "a-1", "bagimlilar": ["b"]}
        self.assertIsNone(yerel.sema_hatasi(iyi, sema))
        self.assertIn("eksik", yerel.sema_hatasi({"kutu": "x"}, sema) or "")
        self.assertIn("fazla", yerel.sema_hatasi({**iyi, "z": 1}, sema) or "")
        self.assertIn("array", yerel.sema_hatasi({**iyi, "bagimlilar": "b"}, sema) or "")
        self.assertIn("[0]", yerel.sema_hatasi({**iyi, "bagimlilar": [1]}, sema) or "")
        self.assertIn("en çok", yerel.sema_hatasi({**iyi, "kutu": "xx"}, sema) or "")
        self.assertIn("biri", yerel.sema_hatasi({"alan": "Uzay"}, yerel.sinif_yukle("sinifla").sema) or "")
        self.assertIn("object", yerel.sema_hatasi([], sema) or "")

    def test_json_ayikla(self) -> None:
        self.assertEqual(yerel.json_ayikla('<think>önce düşün {"a": 0}</think>\n```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(yerel.json_ayikla('Yanıt: {"a": 2} bitti'), {"a": 2})
        with self.assertRaises(ValueError):
            yerel.json_ayikla("JSON yok")


class BetikTesti(unittest.TestCase):
    def test_bilgi_cikar_ve_metin(self) -> None:
        b = yerel.betik("bilgi_cikar", "- [/] **3a** Başlık [id:: mot-kos-3a] [dependsOn:: a-1, b-2] ^mot-kos-3a")
        self.assertEqual(b, {"kutu": "/", "no": "3a", "id": "mot-kos-3a", "bagimlilar": ["a-1", "b-2"]})
        self.assertEqual(yerel.betik("metin_donustur", "yh elle: iş ağacı düzeltmesi"), {"metin": "İş ağacı düzeltmesi"})
        self.assertIsNone(yerel.betik("metin_donustur", "serbest metin"))
        self.assertIsNone(yerel.betik("ozetle", "her şey"))

    def test_komut_coz(self) -> None:
        self.assertEqual(yerel.betik("komut_coz", "yh saglik"), {"komut": "yh saglik"})
        yardim = yerel.komut_yardimlari()["eval"]
        self.assertEqual(yerel.betik("komut_coz", yardim), {"komut": "yh eval"})
        self.assertIsNone(yerel.betik("komut_coz", "yh olmayankomut"))


class YonlendiriciTesti(YerelTabani):
    def test_betik_once_istek_yok(self) -> None:
        r = self.calistir("bilgi_cikar", "- [x] **1** A [id:: x-1] ^x-1")
        self.assertEqual((r.kaynak, r.cikti["id"]), ("betik", "x-1"))
        self.assertEqual(self.sunucu.istekler, [])

    def test_yerel_yanit_ve_istek_bicimi(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = [{"alan": "Yayın"}]
        r = self.calistir("sinifla", "Sürüm etiketi ve yayın notu")
        self.assertEqual((r.kaynak, r.cikti, r.model, r.deneme), ("yerel", {"alan": "Yayın"}, "sahte-model-7b", 1))
        g = self.sunucu.istekler[0]
        self.assertEqual((g["model"], g["temperature"], g["stream"]), ("sahte-model-7b", 0, False))
        self.assertEqual(g["response_format"]["type"], "json_schema")
        self.assertEqual(g["response_format"]["json_schema"]["schema"], yerel.sinif_yukle("sinifla").sema)
        self.assertEqual(len(g["messages"]), 1 + 2 * 10 + 1, "sistem + 10 örnek çifti + girdi")
        self.assertEqual(g["messages"][-1]["content"], "Sürüm etiketi ve yayın notu")
        k = yerel.gecmis(self.a)
        self.assertEqual([(x["no"], x["kaynak"]) for x in k], [(1, "yerel")])

    def test_sema_uymazsa_bir_kez_yeniden(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = ['{"alan": "Uzay"}', {"alan": "Motor"}]
        r = self.calistir("sinifla", "koşu sürücüsü")
        self.assertEqual((r.kaynak, r.cikti, r.deneme), ("yerel", {"alan": "Motor"}, 2))
        self.assertIn("şemaya uymadı", self.sunucu.istekler[1]["messages"][-1]["content"])

    def test_iki_kez_uymazsa_uste(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = ["düz metin", '{"alan": 3}']
        cagri: list[tuple[str, str]] = []
        r = self.calistir("sinifla", "koşu", ust=lambda s, g: cagri.append((s, g)) or {"alan": "Motor"})
        self.assertEqual((r.kaynak, r.cikti, r.deneme), ("ust", {"alan": "Motor"}, 2))
        self.assertTrue(r.neden.startswith("şema:"), r.neden)
        self.assertEqual(cagri, [("sinifla", "koşu")])

    def test_sunucu_kapaliyken_cokmez_uste(self) -> None:
        self.olc("sinifla")
        with mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: f"http://127.0.0.1:{_bos_port()}/v1"}):
            r = self.calistir("sinifla", "koşu", ust=lambda s, g: {"alan": "Motor"}, zaman_asimi=5)
        self.assertEqual((r.kaynak, r.cikti), ("ust", {"alan": "Motor"}))
        self.assertTrue(r.neden.startswith("sunucu:"), r.neden)

    def test_http_hatasi_uste(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = [(500, {"error": "model yüklenemedi"})]
        r = self.calistir("sinifla", "koşu")
        self.assertEqual(r.kaynak, "ust")
        self.assertIn("HTTP 500", r.neden)

    def test_esik_alti_yerel_atlanir(self) -> None:
        r = self.calistir("sinifla", "koşu")
        self.assertEqual(r.kaynak, "ust")
        self.assertIn("eşik altı", r.neden)
        self.olc("sinifla", dogruluk="0.50")
        self.assertIn("0.50", self.calistir("sinifla", "koşu").neden)
        self.assertEqual(self.sunucu.istekler, [], "eşik altında sunucuya gidilmez")
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        self.assertEqual(self.calistir("sinifla", "koşu", zorla=True).kaynak, "yerel")

    def test_iskelet_yerel_cagirmaz(self) -> None:
        r = self.calistir("basit_kod", "şu satırı düzelt", zorla=True)
        self.assertEqual((r.kaynak, r.neden), ("ust", "sınıf iskelet"))
        self.assertEqual(self.sunucu.istekler, [])

    def test_model_yoksa_sunucudaki_ilk(self) -> None:
        yerel.ayar_yaz(self.siniflar / "sinifla" / "ayar.md", dogruluk="0.95")
        self.sunucu.modeller = ["birinci", "ikinci"]
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        self.assertEqual(self.calistir("sinifla", "koşu").model, "birinci")

    def test_yalniz_json_kipi(self) -> None:
        (self.ev / "kisi.toml").write_text('[yerel]\nkip = "yalniz_json"\n', encoding="utf-8")
        self.olc("sinifla")
        self.sunucu.yanitlar = ['<think>hmm</think>```json\n{"alan": "Motor"}\n```']
        r = self.calistir("sinifla", "koşu")
        self.assertEqual((r.kaynak, r.cikti), ("yerel", {"alan": "Motor"}))
        self.assertNotIn("response_format", self.sunucu.istekler[0])
        self.assertIn("başka metin yazma", self.sunucu.istekler[0]["messages"][0]["content"])

    def test_dusunme_eki(self) -> None:
        (self.ev / "kisi.toml").write_text('[yerel]\ndusunme_eki = "/no_think"\n', encoding="utf-8")
        self.olc("sinifla")
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        self.calistir("sinifla", "koşu")
        self.assertEqual(self.sunucu.istekler[0]["messages"][-1]["content"], "koşu /no_think")

    def test_komut_listesi_isteme_girer(self) -> None:
        self.olc("komut_coz")
        self.sunucu.yanitlar = [{"komut": "yh saglik"}]
        self.calistir("komut_coz", "projede bakım denetimi yap")
        sistem = self.sunucu.istekler[0]["messages"][0]["content"]
        self.assertNotIn("{komutlar}", sistem)
        self.assertIn("saglik", sistem)


class AyarTesti(YerelTabani):
    def test_adres_sirasi(self) -> None:
        with mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: ""}):
            self.assertEqual(yerel.ayarlar(self.a)["adres"], yerel.VARSAYILAN_ADRES)
            servis = '[yerel_servis]\nlm_studio_adres = "http://127.0.0.1:1234"\n'
            (self.ev / "kisi.toml").write_text(servis, encoding="utf-8")
            self.assertEqual(yerel.ayarlar(self.a)["adres"], "http://127.0.0.1:1234/v1", "var olan servis kaydı")
            (self.ev / "kisi.toml").write_text('[yerel]\nadres = "http://10.0.0.5:1234/v1/"\n' + servis, encoding="utf-8")
            self.assertEqual(yerel.ayarlar(self.a)["adres"], "http://10.0.0.5:1234/v1")
        self.assertEqual(yerel.ayarlar(self.a)["adres"], self.sunucu.adres, "ortam değişkeni önce")

    def test_kip_denetlenir(self) -> None:
        (self.ev / "kisi.toml").write_text('[yerel]\nkip = "serbest"\n', encoding="utf-8")
        with self.assertRaises(yerel.YhHata):
            yerel.ayarlar(self.a)

    def test_onbellek_gercek_klasor(self) -> None:
        self.assertEqual(yerel.dizin(self.a), self.a.kok / ".yolharitasi" / "onbellek" / "yerel")
        self.assertEqual(yerel.dizin(self.a), katman.onbellek_dizini(self.a) / "yerel")

    def test_ayar_yaz_oteki_satirlara_dokunmaz(self) -> None:
        yol = self.siniflar / "ozetle" / "ayar.md"
        once = yol.read_text(encoding="utf-8")
        yerel.ayar_yaz(yol, model="qwen", gerekce="ölçüm: 48/50", yeni="1")
        sonra = yol.read_text(encoding="utf-8").splitlines()
        self.assertIn("- model: qwen", sonra)
        self.assertIn("- gerekce: ölçüm: 48/50", sonra)
        self.assertEqual(sonra[-1], "- yeni: 1")
        self.assertEqual(once.splitlines()[0], sonra[0])
        self.assertEqual(yerel.sinif_yukle("ozetle", self.siniflar).model, "qwen")


class BozukSunucuTesti(YerelTabani):
    def _tcp(self, yanit: bytes) -> str:
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(5)
        self.addCleanup(srv.close)

        def sun() -> None:
            while True:
                try:
                    c, _ = srv.accept()
                except OSError:
                    return
                with c:
                    c.settimeout(1)
                    try:
                        c.recv(65536)
                        if yanit:
                            c.sendall(yanit)
                    except OSError:
                        pass

        threading.Thread(target=sun, daemon=True).start()
        return f"http://127.0.0.1:{srv.getsockname()[1]}/v1"

    def _ust_gecer(self, adres: str) -> None:
        self.olc("sinifla")
        with mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: adres}):
            r = self.calistir("sinifla", "koşu", zaman_asimi=3)
        self.assertEqual(r.kaynak, "ust")

    def test_http_olmayan_yanit(self) -> None:
        self._ust_gecer(self._tcp(b"merhaba\r\n"))

    def test_baglanti_yarida_kapanir(self) -> None:
        self._ust_gecer(self._tcp(b""))

    def test_bozuk_adres(self) -> None:
        self._ust_gecer("http://[bozuk")

    def test_istek_hatasi_yerel_hata(self) -> None:
        with self.assertRaises(yerel.YerelHata):
            yerel.istek("http://[bozuk", "/models")


class GecmisDuzeltTesti(YerelTabani):
    def test_duzelt_ve_sonraki_isteme_girer(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = [{"alan": "Motor"}, {"alan": "Yayın"}]
        r = self.calistir("sinifla", "Sürüm notu")
        with self.assertRaises(yerel.YhHata):
            yerel.duzelt(self.a, r.no, {"alan": "Uzay"}, self.siniflar)
        with self.assertRaises(yerel.YhHata):
            yerel.duzelt(self.a, 99, {"alan": "Yayın"}, self.siniflar)
        k = yerel.duzelt(self.a, r.no, {"alan": "Yayın"}, self.siniflar)
        self.assertEqual((k["eski"], k["cikti"]), ({"alan": "Motor"}, {"alan": "Yayın"}))
        self.calistir("sinifla", "Başka iş")
        m = self.sunucu.istekler[1]["messages"]
        self.assertEqual(len(m), 1 + 2 * 11 + 1)
        self.assertEqual((m[-3]["content"], m[-2]["content"]), ("Sürüm notu", '{"alan": "Yayın"}'))

    def test_salt_okumada_yazmaz(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        a = self.a
        a.salt_okuma = True
        r = yerel.calistir(a, "sinifla", "koşu", kok=self.siniflar)
        self.assertEqual((r.kaynak, r.no), ("yerel", 0))
        self.assertFalse((yerel.dizin(a) / "gecmis.jsonl").exists())

    def test_duzelt_salt_okumada_yazmaz(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        r = self.calistir("sinifla", "koşu")
        self.a.salt_okuma = True
        with self.assertRaises(yerel.YhHata):
            yerel.duzelt(self.a, r.no, {"alan": "Yayın"}, self.siniflar)
        self.assertFalse((yerel.dizin(self.a) / "duzeltmeler.jsonl").exists())

    def test_bozuk_satir_atlanir(self) -> None:
        yerel._ekle(self.a, "gecmis.jsonl", {"sinif": "sinifla", "kaynak": "ust"})
        with (yerel.dizin(self.a) / "gecmis.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write('{"no": 2, "sinif": "sinif')  # yarım satır, sonda satır sonu yok
        self.assertEqual([k["no"] for k in yerel.gecmis(self.a)], [1])
        self.assertEqual(yerel.kacis(self.a), (1.0, 1, 1), "yarım satır sayılmaz")
        self.assertEqual(yerel.saglik_uyarisi(self.a), [])
        k = yerel._ekle(self.a, "gecmis.jsonl", {"sinif": "sinifla", "kaynak": "ust"})
        self.assertEqual(k["no"], 2)
        self.assertEqual([x["no"] for x in yerel.gecmis(self.a)], [1, 2])


class SinavTesti(YerelTabani):
    def test_dogru_yanitlarla_tam_puan(self) -> None:
        s = yerel.sinif_yukle("metin_donustur", self.siniflar)
        beklenen = {o["girdi"]: o["beklenen"] for o in s.sinav}
        self.sunucu.yanitlayici = lambda g: beklenen[g]
        r = yerel.sinav(self.a, "metin_donustur", kok=self.siniflar)
        self.assertEqual((r["toplam"], r["sema_uyumu"], r["dogru"], r["dogruluk"]), (50, 50, 50, 1.0))
        self.assertEqual(r["model"], "sahte-model-7b")
        self.assertTrue((yerel.dizin(self.a) / "sinav" / "metin_donustur-sahte-model-7b.json").is_file())
        self.assertEqual(yerel.gecmis(self.a), [], "sınav geçmişe yazılmaz (kaçış oranını bozmaz)")

    def test_yanlis_ve_semasiz(self) -> None:
        self.sunucu.yanitlayici = lambda g: "yok" if len(g) % 2 else {"alan": "Motor"}
        r = yerel.sinav(self.a, "sinifla", sinir=10, kok=self.siniflar)
        self.assertEqual(r["toplam"], 10)
        self.assertLess(r["sema_uyumu"], 10)
        self.assertLess(r["dogru"], r["sema_uyumu"] + 1)
        self.assertTrue(r["hatalar"])
        self.assertIn("şema", yerel.sinav_satiri(r))

    def test_sunucu_yoksa_olculemedi(self) -> None:
        with mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: f"http://127.0.0.1:{_bos_port()}/v1"}):
            r = yerel.sinav(self.a, "sinifla", model="m", kok=self.siniflar, zaman_asimi=5)
        self.assertTrue(r["sunucu"])
        self.assertIn("ölçülemedi", yerel.sinav_satiri(r))
        self.assertFalse((yerel.dizin(self.a) / "sinav").exists())

    def test_puanla(self) -> None:
        self.assertTrue(yerel.puanla("ozetle", {"ozet": "P04 yedek motor eklendi."}, {"gerekli": ["P04"], "en_cok": 300}))
        self.assertFalse(yerel.puanla("ozetle", {"ozet": "x" * 301 + "P04"}, {"gerekli": ["P04"], "en_cok": 300}))
        self.assertTrue(yerel.puanla("durum_anlat", {"metin": "25 maddenin 23'ü bitti"}, {"gerekli": ["25", "23"]}))
        self.assertFalse(yerel.puanla("durum_anlat", {"metin": "250 maddenin 23'ü"}, {"gerekli": ["25", "23"]}))
        self.assertTrue(yerel.puanla("komut_coz", {"komut": " YH  saglik"}, {"komut": "yh saglik"}))
        self.assertTrue(yerel.puanla("metin_donustur", {"metin": "A b "}, {"metin": "A b"}))
        self.assertFalse(yerel.puanla("sinifla", None, {"alan": "Motor"}))


class KacisTesti(YerelTabani):
    def _kayit(self, betik: int, yerel_: int, ust: int) -> None:
        for kaynak, n in (("betik", betik), ("yerel", yerel_), ("ust", ust)):
            for _ in range(n):
                yerel._ekle(self.a, "gecmis.jsonl", {"sinif": "sinifla", "kaynak": kaynak})

    def test_oran_ve_uyari(self) -> None:
        self.assertEqual(yerel.kacis(self.a), (None, 0, 0))
        self._kayit(50, 8, 1)
        self.assertEqual(yerel.saglik_uyarisi(self.a), [], "9 kayıt: az")
        self._kayit(0, 0, 1)
        self.assertEqual(yerel.kacis(self.a), (0.2, 2, 10), "betik paydada değil")
        u = yerel.saglik_uyarisi(self.a)
        self.assertEqual(len(u), 1)
        self.assertIn("%20", u[0])
        self.assertIn(u[0], saglik.saglik(self.a))

    def test_esik_alti_oran_uyarmaz(self) -> None:
        self._kayit(0, 9, 2)
        self.assertEqual(yerel.saglik_uyarisi(self.a), [])

    def test_durum(self) -> None:
        self.olc("sinifla")
        self._kayit(1, 2, 3)
        d = yerel.durum(self.a, self.siniflar)
        self.assertTrue(d["sunucu"]["ayakta"])
        self.assertEqual(d["sunucu"]["modeller"], ["sahte-model-7b"])
        c = next(x for x in d["siniflar"] if x["ad"] == "sinifla")
        self.assertEqual((c["sayim"], c["esik_ustu"], c["model"]), ({"betik": 1, "yerel": 2, "ust": 3}, True,
                                                                    "sahte-model-7b"))
        metin = yerel.durum_metni(d)
        self.assertIn("sunucu ayakta", metin)
        self.assertIn("kaçış: %60 (3/5)", metin)
        self.assertEqual(d["uyari"], [], "5 kayıt: uyarı için az")
        with mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: f"http://127.0.0.1:{_bos_port()}/v1"}):
            self.assertIn("kapalı", yerel.durum_metni(yerel.durum(self.a, self.siniflar)))


class CliTesti(YerelTabani):
    def yh(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            redirect_stdout(out),
            redirect_stderr(err),
            mock.patch.dict(os.environ, {"YH_KOK": str(self.kok)}),
            mock.patch.object(Path, "cwd", return_value=self.kok),  # projenin içinden koşulmuş gibi (salt okuma değil)
        ):
            kod = cli.main(list(argv))
        return kod, out.getvalue(), err.getvalue()

    def test_calistir_betik_ve_ust_kodu(self) -> None:
        kod, out, _ = self.yh("yerel", "calistir", "metin_donustur", "yh:", "iki", "kelime", "--dizin", str(self.siniflar))
        self.assertEqual((kod, json.loads(out)), (0, {"metin": "İki kelime"}))
        kod, _, err = self.yh("yerel", "calistir", "sinifla", "koşu", "--dizin", str(self.siniflar))
        self.assertEqual(kod, 3)
        self.assertIn("üst motora: eşik altı", err)

    def test_calistir_json_ve_duzelt_gecmis(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        kod, out, _ = self.yh("yerel", "calistir", "sinifla", "sürüm", "--json", "--dizin", str(self.siniflar))
        r = json.loads(out)
        self.assertEqual((kod, r["kaynak"], r["no"]), (0, "yerel", 1))
        kod, out, _ = self.yh("yerel", "duzelt", "1", '{"alan": "Yayın"}', "--dizin", str(self.siniflar))
        self.assertEqual(kod, 0)
        self.assertIn("düzeltme yazıldı", out)
        self.assertEqual(self.yh("yerel", "duzelt", "1", "{bozuk")[0], 2)
        kod, out, _ = self.yh("yerel", "gecmis")
        self.assertIn("sinifla yerel sahte-model-7b", out)

    def test_sinav_ve_durum(self) -> None:
        s = yerel.sinif_yukle("sinifla", self.siniflar)
        beklenen = {o["girdi"]: o["beklenen"] for o in s.sinav}
        self.sunucu.yanitlayici = lambda g: beklenen[g]
        kod, out, _ = self.yh("yerel", "sinav", "sinifla", "--sinir", "5", "--dizin", str(self.siniflar))
        self.assertEqual(kod, 0)
        self.assertIn("doğru 5/5", out)
        kod, out, _ = self.yh("yerel", "durum", "--json", "--dizin", str(self.siniflar))
        self.assertEqual((kod, json.loads(out)["sunucu"]["ayakta"]), (0, True))

    def test_saglik_kacis_uyarisi(self) -> None:
        for _ in range(10):
            yerel._ekle(self.a, "gecmis.jsonl", {"sinif": "sinifla", "kaynak": "ust"})
        kod, out, _ = self.yh("saglik")
        self.assertEqual(kod, 0)
        self.assertIn("yerel kaçış %100", out)


class OlcumTesti(YerelTabani):
    """P39: yetenek yoklaması, ekran kartı belleği, sınıf × model tablosu, ayar.md'ye yazma."""

    def test_yokla_json_schema_var_dusunme_kapali(self) -> None:
        self.sunucu.yanitlar = [{"sayi": 5}, "mavi"]
        with mock.patch.object(yerel, "vram_mb", return_value=7300):
            r = yerel.yokla(self.a)
        self.assertEqual((r["model"], r["json_schema"], r["dusunme_kapali"], r["vram_mb"]),
                         ("sahte-model-7b", True, True, 7300))
        self.assertEqual(self.sunucu.istekler[0]["response_format"]["type"], "json_schema")
        self.assertNotIn("response_format", self.sunucu.istekler[1])
        self.assertEqual([g.get("reasoning_effort") for g in self.sunucu.istekler], ["none", "none"])

    def test_dusunme_ayari(self) -> None:
        self.olc("sinifla")
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        self.calistir("sinifla", "sürüm")
        self.assertEqual(self.sunucu.istekler[-1]["reasoning_effort"], "none", "varsayılan: düşünme kapalı")
        (self.ev / "kisi.toml").write_text('[yerel]\ndusunme = "acik"\n', encoding="utf-8")
        self.sunucu.yanitlar = [{"alan": "Motor"}]
        self.calistir("sinifla", "sürüm")
        self.assertNotIn("reasoning_effort", self.sunucu.istekler[-1])
        (self.ev / "kisi.toml").write_text('[yerel]\ndusunme = "belki"\n', encoding="utf-8")
        with self.assertRaises(yerel.YhHata):
            yerel.ayarlar(self.a)

    def test_yokla_json_schema_yok(self) -> None:
        self.sunucu.yanitlar = [(400, {"error": "response_format not supported"}), "<think>uzun</think>mavi"]
        with mock.patch.object(yerel, "vram_mb", return_value=None):
            r = yerel.yokla(self.a)
        self.assertIs(r["json_schema"], False)
        self.assertIn("HTTP 400", r["json_schema_neden"])
        self.assertIs(r["dusunme_kapali"], False)

    def test_yokla_semaya_uymayan_yanit(self) -> None:
        self.sunucu.yanitlar = ["Toplam 5.", "mavi"]
        with mock.patch.object(yerel, "vram_mb", return_value=None):
            r = yerel.yokla(self.a)
        self.assertIs(r["json_schema"], False)

    def test_yokla_sunucu_yok(self) -> None:
        with mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: f"http://127.0.0.1:{_bos_port()}/v1"}):
            r = yerel.yokla(self.a, zaman_asimi=5)
        self.assertTrue(r["hata"].startswith("sunucu:"))
        self.assertIsNone(r["json_schema"])

    def test_vram_mb(self) -> None:
        tamam = mock.Mock(returncode=0, stdout="1862\n512\n")
        with mock.patch("subprocess.run", return_value=tamam):
            self.assertEqual(_VRAM_MB(), 2374)
        with mock.patch("subprocess.run", side_effect=OSError("yok")):
            self.assertIsNone(_VRAM_MB())

    def test_tablo_olculmedi_ve_olcum(self) -> None:
        t = yerel.tablo(self.a, self.siniflar)
        self.assertIn("| sinifla | ölçülmedi | ölçülmedi | ölçülmedi | ölçülmedi | ölçülmedi |", t)
        self.assertIn("| basit_kod | — | ölçülmedi (iskelet)", t)
        s = yerel.sinif_yukle("sinifla", self.siniflar)
        beklenen = {o["girdi"]: o["beklenen"] for o in s.sinav}
        self.sunucu.yanitlayici = lambda g: beklenen[g]
        with mock.patch.object(yerel, "vram_mb", return_value=8100):
            r = yerel.sinav(self.a, "sinifla", sinir=4, kok=self.siniflar)
        self.assertEqual(r["vram_mb"], 8100)
        t = yerel.tablo(self.a, self.siniflar)
        self.assertRegex(t, r"\| sinifla \| sahte-model-7b \| 4/4 \| 4/4 \(100%\) \| [0-9.]+ \| 8100 \|")
        self.assertIn("| ozetle | ölçülmedi |", t)

    def test_ayara_yaz(self) -> None:
        r = {"sinif": "sinifla", "model": "m-1", "dogru": 46, "toplam": 50, "sema_uyumu": 50, "dogruluk": 0.92,
             "ort_sure": 1.4, "kip": "json_schema", "zaman": "2026-12-13T22:00:00+03:00"}
        yerel.ayara_yaz(self.a, r, self.siniflar)
        s = yerel.sinif_yukle("sinifla", self.siniflar)
        self.assertEqual((s.model, s.dogruluk, s.esik_ustu), ("m-1", 0.92, True))
        self.assertIn("doğru 46/50", s.gerekce)
        self.assertIn("karar: yerel kullanılır", s.gerekce)
        yerel.ayara_yaz(self.a, {**r, "dogru": 20, "dogruluk": 0.4}, self.siniflar)
        s = yerel.sinif_yukle("sinifla", self.siniflar)
        self.assertFalse(s.esik_ustu)
        self.assertIn("yerel atlanır", s.gerekce)

    def test_ayara_yaz_yarim_sinav_ve_salt_okuma_yazmaz(self) -> None:
        r = {"sinif": "sinifla", "model": "m-1", "dogru": 3, "toplam": 3, "sema_uyumu": 3, "dogruluk": 1.0,
             "ort_sure": 1.4, "kip": "json_schema", "zaman": "2026-12-13T22:00:00+03:00"}
        once = (self.siniflar / "sinifla" / "ayar.md").read_bytes()
        with self.assertRaisesRegex(YhHata, "yarım sınav"):
            yerel.ayara_yaz(self.a, r, self.siniflar)
        with self.assertRaisesRegex(YhHata, "salt okuma"):
            yerel.ayara_yaz(dataclasses.replace(self.a, salt_okuma=True), {**r, "toplam": 50}, self.siniflar)
        self.assertEqual((self.siniflar / "sinifla" / "ayar.md").read_bytes(), once)


class OlcumCliTesti(CliTesti):
    """P39: `yh yerel yokla | tablo` ve `sinav --yaz`."""

    def test_sinav_yaz_ve_tablo(self) -> None:
        s = yerel.sinif_yukle("sinifla", self.siniflar)
        beklenen = {o["girdi"]: o["beklenen"] for o in s.sinav}
        self.sunucu.yanitlayici = lambda g: beklenen[g]
        with mock.patch.object(yerel, "vram_mb", return_value=7700):
            kod, out, _ = self.yh("yerel", "sinav", "sinifla", "--yaz", "--dizin", str(self.siniflar))
        self.assertEqual(kod, 0, out)
        n = len(s.sinav)
        s = yerel.sinif_yukle("sinifla", self.siniflar)
        self.assertEqual((s.model, s.dogruluk), ("sahte-model-7b", 1.0))
        self.assertIn(f"doğru {n}/{n}", s.gerekce)
        kod, out, _ = self.yh("yerel", "tablo", "--dizin", str(self.siniflar))
        self.assertEqual(kod, 0)
        self.assertRegex(out, rf"\| sinifla \| sahte-model-7b \| {n}/{n} \| {n}/{n} \(100%\) \| [0-9.]+ \| 7700 \|")

    def test_sinav_yaz_sinirla_reddedilir(self) -> None:
        once = (self.siniflar / "sinifla" / "ayar.md").read_bytes()
        kod, out, err = self.yh("yerel", "sinav", "sinifla", "--sinir", "3", "--yaz", "--dizin", str(self.siniflar))
        self.assertNotEqual(kod, 0)
        self.assertIn("--sinir", out + err)
        self.assertEqual((self.siniflar / "sinifla" / "ayar.md").read_bytes(), once)

    def test_sinav_yazsiz_ayara_dokunmaz(self) -> None:
        s = yerel.sinif_yukle("sinifla", self.siniflar)
        beklenen = {o["girdi"]: o["beklenen"] for o in s.sinav}
        self.sunucu.yanitlayici = lambda g: beklenen[g]
        once = (self.siniflar / "sinifla" / "ayar.md").read_bytes()
        with mock.patch.object(yerel, "vram_mb", return_value=None):
            self.assertEqual(self.yh("yerel", "sinav", "sinifla", "--sinir", "2", "--dizin", str(self.siniflar))[0], 0)
        self.assertEqual((self.siniflar / "sinifla" / "ayar.md").read_bytes(), once)

    def test_yokla_json_ve_sunucu_yok(self) -> None:
        self.sunucu.yanitlar = [{"sayi": 5}, "mavi"]
        with mock.patch.object(yerel, "vram_mb", return_value=None):
            kod, out, _ = self.yh("yerel", "yokla", "--json")
        self.assertEqual((kod, json.loads(out)["json_schema"]), (0, True))
        with mock.patch.dict(os.environ, {yerel.ADRES_ORTAMI: f"http://127.0.0.1:{_bos_port()}/v1"}):
            self.assertEqual(self.yh("yerel", "yokla")[0], 1)


if __name__ == "__main__":
    unittest.main()
