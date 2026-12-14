"""Örnek kasa (Türkçe dosya adları) — her test geçici klasörde taze kopya kurar."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yolharitasi import bicim, olay
from yolharitasi.ayar import Ayar, yukle
from yolharitasi.dosya import gecici_sil
from yolharitasi.harita import Harita

# MOT-KOS-92 (K-0236): uykulu / yük / süre sınırlı test yalnız gece koşar: gece tam takımı `YH_YAVAS_TEST=1` verir.
# İşçinin listesi, gündüz tam takımı ve elle koşu atlar; elle koşmak için `YH_YAVAS_TEST=1`.
yavas = unittest.skipUnless(os.environ.get("YH_YAVAS_TEST") == "1", "yavaş: gece tam takımında koşar (YH_YAVAS_TEST=1)")

AYAR = """bicim = 1

[proje]
ad = "Örnek"
kod = "ÖR"
sablon = "yazilim"
kasa = "."
harita = "yol-haritasi"

[kurallar]
korunan_yollar = ["çekirdek/", "ayar.py"]
kisi_gereken_kategoriler = ["GUV"]

[[kategori]]
kod = "UI"
ad = "UI / UX"

[[kategori]]
kod = "BE"
ad = "Backend / Çekirdek"

[[kategori]]
kod = "GUV"
ad = "Güvenlik ve onay"
"""

AJANLAR = """---
tur: alan
kategori: "[[UI-UX]]"
kod: UI-AJN
efor: sonnet-medium
kaynak: ["[[R-102-u3-arayuz-plani#4c]]"]
---
# Ajanlar ekranı

Amaç: şirketin bütün ajanları tek ekranda, ne yaptıkları görünür.

- [ ] **1** Tüm ajanlar kart olarak sıralanır [id:: ui-ajn-1] ^ui-ajn-1
  - [x] **1a** Kartın üstünde ajanın adı [id:: ui-ajn-1a] ^ui-ajn-1a
    - kanit:: test 4/4
  - [ ] **1b** Kartın üstünde ajan görseli [id:: ui-ajn-1b] [dependsOn:: be-ses-2] ^ui-ajn-1b
    - kabul:: 12 ajanın 12'sinde görsel; kart başına çizim < 2 ms
    - boyut:: M
- [ ] **2** Kartlar tıklanabilir, ayrıntı penceresi açılır [id:: ui-ajn-2] ^ui-ajn-2
  - [?] **2a** Ayrıntıda "işi durdur" düğmesi [id:: ui-ajn-2a] ^ui-ajn-2a
    - soru:: düğme her ajanda mı, yalnız çalışan işte mi?
    - [ ] **2a-1** Düğmenin rengi [id:: ui-ajn-2a-1] ^ui-ajn-2a-1
  - [ ] **2b** Ayrıntıda geçmiş listesi [id:: ui-ajn-2b] ^ui-ajn-2b

Kişinin serbest notu: bu satıra kod dokunmaz.
"""

SES = """---
tur: alan
kategori: "[[Backend-Çekirdek]]"
kod: BE-SES
---
# Ses yolu

- [x] **1** Mikrofon kaydı ağ geçidine [id:: be-ses-1] ^be-ses-1
  - kanit:: test 12/12
- [ ] **2** Node yolunu kapat [id:: be-ses-2] [dependsOn:: be-ses-1] ^be-ses-2
- [ ] **3** Çekirdek ayarına dokunan iş [id:: be-ses-3] ^be-ses-3
  - dosyalar:: çekirdek/ses.py
- [ ] **4** Havuzdaki fikir [id:: be-ses-4] ^be-ses-4
  - onay:: havuz
- [ ] **5** Kişinin eli gereken iş [id:: be-ses-5] ^be-ses-5
  - kisi:: el
"""

ONAY = """---
tur: alan
kategori: "[[Güvenlik ve onay]]"
kod: GUV-ONY
---
# Onay akışı

- [ ] **1** Sesli onay kaydı [id:: guv-ony-1] ^guv-ony-1
"""


def kategori(kod: str, ad: str) -> str:
    return f"---\ntur: kategori\nkod: {kod}\n---\n# {ad}\n"


def kur(hedef: Path) -> Path:
    hedef.mkdir(parents=True, exist_ok=True)
    (hedef / ".yolharitasi.toml").write_text(AYAR, encoding="utf-8", newline="\n")
    h = hedef / "yol-haritasi"
    for ad, metin in {
        "kategoriler/UI-UX.md": kategori("UI", "UI / UX"),
        "kategoriler/Backend-Çekirdek.md": kategori("BE", "Backend / Çekirdek"),
        "kategoriler/Güvenlik ve onay.md": kategori("GUV", "Güvenlik ve onay"),
        "alanlar/UI-UX/Ajanlar ekranı.md": AJANLAR,
        "alanlar/Backend-Çekirdek/Ses yolu.md": SES,
        "alanlar/Güvenlik ve onay/Onay akışı.md": ONAY,
    }.items():
        y = h / ad
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")
    (h / "_durum").mkdir()
    (h / "sorunlar").mkdir()
    return hedef


class KasaTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = Path(tempfile.mkdtemp(prefix="yh-örnek-")).resolve()  # 8.3 kısa yol (ör. RUNNER~1) açılır
        self.kok = kur(self._gecici / "proje kökü")
        # ev dizini: PATH, kurulu eklenti ve kişisel veriler gerçek makineden gelmesin (MOT-VRM-21b)
        _ev = self._gecici / ".home"
        _ev.mkdir()
        yama_ev = mock.patch.object(Path, "home", return_value=_ev)
        yama_ev.start()
        self.addCleanup(yama_ev.stop)
        # Claude Code içinden koşulan testler gerçek oturumun bağlamını okumasın (devir.baglam_oku)
        yama = mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "", "YH_KOS_SURUCU": ""})
        yama.start()
        self.addCleanup(yama.stop)
        # kanca testleri arka planda gerçek `claude` başlatmasın (token harcar)
        limit = mock.patch("yolharitasi.kanca._limit_tazele_baslat")
        limit.start()
        self.addCleanup(limit.stop)

    def tearDown(self) -> None:
        gecici_sil(self._gecici)

    @property
    def ayar(self) -> Ayar:
        return yukle(self.kok)

    def obsidian_ac(self) -> None:
        """`[gorunum] obsidian = true` (K-0071: Obsidian parçaları isteğe bağlı)."""
        t = self.kok / ".yolharitasi.toml"
        t.write_text(t.read_text(encoding="utf-8") + "\n[gorunum]\nobsidian = true\n", encoding="utf-8", newline="\n")

    def harita(self) -> Harita:
        return Harita.yukle(self.ayar)

    def not_metni(self, goreli: str) -> str:
        return (self.kok / "yol-haritasi" / goreli).read_text(encoding="utf-8")

    def not_yaz(self, goreli: str, metin: str) -> None:
        (self.kok / "yol-haritasi" / goreli).write_text(metin, encoding="utf-8", newline="\n")


def elle_yaz(yol: Path, satirlar: list[str]) -> None:
    """Test kurgusu: notu kişinin elle düzenlemesi gibi yazar. Testlerde kilitsiz alan notu yazısı reddedilir
    (`bicim.KILIT_DENETIMI`, P02); kurgu yazısı da harita kilidi altında yapılır."""
    durum = next((u.parent / "_durum" for u in Path(yol).parents if u.name == "alanlar"), None)
    if durum is None:
        bicim.not_yaz(yol, satirlar)
        return
    with olay.harita_kilidi(durum):
        bicim.not_yaz(yol, satirlar)
