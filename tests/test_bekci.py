"""Bekçi (YAY-HER-2h, YAY-HER-5, F-0004): depoda belli bir projenin adı geçmez; yh kendi başına bir skill'dir.

Kapsam: motor, test, skill, komut, belge, kök dosyalar, bağlayıcı klasörü ve örnek kasa (`yol-haritasi/`: madde
notları, kararlar, Roadmap; K-0020; `_durum/` git'te yok, MOT-EKP-2a). Git'in yok saydığı dosya (ör. kişinin
`.claude/settings.local.json` izin listesi) depoya girmez; taranmaz.
"""

import subprocess
import unittest
from pathlib import Path

from tests.canli import gecici_mi
from yolharitasi import gizlilik

KOK = Path(__file__).resolve().parent.parent
YASAK = "va" + "rez"  # bu dosyanın kendisi bekçiye takılmasın
ATLA_DIZIN = {".git", ".obsidian", ".venv", "__pycache__", ".mypy_cache", ".ruff_cache", ".yolharitasi"}
UZANTI = {
    ".py", ".md", ".toml", ".json", ".jsonl", ".txt", ".log", ".cfg", ".yml", ".yaml", ".canvas",
    ".gitignore", ".gitattributes",
}  # fmt: skip


def _yok_sayilan() -> set[str]:
    """Git'in yok saydığı yollar (depoya hiç girmez); git yoksa boş."""
    try:
        r = subprocess.run(
            ["git", "-c", "core.quotePath=false", "ls-files", "--others", "--ignored", "--exclude-standard"],
            cwd=KOK, capture_output=True, text=True, encoding="utf-8", check=False,
        )  # fmt: skip
    except OSError:
        return set()
    return set(r.stdout.splitlines()) if r.returncode == 0 else set()


def _dosyalar() -> list[Path]:
    liste: list[Path] = []
    yok = _yok_sayilan()
    for p in sorted(KOK.rglob("*")):
        rel = p.relative_to(KOK)
        # gecici_mi: kilit / .tmp, başka yh süreci (MOT-CEK-7)
        if not p.is_file() or ATLA_DIZIN & set(rel.parts) or gecici_mi(p) or rel.as_posix() in yok:
            continue
        if p.suffix.lower() in UZANTI or p.name.startswith("."):
            liste.append(p)
    return liste


class BekciTesti(unittest.TestCase):
    def test_tarama_bos_degil(self) -> None:
        adlar = {p.relative_to(KOK).parts[0] for p in _dosyalar()}
        for beklenen in ("motor", "tests", "skills", "docs", "yol-haritasi"):
            self.assertIn(beklenen, adlar)
        kasa = {p.relative_to(KOK).as_posix() for p in _dosyalar() if p.relative_to(KOK).parts[0] == "yol-haritasi"}
        # kasa da taranır (YAY-HER-5); `_durum/` makineye özel, git izlemez (MOT-EKP-2a, K-0320)
        self.assertIn("yol-haritasi/Roadmap.md", kasa)

    def test_dosya_adinda_yok(self) -> None:
        kamu = gizlilik.kamu_kimligi(KOK)  # içerikteki gibi: açık kimlik metninin içindeki geçiş serbest (MOT-KOS-54)
        for p in _dosyalar():
            yol = p.relative_to(KOK).as_posix()
            self.assertTrue(gizlilik.serbest_mi(yol, YASAK, kamu), f"yol: {yol}")

    def test_obur_proje_adi_yok(self) -> None:
        """F-0004: öteki projelerin adı (depo dışındaki yer imi / `gizlilik.txt` listesinden; ad depoya yazılmaz) dosya
        adında ve içerikte geçmez. Listesi olmayan makinede yalnız ilk iki test koşar. Bu depoda `[gizlilik] serbest`
        `oteki_proje` içerir (depo açık yayınlanmaz): yer imi adları sayılmaz, yalnız elle `gizlilik.txt` listesi aranır.
        Liste boşsa test geçti sayılmaz, nedeniyle atlanır (laptopta liste yokken boş geçiyordu); eksik yapılandırmayı
        `yh gizlilik --liste` ayrıca bildirir. Hata iletisi adı yazmaz (ad #n), günlüğe ad düşmez. Tarama mantığı
        gerçek listeden bağımsız: tests/test_gizlilik_liste_bekci.py."""
        adlar = gizlilik.proje_adlari(KOK, gecici_dahil=False)  # test kasalarının geçici adları sayılmaz
        if not adlar:
            self.skipTest("öteki proje adı listesi yok (~/.yolharitasi/gizlilik.txt); denetim yapılmadı: yh gizlilik --liste")
        ihlal = gizlilik.ad_ihlalleri(KOK, _dosyalar(), adlar)
        self.assertEqual(ihlal, [], "öteki projenin adı geçiyor:\n" + "\n".join(ihlal[:20]))

    def test_icerikte_yok(self) -> None:
        kamu = gizlilik.kamu_kimligi(KOK)  # yazar adı istisnası: kişinin bilerek seçtiği görünen ad (karar / eklenti bilgisi)
        for p in _dosyalar():
            try:
                metin = p.read_text(encoding="utf-8", errors="replace")
            except FileNotFoundError:
                continue  # taramadan sonra silindi (MOT-CEK-7)
            self.assertTrue(gizlilik.serbest_mi(metin, YASAK, kamu), f"içerik: {p.relative_to(KOK)}")


if __name__ == "__main__":
    unittest.main()
