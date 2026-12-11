"""EKO-BYN-6a: yetenek yayın kapısı."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import cli
from yolharitasi.bilgi import Karar
from yolharitasi.eko import katalog, yetenek
from yolharitasi.hata import YhHata

ADAY = {
    "id": '"plan.ozet"',
    "proje": '"motor"',
    "tur": '"skill"',
    "surum": '"1.0.0"',
    "sha256": f'"{"a" * 64}"',
    "lisans": '"MIT"',
    "durum": '"deneysel"',
    "izin": '{ oku = ["docs"], yaz = [], ag = false, dis_eylem = false }',
    "dogrulama": '{ durum = "gecti", kanit = "test 3/3", sha = "abc1234", tarih = 2026-12-11 }',
    "bagimlilik": '[{ id = "temel", surum = ">=1.0.0" }]',
}


def _git(*argv: str) -> tuple[int, str, str]:
    return (0 if argv[-1] == "abc1234^{commit}" else 128), "", ""


def _karar(kaynak: str = "kisi", soru: str = "'plan.ozet' yeteneği", cevap: str = yetenek.ONAY_CEVABI) -> Karar:
    return Karar("K-0001", Path("K-0001.md"), soru, cevap, "madde", "", "", kaynak, "2026-12-11")


class Yayin(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.dizin = Path(gecici.name)
        (self.dizin / yetenek.YAYIN_DIZINI).mkdir()

    def _aday(self, **degisen: str | None) -> None:
        alanlar = {**ADAY, **degisen}
        metin = "".join(f"{a} = {d}\n" for a, d in alanlar.items() if d is not None)
        (self.dizin / yetenek.YAYIN_DIZINI / "plan.ozet.toml").write_text(metin, encoding="utf-8")

    def _yayimla(self, surum: str = "1.0.0", karar: Karar | None = None) -> Path:
        return yetenek.yayimla(self.dizin, "plan.ozet", surum, _git, [karar or _karar()], "K-0001")

    def _yayimlanan(self) -> list[str]:
        return sorted(y.name for y in (self.dizin / "yayin" / "yayimlanan").glob("*"))

    def test_kosullar_tamsa_hazir_yazilir(self) -> None:
        self._aday()

        hedef = self._yayimla()

        kayit = tomllib.loads(hedef.read_bytes().decode("utf-8"))
        self.assertEqual(kayit["durum"], "hazir")
        self.assertEqual(yetenek.yetenek_dogrula(kayit), [])
        self.assertEqual(kayit["bagimlilik"], [{"id": "temel", "surum": ">=1.0.0"}])
        self.assertEqual(katalog.yukle(self.dizin).hatalar, ())

    def test_eksik_kosul_reddedilir(self) -> None:
        kanitsiz = '{ durum = "yok" }'
        kaldi = ADAY["dogrulama"].replace("gecti", "kaldi")
        commitsiz = ADAY["dogrulama"].replace("abc1234", "def5678")
        for alan, deger in (
            ("lisans", None),
            ("sha256", None),
            ("izin", None),
            ("dogrulama", None),
            ("dogrulama", kanitsiz),
            ("dogrulama", kaldi),
            ("dogrulama", commitsiz),
            ("durum", '"devre-disi"'),
            ("id", '"baska"'),
        ):
            with self.subTest(alan=alan, deger=deger):
                self._aday(**{alan: deger})
                with self.assertRaisesRegex(YhHata, "yayımlanmadı"):
                    self._yayimla()
                self.assertEqual(self._yayimlanan(), [])

    def test_ilk_yayin_yalniz_kisinin_onayiyla(self) -> None:
        self._aday()
        for karar in (
            _karar(kaynak="vekil"),
            _karar(kaynak="operator"),
            _karar(soru="'baska' yeteneği"),
            _karar(cevap="Hayır, bekle"),
        ):
            with self.subTest(karar=karar), self.assertRaisesRegex(YhHata, "kişi onayı"):
                self._yayimla(karar=karar)
        with self.assertRaisesRegex(YhHata, "kişi onayı"):
            yetenek.yayimla(self.dizin, "plan.ozet", "1.0.0", _git)
        self.assertEqual(self._yayimlanan(), [])

    def test_sonraki_surum_onaysiz_ayni_surum_degismez(self) -> None:
        self._aday()
        self._yayimla()
        with self.assertRaisesRegex(YhHata, "zaten yayımlanmış"):
            self._yayimla()
        self._aday(surum='"1.1.0"')

        yetenek.yayimla(self.dizin, "plan.ozet", "1.1.0", _git)

        self.assertEqual(self._yayimlanan(), ["plan.ozet@1.0.0.toml", "plan.ozet@1.1.0.toml"])

    def test_surum_ve_kimlik_denetlenir(self) -> None:
        self._aday()
        with self.assertRaisesRegex(YhHata, "uyuşmuyor"):
            self._yayimla("2.0.0")
        with self.assertRaisesRegex(YhHata, "semver"):
            self._yayimla("1.0")
        with self.assertRaisesRegex(YhHata, "kimliği"):
            yetenek.yayimla(self.dizin, "../kacak", "1.0.0", _git)

class Komut(unittest.TestCase):
    """EKO-BYN-8: `yh eko yetenek yayimla` yayın kapısını çağırır."""

    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        (self.kok / ".yolharitasi.toml").write_text('[proje]\nad = "p"\n', encoding="utf-8")

    def _kos(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", *arg])
        return kod, cikti.getvalue()

    def test_komut_kapiya_gider(self) -> None:
        with mock.patch.object(yetenek, "yayimla") as kapi:
            kod, cikti = self._kos("yetenek", "yayimla", "plan.ozet", "--surum", "1.0.0", "--karar", "K-0001")

        self.assertEqual(kod, 0, cikti)
        self.assertIn("yayımlandı: plan.ozet 1.0.0", cikti)
        dizin, kimlik, surum, _, _, karar = kapi.call_args.args
        self.assertEqual((dizin.name, kimlik, surum, karar), ("eko", "plan.ozet", "1.0.0", "K-0001"))

    def test_red_ve_eksik_arguman(self) -> None:
        for arg, beklenen in (
            (("yetenek", "yayimla", "plan.ozet", "--surum", "1.0.0"), "yetenek adayı yok"),
            (("yetenek", "yayimla", "plan.ozet"), "yh eko yetenek yayimla"),
            (("yetenek", "sil", "plan.ozet", "--surum", "1.0.0"), "yh eko yetenek yayimla"),
            (("beyin", "sablon", "--surum", "1.0.0"), "--surum ve --karar yalnız"),
            (("yetenek", "ara"), "aranan metin boş"),
            (("yetenek", "ara", "plan", "--surum", "1.0.0"), "yh eko yetenek ara"),
        ):
            with self.subTest(arg=arg):
                kod, cikti = self._kos(*arg)
                self.assertNotEqual(kod, 0)
                self.assertIn(beklenen, cikti)


    def test_ara_kisa_ozet_ve_json(self) -> None:
        bulunan = [{"id": "plan.ozet", "ozet": "Plan özetler"}, {"id": "temel", "ozet": ""}]
        with mock.patch.object(yetenek, "ara", return_value=bulunan) as ara:
            kod, cikti = self._kos("yetenek", "ara", "plan")
            kod_json, cikti_json = self._kos("yetenek", "ara", "plan", "--json")

        self.assertEqual((kod, cikti), (0, "plan.ozet · Plan özetler\ntemel\n"))
        self.assertEqual((kod_json, json.loads(cikti_json)), (0, bulunan))
        self.assertEqual(ara.call_args.args[1], "plan")

    def test_ara_sonucsuz(self) -> None:
        self.assertEqual(self._kos("yetenek", "ara", "yok"), (0, "eşleşen hazır yetenek yok\n"))
        self.assertEqual(self._kos("yetenek", "ara", "yok", "--json"), (0, "[]\n"))


class Arama(unittest.TestCase):
    """EKO-BYN-5b: yalnız hazır yetenek bulunur; kimlik ve özet döner."""

    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.dizin = Path(gecici.name)
        (self.dizin / "yayin" / "yayimlanan").mkdir(parents=True)

    def _kayit(self, kimlik: str, surum: str, ozet: str, durum: str = "hazir", klasor: str = "yayin/yayimlanan") -> None:
        alanlar = {**ADAY, "id": f'"{kimlik}"', "surum": f'"{surum}"', "durum": f'"{durum}"', "ozet": f'"{ozet}"'}
        metin = "".join(f"{a} = {d}\n" for a, d in alanlar.items())
        (self.dizin / klasor / f"{kimlik}@{surum}.toml").write_text(metin, encoding="utf-8")

    def test_son_hazir_surumun_kimlik_ve_ozeti(self) -> None:
        self._kayit("plan.ozet", "1.2.0", "Eski özet")
        self._kayit("plan.ozet", "1.10.0", "İş planı özetler")
        self._kayit("plan.ozet", "2.0.0-rc.1", "Deneme özeti")
        self._kayit("ag.onar", "1.0.0", "Ağ onarır")
        self._kayit("plan.taslak", "1.0.0", "İş taslağı", durum="taslak")
        self._kayit("plan.aday", "1.0.0", "İş adayı", klasor="yayin")

        beklenen = [{"id": "plan.ozet", "ozet": "İş planı özetler"}]
        self.assertEqual(yetenek.ara(self.dizin, "iş PLAN"), beklenen)
        self.assertEqual(yetenek.ara(self.dizin, "eski"), [])
        self.assertEqual([b["id"] for b in yetenek.ara(self.dizin, "motor skill")], ["ag.onar", "plan.ozet"])

    def test_bos_metin_reddedilir(self) -> None:
        with self.assertRaisesRegex(YhHata, "boş"):
            yetenek.ara(self.dizin, "  ")


class Secim(unittest.TestCase):
    """EKO-BYN-6b: yalnız hazır ve sürümü uyan yetenek seçilir."""

    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.dizin = Path(gecici.name)
        (self.dizin / "yayin" / "yayimlanan").mkdir(parents=True)

    def _kayit(self, surum: str, durum: str = "hazir", ad: str = "", klasor: str = "yayin/yayimlanan") -> None:
        alanlar = {**ADAY, "surum": f'"{surum}"', "durum": f'"{durum}"'}
        metin = "".join(f"{a} = {d}\n" for a, d in alanlar.items())
        (self.dizin / klasor / (ad or f"plan.ozet@{surum}.toml")).write_text(metin, encoding="utf-8")

    def _secilen(self, aralik: str = "") -> str | None:
        kayit = yetenek.sec(self.dizin, "plan.ozet", aralik)
        return kayit and kayit["surum"]

    def test_aralikta_en_yuksek_surum(self) -> None:
        for surum in ("0.2.0", "0.2.5", "0.3.0", "1.2.0", "1.10.0", "2.0.0-rc.1"):
            self._kayit(surum)
        for aralik, beklenen in (
            ("", "1.10.0"),
            (">=1.0.0,<2.0.0", "1.10.0"),
            ("<1.10.0", "1.2.0"),
            ("^0.2.0", "0.2.5"),
            ("~1.2.0", "1.2.0"),
            ("^1.2.0", "1.10.0"),
            ("0.3.0", "0.3.0"),
            (">=2.0.0-rc.1", "2.0.0-rc.1"),
            (">=2.0.0", None),
        ):
            with self.subTest(aralik=aralik):
                self.assertEqual(self._secilen(aralik), beklenen)

    def test_hazir_olmayan_secilmez(self) -> None:
        self._kayit("1.0.0")
        for surum, durum in (("1.1.0", "taslak"), ("1.2.0", "deneysel"), ("1.3.0", "devre-disi")):
            self._kayit(surum, durum)
        self._kayit("1.4.0", ad="plan.ozet@9.9.9.toml")  # dosya adı tutmuyor
        self._kayit("1.5.0", ad="plan.ozet.toml", klasor="yayin")  # aday
        (self.dizin / "yayin" / "yayimlanan" / "plan.ozet@1.6.0.toml").write_text("bozuk =", encoding="utf-8")

        self.assertEqual(self._secilen(), "1.0.0")
        self.assertIsNone(self._secilen(">1.0.0"))

    def test_bozuk_istek_reddedilir(self) -> None:
        with self.assertRaisesRegex(YhHata, "sürüm aralığı"):
            self._secilen("en yeni")
        with self.assertRaisesRegex(YhHata, "kimliği"):
            yetenek.sec(self.dizin, "../kacak")


if __name__ == "__main__":
    unittest.main()
