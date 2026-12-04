"""MOT-BAS-149 önlemi: commit önerisi yeni biten işin dosyasını eski maddeye vermez; sahipsiz kaynak kod uyarılır.

Ders: koşu sonu commit'inde yeni biten işin TASARIM / README değişikliği eski maddenin iletisine gitti; `dosyalar::`
alanı olmayan maddelerin kaynak kodu sahipsiz kaldı, testleri başka commit'e girdi, HEAD kırık kaldı.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest import mock

from tests.ornek import KasaTesti
from yolharitasi import gonder


def _madde(id_: str, dosya: list[str] | None = None, kanit: list[str] | None = None) -> SimpleNamespace:
    alan = {"dosyalar": dosya or []}
    if kanit:
        alan["kanit"] = kanit
    return SimpleNamespace(
        id=id_,
        kod=id_.upper(),
        baslik=f"iş {id_}",
        kutu="x",
        alanlar=alan,
        deger=lambda k, a=alan: ", ".join(a.get(k, [])),
    )


class OnlemTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        for yama in (
            mock.patch.object(gonder, "gizli_neden", return_value=""),
            mock.patch.object(gonder, "dosyalar", side_effect=lambda m: list(m.alanlar.get("dosyalar", []))),
            mock.patch("yolharitasi.koruma.madde_mesaji", side_effect=lambda m: f"{m.kod} ileti"),
        ):
            yama.start()
            self.addCleanup(yama.stop)

    def _harita(self, *maddeler: SimpleNamespace) -> SimpleNamespace:
        return SimpleNamespace(maddeler={m.id: m for m in maddeler}, etkin=lambda m: m.kutu)

    def test_yeni_biten_ortak_dosyayi_alir(self) -> None:
        eski = _madde("a-b-1", ["docs/TASARIM.md"], ["test 3/3"])
        yeni = _madde("a-b-2", ["docs/TASARIM.md"], ["test 5/5"])
        bitis = {"a-b-1": "2026-12-01T10:00:00+03:00", "a-b-2": "2026-12-04T10:00:00+03:00"}
        with mock.patch.object(gonder, "_bitis_zamanlari", return_value=bitis):
            o = gonder.oner(self.ayar, self._harita(eski, yeni), ["docs/TASARIM.md"])  # type: ignore[arg-type]
        self.assertEqual([g.kod for g in o.gruplar], ["A-B-2"])

    def test_kanittaki_dosya_sahipsiz_kalmaz(self) -> None:
        m = _madde("a-b-3", None, ["test 4/4; dosya: motor/pkg/mimari.py, tests/test_mimari.py"])
        o = gonder.oner(self.ayar, self._harita(m), ["motor/pkg/mimari.py", "tests/test_mimari.py"])  # type: ignore[arg-type]
        self.assertEqual(o.sahipsiz, [])
        self.assertEqual(sorted(o.gruplar[0].yollar), ["motor/pkg/mimari.py", "tests/test_mimari.py"])

    def test_sahipsiz_kaynak_testi_baska_grupta_uyarir(self) -> None:
        m = _madde("a-b-4", ["tests/test_kesif.py"], ["test 2/2"])
        o = gonder.oner(self.ayar, self._harita(m), ["motor/pkg/kesif.py", "tests/test_kesif.py", "notlar.txt"])  # type: ignore[arg-type]
        self.assertEqual(gonder.sahipsiz_kod(o), ["motor/pkg/kesif.py"])
        self.assertIn("UYARI: 1 kaynak kod dosyası sahipsiz", gonder.metin(o))

    def test_test_yoksa_uyari_yok(self) -> None:
        m = _madde("a-b-5", ["docs/README.md"], ["test 1/1"])
        o = gonder.oner(self.ayar, self._harita(m), ["motor/pkg/x.py", "docs/README.md"])  # type: ignore[arg-type]
        self.assertEqual(gonder.sahipsiz_kod(o), [])
        self.assertNotIn("UYARI", gonder.metin(o))
