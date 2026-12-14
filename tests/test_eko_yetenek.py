"""EKO-BYN-2a: yetenek envanteri kaydı."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from yolharitasi import cli
from yolharitasi.eko import sema, yetenek


def _yaz(yol: Path, metin: str) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8")


class YetenekKaydi(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.proje, self.ev, self.dizin = kok / "proje", kok / "ev", kok / "harita" / "eko"

    def _kaydet(self) -> tuple[yetenek.Dokum, str]:
        dokum = yetenek.kaydet(self.proje, self.dizin, self.ev)
        return dokum, (self.dizin / yetenek.DOSYA).read_bytes().decode("utf-8")

    def test_dort_tur_semaya_uygun_yazilir(self) -> None:
        kanca = {"hooks": [{"type": "command", "command": "py C:/gizli/yer/bekci.py"}]}
        _yaz(
            self.proje / ".claude" / "settings.json",
            json.dumps({"hooks": {"PreToolUse": [kanca], "Stop": [kanca]}, "enabledPlugins": {"x@y": True}}),
        )
        _yaz(self.proje / ".mcp.json", json.dumps({"mcpServers": {"ara": {}}}))
        _yaz(self.proje / ".claude" / "skills" / "plan" / "SKILL.md", "---\nname: plan\n---\n")
        _yaz(self.ev / ".claude" / "skills" / "plan" / "SKILL.md", "---\nname: plan\n---\n")
        _yaz(self.ev / ".claude" / "agents" / "usta.md", "---\nname: usta\n---\n")

        dokum, metin = self._kaydet()

        belge = tomllib.loads(metin)
        self.assertEqual(sema.dogrula(belge), [])
        self.assertEqual(belge["skill"], [{"ad": "plan", "kapsam": "kullanici, proje"}])
        self.assertEqual(belge["mcp"], [{"ad": "ara", "aciklama": "proje"}])
        self.assertEqual(belge["ajan"], [{"ad": "usta", "aciklama": "kullanici"}])
        self.assertEqual([(h["ad"], h["olay"]) for h in belge["hook"]], [("bekci", "PreToolUse"), ("bekci", "Stop")])
        self.assertNotIn("gizli", metin)
        self.assertNotIn("x@y", metin)
        self.assertNotIn("\r", metin)
        self.assertEqual(dokum.atlanan, ())

    def test_semaya_uymayan_ad_atlanir_ve_bildirilir(self) -> None:
        _yaz(self.proje / ".mcp.json", json.dumps({"mcpServers": {"a/b": {}, "iyi": {}}}))

        dokum, metin = self._kaydet()

        self.assertEqual([k["ad"] for _, k in dokum.kayitlar], ["iyi"])
        self.assertEqual(len(dokum.atlanan), 1)
        self.assertEqual(sema.dogrula(tomllib.loads(metin)), [])

    def test_bos_envanter_gecerli_belge(self) -> None:
        _, metin = self._kaydet()

        self.assertEqual(sema.dogrula(tomllib.loads(metin)), [])


class YinelemeRaporu(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.proje, self.ev, self.dizin = kok / "proje", kok / "ev", kok / "harita" / "eko"

    def _skill(self, kok: Path, klasor: str, ad: str, aciklama: str, govde: str = "") -> Path:
        yol = kok / ".claude" / "skills" / klasor / "SKILL.md"
        _yaz(yol, f"---\nname: {ad}\ndescription: {aciklama}\n---\n{govde}")
        return yol

    def _bulgular(self) -> list[tuple[str, tuple[str, ...], tuple[str, ...]]]:
        dokum = yetenek.kaydet(self.proje, self.dizin, self.ev)
        return [(y.tur, y.olcutler, y.kopyalar) for y in dokum.yinelenen]

    def test_ayni_skill_iki_kapsamda_tek_bulgu_ve_silinmez(self) -> None:
        yollar = [self._skill(k, "plan", "plan", "Plan yapar") for k in (self.proje, self.ev)]

        dokum = yetenek.kaydet(self.proje, self.dizin, self.ev)

        (bulgu,) = dokum.yinelenen
        self.assertEqual(bulgu.olcutler, ("ad", "içerik", "işlev"))
        self.assertEqual(bulgu.kopyalar, ("plan (kullanici)", "plan (proje)"))
        self.assertIn("kullanıcı düzeyi", bulgu.oneri)
        self.assertTrue(all(y.is_file() for y in yollar))
        metin = (self.dizin / yetenek.RAPOR).read_bytes().decode("utf-8")
        self.assertIn("plan (proje)", metin)
        self.assertNotIn(str(self.proje.parent), metin)
        self.assertNotIn("\r", metin)

    def test_ayni_ad_farkli_icerik_elle_karsilastirilir(self) -> None:
        self._skill(self.proje, "plan", "plan", "Proje planı", "a")
        self._skill(self.ev, "plan", "plan", "Genel plan", "b")

        (bulgu,) = yetenek.kaydet(self.proje, self.dizin, self.ev).yinelenen

        self.assertEqual(bulgu.olcutler, ("ad",))
        self.assertIn("elle", bulgu.oneri)

    def test_farkli_adda_ayni_islev(self) -> None:
        self._skill(self.proje, "plan", "plan", ">\n  Plan\n  yapar")
        self._skill(self.ev, "tasarla", "tasarla", "plan yapar")

        self.assertEqual(self._bulgular(), [("skill", ("işlev",), ("plan (proje)", "tasarla (kullanici)"))])

    def test_mcp_ve_kanca_icerikten_yakalanir(self) -> None:
        sunucu = {"command": "node", "args": ["sunucu.js"]}
        _yaz(self.proje / ".mcp.json", json.dumps({"mcpServers": {"ara": sunucu}}))
        _yaz(self.ev / ".claude.json", json.dumps({"mcpServers": {"bul": sunucu}}))
        uzun = "py -m arac kanca " + "x" * 100
        for kok, ek in ((self.proje, "bir"), (self.ev, "iki")):
            kancalar = [{"hooks": [{"type": "command", "command": k} for k in (uzun + ek, "py bekci.py")]}]
            _yaz(kok / ".claude" / "settings.json", json.dumps({"hooks": {"Stop": kancalar}}))

        self.assertEqual(
            self._bulgular(),
            [
                ("hook", ("içerik",), ("bekci (kullanici, Stop)", "bekci (proje, Stop)")),
                ("mcp", ("içerik",), ("ara (proje)", "bul (kullanici)")),
            ],
        )

    def test_ev_ile_proje_ayni_dizinse_yineleme_yok(self) -> None:
        self._skill(self.proje, "plan", "plan", "Plan yapar")

        dokum = yetenek.kaydet(self.proje, self.dizin, self.proje)

        self.assertEqual(dokum.yinelenen, ())
        self.assertIn("Yineleme yok.", (self.dizin / yetenek.RAPOR).read_text(encoding="utf-8"))

_KAYIT = """
id = "motor.mesh-onar"
proje = "motor"
modul = "mesh"
tur = "skill"
surum = "1.2.0"
sha256 = "%s"
ozet = "Ağ onarır"
girdi = ["stl"]
cikti = ["stl"]
gerek = ["python"]
donanim = []
bagimlilik = [{ id = "motor.mesh-oku", surum = ">=1.0.0,<2.0.0" }]
lisans = "MIT"
durum = "hazir"
izin = { oku = ["girdi"], yaz = ["cikti"], ag = false, dis_eylem = false }
dogrulama = { durum = "gecti", kanit = "test 5/5", sha = "abc1234", tarih = 2026-12-11 }
""" % ("a" * 64)


class KancaEslemesi(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.proje, self.ev, self.dizin = kok / "proje", kok / "ev", kok / "harita" / "eko"

    def _ayar(self, kok: Path, olaylar: dict[str, list[tuple[str, str]]]) -> Path:
        yol = kok / ".claude" / "settings.json"
        kancalar = {
            olay: [{"matcher": m, "hooks": [{"type": "command", "command": k}]} for m, k in kayitlar]
            for olay, kayitlar in olaylar.items()
        }
        _yaz(yol, json.dumps({"hooks": kancalar}))
        return yol

    def _rapor(self) -> str:
        yetenek.kaydet(self.proje, self.dizin, self.ev)
        return (self.dizin / yetenek.KANCALAR).read_bytes().decode("utf-8")

    def test_olaya_gore_eslesme_ve_komut_yazilmaz(self) -> None:
        self._ayar(self.proje, {"PreToolUse": [("Bash", "py C:/gizli/bekci.py")], "Stop": [("", "py son.py")]})

        rapor = self._rapor()

        self.assertIn("## PreToolUse\n\n- bekci (proje) · eşleştirici: `Bash`\n", rapor)
        self.assertIn("## Stop\n\n- son (proje)\n", rapor)
        self.assertNotIn("gizli", rapor)
        self.assertNotIn("eşleştirici yok", rapor)
        self.assertNotIn("\r", rapor)

    def test_eslestiricisiz_arac_kancasi_isaretlenir(self) -> None:
        self._ayar(self.proje, {"PreToolUse": [("", "py a.py")], "PostToolUse": [("*", "py b.py")]})

        rapor = self._rapor()

        self.assertIn("- a (proje) · eşleştirici yok: her araç çağrısında çalışır", rapor)
        self.assertIn("- b (proje) · eşleştirici yok: her araç çağrısında çalışır", rapor)

    def test_ayni_kanca_iki_kez_raporlanir_ayar_degismez(self) -> None:
        yol = self._ayar(self.proje, {"Stop": [("", "py bekci.py"), ("", "py bekci.py")]})
        once = yol.read_bytes()

        rapor = self._rapor()

        self.assertIn("- bekci (proje) ×2", rapor)
        self.assertIn("## Yinelenen\n\n- bekci (proje, Stop) + bekci (proje, Stop) → ", rapor)
        self.assertIn("önce fark gösterilir, onay alınır", rapor)
        self.assertEqual(yol.read_bytes(), once)

    def test_kanca_yoksa_bos_rapor(self) -> None:
        self.assertIn("Kanca yok.", self._rapor())


class YetenekSemasi(unittest.TestCase):
    def setUp(self) -> None:
        self.kayit = tomllib.loads(_KAYIT)

    def test_tam_kayit_gecerli(self) -> None:
        self.assertEqual(yetenek.yetenek_dogrula(self.kayit), [])

    def test_taslak_yalniz_zorunlu_alanlarla_gecerli(self) -> None:
        taslak = {a: self.kayit[a] for a in ("id", "proje", "tur", "surum", "izin")} | {"durum": "taslak"}

        self.assertEqual(yetenek.yetenek_dogrula(taslak), [])

    def test_zorunlu_alanlar(self) -> None:
        for alan in ("id", "proje", "tur", "surum", "izin", "durum"):
            eksik = {a: d for a, d in self.kayit.items() if a != alan}
            self.assertEqual(yetenek.yetenek_dogrula(eksik), [f"zorunlu alan eksik: {alan}"])

    def test_bozuk_degerler_reddedilir(self) -> None:
        izin = self.kayit["izin"]
        kanit = self.kayit["dogrulama"]
        for alan, deger in (
            ("id", "A B"),
            ("tur", "eklenti"),
            ("surum", "1.2"),
            ("sha256", "abc"),
            ("durum", "bitti"),
            ("girdi", "stl"),
            ("izin", {a: d for a, d in izin.items() if a != "ag"}),
            ("izin", izin | {"yaz": ["../dis"]}),
            ("izin", izin | {"ag": "evet"}),
            ("bagimlilik", [{"id": "motor.mesh-oku", "surum": "yeni"}]),
            ("dogrulama", {"durum": "gecti"}),
            ("dogrulama", kanit | {"tarih": "dün"}),
            ("lisans", ["MIT"]),
            ("ozet", "bkz. C:/gizli/yer"),
            ("fazla", 1),
        ):
            with self.subTest(alan=alan, deger=deger):
                self.assertNotEqual(yetenek.yetenek_dogrula(self.kayit | {alan: deger}), [])

    def test_tablo_olmayan_kayit_istisna_atmaz(self) -> None:
        self.assertEqual(yetenek.yetenek_dogrula("x"), ["kayıt tablo olmalı"])


class AjanEslemesi(unittest.TestCase):
    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name)
        self.proje, self.ev, self.dizin = kok / "proje", kok / "ev", kok / "harita" / "eko"
        _yaz(
            self.dizin / yetenek.AJANLAR,
            'bicim = 1\n\n[[ajan]]\nad = "Yazılım"\naciklama = "kod test"\nskiller = ["hata-bul", "ara", "yok"]\n'
            '\n[[ajan]]\nad = "Dosya"\naciklama = "dosya klasör"\nskiller = ["duzen"]\n',
        )
        for ad in ("hata-bul", "duzen", "ilgisiz"):
            _yaz(self.ev / ".claude" / "skills" / ad / "SKILL.md", f"---\nname: {ad}\n---\n")
        _yaz(self.proje / ".mcp.json", json.dumps({"mcpServers": {"ara": {}, "baska": {}}}))

    def _satirlar(self, sorgu: str) -> list[str]:
        return yetenek.ajan_satirlari(self.proje, self.dizin, sorgu, self.ev)

    def test_yalniz_eslesen_ajanin_kurulu_adlari(self) -> None:
        self.assertEqual(self._satirlar("Kod testi ekle"), ["ajan: Yazılım · beceri: hata-bul · mcp: ara"])
        self.assertEqual(self._satirlar("Klasör düzeni"), ["ajan: Dosya · beceri: duzen"])

    def test_eslesme_kurulu_ad_ya_da_dosya_yoksa_satir_yok(self) -> None:
        self.assertEqual(self._satirlar("Bahçe sulama"), [])
        self.assertEqual(yetenek.ajan_satirlari(self.proje, self.dizin, "Klasör düzeni", self.proje), [])
        (self.dizin / yetenek.AJANLAR).write_text("bozuk = [", encoding="utf-8")
        self.assertEqual(self._satirlar("Kod testi ekle"), [])

    def test_depo_eslemesi_semaya_uygun_ve_alti_ajanli(self) -> None:
        yol = Path(__file__).resolve().parents[1] / "yol-haritasi" / "eko" / yetenek.AJANLAR
        belge = tomllib.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(sema.dogrula(belge), [])
        self.assertEqual(
            [a["ad"] for a in belge["ajan"]],
            ["Modelleme", "Yazılım", "Altyapı", "Araştırma", "Dosya", "Yönetim"],
        )


class YetenekArama(unittest.TestCase):
    """EKO-BYN-5b: laptop dalındaki arama testleri (2026-12-13 birleştirmede ana dalın koduna uyarlandı)."""

    def setUp(self) -> None:
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        _yaz(self.kok / ".yolharitasi.toml", '[proje]\nharita = "harita"\n')
        self.dizin = self.kok / "harita" / "eko"

    def _yayimlanan(self, kimlik: str, surum: str, ozet: str, durum: str = "hazir") -> None:
        metin = _KAYIT
        for eski, yeni in (
            ('id = "motor.mesh-onar"', f'id = "{kimlik}"'),
            ('surum = "1.2.0"', f'surum = "{surum}"'),
            ('durum = "hazir"', f'durum = "{durum}"'),
        ):
            self.assertIn(eski, metin)
            metin = metin.replace(eski, yeni)
        kayit = tomllib.loads(metin) | {"ozet": ozet}
        yol = self.dizin / yetenek.YAYIN_DIZINI / yetenek.YAYIMLANAN / f"{kimlik}@{surum}.toml"
        _yaz(yol, yetenek._toml(kayit))

    def _komut(self, *arg: str) -> tuple[int, str]:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = cli.main(["--kok", str(self.kok), "eko", "yetenek", *arg])
        return kod, cikti.getvalue()

    def test_yalniz_kimlik_ve_ozet_en_yuksek_surumden(self) -> None:
        self._yayimlanan("a.onar", "1.0.0", "eski özet")
        self._yayimlanan("a.onar", "1.10.0", "İnce duvar ONARIMI")
        self._yayimlanan("a.onar", "2.0.0-rc.1", "ön sürüm")
        self._yayimlanan("b.kes", "1.0.0", "dilimleme")

        self.assertEqual(yetenek.ara(self.dizin, "ince onarımı"), [{"id": "a.onar", "ozet": "İnce duvar ONARIMI"}])
        self.assertEqual(yetenek.ara(self.dizin, "eski"), [])
        self.assertEqual([y["id"] for y in yetenek.ara(self.dizin, "MOTOR")], ["a.onar", "b.kes"])  # proje alanı

    def test_hazir_olmayan_bulunmaz(self) -> None:
        self._yayimlanan("a.onar", "1.0.0", "onarım", durum="devre-disi")
        _yaz(self.dizin / yetenek.YAYIN_DIZINI / "b.kes.toml", _KAYIT)

        self.assertEqual(yetenek.ara(self.dizin, "onar"), [])

    def test_komut_metin_ve_json(self) -> None:
        self._yayimlanan("a.onar", "1.0.0", "onarım")

        self.assertEqual(self._komut("ara", "onar"), (0, "a.onar · onarım\n"))
        kod, cikti = self._komut("ara", "onar", "--json")
        self.assertEqual((kod, json.loads(cikti)), (0, [{"id": "a.onar", "ozet": "onarım"}]))
        self.assertEqual(self._komut("ara", "yokboyle"), (0, "eşleşen hazır yetenek yok\n"))
        self.assertNotEqual(self._komut("ara")[0], 0)


if __name__ == "__main__":
    unittest.main()
