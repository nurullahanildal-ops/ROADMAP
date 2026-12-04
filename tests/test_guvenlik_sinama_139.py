"""MOT-BAS-139 önlem (ders: gerçek projede güvenlik taraması sınama verisindeki sahte anahtarları kritik saydı).

MOT-BAS-127 yh'nin kendi taramasını düzeltti; bu önlem son ağdır: dış araç (gitleaks) da sınama yolundaki biçimli anahtarı
kritik saymaz, kapanmış açık aynı anahtarla dönerse "geri geldi" diye işaretlenir (döngü görünür), kritik açığın yerleri
değer yazdırmadan klasör başına sayılır.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import guvenlik, hat, islem, olay
from yolharitasi.backend import SINAMA_BASLIK

GIZLI = "ghp_" + "Zx9Q" * 9  # parça parça: bu dosya taranınca kendisi bulgu vermesin


def _bulgu(dosya: str, satir: int, kural: str = "github-pat", ad: str = "GitHub Personal Access Token") -> dict[str, object]:
    return {"RuleID": kural, "Description": ad, "File": dosya, "StartLine": satir, "Secret": GIZLI, "Match": GIZLI}


class SinamaAyirTesti(KasaTesti):
    def test_yalniz_sinama_yerli_acik_duser_gercek_yer_kritik_kalir(self) -> None:
        a = guvenlik.Acik(
            "kritik",
            "gitleaks: GitHub Personal Access Token (4 yer)",
            ["tests/test_temizle.py:3", "pkg/fixtures/x.json:1", "src/evaluation/suite.py:9@a1b2c3d", "app/ayar.py:5"],
            "anahtarı döndür",
            "gitleaks",
        )
        sonuc = {x.baslik: x for x in guvenlik.sinama_ayir([a])}
        self.assertEqual(sonuc["gitleaks: GitHub Personal Access Token (1 yer)"].ciddiyet, "kritik")
        self.assertEqual(sonuc["gitleaks: GitHub Personal Access Token (1 yer)"].yerler, ["app/ayar.py:5"])
        snm = sonuc[f"{SINAMA_BASLIK}: gitleaks: GitHub Personal Access Token (3 yer)"]
        self.assertEqual(snm.ciddiyet, "dusuk")
        self.assertEqual(len(snm.yerler), 3)

    def test_gecmisteki_gizli_dosya_ve_dusuk_acik_dokunulmaz(self) -> None:
        git = guvenlik.Acik("kritik", "Gizli dosya git'te (1): geçmişte kalır", ["tests/fixtures/.env:1"], "döndür")
        orta = guvenlik.Acik("orta", "Gizli dosya .gitignore'da değil (1)", ["tests/.env:1"], "ekle")
        self.assertEqual([(x.ciddiyet, x.baslik) for x in guvenlik.sinama_ayir([git, orta])], [
            ("kritik", "Gizli dosya git'te (1): geçmişte kalır"),
            ("orta", "Gizli dosya .gitignore'da değil (1)"),
        ])

    def test_klasor_sayimi_deger_yazmaz(self) -> None:
        yerler = ["tests/a.py:1", "tests/b.py:2", "app/x.py:3@abc1234", "kok.py:4"]
        self.assertEqual(guvenlik.klasor_sayim(yerler), "tests 2 · . 1 · app 1")


class TaraAgTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.rapor: list[dict[str, object]] = []

        def kos(komut: list[str], kok: Path) -> tuple[int, str, str]:
            if "detect" in komut:
                Path(komut[komut.index("--report-path") + 1]).write_text(json.dumps(self.rapor), encoding="utf-8")
            return 0, "", ""

        for hedef, yerine in (("_bul", lambda ad: f"C:/araclar/{ad}.exe" if ad == "gitleaks" else ""), ("_kos", kos)):
            p = mock.patch.object(guvenlik, hedef, side_effect=yerine)
            p.start()
            self.addCleanup(p.stop)
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        m = hat._asama(self.harita(), "guvenlik")
        assert m is not None
        self.aid = str(m.id)

    def guvenlik_sorunlari(self) -> dict[str, str]:
        return {s.baslik: s.ciddiyet for s in self.harita().sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik"}

    def test_gitleaks_sinama_verisi_hatti_durdurmaz(self) -> None:
        self.rapor = [_bulgu(f"tests/test_t{i}.py", i) for i in range(1, 6)] + [_bulgu("evals/vaka.json", 2)]
        cikti = guvenlik.tara(self.ayar)
        self.assertEqual(
            self.guvenlik_sorunlari(), {f"{SINAMA_BASLIK}: gitleaks: GitHub Personal Access Token (6 yer)": "dusuk"}
        )
        self.assertIn("kritik açık 0", cikti)
        self.assertNotEqual(self.harita().etkin(self.harita().madde(self.aid)), "!", "sınama verisi aşamayı durdurmaz")
        self.assertNotIn(GIZLI, cikti)

    def test_kritik_satirinda_klasor_sayimi(self) -> None:
        self.rapor = [_bulgu("app/ayar.py", 3), _bulgu("app/vt.py", 8), _bulgu("kok.py", 1)]
        cikti = guvenlik.tara(self.ayar)
        satir = next(s for s in cikti.splitlines() if "[kritik]" in s)
        self.assertIn("klasör: app 2 · . 1", satir)
        self.assertNotIn(GIZLI, cikti)

    def test_kapanan_acik_geri_gelirse_dongu_gorunur(self) -> None:
        # yüksek: kritik çözüm maddesi açar, kapatma onu bekler; döngü ciddiyetten bağımsız
        self.rapor = [_bulgu("app/ayar.py", 3, "generic-api-key", "Generic API Key")]
        guvenlik.tara(self.ayar)
        ilk = next(s for s in self.harita().sorunlar.values() if s.tur == "guvenlik")
        islem.kapat(self.ayar, ilk.id, not_="kapatıldı ama kod düzelmedi")
        cikti = guvenlik.tara(self.ayar)
        ikinci = [s for s in self.harita().sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik"]
        self.assertEqual(len(ikinci), 1)
        self.assertNotEqual(ikinci[0].id, ilk.id)
        self.assertIn(f"geri geldi ({ilk.id} kapanmıştı): kapatmak yetmedi", cikti)
        son = [o for o in olay.oku(self.ayar.durum_dizini) if o.get("olay") == "guvenlik_tara"][-1]
        self.assertEqual(son.get("geri"), [ikinci[0].id])
