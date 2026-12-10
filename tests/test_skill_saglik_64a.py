"""MOT-KOS-64a: skill sağlığı ölçümü; eşikte `skill` sorunu ve süzgeçli "bu skill güncellensin mi?" sorusu."""

from __future__ import annotations

import json
import unittest

from tests.ornek import KasaTesti
from yolharitasi import kos, olay, olcum, saglayici


def _deneme(kid: str, basari: bool, skill: list[str] | None, token: int = 1000) -> dict[str, object]:
    k: dict[str, object] = {"olay": "kos_kaydet" if basari else "kos_deneme", "id": kid, "token": token}
    k["sonuc"] = "tamam" if basari else "kapanmadi"
    if skill is not None:
        k["skill"] = skill
    return k


class SkillSagligiHesap(unittest.TestCase):
    def test_skill_basina_oran_ve_token(self) -> None:
        kayit = [
            _deneme("a-1", False, ["kotu"], 4000),
            _deneme("a-2", False, ["kotu", "iyi"], 6000),
            _deneme("a-3", True, ["kotu"], 2000),
            _deneme("a-4", True, ["iyi"], 1000),
            _deneme("a-5", True, [], 1000),
            _deneme("eski", False, None),  # alanı olmayan eski olay sayılmaz
            {"olay": "kos_kaydet", "id": "a-6", "sonuc": "soru", "skill": ["kotu"]},  # soru sonuç sayılmaz
        ]
        s = olcum.skill_sagligi(kayit)
        self.assertEqual(s["kotu"], {"deneme": 3, "basarisiz": 2, "oran": 0.67, "ortanca_token": 4000, "madde": "a-2"})
        self.assertEqual(s["iyi"]["deneme"], 2)
        self.assertEqual(s[olcum.SKILLSIZ]["deneme"], 1)
        self.assertNotIn("?", s)

    def test_esik_oran_ve_en_az_deneme(self) -> None:
        az = olcum.skill_sagligi([_deneme("a-1", False, ["x"]), _deneme("a-2", False, ["x"])])
        self.assertEqual(olcum.esik_asanlar(az), [], "2 deneme: eşik bakılmaz")
        cok = olcum.skill_sagligi([_deneme(f"a-{i}", i == 0, ["x"]) for i in range(3)])
        (ad, neden), *_ = olcum.esik_asanlar(cok)
        self.assertEqual(ad, "x")
        self.assertIn("3 denemenin 2'i kapanmadı", neden)
        iyi = olcum.skill_sagligi([_deneme(f"a-{i}", i != 0, ["x"]) for i in range(3)])
        self.assertEqual(olcum.esik_asanlar(iyi), [], "1/3 kapanmadı: eşik altı")

    def test_esik_token_tabana_gore(self) -> None:
        kayit = [_deneme(f"t-{i}", True, [], 1000) for i in range(3)]
        kayit += [_deneme(f"s-{i}", True, ["agir"], 2500) for i in range(3)]
        (ad, neden), *_ = olcum.esik_asanlar(olcum.skill_sagligi(kayit))
        self.assertEqual(ad, "agir")
        self.assertIn("2,5 katı", neden)

    def test_tek_uzun_is_token_esigini_asmaz(self) -> None:
        kayit = [_deneme(f"t-{i}", True, [], 500) for i in range(3)]
        kayit += [_deneme(f"s-{i}", True, ["x"], n) for i, n in enumerate((4700, 350, 500, 700))]
        s = olcum.skill_sagligi(kayit)
        self.assertEqual(s["x"]["ortanca_token"], 600)
        self.assertEqual(olcum.esik_asanlar(s), [])

    def test_soru_olayi_sayaci_sifirlar(self) -> None:
        kayit = [_deneme(f"a-{i}", False, ["x"]) for i in range(3)]
        kayit.append({"olay": olcum.SORU_OLAYI, "skill": "x"})
        kayit.append(_deneme("a-9", False, ["x"]))
        s = olcum.skill_sagligi(kayit)
        self.assertEqual(s["x"]["deneme"], 1)
        self.assertEqual(olcum.esik_asanlar(s), [])

    def test_isci_kaydindan_skill_adlari(self) -> None:
        satirlar = [
            {"type": "assistant", "message": {"id": "m1", "content": [
                {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "pdf"}},
                {"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "a.py"}},
            ], "usage": {"input_tokens": 5}}},
        ]
        cikti = "\n".join(json.dumps(s) for s in satirlar)
        self.assertEqual(saglayici.kullanim_ayikla(cikti, ayrinti=True)["skill"], ["pdf"])  # type: ignore[index]
        bos = json.dumps({"type": "assistant", "message": {"id": "m2", "content": [], "usage": {}}})
        self.assertEqual(saglayici.kullanim_ayikla(bos, ayrinti=True)["skill"], [])  # type: ignore[index]
        self.assertNotIn("skill", saglayici.kullanim_ayikla(bos) or {})


class SkillSagligiSoru(KasaTesti):
    def _yaz(self, kayit: list[dict[str, object]]) -> None:
        for k in kayit:
            veri = {a: b for a, b in k.items() if a != "olay"}
            olay.yaz(self.ayar.durum_dizini, str(k["olay"]), **veri)

    def test_esikte_sorun_ve_suzgecli_soru(self) -> None:
        self._yaz([_deneme("be-ses-2", False, ["kotu"]), _deneme("be-ses-3", False, ["kotu"]),
                   _deneme("be-ses-4", True, ["kotu"])])
        satirlar = olcum.skill_denetle(self.ayar)
        self.assertEqual(len(satirlar), 1)
        self.assertIn("SKILL «kotu»", satirlar[0])
        h = self.harita()
        (s,) = [s for s in h.sorunlar.values() if s.tur == "skill"]
        self.assertEqual(s.madde, "be-ses-3", "son başarısız madde")
        self.assertIn("«kotu»", s.baslik)
        self.assertNotEqual(h.etkin(h.madde("be-ses-3")), "!", "başarısız madde bloklanmaz")
        cozum = h.madde(s.cozum)
        self.assertEqual(cozum.kutu, "?")
        self.assertIn("güncellensin mi", str(cozum.deger("soru")))
        self.assertEqual(cozum.deger("oncelik"), "P2")
        soru = [k for k in olay.oku(self.ayar.durum_dizini) if k.get("olay") == olcum.SORU_OLAYI]
        self.assertEqual(soru[-1]["skill"], "kotu")
        self.assertEqual(soru[-1]["sonuc"], "SOR")
        self.assertEqual(olcum.skill_denetle(self.ayar), [], "aynı skill için ikinci kez sorulmaz")

    def test_esik_altinda_sessiz(self) -> None:
        self._yaz([_deneme("be-ses-2", True, ["iyi"]) for _ in range(3)])
        self.assertEqual(olcum.skill_denetle(self.ayar), [])
        self.assertFalse([s for s in self.harita().sorunlar.values() if s.tur == "skill"])

    def test_kos_olcum_ozetinde_skill_sagligi(self) -> None:
        kayit = [_deneme("be-ses-2", False, ["kotu"], 3000), _deneme("be-ses-3", True, [], 1000)]
        metin = kos.olcum_ozeti(self.ayar, kayit)
        self.assertIn("skill sağlığı: kotu 1/1 kapanmadı ~3000 token", metin)


if __name__ == "__main__":
    unittest.main()
