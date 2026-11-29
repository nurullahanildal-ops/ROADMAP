"""EKL-KUR-6c: ekleme önerisi. Hat skill adayı + yapıya uygun skill / MCP; ağ ayarına uyar; yazmaz."""

import json

from tests.ornek import KasaTesti
from yolharitasi import oneri


class OneriTesti(KasaTesti):
    def ayarla(self, ag: str | None) -> None:
        if ag:
            t = self.kok / ".yolharitasi.toml"
            t.write_text(t.read_text(encoding="utf-8") + f'\n[arastirma]\nag = "{ag}"\n', encoding="utf-8", newline="\n")

    def web(self) -> None:
        (self.kok / "package.json").write_text(json.dumps({"dependencies": {"react": "1"}}), encoding="utf-8")

    def test_hat_adayi_kurulu_skill_yoksa(self) -> None:
        a = oneri.hat_adaylari(self.ayar, kurulu=[])
        self.assertTrue(a)
        self.assertNotIn("kapanis", [o.ad for o in a])
        self.assertTrue(all(o.tur == "skill" for o in a))

    def test_kurulu_skill_kapsayan_asama_aday_degil(self) -> None:
        bos = {o.ad: o for o in oneri.hat_adaylari(self.ayar, kurulu=[])}
        from yolharitasi import hat

        kod, baslik = next((k, b) for k, b in hat.asamalar(self.ayar) if k in bos)
        kalan = {o.ad for o in oneri.hat_adaylari(self.ayar, kurulu=[f"{baslik} {baslik} aşaması"])}
        self.assertNotIn(kod, kalan)

    def test_yapi_web_playwright_onerir(self) -> None:
        self.web()
        self.assertEqual([o.ad for o in oneri.yapi_onerileri(self.ayar)], ["playwright"])

    def test_yapi_yoksa_oneri_yok_ve_kurulu_tekrarlanmaz(self) -> None:
        self.assertEqual(oneri.yapi_onerileri(self.ayar), [])
        self.web()
        (self.kok / ".mcp.json").write_text(json.dumps({"mcpServers": {"playwright": {}}}), encoding="utf-8")
        self.assertEqual(oneri.yapi_onerileri(self.ayar), [])

    def test_ag_ayari(self) -> None:
        self.ayarla("kapali")
        self.assertIn("ağ kapalı", oneri.arama_satiri(self.ayar, "x"))
        self.assertNotIn("npx", oneri.arama_satiri(self.ayar, "x"))

    def test_ag_sor_ve_izinli(self) -> None:
        self.assertIn("önce kişiye sor", oneri.arama_satiri(self.ayar, "playwright"))

    def test_metin_kurulum_kisiye_ve_yazmaz(self) -> None:
        self.web()
        once = sorted(p.name for p in self.kok.iterdir())
        m = oneri.metin(self.ayar, kurulu=[])
        self.assertIn("playwright", m)
        self.assertIn("kurulum kişiye", m)
        self.assertEqual(sorted(p.name for p in self.kok.iterdir()), once)
