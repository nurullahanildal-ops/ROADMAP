"""MOT-BAS-37c: kos işçi paketi ve skill kuralı: yolda görülen güvenlik açığı kaydedilir."""

from __future__ import annotations

import re
import shlex
import unittest
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import cli, guvenlik, islem, kos

KOK = Path(kos.__file__).resolve().parents[2]


def _duz(metin: str) -> str:
    return re.sub(r"\s+", " ", metin)


def _komut(metin: str) -> str:
    m = re.search(r"`(yh sorun <ID> --tur guvenlik[^`]*)`", _duz(metin))
    assert m, "güvenlik kayıt komutu yok"
    return m.group(1)


class GuvenlikSozlesmeTesti(KasaTesti):
    def test_sozlesme_kos_md_ve_skill_ayni_kurali_tasir(self) -> None:
        kaynaklar = {
            "kos.SOZLESME": kos.SOZLESME,
            "kos.md": (KOK / "skills" / "yh" / "reference" / "kos.md").read_text(encoding="utf-8"),
            "SKILL.md": (KOK / "skills" / "yh" / "SKILL.md").read_text(encoding="utf-8"),
        }
        for ad, metin in kaynaklar.items():
            d = _duz(metin)
            with self.subTest(ad):
                self.assertIn("güvenlik açığı", d.lower())
                self.assertIn("geçilmez, hemen kaydedilir", d)
                self.assertIn("gizli değer", d.lower())
                self.assertIn("`kritik` maddeyi durdurur", d)
                self.assertIn("--ciddiyet kritik|yuksek|orta|dusuk", _komut(metin))

    def test_sozlesme_paketin_sonunda_gider(self) -> None:
        bolum = kos.SOZLESME.split("- Güvenlik açığı", 1)
        self.assertEqual(len(bolum), 2, "kural sözleşmede tek satır")
        self.assertIn("durum: kapanmadı", bolum[1].split("\n- ", 1)[0])

    def test_komut_kalibi_cli_ile_calisir(self) -> None:
        kalip = _komut(kos.SOZLESME)
        for ciddiyet in ("orta", "kritik"):
            arg = shlex.split(
                kalip.replace("<ID>", "be-ses-3")
                .replace("kritik|yuksek|orta|dusuk", ciddiyet)
                .replace('"…"', f'"açık {ciddiyet}"', 1)
                .replace('"<yer: nasıl>"', '"motor/x.py: parola loga yazılıyor"')
            )[1:]
            a = cli._ayristirici().parse_args(arg)
            self.assertEqual((a.komut, a.tur, a.ciddiyet), ("sorun", "guvenlik", ciddiyet))
            islem.sorun(self.ayar, a.id, a.baslik, a.tur, belirti=a.belirti, ciddiyet=a.ciddiyet)
        h = self.harita()
        acik = guvenlik.acikler(h)["acik"]
        self.assertEqual([s.ciddiyet for s in acik], ["kritik", "orta"], "ikisi de kayıtlı, kritik önce")
        self.assertEqual(h.etkin(h.maddeler["be-ses-3"]), "!", "kritik maddeyi durdurur")


if __name__ == "__main__":
    unittest.main()
