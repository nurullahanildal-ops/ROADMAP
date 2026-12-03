"""MOT-BAS-119: iş türü skill'i (adı iş türü olan, `mot-bas`) o türün paketlerine bağlanır, başka türe sözcükle yapışmaz;
paket satırı skill dosyasının yolunu taşır; işçinin skill dosyasını okuması kullanım sayılır; kurulu türe üretim önerilmez."""

from __future__ import annotations

import unittest

from tests.ornek import KasaTesti
from yolharitasi import hat, kos, olay, olcum


def _skill_yaz(kok: object, ad: str, aciklama: str) -> None:
    from pathlib import Path

    d = Path(str(kok)) / ".claude" / "skills" / ad
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {ad}\ndescription: >\n  {aciklama}\n---\n", encoding="utf-8")


def _okuma(yol: str) -> dict[str, object]:
    return {"type": "tool_use", "name": "Read", "input": {"file_path": yol}}


class IsTuru(unittest.TestCase):
    def test_harfli_alt_madde_ayni_tur(self) -> None:
        self.assertEqual(olcum.is_turu("MOT-BAS-71a"), "mot-bas")
        self.assertEqual(olcum.is_turu("mot-bas-2i"), "mot-bas")
        self.assertEqual(olcum.is_turu("mot-bas-119"), "mot-bas")
        self.assertEqual(olcum.is_turu("a-b-cd"), "a-b-cd", "numarasız son parça tür değildir")
        self.assertEqual(olcum.is_turu("x"), "x")

    def test_harfli_alt_maddeler_esigi_doldurur(self) -> None:
        kayit = [{"olay": "kos_kaydet", "id": f"mot-bas-71{h}", "sonuc": "tamam", "skill": []} for h in "abcde"]
        self.assertEqual(olcum.uretim_adaylari(kayit), [("mot-bas", 5)])


class SkillOkuma(unittest.TestCase):
    def test_skill_dosyasini_okumak_kullanimdir(self) -> None:
        self.assertEqual(olcum.skill_adi(_okuma("D:\\depo\\x\\.claude\\skills\\mot-bas\\SKILL.md")), "mot-bas")
        self.assertEqual(olcum.skill_adi(_okuma("/ev/x/.claude/skills/ses-motoru/SKILL.md")), "ses-motoru")
        self.assertEqual(olcum.skill_adi(_okuma(".claude/skills/mot-bas/SKILL.md")), "mot-bas")

    def test_baska_okuma_ve_arac_skill_degil(self) -> None:
        self.assertIsNone(olcum.skill_adi(_okuma("/ev/x/.claude/skills/mot-bas/references/a.md")))
        self.assertIsNone(olcum.skill_adi(_okuma("/ev/x/skills/yh/SKILL.md")))
        self.assertIsNone(olcum.skill_adi({"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}))
        self.assertEqual(olcum.skill_adi({"type": "tool_use", "name": "Skill", "input": {"skill": "pdf"}}), "pdf")


class PaketBag(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        # açıklama be-ses-2'nin başlığıyla sözcük paylaşır: tür skill'i olmasaydı ona yapışırdı
        _skill_yaz(self.kok, "ui-ajn", "Ajan kartları arayüzü; node yolunu kapat işleri de burada anlatılır")

    def test_tur_skilli_kendi_turune_baglanir(self) -> None:
        s = hat.paket_skill_satiri(self.ayar, "Fatura tablosu", [], "UI-AJN-1b", frozenset({"ui-ajn", "be-ses"}))
        self.assertEqual(s, "skill: ui-ajn · önce oku: .claude/skills/ui-ajn/SKILL.md")

    def test_tur_skilli_baska_ture_sozcukle_yapismaz(self) -> None:
        turler = frozenset({"ui-ajn", "be-ses"})
        self.assertEqual(hat.paket_skill_satiri(self.ayar, "Node yolunu kapat", [], "be-ses-2", turler), hat.SKILL_YOK)
        self.assertTrue(hat.paket_skill_satiri(self.ayar, "Node yolunu kapat", [], "be-ses-2").startswith("skill: ui-ajn"))

    def test_paket_tur_skillini_tasir(self) -> None:
        h = self.harita()
        self.assertIn("skill: ui-ajn · önce oku: .claude/skills/ui-ajn/SKILL.md", kos.paket(self.ayar, h, h.madde("ui-ajn-1b")))
        self.assertIn(hat.SKILL_YOK, kos.paket(self.ayar, h, h.madde("be-ses-2")))

    def test_kurulu_ture_uretim_onerilmez(self) -> None:
        for i in range(1, 1 + olcum.URETIM_EN_AZ):
            olay.yaz(self.ayar.durum_dizini, "kos_kaydet", id=f"ui-ajn-{i}", sonuc="tamam", skill=[])
        self.assertEqual(olcum.uretim_adaylari(olay.oku(self.ayar.durum_dizini)), [("ui-ajn", olcum.URETIM_EN_AZ)])
        self.assertEqual(olcum.uretim_oner(self.ayar), [])


if __name__ == "__main__":
    unittest.main()
