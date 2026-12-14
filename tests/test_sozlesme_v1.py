"""P06: dış sözleşme v1. Dört uç örnek haritada çalışır; her alanın varlığı ve tipi `docs/sozlesme.v1.md`'deki tablolarla
denetlenir (dış kütüphane yok). Şema bu dosyada elle yazılıdır; belgedeki tablo bu şemanın aynısı olmalıdır."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import re
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import cli, fikir, islem, kutu
from yolharitasi.eko import katalog
from yolharitasi.harita import Harita
from yolharitasi.sira import imlec

BELGE = Path(__file__).resolve().parents[1] / "docs" / "sozlesme.v1.md"

KISA = {"id": "metin", "kod": "metin", "baslik": "metin", "yol": "metin"}


def _alt(on: str, alanlar: dict[str, str]) -> dict[str, str]:
    return {f"{on}.{k}": v for k, v in alanlar.items()}


SEMALAR: dict[str, dict[str, str]] = {
    "yh sor durum --json": {
        "sozlesme": "metin", "sema": "tamsayı", "var": "mantıksal", "uretildi": "metin", "proje": "metin", "yuzde": "tamsayı",
        "sayilar": "nesne", "sayilar.toplam": "tamsayı", "sayilar.biten": "tamsayı", "sayilar.soru": "tamsayı",
        "sayilar.engelli": "tamsayı", "sayilar.acik_sorun": "tamsayı",
        "yapilan": "liste", **_alt("yapilan[]", KISA),
        "siradaki": "nesne | null", **_alt("siradaki", KISA),
        "sorular": "liste", **_alt("sorular[]", {**KISA, "soru": "metin"}),
        "sorunlar": "liste", **_alt("sorunlar[]", {"id": "metin", "tur": "metin", "baslik": "metin", "madde": "metin"}),
    },
    "yh sor projeler --json": {
        "sozlesme": "metin", "sema": "tamsayı", "var": "mantıksal", "uretildi": "metin",
        "projeler": "liste", **_alt("projeler[]", {"ad": "metin", "tur": "metin", "aciklama": "metin", "etiketler": "liste",
                                                    "durum": "metin", "gorunen": "metin"}),
        "hatalar": "liste",
    },
    "yh kutu --json": {
        "sozlesme": "metin",
        "sorular": "liste", **_alt("sorular[]", {
            "kimlik": "metin", "proje": "metin", "kok": "metin", "ajan": "metin", "madde": "metin", "soru": "metin",
            "oneri": "metin", "secenekler": "liste", "serbest": "mantıksal", "zaman": "metin", "durum": "metin",
            "tur": "metin"}),
    },
    "yh fikir baslat --json": {
        "sozlesme": "metin", "kimlik": "metin", "adim": "metin", "bekliyor": "metin", "sorular": "liste",
        "sonraki_komut": "metin", "benzer": "liste",
        **_alt("benzer[]", {"fikir": "metin", "durum": "metin", "benzerlik": "sayı"}), "adimlar": "liste",
    },
    "yh ozet sabah --json": {  # P11
        "sozlesme": "metin", "uretildi": "metin", "bekleyen_sayi": "tamsayı", "ilk_satir": "metin", "maddeler": "liste",
        **_alt("maddeler[]", {"sira": "tamsayı", "proje": "metin", "kod": "metin", "tur": "metin", "metin": "metin"}),
        "son_24_saat": "metin", "metin": "metin", "kelime": "tamsayı",
    },
    "yh gorevler --json": {  # P08
        "sozlesme": "metin", "uretildi": "metin", "projeler": "liste", "hatalar": "liste",
        **{k: v for g in ("calisiyor", "seni_bekliyor", "durdu", "bitti_son_24s") for k, v in {
            g: "liste", **_alt(f"{g}[]", {a: "metin" for a in ("proje", "kod", "baslik", "durum", "bekledigi",
                                                                "son_degisiklik")})}.items()},
    },
}


def _tip_uyar(deger: Any, tip: str) -> bool:
    secenek = [t.strip() for t in tip.split("|")]
    if deger is None:
        return "null" in secenek
    return any(
        (t == "metin" and isinstance(deger, str))
        or (t == "tamsayı" and isinstance(deger, int) and not isinstance(deger, bool))
        or (t == "sayı" and isinstance(deger, int | float) and not isinstance(deger, bool))
        or (t == "mantıksal" and isinstance(deger, bool))
        or (t == "liste" and isinstance(deger, list))
        or (t == "nesne" and isinstance(deger, dict))
        for t in secenek
    )


def _degerler(veri: Any, yol: str) -> list[Any] | None:
    """`a.b` / `a[].b` yolundaki değerler. Ara nesne null ya da liste boşsa [] (denetlenecek değer yok); alan yoksa None."""
    simdiki: list[Any] = [veri]
    for parca in yol.split("."):
        liste = parca.endswith("[]")
        ad = parca.removesuffix("[]")
        sonraki: list[Any] = []
        for d in simdiki:
            if d is None:
                continue
            if not isinstance(d, dict) or ad not in d:
                return None
            sonraki.extend(d[ad] if liste and isinstance(d[ad], list) else [d[ad]])
        simdiki = sonraki
    return simdiki


def denetle(veri: Any, sema: dict[str, str]) -> list[str]:
    """Şemadaki her alan var ve tipi tutuyor mu; hata iletileri (boş = uygun)."""
    hatalar: list[str] = []
    for yol, tip in sema.items():
        degerler = _degerler(veri, yol)
        if degerler is None:
            hatalar.append(f"{yol}: alan yok")
            continue
        hatalar += [f"{yol}: {tip} değil ({type(d).__name__})" for d in degerler if not _tip_uyar(d, tip)]
    if isinstance(veri, dict) and veri.get("sozlesme") != "v1":
        hatalar.append(f"sozlesme: v1 değil ({veri.get('sozlesme')!r})")
    return hatalar


def belge_tablolari() -> dict[str, dict[str, str]]:
    """Belgedeki `## \\`<uç>\\`` bölümlerinin alan tabloları: alan yolu → tip."""
    sonuc: dict[str, dict[str, str]] = {}
    uc = ""
    for satir in BELGE.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^## `(.+)`$", satir):
            uc = m.group(1)
            sonuc[uc] = {}
        elif uc and (m := re.match(r"^\| `([^`]+)` \| ([^|]+?(?: \\\| null)?) \|", satir)):
            sonuc[uc][m.group(1)] = m.group(2).replace("\\|", "|").strip()
    return sonuc


class Sozlesme(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        ev = self._gecici / "yh-ev"
        ev.mkdir()
        yama = mock.patch.dict(os.environ, {"YH_EV": str(ev)})
        yama.start()
        self.addCleanup(yama.stop)
        ayar = self.ayar
        h = Harita.yukle(ayar)
        sirada = imlec(h)
        assert sirada is not None
        islem.basla(ayar, sirada.id, oturum="o1")  # yapilan dolu
        baska = next(m.id for m in h.maddeler.values() if m.yaprak and m.kutu == " " and m.id != sirada.id)
        islem.sorun(ayar, baska, "deneme sorunu", "engel", belirti="test")  # sorunlar dolu (başka madde)
        katalog.proje_ekle(ayar.harita / "eko", {"ad": "demo", "tur": "yazilim", "aciklama": "deneme", "etiketler": ["ornek"]})
        kutu.ekle(ayar.ad, self.kok, "Hangisi?", ["A", "B"], "A", madde="FS-0001", ajan="ajan")
        fikir.ac(ayar, "Ses kaydını sıkıştır")  # benzer dolu

    def calistir(self, *arg: str) -> tuple[int, str, str]:
        cikti, hata = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(hata):
            kod = cli.main(["--kok", str(self.kok), *arg])
        return kod, cikti.getvalue(), hata.getvalue()

    def uc(self, ad: str) -> dict[str, Any]:
        arg = {"yh fikir baslat --json": ("fikir", "baslat", "Ses kaydını sıkıştır", "--json")}.get(
            ad, tuple(ad.split()[1:]))
        kod, cikti, hata = self.calistir(*arg)
        self.assertEqual(kod, 0, hata)
        self.assertEqual(len(cikti.strip().splitlines()), 1, "tek satır JSON")
        veri = json.loads(cikti)
        self.assertIsInstance(veri, dict)
        return veri

    def test_her_uc_v1_ve_alanlari_tutar(self) -> None:
        for ad, sema in SEMALAR.items():
            with self.subTest(uc=ad):
                veri = self.uc(ad)
                self.assertEqual(veri["sozlesme"], "v1")
                self.assertEqual(denetle(veri, sema), [])

    def test_listeler_dolu_denetlendi(self) -> None:
        """Öğe alanları gerçekten denetlensin: örnek veride listeler boş değil."""
        self.assertTrue(self.uc("yh sor durum --json")["yapilan"])
        self.assertTrue(self.uc("yh sor durum --json")["sorunlar"])
        self.assertTrue(self.uc("yh sor projeler --json")["projeler"])
        self.assertTrue(self.uc("yh kutu --json")["sorular"])
        self.assertTrue(self.uc("yh fikir baslat --json")["benzer"])
        self.assertTrue(self.uc("yh ozet sabah --json")["maddeler"])
        gorev = self.uc("yh gorevler --json")
        for g in ("calisiyor", "seni_bekliyor", "durdu"):
            self.assertTrue(gorev[g], g)

    def test_alan_silinir_ya_da_tipi_degisirse_duser(self) -> None:
        for ad, sema in SEMALAR.items():
            veri = self.uc(ad)
            with self.subTest(uc=ad, degisim="silme"):
                eksik = copy.deepcopy(veri)
                anahtar = next(k for k in eksik if k != "sozlesme")
                del eksik[anahtar]
                self.assertIn(f"{anahtar}: alan yok", denetle(eksik, sema))
            with self.subTest(uc=ad, degisim="tip"):
                bozuk = copy.deepcopy(veri)
                anahtar = next(k for k in bozuk if k != "sozlesme")
                bozuk[anahtar] = 3.5 if not isinstance(bozuk[anahtar], float) else "metin"
                self.assertTrue(any(h.startswith(f"{anahtar}: ") for h in denetle(bozuk, sema)))
            with self.subTest(uc=ad, degisim="sürüm"):
                self.assertIn("sozlesme: v1 değil ('v2')", denetle({**veri, "sozlesme": "v2"}, sema))
        icteki = self.uc("yh kutu --json")
        icteki["sorular"][0]["serbest"] = "evet"
        self.assertEqual(denetle(icteki, SEMALAR["yh kutu --json"]), ["sorular[].serbest: mantıksal değil (str)"])

    def test_belge_ile_sema_ayni(self) -> None:
        self.assertEqual(belge_tablolari(), SEMALAR)

    def test_hata_bicimi(self) -> None:
        bos = self._gecici / "proje-degil"
        bos.mkdir()
        for alt in ("durum", "projeler"):
            with self.subTest(alt=alt):
                cikti = io.StringIO()
                with contextlib.redirect_stdout(cikti):
                    kod = cli.main(["--kok", str(bos), "sor", alt, "--json"])
                veri = json.loads(cikti.getvalue())
                self.assertEqual((kod, veri["sozlesme"], veri["sema"], veri["var"]), (2, "v1", 1, False))
                self.assertIsInstance(veri["neden"], str)
        kod, cikti, hata = self.calistir("fikir", "baslat", "", "--json")
        self.assertEqual((kod, cikti), (2, ""))
        self.assertTrue(hata.startswith("yh: fikir notu boş"))

    def test_bos_kutu_da_surumlu(self) -> None:
        kutu.kapat(kutu.bekleyenler()[0]["kimlik"], "A")
        self.assertEqual(self.uc("yh kutu --json"), {"sozlesme": "v1", "sorular": []})


class Denetleyici(unittest.TestCase):
    def test_tipler(self) -> None:
        self.assertTrue(_tip_uyar(None, "nesne | null"))
        self.assertFalse(_tip_uyar(None, "nesne"))
        self.assertFalse(_tip_uyar(True, "tamsayı"))
        self.assertTrue(_tip_uyar(0.5, "sayı"))
        self.assertFalse(_tip_uyar(0.5, "tamsayı"))
        self.assertEqual(_degerler({"a": None}, "a.b"), [])
        self.assertIsNone(_degerler({"a": {}}, "a.b"))
