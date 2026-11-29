"""EKL-KUR-6b: uygunluk kararı. Kullanılmayan ve uzak = kapat adayı; belirsiz = koru."""

import json

from tests.ornek import KasaTesti
from yolharitasi import arac_uygula, uygunluk


class UygunlukTesti(KasaTesti):
    def kur(self, yazi: str | None = "# Örnek\n\nBlender eklentisi kullanılır.\n") -> None:
        if yazi is not None:
            (self.kok / "CLAUDE.md").write_text(yazi, encoding="utf-8", newline="\n")
        y = arac_uygula.ayar_yolu(self.kok)
        y.parent.mkdir(parents=True, exist_ok=True)
        eklentiler = {"blender@x": True, "gereksiz@y": True, "kullanilan@z": True}
        y.write_text(json.dumps({"enabledPlugins": eklentiler}), encoding="utf-8")
        (self.kok / ".mcp.json").write_text(json.dumps({"mcpServers": {"ses": {}, "harita": {}}}), encoding="utf-8")

    def karar(self, olcum: dict) -> dict[str, uygunluk.Karar]:  # type: ignore[type-arg]
        return {k.ad: k for k in uygunluk.degerlendir(self.ayar, olcum)}

    def test_kullanilmayan_ve_uzak_kapat_adayi(self) -> None:
        self.kur()
        k = self.karar({"gun": 30, "oturum": 5, "mcp": {"harita": 3}, "skill": {"kullanilan:ekle": 2}})
        self.assertEqual(k["gereksiz@y"].karar, "kapat")
        self.assertEqual(k["ses"].karar, "kapat")
        self.assertEqual([a.ad for a in uygunluk.kapat_adaylari(list(k.values()))], ["gereksiz@y", "ses"])

    def test_cagrisi_olan_veya_anilan_korunur(self) -> None:
        self.kur()
        k = self.karar({"gun": 30, "oturum": 5, "mcp": {"harita": 3}, "skill": {"kullanilan:ekle": 2}})
        self.assertEqual(k["blender@x"].karar, "koru")  # yazıda anılıyor
        self.assertEqual(k["harita"].karar, "koru")  # çağrı var
        self.assertIn("3 çağrı", k["harita"].neden)
        self.assertEqual(k["kullanilan@z"].karar, "koru")  # eklenti skill çağrısı

    def test_belirsiz_koru(self) -> None:
        self.kur()
        k = self.karar({"gun": 30, "oturum": 0})  # ölçüm yok
        self.assertEqual({x.karar for x in k.values()}, {"koru"})
        self.assertIn("ölçüm yok", k["gereksiz@y"].neden)

    def test_yazi_yoksa_koru(self) -> None:
        self.kur(yazi=None)
        k = self.karar({"gun": 30, "oturum": 5})
        self.assertTrue(all(x.karar == "koru" for x in k.values()), k)

    def test_eklenti_mcp_sunucusu_sayilir(self) -> None:
        self.assertEqual(uygunluk.cagri("eklenti", "context-mode@m", {"mcp": {"plugin_context-mode_context-mode": 4}}), 4)
        self.assertEqual(uygunluk.cagri("mcp", "x", {"mcp": {"y": 9}}), 0)
