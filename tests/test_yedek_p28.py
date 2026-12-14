"""P28: `araclar/yedek.py` — sırsız yedek, sha256 listesi, erişilemeyen hedef, saklama kuralı, deneme."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tomllib
import unittest
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi.hata import YhHata
from yolharitasi.katman import onbellek_dizini

KOK = Path(__file__).resolve().parents[1]


def _yukle_yedek():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("araclar_yedek", KOK / "araclar" / "yedek.py")
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules["araclar_yedek"] = modul
    spec.loader.exec_module(modul)
    return modul


yedek = _yukle_yedek()

SIRLAR = ("ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123", "gizli-parola-77", "ntfy-konu-99", "sk-ant-abcdefghijklmnopqrstuvwxyz",
          "kullanici:sifre123@")
SIRLI_TOML = f'''
[yedek_ornek]
github_token = "{SIRLAR[0]}"
password = "{SIRLAR[1]}"
api_key = """
{SIRLAR[3]}
"""
uzak = "https://{SIRLAR[4]}git.example.com/depo.git"
acik_deger = "kalsın"
liste = [
  "a",
  "b",
]
# eski anahtar: {SIRLAR[0]}

[kos2]
ntfy_konu = "{SIRLAR[2]}"
paralel = 2
'''


class SirAyiklama(unittest.TestCase):
    def test_sir_satirlari_cikar_geri_kalan_okunur(self) -> None:
        temiz, cikan = yedek.sirsiz_toml(SIRLI_TOML)
        for s in SIRLAR:
            self.assertNotIn(s, temiz)
        belge = tomllib.loads(temiz)
        self.assertEqual(belge["yedek_ornek"], {"acik_deger": "kalsın", "liste": ["a", "b"]})
        self.assertEqual(belge["kos2"], {"paralel": 2})
        self.assertEqual(set(cikan), {"github_token", "password", "api_key", "uzak", "(satır)", "ntfy_konu"})

    def test_sade_anahtar_adlari_sir_sayilmaz(self) -> None:
        temiz, cikan = yedek.sirsiz_toml('[proje]\nad = "x"\nanahtar_sozcuk = "y"\nmonkey = 1\n')
        self.assertEqual((cikan, tomllib.loads(temiz)["proje"]["monkey"]), ([], 1))


class YedekTaban(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = self._gecici / "yh-ev"
        self.ev.mkdir()
        yama = mock.patch.dict(os.environ, {"YH_EV": str(self.ev)})
        yama.start()
        self.addCleanup(yama.stop)
        self.hedef = self._gecici / "hedef"
        self.hedef.mkdir()
        self.yok = self._gecici / "takili-olmayan-disk"
        self.ayar_ekle(f"\n[yedek]\nhedefler = [{json.dumps(str(self.hedef))}, {json.dumps(str(self.yok))}]\n")
        self.simdi = datetime(2026, 12, 13, 2, 47, 0)

    def ayar_ekle(self, metin: str) -> None:
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + metin, encoding="utf-8", newline="\n")

    def zip_icerigi(self, yol: Path) -> dict[str, bytes]:
        with zipfile.ZipFile(yol) as z:
            return {ad: z.read(ad) for ad in z.namelist()}


class Al(YedekTaban):
    def test_sir_yok_sha_listesi_ve_atlanan_hedef(self) -> None:
        self.ayar_ekle(SIRLI_TOML)
        (self.ev / "kisi.toml").write_text(f'[vekil]\nacik = true\ntoken = "{SIRLAR[0]}"\n', encoding="utf-8")
        harita = self.ayar.harita
        (harita / ".env").write_text(f"GH={SIRLAR[0]}\n", encoding="utf-8")
        (harita / "kararlar").mkdir(exist_ok=True)
        (harita / "kararlar" / "K-0001 deneme.md").write_text("karar\n", encoding="utf-8")
        s = yedek.al(self.ayar, self.simdi, ev=self._gecici / ".home")
        ad = f"yh-yedek-{yedek.proje_adi(self.ayar)}-20261213-024700.zip"
        zip_yolu = self.hedef / yedek.proje_adi(self.ayar) / ad
        self.assertEqual((s.zip, s.hedefler), (ad, [str(zip_yolu)]))
        self.assertEqual(len(s.atlanan_hedef), 1)
        self.assertIn("takili-olmayan-disk: yok ya da erişilemiyor", s.atlanan_hedef[0])
        self.assertTrue(any(x.endswith(".env: adı sır kokuyor") for x in s.atlanan_dosya), s.atlanan_dosya)
        icerik = self.zip_icerigi(zip_yolu)
        on = harita.relative_to(self.kok).as_posix()
        self.assertIn(f"{on}/kararlar/K-0001 deneme.md", icerik)
        for zorunlu in (".yolharitasi.toml", "kullanici/kisi.toml", "beceriler.txt", "SHA256SUMS"):
            self.assertIn(zorunlu, icerik)
        for ad_ic, veri in icerik.items():
            for sir in SIRLAR:
                self.assertNotIn(sir.encode(), veri, f"{sir} {ad_ic} içinde")
        self.assertEqual(tomllib.loads(icerik["kullanici/kisi.toml"].decode()), {"vekil": {"acik": True}})
        ozet = yedek._ozet_oku(icerik["SHA256SUMS"].decode())
        self.assertEqual(set(ozet), set(icerik) - {"SHA256SUMS"})
        self.assertTrue(all(yedek.sha256(icerik[a]) == h for a, h in ozet.items()))
        yan = zip_yolu.with_name(ad + ".sha256").read_text(encoding="utf-8").split()
        self.assertEqual(yan, [yedek.dosya_sha256(zip_yolu), ad])

    def test_hedef_yoksa_ya_da_hicbiri_erisilemezse_hata(self) -> None:
        shutil.rmtree(self.hedef)
        with self.assertRaisesRegex(YhHata, "hiçbir hedefe yazılamadı.*hedef: yok"):
            yedek.al(self.ayar, self.simdi)
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8").replace("[yedek]", "[yedek_eski]"), encoding="utf-8")
        with self.assertRaisesRegex(YhHata, "hedef yok"):
            yedek.al(self.ayar, self.simdi)

    def test_komut_json(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = yedek.main(["al", "--kok", str(self.kok), "--json"])
        self.assertEqual(kod, 0)
        self.assertEqual(len(json.loads(cikti.getvalue())["hedefler"]), 1)


class Saklama(unittest.TestCase):
    BUGUN = date(2026, 12, 13)  # pazar

    def ad(self, z: datetime) -> str:
        return f"yh-yedek-p-{z.strftime('%Y%m%d-%H%M%S')}.zip"

    def test_gun_hafta_ay_kurali(self) -> None:
        adlar = []
        for i in range(500):  # her gün 02:47, ayrıca bugün ve dün ikinci yedek
            g = self.BUGUN - timedelta(days=i)
            adlar.append(self.ad(datetime(g.year, g.month, g.day, 2, 47)))
        adlar += [self.ad(datetime(2026, 12, 13, 14, 0)), self.ad(datetime(2026, 12, 12, 1, 0)), "baska-dosya.zip"]
        tut = yedek.saklanacaklar(adlar, self.BUGUN)
        self.assertIn("baska-dosya.zip", tut)
        tarih = {a: yedek.yedek_zamani(a) for a in tut if yedek.yedek_zamani(a)}
        gunler = sorted({z.date() for z in tarih.values()}, reverse=True)
        # son 14 gün: her gün tam bir yedek, o günün en yenisi
        son14 = [self.BUGUN - timedelta(days=i) for i in range(14)]
        for g in son14:
            self.assertEqual(sum(1 for z in tarih.values() if z.date() == g), 1, g)
        self.assertIn(self.ad(datetime(2026, 12, 13, 14, 0)), tut)
        self.assertNotIn(self.ad(datetime(2026, 12, 13, 2, 47)), tut)
        self.assertNotIn(self.ad(datetime(2026, 12, 12, 1, 0)), tut)
        # 14 günden eski: haftanın ya da ayın en yenisi değilse silinir
        eski = [g for g in gunler if g not in son14]
        for g in eski:
            hafta_son = g + timedelta(days=6 - g.weekday())
            ay_son = (date(g.year + g.month // 12, g.month % 12 + 1, 1) - timedelta(days=1))
            self.assertTrue(g in (hafta_son, ay_son), g)
        # son 8 haftanın her biri temsil edilir; 12 aydan eskisi yok
        haftalar = {z.date().isocalendar()[:2] for z in tarih.values()}
        for i in range(8):
            self.assertIn((self.BUGUN - timedelta(weeks=i)).isocalendar()[:2], haftalar)
        aylar = {(z.year, z.month) for z in tarih.values()}
        self.assertEqual(len(aylar), 12)
        self.assertGreaterEqual(min(aylar), (2026, 1))
        self.assertEqual(len(tut), 1 + 14 + len(eski))

    def test_saklama_uygula_yalniz_yedek_dosyalarini_siler(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            klasor = Path(d)
            eski = self.ad(datetime(2024, 1, 1, 2, 47))
            yeni = self.ad(datetime(2026, 12, 13, 2, 47))
            for ad in (eski, yeni, "not.txt"):
                (klasor / ad).write_bytes(b"x")
            (klasor / f"{eski}.sha256").write_text("x", encoding="utf-8")
            self.assertEqual(yedek.saklama_uygula(klasor, self.BUGUN), [eski])
            self.assertEqual(sorted(p.name for p in klasor.iterdir()), ["not.txt", yeni])


class Dene(YedekTaban):
    def deneme_kaydi(self) -> dict:
        return json.loads((onbellek_dizini(self.ayar) / "yedek_deneme.json").read_text(encoding="utf-8"))

    def test_yedek_yoksa_kaldi(self) -> None:
        k = yedek.dene(self.ayar)
        self.assertEqual((k["sonuc"], k["neden"]), ("kaldi", "erişilebilen hedefte yedek yok"))
        self.assertEqual(self.deneme_kaydi()["sonuc"], "kaldi")

    def test_saglam_yedek_gecer_ve_kayit_yazilir(self) -> None:
        yedek.al(self.ayar, self.simdi)
        k = yedek.dene(self.ayar)
        self.assertEqual(k["sonuc"], "gecti", k)
        self.assertTrue(k["sha256"]["zip_sha256"])
        self.assertEqual(k["denetim"]["hata"], 0)
        self.assertEqual(self.deneme_kaydi()["yedek"], k["yedek"])
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            self.assertEqual(yedek.main(["dene", "--kok", str(self.kok)]), 0)
        self.assertIn("yedek denemesi geçti", cikti.getvalue())

    def test_bozuk_dosya_yakalanir(self) -> None:
        s = yedek.al(self.ayar, self.simdi)
        yol = Path(s.hedefler[0])
        icerik = self.zip_icerigi(yol)
        hedef_ad = next(a for a in icerik if a.endswith(".md"))
        with zipfile.ZipFile(yol, "w") as z:  # içerik değişti, SHA256SUMS eski
            for ad, veri in icerik.items():
                z.writestr(ad, veri + b"bozuldu" if ad == hedef_ad else veri)
        k = yedek.dene(self.ayar)
        self.assertEqual(k["sonuc"], "kaldi")
        self.assertEqual(k["sha256"]["bozuk"], [hedef_ad])
        self.assertFalse(k["sha256"]["zip_sha256"])  # yan dosyadaki zip sha'sı da tutmaz
        self.assertIn("sha256 tutmadı", k["neden"])

    def test_crc_bozuk_zip_dusurmez(self) -> None:
        s = yedek.al(self.ayar, self.simdi)
        yol = Path(s.hedefler[0])
        veri = bytearray(yol.read_bytes())
        with zipfile.ZipFile(yol) as z:
            bilgi = next(i for i in z.infolist() if i.filename.endswith(".md") and i.compress_size > 20)
        bas = bilgi.header_offset + 30 + len(bilgi.filename.encode()) + len(bilgi.extra)
        veri[bas + 5] ^= 0xFF  # sıkıştırılmış veride tek bayt
        yol.write_bytes(bytes(veri))
        k = yedek.dene(self.ayar)
        self.assertEqual(k["sonuc"], "kaldi")
        self.assertIn(bilgi.filename, k["sha256"]["bozuk"])


class GorevBetigi(unittest.TestCase):
    def test_betik_hazir_kurulum_kisinin_elinde(self) -> None:
        metin = (KOK / "araclar" / "yedek-gorev.ps1").read_text(encoding="utf-8")
        self.assertIn("schtasks /Create", metin)
        self.assertIn("yedek.py", metin)
        self.assertIn("[switch]$Kur", metin)
        self.assertIn("yalnız gösterim, -Kur ile kurulur", metin)  # -Kur verilmezse yalnız yazar
        self.assertNotIn(b"\r", (KOK / "araclar" / "yedek-gorev.ps1").read_bytes())
