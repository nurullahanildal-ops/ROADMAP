"""MOT-BAS-38b: gitleaks / osv-scanner kuruluysa `yh guvenlik tara` içinde çalışır, çıktı bulguya döner; kurmak kişiye."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import guvenlik, hat, islem, olay

# Sahte gizli değer parça parça: bu dosya taranınca kendisi bulgu vermesin.
GIZLI = "ghp_" + "Zx9Q" * 9

GITLEAKS = [
    {
        "RuleID": "github-pat",
        "Description": "GitHub Personal Access Token",
        "File": "app/istemci.py",
        "StartLine": 3,
        "Secret": GIZLI,
        "Match": f"token = '{GIZLI}'",
        "Commit": "",
    },
    {
        "RuleID": "github-pat",
        "Description": "GitHub Personal Access Token",
        "File": "eski/ayar.py",
        "StartLine": 9,
        "Secret": GIZLI,
        "Match": GIZLI,
        "Commit": "a1b2c3d4e5f6",
    },
    {"RuleID": "generic-api-key", "Description": "Generic API Key", "File": "app/x.py", "StartLine": 1, "Secret": GIZLI},
]

OSV = {
    "results": [
        {
            "source": {"path": "PLACEHOLDER/package-lock.json", "type": "lockfile"},
            "packages": [
                {
                    "package": {"name": "lodash", "version": "4.17.20", "ecosystem": "npm"},
                    "vulnerabilities": [{"id": "GHSA-35jh-r3h4-6jhm", "summary": "Command injection"}],
                    "groups": [{"ids": ["GHSA-35jh-r3h4-6jhm", "CVE-2021-23337"], "max_severity": "7.2"}],
                },
                {
                    "package": {"name": "minimist", "version": "1.2.5", "ecosystem": "npm"},
                    "vulnerabilities": [{"id": "GHSA-xvch-5gv4-984h", "database_specific": {"severity": "CRITICAL"}}],
                    "groups": [{"ids": ["GHSA-xvch-5gv4-984h"], "max_severity": ""}],
                },
                {"package": {"name": "temiz", "version": "1.0.0", "ecosystem": "npm"}, "vulnerabilities": []},
            ],
        }
    ]
}


class DisAracTesti(KasaTesti):
    def sahte(self, kurulu: tuple[str, ...], gitleaks: object = None, osv: object = None, rc: int = 0) -> list[list[str]]:
        """`_bul` / `_kos` yerine sahte: kurulu araçlar gerçek biçimde JSON verir. Çalışan komutlar döner."""
        komutlar: list[list[str]] = []

        def kos(komut: list[str], kok: Path) -> tuple[int, str, str]:
            komutlar.append(komut)
            if "detect" in komut:
                rapor = Path(komut[komut.index("--report-path") + 1])
                rapor.write_text(json.dumps(gitleaks if gitleaks is not None else []), encoding="utf-8")
                return rc, "", ""
            metin = json.dumps(osv).replace("PLACEHOLDER", json.dumps(str(kok))[1:-1]) if osv is not None else ""
            return (1 if osv else rc), metin, ""

        for hedef, yerine in (("_bul", lambda ad: f"C:/araclar/{ad}.exe" if ad in kurulu else ""), ("_kos", kos)):
            p = mock.patch.object(guvenlik, hedef, side_effect=yerine)
            p.start()
            self.addCleanup(p.stop)
        return komutlar

    def hat_kur(self) -> str:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        m = hat._asama(self.harita(), "guvenlik")
        assert m is not None
        return str(m.id)

    def test_kurulu_degilse_kurulum_kisiye_onerilir_calistirilmaz(self) -> None:
        komutlar = self.sahte(())
        cikti = guvenlik.tara(self.ayar, kuru=True)
        self.assertEqual(komutlar, [], "kurulu olmayan araç çalışmaz, yh kurmaz")
        self.assertIn("gitleaks kurulu değil (kurmak kişiye: go install", cikti)
        self.assertIn("osv-scanner kurulu değil (kurmak kişiye:", cikti)

    def test_gitleaks_ciktisi_bulguya_doner_gizli_deger_yazilmaz(self) -> None:
        aid = self.hat_kur()
        komutlar = self.sahte(("gitleaks",), gitleaks=GITLEAKS)
        cikti = guvenlik.tara(self.ayar)
        self.assertIn("--redact", komutlar[0])
        self.assertIn("--no-git", komutlar[0], "git deposu değil: çalışma ağacı taranır")
        h = self.harita()
        s = {x.baslik: x for x in h.sorunlar.values()}
        pat = s["gitleaks: GitHub Personal Access Token (2 yer)"]
        self.assertEqual(pat.ciddiyet, "kritik")
        self.assertEqual(s["gitleaks: Generic API Key (1 yer)"].ciddiyet, "yuksek", "sezgisel kural kritik değil")
        govde = pat.yol.read_text(encoding="utf-8")
        self.assertIn("app/istemci.py:3", govde)
        self.assertIn("eski/ayar.py:9@a1b2c3d", govde, "git geçmişindeki bulgu commit ile")
        self.assertIn("geçmişten temizle", govde)
        self.assertIn("yh guvenlik tara (gitleaks)", govde, "kanıt kaynağı araç")
        metin = "\n".join(x.yol.read_text(encoding="utf-8") for x in h.sorunlar.values())
        self.assertNotIn(GIZLI, metin + cikti, "gizli değer kayda / çıktıya yazılmaz")
        self.assertEqual(h.etkin(h.madde(aid)), "!", "kritik dış bulgu aşamayı durdurur")
        self.assertIn("gitleaks çalıştı: 3 bulgu", cikti)
        self.assertEqual(
            [o.get("dis") for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "guvenlik_tara"], [["gitleaks"]]
        )

    def test_osv_ciktisi_paket_basina_bulgu_ciddiyet_cvss_ya_da_etiket(self) -> None:
        self.hat_kur()
        self.yaz_lock()
        self.sahte(("osv-scanner",), osv=OSV)
        cikti = guvenlik.tara(self.ayar)
        s = {x.baslik: x for x in self.harita().sorunlar.values()}
        self.assertEqual(s["Bağımlılık açığı: lodash (npm) · 1 açık"].ciddiyet, "yuksek", "CVSS 7.2")
        self.assertEqual(s["Bağımlılık açığı: minimist (npm) · 1 açık"].ciddiyet, "kritik", "puan yok: etiket")
        self.assertEqual(len(s), 2, "açıksız paket bulgu değil")
        govde = s["Bağımlılık açığı: lodash (npm) · 1 açık"].yol.read_text(encoding="utf-8")
        self.assertIn("package-lock.json", govde)
        self.assertNotIn(str(self.kok), govde, "yer köke göreli")
        self.assertIn("GHSA-35jh-r3h4-6jhm", govde)
        self.assertIn("osv-scanner çalıştı: 2 açıklı paket", cikti)
        guvenlik.tara(self.ayar)
        self.assertEqual(len(self.harita().sorunlar), 2, "yeniden tarama çoğaltmaz")

    def yaz_lock(self) -> None:
        (self.kok / "package-lock.json").write_text("{}\n", encoding="utf-8")

    def test_yh_ile_ayni_yer_yinelenmez(self) -> None:
        aws = "AKIA" + "Q7ZP" * 4
        (self.kok / "app").mkdir(exist_ok=True)
        (self.kok / "app/ayar.py").write_text(f'AWS_ID = "{aws}"\n', encoding="utf-8")
        ayni = [{"RuleID": "aws-access-token", "Description": "AWS", "File": "app/ayar.py", "StartLine": 1, "Secret": aws}]
        self.sahte(("gitleaks",), gitleaks=ayni)
        cikti = guvenlik.tara(self.ayar, kuru=True)
        self.assertIn("Kodda gizli bilgi: AWS erişim anahtarı", cikti)
        self.assertNotIn("gitleaks: AWS", cikti, "yh'nin bulduğu yer ikinci kez yazılmaz")
        self.assertNotIn(aws, cikti)

    def test_arac_hatasi_ya_da_bozuk_cikti_taramayi_durdurmaz(self) -> None:
        def kos(komut: list[str], kok: Path) -> tuple[int, str, str]:
            if "detect" in komut:
                Path(komut[komut.index("--report-path") + 1]).write_text("{bozuk", encoding="utf-8")
                return 0, "", ""
            return 2, "", "osv çöktü"

        with (
            mock.patch.object(guvenlik, "_bul", side_effect=lambda ad: ad),
            mock.patch.object(guvenlik, "_kos", side_effect=kos),
        ):
            cikti = guvenlik.tara(self.ayar, kuru=True)
            self.assertIn("gitleaks çıktısı okunamadı: JSONDecodeError", cikti)
            self.assertIn("osv-scanner hata verdi (çıkış 2): osv çöktü", cikti)
            self.assertIn("Güvenlik taraması: 0 açık", cikti)
        with (
            mock.patch.object(guvenlik, "_bul", side_effect=lambda ad: ad),
            mock.patch.object(guvenlik, "_kos", return_value=(128, "", "")),
        ):
            self.assertIn("osv-scanner çalıştı: paket / kilit dosyası yok", guvenlik.tara(self.ayar, kuru=True))

    def test_ayristiricilar_bozuk_girdiye_dayanikli(self) -> None:
        self.assertEqual(guvenlik.gitleaks_coz({"x": 1}, self.kok), [])
        self.assertEqual(guvenlik.gitleaks_coz(["x", 3], self.kok), [])
        self.assertEqual(guvenlik.osv_coz([], self.kok), [])
        self.assertEqual(guvenlik.osv_coz({"results": [{"packages": [{"package": {}}]}]}, self.kok), [])


if __name__ == "__main__":
    import unittest

    unittest.main()
