"""EKO-KPT-7a: İş Listesi, Git / Ortak Depolar, Bilgi ve Kararlar, Skills / MCP / Hooks, Modeller, Ayarlar."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import haritaveri

KOKPIT = Path(__file__).resolve().parents[1] / "harita" / "kokpit.js"
ADLAR = ("islerPanel", "depolarPanel", "bilgiPanel", "araclarPanel", "modellerPanel", "ayarlarPanel")
VERI = {
    "yol": [
        {"kod": "A-1", "baslik": "üst", "durum": "/", "ust": ""},
        {"kod": "A-1a", "baslik": "<b>alt</b>", "durum": " ", "ust": "A-1"},
        {"kod": "A-2", "baslik": "biten", "durum": "x", "ust": ""},
    ],
    "serit": {"dal": "main"},
    "pano": {"commitlenmemis": {"sayi": 40, "dosyalar": ["a/b.py"], "son_commit": {"sha": "abc123", "konu": "konu"}}},
    "motorlar": [{"ad": "Yan", "kok": "C:/P/Yan", "kurulu": False, "hata": "klasör yok"}],
    "kararlar": [{"id": "K-0001", "soru": "soru?", "cevap": "evet"}],
    "sorunlar": {"dersler": [{"baslik": "ders bir"}], "ders_sayi": 1},
    "araclar": [{"tur": "skill", "ad": "yh", "kapsam": "proje", "olay": "", "yol": ".claude/skills/yh/SKILL.md"},
                {"tur": "kanca", "ad": "k", "kapsam": "kullanici", "olay": "Stop", "yol": ""}],
    "modeller": {"kademeler": [{"kademe": "sonnet-low", "model": "Sonnet", "efor": "low"}], "varsayilan": "sonnet-low"},
    "ayarlar": [{"ad": "Proje", "deger": "<x>"}],
}


@unittest.skipUnless(shutil.which("node"), "node yok")
class SekmePanelleri(unittest.TestCase):
    def js(self, ifade: str, veri: dict = VERI) -> str:
        kod = f"const k=require({json.dumps(str(KOKPIT))});const v={json.dumps(veri)};process.stdout.write(String({ifade}))"
        return subprocess.run(["node", "-e", kod], capture_output=True, encoding="utf-8", check=True).stdout

    def test_is_listesi_yalniz_acik_yaprak(self) -> None:
        h = self.js("k.islerPanel(v)")
        self.assertIn("A-1a", h)
        self.assertNotIn("<b>alt</b>", h)
        self.assertNotIn("biten</", h)
        self.assertNotIn(">A-1<", h)

    def test_icerik(self) -> None:
        beklenen = {
            "depolarPanel": ("abc123", "a/b.py", "+ 39 tane daha", "klasör yok"),
            "bilgiPanel": ('data-tur="karar"', "Cevap: evet", 'data-tur="ders"'),
            "araclarPanel": ('data-yol=".claude/skills/yh/SKILL.md"', "Stop", "MCP sunucuları (0)"),
            "modellerPanel": ("Sonnet", "efor low", "varsayılan"),
            "ayarlarPanel": ("&lt;x&gt;",),
        }
        for ad, parcalar in beklenen.items():
            h = self.js(f"k.{ad}(v)")
            for parca in parcalar:
                self.assertIn(parca, h, ad)

    def test_veri_yoksa_sekme_yok(self) -> None:
        for ad in ADLAR:
            self.assertEqual(self.js(f"k.{ad}(v)", {}), "", ad)

    def test_yerlesimde_alti_sekme_yoldan_sonra(self) -> None:
        h = self.js("k.yerlesimHtml(v,{},null)")
        yol = h.index('data-panel="yol"')
        for kimlik in ("isler", "depolar", "bilgi", "araclar", "modeller", "ayarlar"):
            self.assertGreater(h.index(f'data-panel="{kimlik}"'), yol, kimlik)


class SekmeVerisi(KasaTesti):
    def test_kanca_komutu_ve_ham_ayar_cikmaz(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        claude = Path(t.name) / ".claude"
        claude.mkdir()
        (claude / "settings.json").write_text(
            json.dumps({"hooks": {"Stop": [{"hooks": [{"command": "node kanca.js --token GIZLI"}]}]}}), encoding="utf-8"
        )
        kalemler = haritaveri.araclar(self.ayar, Path(t.name))
        self.assertIn({"tur": "kanca", "ad": "kanca", "kapsam": "kullanici", "olay": "Stop", "yol": ""}, kalemler)
        self.assertNotIn("GIZLI", json.dumps(kalemler))
        ayar = self.ayar  # her erişim ayarı yeniden okur
        ayar.ham["eko"] = {"gitea_adres": "http://GIZLI"}
        ayar.ham["git"] = {"saglayici": "gitea", "adres": "http://GIZLI"}
        satirlar = haritaveri.ayarlar(ayar)
        self.assertIn({"ad": "Git sağlayıcı", "deger": "gitea"}, satirlar)  # değiştirilen ayar okundu
        self.assertNotIn("GIZLI", json.dumps(satirlar))

    def test_kosu_dallari_makineye_gore(self) -> None:
        ayar = self.ayar  # her erişim ayarı yeniden okur

        def dallar() -> dict[str, str]:
            return {s["ad"]: s["deger"] for s in haritaveri.ayarlar(ayar) if s["ad"].startswith("Koşunun")}

        ayar.ham["kos"] = {"yalniz": ["AAA"]}
        self.assertEqual(dallar(), {"Koşunun aldığı dallar": "AAA"})
        ayar.ham["kos"]["makine"] = {
            "bir": {"yalniz": []},
            "iki": {"yalniz": ["BBB", "CCC"], "bosta_hepsi": True},
            "uc": {},
        }
        self.assertEqual(
            dallar(),
            {
                "Koşunun aldığı dallar (öteki makineler)": "AAA",
                "Koşunun aldığı dallar (bir)": "hepsi",
                "Koşunun aldığı dallar (iki)": "BBB, CCC (boş kalınca hepsi)",
                "Koşunun aldığı dallar (uc)": "AAA",
            },
        )

    def test_modeller(self) -> None:
        m = haritaveri.modeller(self.ayar)
        self.assertIn(m["varsayilan"], [x["kademe"] for x in m["kademeler"]])


if __name__ == "__main__":
    unittest.main()
