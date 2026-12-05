"""MOT-BAS-72d: yön istemine ad değiştir testi + yasak tarif sözcükleri; düzeltmenin tasarım skill'ine devri (kişi onayıyla);
yeni hatta (istem) ve yarım hatta (yapı adımı) bağlama."""

from __future__ import annotations

import tempfile
from pathlib import Path

from tests.ornek import KasaTesti
from yolharitasi import arayuz_iz as ai
from yolharitasi import hat, islem, yapi
from yolharitasi.dosya import gecici_sil
from yolharitasi.hata import YhHata

AGIR_CSS = ".hero { background: linear-gradient(135deg, #7c3aed, #3b82f6); }\n"
HAFIF_CSS = ".btn { transition: all 0.2s; }\n"
TEMIZ_CSS = ".btn { padding: 8px 16px; }\n"


def _skill(kok: Path, ad: str) -> None:
    d = kok / ad
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {ad}\ndescription: tasarım\n---\n# {ad}\n", encoding="utf-8")


class IstemTesti(KasaTesti):
    def test_istemde_ad_testi_ve_yasak_sozcukler(self) -> None:
        istem = hat.tasarim_istemi(self.ayar)
        self.assertIn("Ad değiştir testi", istem)
        for s in hat.YASAK_TARIF:
            self.assertIn(s, istem)
        self.assertIn("yh hat kararlar iz", istem, "yeni hatta bağlama")

    def test_yasak_tarif_ekli_bicim(self) -> None:
        self.assertEqual(hat.yasak_tarif("Minimalist ve şıklık dolu, Modern"), ["minimalist", "şıklık", "modern"])
        self.assertEqual(hat.yasak_tarif("Yoğun tablo — tek renk vurgu"), [])
        self.assertEqual(hat.yasak_tarif("postmodern değil"), [], "sözcük ortası sayılmaz")

    def test_yon_sec_yasak_sozcugu_reddeder(self) -> None:
        with self.assertRaises(YhHata) as h:
            hat.yon_sec(self.ayar, ["YÖN 1: Sade — temiz ve modern", "YÖN 2: Atölye — el yazısı", "YÖN 3: Pano — yoğun tablo"])
        self.assertIn("temiz", str(h.exception))
        self.assertIn("Ad değiştir", str(h.exception))

    def test_yon_sec_somut_yonu_kabul_eder(self) -> None:
        islem.alan_ac(self.ayar, "BE-HAT", "Başlangıç", "BE")
        hat.kur(self.ayar, "BE-HAT")
        yonler = ["YÖN 1: Atölye — el yazısı başlık", "YÖN 2: Pano — yoğun tablo", "YÖN 3: Gece — tek vurgu"]
        self.assertIn("Atölye", hat.yon_sec(self.ayar, yonler))


class DevirTesti(KasaTesti):
    def setUp(self) -> None:
        super().setUp()
        self.ev = Path(tempfile.mkdtemp(prefix="yh-ev-"))
        self.addCleanup(gecici_sil, self.ev)

    def _yaz(self, goreli: str, metin: str) -> None:
        p = self.kok / goreli
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(metin, encoding="utf-8")

    def test_temiz_ekran_degistirilmez(self) -> None:
        self._yaz("src/a.css", TEMIZ_CSS)
        satirlar = ai.devir_satirlari(self.ayar, ai.tara(self.kok / "src"), ev=self.ev)
        self.assertEqual(satirlar, ["düzeltme yok: ekran temiz, iyi ekran değiştirilmez"])
        self.assertNotIn("yh sor", "\n".join(satirlar))

    def test_skill_yoksa_elle_ve_onay(self) -> None:
        self._yaz("src/a.css", AGIR_CSS)
        b = ai.tara(self.kok / "src")
        satirlar = ai.devir_satirlari(self.ayar, b, dugum="X-1", ev=self.ev)
        metin = "\n".join(satirlar)
        self.assertIn("kurulu tasarım skill'i yok", metin)
        self.assertIn('--dugum X-1 --secenek "elle düzelt" --secenek "bırak" --oneri "elle düzelt"', metin)
        self.assertIn("onaysız düzeltme yok", metin)

    def test_unslop_once_devralir(self) -> None:
        self._yaz("src/a.css", AGIR_CSS)
        _skill(self.ev / ".claude" / "skills", "brandkit")
        _skill(self.ev / ".claude" / "skills", "unslop")
        metin = "\n".join(ai.devir_satirlari(self.ayar, ai.tara(self.kok / "src"), ev=self.ev))
        self.assertIn("düzeltme devri: unslop skill (kullanıcı)", metin)
        self.assertIn('--secenek "unslop ile düzelt"', metin)

    def test_hafif_izde_oneri_birak(self) -> None:
        self._yaz("src/a.css", HAFIF_CSS)
        _skill(self.ev / ".claude" / "skills", "ui-ux-pro-max")
        metin = "\n".join(ai.devir_satirlari(self.ayar, ai.tara(self.kok / "src"), ev=self.ev))
        self.assertIn("ui-ux-pro-max", metin)
        self.assertIn('--oneri "bırak"', metin)

    def test_rapor_devir_satirlariyla(self) -> None:
        self._yaz("src/a.css", AGIR_CSS)
        b = ai.tara(self.kok / "src")
        cikti = ai.rapor(self.kok / "src", b, ai.devir_satirlari(self.ayar, b, ev=self.ev))
        self.assertNotIn("kurulu tasarım skill'inde yapılır", cikti, "devir verilince eski satır yok")
        self.assertIn("onay: yh sor", cikti)
        self.assertTrue(cikti.endswith(ai.ATIF))

    def test_yarim_yapi_adimi_ozeti(self) -> None:
        self.assertEqual(ai.hat_satiri(self.kok), "", "arayüz dosyası yok")
        self.assertNotIn("arayüz:", yapi.calistir(self.ayar, False, None, None))
        self._yaz("web/a.css", AGIR_CSS)
        cikti = yapi.calistir(self.ayar, False, None, None)
        self.assertIn("arayüz: yapay görünüm derecesi ağır (1 iz, 1 ağır) · ayrıntı ve onay: yh hat kararlar iz", cikti)

    def test_yarim_temiz_arayuz(self) -> None:
        self._yaz("web/a.css", TEMIZ_CSS)
        self.assertEqual(ai.hat_satiri(self.kok), "arayüz: yapay görünüm derecesi temiz · iyi ekran değiştirilmez")
