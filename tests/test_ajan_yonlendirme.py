"""Ajan yönlendirmesi: ajan dosyalarının ön bilgisi, belge, CLAUDE.md ve ayar tutarlılığı."""

import json
import unittest
from pathlib import Path

DEPO = Path(__file__).resolve().parents[1]
AJANLAR = DEPO / ".claude" / "agents"

IZINLI_ALANLAR = {
    "name", "description", "tools", "disallowedTools", "model", "effort", "permissionMode",
    "maxTurns", "autoCompactWindow", "skills", "mcpServers", "hooks", "memory", "background",
    "omitClaudeMd", "isolation", "color", "initialPrompt", "experimental",
}
MODELLER = {"haiku", "sonnet", "opus", "fable", "inherit"}
EFORLAR = {"low", "medium", "high", "xhigh", "max"}
YAZAN = {"Edit", "Write", "NotebookEdit", "Bash"}

BEKLENEN = {
    "yh-kosucu": ("haiku", "low", {"Bash", "Read", "Grep", "Glob"}),
    "yh-paketci": ("sonnet", "medium", {"Read", "Edit", "Write", "Bash", "Grep", "Glob"}),
    "yh-zor": ("opus", "high", {"Read", "Edit", "Write", "Bash", "Grep", "Glob"}),
    "yh-inceleyici": ("opus", "high", {"Read", "Grep", "Glob"}),
    "Explore": ("haiku", "low", {"Read", "Grep", "Glob"}),
}
SALT_OKUMA = ("yh-inceleyici", "Explore", "yh-denetci")


def _ayristir(yol: Path) -> tuple[dict[str, str], str]:
    """Ön bilgiyi (anahtar: değer) ve gövdeyi döndürür."""
    metin = yol.read_text(encoding="utf-8")
    satirlar = metin.split("\n")
    assert satirlar[0] == "---", f"{yol.name}: ön bilgi '---' ile başlamıyor"
    alanlar: dict[str, str] = {}
    bitis = None
    for i, satir in enumerate(satirlar[1:], start=1):
        if satir.strip() == "---":
            bitis = i
            break
        if not satir.strip() or satir.lstrip().startswith("#") or ": " not in satir:
            continue
        anahtar, deger = satir.split(": ", 1)
        # YAML düz değerinde ": " ve " #" anlam değiştirir; ön bilgi tırnaksız kalsın diye yasak
        assert ": " not in deger and " #" not in deger, f"{yol.name}: {anahtar} değeri YAML'da bozulur"
        alanlar[anahtar.strip()] = deger.strip()
    assert bitis is not None, f"{yol.name}: ön bilgi kapanmıyor"
    return alanlar, "\n".join(satirlar[bitis + 1:])


def _araclar(deger: str) -> set[str]:
    return {p.strip() for p in deger.split(",") if p.strip()}


def _ajan_dosyalari() -> list[Path]:
    return sorted(AJANLAR.glob("*.md"))


class AjanOnBilgisi(unittest.TestCase):
    def test_beklenen_alanlar(self) -> None:
        """Beş yönlendirme ajanının model, effort ve araçları tam beklenen gibi."""
        for ad, (model, effort, araclar) in BEKLENEN.items():
            with self.subTest(ajan=ad):
                alanlar, _ = _ayristir(AJANLAR / f"{ad}.md")
                self.assertEqual(alanlar.get("name"), ad)
                self.assertEqual(alanlar.get("model"), model)
                self.assertEqual(alanlar.get("effort"), effort)
                self.assertEqual(_araclar(alanlar.get("tools", "")), araclar)

    def test_tum_ajanlar_gecerli(self) -> None:
        """Klasördeki her ajan dosyası şemaya uyar."""
        dosyalar = _ajan_dosyalari()
        self.assertGreaterEqual(len(dosyalar), 7)
        for yol in dosyalar:
            with self.subTest(ajan=yol.name):
                alanlar, govde = _ayristir(yol)
                self.assertEqual(alanlar.get("name"), yol.stem)
                self.assertTrue(alanlar.get("description", "").strip())
                if "model" in alanlar:
                    m = alanlar["model"]
                    self.assertTrue(m in MODELLER or m.startswith("claude-"), m)
                if "effort" in alanlar:
                    self.assertIn(alanlar["effort"], EFORLAR)
                self.assertEqual(set(alanlar) - IZINLI_ALANLAR, set())
                self.assertTrue(govde.strip(), "gövde boş")

    def test_salt_okuma_ajanlari_yazamaz(self) -> None:
        """İnceleyici, Explore ve denetçi dosya yazma ya da komut aracı taşımaz."""
        for ad in SALT_OKUMA:
            with self.subTest(ajan=ad):
                alanlar, _ = _ayristir(AJANLAR / f"{ad}.md")
                self.assertEqual(_araclar(alanlar.get("tools", "")) & YAZAN, set())

    def test_isci_ve_denetci_model_belirtmez(self) -> None:
        """yh-isci ve yh-denetci eski hâlinde: model ve effort anahtarı yok."""
        for ad in ("yh-isci", "yh-denetci"):
            with self.subTest(ajan=ad):
                alanlar, _ = _ayristir(AJANLAR / f"{ad}.md")
                self.assertNotIn("model", alanlar)
                self.assertNotIn("effort", alanlar)


class BelgeVeAyar(unittest.TestCase):
    def test_yonlendirme_belgesi(self) -> None:
        """docs/ajan-yonlendirme.md beş ajanı ve anahtar ifadeleri anar."""
        metin = (DEPO / "docs" / "ajan-yonlendirme.md").read_text(encoding="utf-8")
        for ad in BEKLENEN:
            with self.subTest(ajan=ad):
                self.assertIn(f"`{ad}`", metin)
        self.assertIn("+1 kademe", metin)
        self.assertIn("her commit öncesi", metin)

    def test_claude_md_belgeyi_iceri_alir(self) -> None:
        """CLAUDE.md'de '@docs/ajan-yonlendirme.md' satırı tek başına durur."""
        satirlar = (DEPO / "CLAUDE.md").read_text(encoding="utf-8").split("\n")
        self.assertIn("@docs/ajan-yonlendirme.md", satirlar)

    def test_settings_json(self) -> None:
        """Ayar dosyası okunur; sıkıştırma penceresi ve push izinleri yerinde."""
        veri = json.loads((DEPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(veri["modelSettings"]["claude-opus-5-5"]["autoCompactWindow"], 400000)
        self.assertIn("Bash(git push:*)", veri["permissions"]["allow"])
        self.assertIn("Bash(git push --force*)", veri["permissions"]["deny"])


class SatirSonu(unittest.TestCase):
    def test_dosyalar_utf8_ve_lf(self) -> None:
        """İlgili dosyalar UTF-8 okunur ve CRLF içermez."""
        yollar = _ajan_dosyalari() + [
            DEPO / "docs" / "ajan-yonlendirme.md",
            DEPO / "CLAUDE.md",
            DEPO / ".claude" / "settings.json",
            Path(__file__),
        ]
        for yol in yollar:
            with self.subTest(dosya=yol.name):
                ham = yol.read_bytes()
                ham.decode("utf-8")
                self.assertNotIn(b"\r\n", ham)


if __name__ == "__main__":
    unittest.main()
