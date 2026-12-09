"""MOT-EKP-2a: `_durum/` makineye özel; deponun `.gitignore`'u onu bütünüyle dışarıda tutar.
MOT-EKP-2b: üretilen notlar (Roadmap / SIMDI / Bitiş / Tanıtım) iki makinenin dalı birleşirken çakışmaz."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from yolharitasi import ayar as ayar_modulu
from yolharitasi import birlesim_surucu, uretilen
from yolharitasi.kurulum import init

KOK = Path(__file__).resolve().parents[1]


class DurumIzlenmezTesti(unittest.TestCase):
    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._gecici.cleanup)
        self.kok = Path(self._gecici.name)
        subprocess.run(["git", "init", "--quiet", str(self.kok)], check=True, capture_output=True)
        shutil.copy(KOK / ".gitignore", self.kok / ".gitignore")

    def yok_sayilir(self, yol: str) -> bool:
        r = subprocess.run(["git", "-C", str(self.kok), "check-ignore", "--quiet", yol], capture_output=True)
        self.assertIn(r.returncode, (0, 1))
        return r.returncode == 0

    def test_durum_klasorunun_tamami_yok_sayilir(self) -> None:
        for ad in ("olaylar.jsonl", "limit.json", "Harita.html", "devir.md", "istekler/I-0001.json", "ara/x.md", "yeni.dosya"):
            with self.subTest(ad=ad):
                self.assertTrue(self.yok_sayilir(f"yol-haritasi/_durum/{ad}"))

    def test_harita_notlari_izlenir(self) -> None:
        for yol in ("yol-haritasi/alanlar/Motor/not.md", "yol-haritasi/hafiza/00_INDEX.md"):
            with self.subTest(yol=yol):
                self.assertFalse(self.yok_sayilir(yol))

    def test_yeni_kurulum_durumu_yok_sayar(self) -> None:
        (self.kok / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
        init(self.kok)
        init(self.kok)
        satirlar = (self.kok / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertEqual(satirlar, ["*.pyc", "yol-haritasi/_durum/", ".yolharitasi/", ".yh-is/"])
        self.assertTrue(self.yok_sayilir("yol-haritasi/_durum/olaylar.jsonl"))


def _git(kok: Path, *argv: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(kok), "-c", "user.name=t", "-c", "user.email=t@t", *argv],
        capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, check=False,
    )


ROADMAP = "# Roadmap\n\n{kisi}\n<!-- yh:roadmap -->\n{blok}\n<!-- /yh:roadmap -->\n\nson not\n"
ALAN = (
    "# Alan {ad}\n\n- [{k1}] **1** bir\n  - efor:: s\n  - dosyalar:: a.py\n"
    "- [{k2}] **2** iki\n  - efor:: s\n  - dosyalar:: b.py\n"
)


class UretilenBirlesimTesti(unittest.TestCase):
    """İki makinenin dalı: alan notları ayrı ayrı, üretilen notlar ikisinde de değişir; sürücüyle çakışma yok."""

    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._gecici.cleanup)
        self.kok = Path(self._gecici.name)
        _git(self.kok, "init", "--quiet", "-b", "main")
        init(self.kok)
        self.ayar = ayar_modulu.yukle(self.kok)
        self.h = self.ayar.harita
        self.yaz(kisi="kişi notu", blok="eski blok", s="SIMDI eski", a=" ", b=" ", c=" ", d=" ")
        self.commit("taban")

    def yaz(self, kisi: str, blok: str, s: str, a: str, b: str, c: str, d: str) -> None:
        (self.h / "Roadmap.md").write_text(ROADMAP.format(kisi=kisi, blok=blok), encoding="utf-8", newline="\n")
        for ad in ("SIMDI.md", "Bitiş.md", "00 Proje Tanıtımı.md"):
            (self.h / ad).write_text(f"{s}\n", encoding="utf-8", newline="\n")
        (self.h / "alanlar").mkdir(exist_ok=True)
        (self.h / "alanlar" / "A.md").write_text(ALAN.format(ad="A", k1=a, k2=b), encoding="utf-8", newline="\n")
        (self.h / "alanlar" / "B.md").write_text(ALAN.format(ad="B", k1=c, k2=d), encoding="utf-8", newline="\n")

    def commit(self, ileti: str) -> None:
        _git(self.kok, "add", "-A")
        self.assertEqual(_git(self.kok, "commit", "--quiet", "-m", ileti).returncode, 0)

    def iki_dal(self, kisi_biz: str = "kişi notu", kisi_onlar: str = "kişi notu") -> subprocess.CompletedProcess[str]:
        _git(self.kok, "switch", "--quiet", "-c", "yh/laptop/b-1")
        self.yaz(kisi=kisi_onlar, blok="laptop blok", s="SIMDI laptop", a=" ", b=" ", c="x", d=" ")
        self.commit("laptop: B-1")
        _git(self.kok, "switch", "--quiet", "main")
        self.yaz(kisi=kisi_biz, blok="ana blok", s="SIMDI ana", a="x", b=" ", c=" ", d=" ")
        self.commit("ana: A-1")
        return _git(self.kok, "merge", "--no-ff", "--no-edit", "yh/laptop/b-1")

    def test_kurulum_dort_notu_isaretler(self) -> None:
        for ad in uretilen.NOTLAR:
            with self.subTest(ad=ad):
                r = _git(self.kok, "check-attr", "merge", "--", f"{self.h.name}/{ad}")
                self.assertTrue(r.stdout.strip().endswith(f"merge: {uretilen.SURUCU}"), r.stdout)
        self.assertEqual(uretilen.kur(self.ayar), [])  # ikinci kez: hiçbir şey yazılmaz

    def test_iki_dal_cakismadan_birlesir(self) -> None:
        r = self.iki_dal(kisi_onlar="laptop kişi notu")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        roadmap = (self.h / "Roadmap.md").read_text(encoding="utf-8")
        self.assertIn("ana blok", roadmap)  # blok bizimki; `yh uret` yeniden yazar
        self.assertNotIn("laptop blok", roadmap)
        self.assertIn("laptop kişi notu", roadmap)  # blok dışı kişi metni kaybolmaz
        self.assertEqual((self.h / "SIMDI.md").read_text(encoding="utf-8"), "SIMDI ana\n")
        self.assertIn("- [x] **1** bir", (self.h / "alanlar" / "A.md").read_text(encoding="utf-8"))
        self.assertIn("- [x] **1** bir", (self.h / "alanlar" / "B.md").read_text(encoding="utf-8"))

    def test_kisi_metni_iki_yanda_degisirse_cakisir(self) -> None:
        r = self.iki_dal(kisi_biz="ana kişi", kisi_onlar="laptop kişi")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Roadmap.md", _git(self.kok, "diff", "--name-only", "--diff-filter=U").stdout)

    def test_surucu_yoksa_uretilen_not_cakisir(self) -> None:
        _git(self.kok, "config", "--local", "--unset", f"merge.{uretilen.SURUCU}.driver")
        r = self.iki_dal()
        self.assertNotEqual(r.returncode, 0)  # sürücünün neden gerektiğinin kanıtı

    def test_ayni_alanda_iki_madde_satir_birlesmesi(self) -> None:
        """Aynı alan notunda iki farklı madde `[x]` + kanıt satırı: aralarında üst bilgi satırı var, git birleştirir."""
        _git(self.kok, "switch", "--quiet", "-c", "yh/laptop/a-2")
        a = self.h / "alanlar" / "A.md"
        a.write_text(a.read_text(encoding="utf-8").replace("- [ ] **2** iki", "- [x] **2** iki") + "  - kanit:: b\n",
                     encoding="utf-8", newline="\n")
        self.commit("laptop: A-2")
        _git(self.kok, "switch", "--quiet", "main")
        a.write_text(a.read_text(encoding="utf-8").replace("- [ ] **1** bir", "- [x] **1** bir").replace(
            "  - dosyalar:: a.py\n", "  - dosyalar:: a.py\n  - kanit:: a\n"), encoding="utf-8", newline="\n")
        self.commit("ana: A-1")
        r = _git(self.kok, "merge", "--no-ff", "--no-edit", "yh/laptop/a-2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        son = a.read_text(encoding="utf-8")
        self.assertIn("- [x] **1** bir", son)
        self.assertIn("- [x] **2** iki", son)
        self.assertIn("  - kanit:: a", son)
        self.assertIn("  - kanit:: b", son)

    def test_merge_tree_de_surucuyu_kullanir(self) -> None:
        """`yh birlestir` `git merge-tree --write-tree` ile sınar: sürücü orada da çakışmayı önler."""
        _git(self.kok, "switch", "--quiet", "-c", "yh/laptop/b-1")
        self.yaz(kisi="kişi notu", blok="laptop blok", s="SIMDI laptop", a=" ", b=" ", c="x", d=" ")
        self.commit("laptop")
        _git(self.kok, "switch", "--quiet", "main")
        self.yaz(kisi="kişi notu", blok="ana blok", s="SIMDI ana", a="x", b=" ", c=" ", d=" ")
        self.commit("ana")
        r = _git(self.kok, "merge-tree", "--write-tree", "--name-only", "main", "yh/laptop/b-1")
        self.assertEqual(r.returncode, 0, r.stdout)


class SurucuBirimTesti(unittest.TestCase):
    def test_blok_yoksa_bizimki(self) -> None:
        self.assertEqual(birlesim_surucu.birlestir("a\n", "b\n", "c\n"), ("b\n", True))

    def test_blok_ici_bizimki_disi_birlesir(self) -> None:
        ata = ROADMAP.format(kisi="k", blok="x")
        biz = ROADMAP.format(kisi="k", blok="biz").replace("son not", "son not biz")
        onlar = ROADMAP.format(kisi="k onlar", blok="onlar")
        sonuc, temiz = birlesim_surucu.birlestir(ata, biz, onlar)
        self.assertTrue(temiz)
        self.assertEqual(sonuc, ROADMAP.format(kisi="k onlar", blok="biz").replace("son not", "son not biz"))


    def test_ayni_madde_iki_yanda_farkli_cakisir(self) -> None:
        ata = "# A\n- [ ] **1** bir ^a-1\n  - efor:: s\n"
        biz = "# A\n- [x] **1** bir ^a-1\n  - efor:: s\n"
        onlar = "# A\n- [ ] **1** bir ^a-1\n  - efor:: m\n"
        # aynı birim iki yanda farklı satırda: güvenli yol (git merge-file) satır düzeyinde birleştirir
        self.assertEqual(birlesim_surucu.birlestir(ata, biz, onlar, "not"), (biz.replace("s\n", "m\n"), True))
        onlar2 = "# A\n- [-] **1** bir ^a-1\n  - efor:: s\n"
        sonuc, temiz = birlesim_surucu.birlestir(ata, biz, onlar2, "not")
        self.assertFalse(temiz)
        self.assertIn("<<<<<<< biz", sonuc)

    def test_kutu_ve_bag_ayri_yanda_sayac_cakismaz(self) -> None:
        """2026-12-08: laptop maddeyi kapattı, masaüstü aynı satıra bağ ekledi; `bulunan::` sayacı iki yanda farklıydı."""
        ata = "# A\n- [ ] **1** bir [id:: a-1] ^a-1\n  - efor:: s\n"
        biz = "# A\n- [ ] **1** bir [id:: a-1] [dependsOn:: b-2] ^a-1\n  - efor:: s\n  - bulunan:: 1/1\n"
        onlar = "# A\n- [x] **1** bir [id:: a-1] ^a-1\n  - efor:: s\n  - kanit:: test 1/1\n  - bulunan:: 0/1\n"
        self.assertEqual(birlesim_surucu.birlestir(ata, biz, onlar, "not"), (
            "# A\n- [x] **1** bir [id:: a-1] [dependsOn:: b-2] ^a-1\n  - efor:: s\n  - kanit:: test 1/1\n  - bulunan:: 1/1\n",
            True,
        ))

    def test_iki_yanda_ayri_anahtar_eklenince_cakismaz(self) -> None:
        """2026-12-09: masaüstü sıra düzenlemesi `oncelik::` ekledi, laptop aynı maddeyi kapatıp `kanit::` yazdı
        (MOT-BEY-20); gövde uzunlukları farklı diye dal birleşmedi, kişiye kaldı."""
        ata = "# A\n- [ ] **1** bir ^a-1\n  - efor:: s\n  - bulundu:: x\n"
        biz = ata + "  - oncelik:: P3\n"
        onlar = ata.replace("[ ]", "[x]") + "  - oncelik:: P3\n  - kanit:: test 1/1\n"
        self.assertEqual(birlesim_surucu.birlestir(ata, biz, onlar, "not"), (onlar, True))
        biz2 = ata.replace("efor:: s", "efor:: m") + "  - oncelik:: P2\n"
        self.assertEqual(birlesim_surucu.birlestir(ata, biz2, onlar, "not")[1], False, "aynı anahtar iki yanda farklı")
        biz3 = ata.replace("  - efor:: s\n", "") + "  - oncelik:: P3\n"
        self.assertEqual(birlesim_surucu.birlestir(ata, biz3, onlar, "not"), (onlar.replace("  - efor:: s\n", ""), True))

    def test_geri_birakilan_madde_kapanisla_birlesir(self) -> None:
        """2026-12-09: koşu son evre maddesini [/] → [ ] geri bıraktı, laptop aynı maddeyi [x] kapattı (YAY-HER-12b)."""
        ata = "# A\n- [/] **1** bir ^a-1\n  - efor:: s\n"
        biz = ata.replace("[/]", "[ ]")
        onlar = ata.replace("[/]", "[x]") + "  - kanit:: test 1/1\n"
        self.assertEqual(birlesim_surucu.birlestir(ata, biz, onlar, "not"), (onlar, True))
        self.assertEqual(birlesim_surucu.birlestir(ata, onlar, biz, "not"), (onlar, True), "yön fark etmez")
        iptal = ata.replace("[/]", "[-]")
        self.assertFalse(birlesim_surucu.birlestir(ata, iptal, onlar, "not")[1], "iki ayrı kapanış çakışır")
        kapali = ata.replace("[/]", "[x]")
        self.assertFalse(
            birlesim_surucu.birlestir(kapali, kapali.replace("[x]", "[ ]"), kapali.replace("[x]", "[-]"), "not")[1],
            "yeniden açma kurala girmez",
        )

    def test_ayni_soru_iki_numarayla_tek_soru(self) -> None:
        """2026-12-08 (MOT-BEY-18): iki makine aynı kapı sorusunu S-0130 / S-0131 diye yazdı, laptop dalı birleşmedi."""
        ata = "# A\n- [ ] **1** bir ^a-1\n  - efor:: s\n"
        ek = "  - soru:: onay?\n  - secenek:: evet\n  - sorun:: S-{s}\n  - karar:: K-{k}\n"
        biz = ata + ek.format(s="0131", k="0531")
        onlar = ata + ek.format(s="0130", k="0530")
        self.assertEqual(birlesim_surucu.birlestir(ata, biz, onlar, "not"), (biz, True))
        onlar_farkli = ata + ek.format(s="0130", k="0530").replace("onay?", "başka soru?")
        self.assertFalse(birlesim_surucu.birlestir(ata, biz, onlar_farkli, "not")[1], "içerik farklıysa çakışma kalır")

    def test_onlarda_yeni_madde_oncul_arkasina(self) -> None:
        ata = "# A\n- [ ] **1** bir ^a-1\n- [ ] **3** uc ^a-3\n"
        biz = "# A\n- [x] **1** bir ^a-1\n- [ ] **3** uc ^a-3\n"
        onlar = "# A\n- [ ] **1** bir ^a-1\n- [ ] **2** iki ^a-2\n  - efor:: s\n- [ ] **3** uc ^a-3\n"
        sonuc, temiz = birlesim_surucu.birlestir(ata, biz, onlar, "not")
        self.assertTrue(temiz)
        self.assertEqual(sonuc, "# A\n- [x] **1** bir ^a-1\n- [ ] **2** iki ^a-2\n  - efor:: s\n- [ ] **3** uc ^a-3\n")

    def test_ilerleme_ve_baglar_bizimki(self) -> None:
        def kart(ilerleme: str, durum: str, bag: str) -> str:
            return (
                f"---\nid: F-1\nilerleme: {ilerleme}\ndurum: {durum}\n---\n# F\n"
                f"<!-- yh:baglar -->\n{bag}\n<!-- /yh:baglar -->\n"
            )

        sonuc, temiz = birlesim_surucu.birlestir(
            kart("1/4", "yerlesti", "x"), kart("2/4", "yerlesti", "biz"), kart("3/4", "uygulandi", "onlar"), "not"
        )
        self.assertTrue(temiz)
        self.assertEqual(sonuc, kart("2/4", "uygulandi", "biz"))

    def test_gercek_alan_notu_birimleri(self) -> None:
        for yol in sorted((KOK / "yol-haritasi" / "alanlar" / "Motor").glob("*.md"))[:25]:
            with self.subTest(yol=yol.name):
                m = yol.read_text(encoding="utf-8")
                self.assertEqual("".join(v for _, v in birlesim_surucu.birimler(m)), m)  # bölme kayıpsız


if __name__ == "__main__":
    unittest.main()
