"""Yarım projede mimari denetim, 1. soru: amaç ↔ mimari (MOT-BAS-10a)."""

from __future__ import annotations

import contextlib
import io

from tests.ornek import KasaTesti
from yolharitasi import bilgi, fikir, mimari
from yolharitasi.bicim import not_ayristir, not_yaz
from yolharitasi.cli import main
from yolharitasi.dogrula import dogrula


class MimariTesti(KasaTesti):
    def yaz(self, goreli: str, metin: str) -> None:
        y = self.kok / goreli
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_text(metin, encoding="utf-8", newline="\n")

    def setUp(self) -> None:
        super().setUp()
        self.yaz("README.md", "# Proje\n\n![rozet](x.svg)\n\nSes komutlarıyla çalışan\nmasaüstü asistanı.\n\n## Kurulum\n")
        # api ↔ cekirdek döngüsü; cekirdek/ortak.py merkez ve büyük (tanrı modül adayı)
        self.yaz("cekirdek/__init__.py", "")
        self.yaz("cekirdek/ortak.py", "X = 1\n" * 900)
        self.yaz("cekirdek/is.py", "from api import uc\nfrom cekirdek import ortak\n")
        self.yaz("api/__init__.py", "")
        self.yaz("api/uc.py", "from cekirdek import ortak\n")
        for i in range(4):
            self.yaz(f"arayuz/e{i}.py", "from cekirdek import ortak\nfrom api import uc\n")

    def test_ozet_dallar_yonler_isaretler(self) -> None:
        o = mimari.ozet(self.ayar)
        self.assertEqual(o.amac, "Ses komutlarıyla çalışan masaüstü asistanı.", "rozet atlanır, paragraf birleşir")
        self.assertEqual(o.amac_kaynak, "README (tahmin)")
        self.assertEqual(o.dallar[0][0], "cekirdek", "en çok satır önde")
        self.assertEqual({y for y, _, _ in o.dallar}, {"cekirdek", "api", "arayuz"}, "harita kasası dal olmaz")
        yon = {(x, y): n for x, y, n in o.yonler}
        self.assertEqual(yon[("arayuz", "cekirdek")], 4)
        self.assertEqual(yon[("arayuz", "api")], 4)
        self.assertNotIn(("cekirdek", "arayuz"), yon, "dal içi ve ters yön sayılmaz")
        self.assertEqual(o.donguler, [("api", "cekirdek")])
        self.assertEqual([g for g, _, _ in o.merkez], ["cekirdek/ortak.py", "api/uc.py"], "en az 5 giren; çok giren önde")
        self.assertNotIn("tanrı modül adayı: api/uc.py", "\n".join(o.isaretler), "küçük merkez tanrı modül değil")
        self.assertEqual(o.buyuk, [("cekirdek/ortak.py", 901)], "satır: kod haritası sayımı (satır sonu + 1)")
        metin = "\n".join(o.isaretler)
        self.assertIn("döngü: api ↔ cekirdek", metin)
        self.assertIn("tanrı modül adayı: cekirdek/ortak.py", metin)
        self.assertIn("yığılma: kodun %", metin)
        self.assertIn("amaç README tahmini", metin)
        self.assertIn("test komutu bulunamadı", metin)
        cikti = mimari.metin(o)
        self.assertIn("**Yönler:** arayuz → api (4) · arayuz → cekirdek (4)", cikti)
        self.assertIn("yh yarim mimari --fikir", cikti)
        self.assertLessEqual(len(cikti), 3072)

    def test_graphify_varken_bulgu_bosalmaz(self) -> None:
        """MOT-DVR-9a: graphify-out olsa da kendi ağımız kurulur; mimari bulgular aynı kalır."""
        once = mimari.ozet(self.ayar)
        self.yaz("graphify-out/graph.json", '{"nodes": [], "links": []}\n')
        o = mimari.ozet(self.ayar)
        self.assertEqual(o.kaynak, "stdlib")
        self.assertEqual((o.dallar, o.yonler, o.donguler, o.merkez), (once.dallar, once.yonler, once.donguler, once.merkez))
        self.assertEqual(o.donguler, [("api", "cekirdek")])
        self.assertIn("döngü: api ↔ cekirdek", "\n".join(o.isaretler))

    def test_modul_dongusu_uc_adimli(self) -> None:
        """MOT-DVR-16a: aynı daldaki A→B→C→A, dal döngüsü olmasa da işaret olur."""
        self.yaz("arayuz/a.py", "from arayuz import b\n")
        self.yaz("arayuz/b.py", "X = 1\nfrom arayuz import c\n")
        self.yaz("arayuz/c.py", "from arayuz import a\n")
        o = mimari.ozet(self.ayar)
        yol = ["arayuz/a.py", "arayuz/b.py", "arayuz/c.py", "arayuz/a.py"]
        self.assertEqual(o.modul_donguleri, [(yol, 3, "arayuz/a.py:1")])
        self.assertIn("döngü (modül): " + " → ".join(yol) + " · arayuz/a.py:1", o.isaretler)
        self.assertEqual(o.donguler, [("api", "cekirdek")], "dal döngüsü değişmez")

    def test_modul_dongusu_yoksa_ve_dallar_arasi_ikili_yinelenmez(self) -> None:
        self.assertEqual(mimari.ozet(self.ayar).modul_donguleri, [])
        self.yaz("api/geri.py", "from cekirdek import ileri\n")
        self.yaz("cekirdek/ileri.py", "from api import geri\n")
        self.assertEqual(mimari.ozet(self.ayar).modul_donguleri, [])

    def test_amac_karari_readme_tahmininden_once(self) -> None:
        k = bilgi.karar_yaz(self.ayar, "Proje ne için?", "Sesle bilgisayar kullanımı", "proje", "", "amac", "kisi")
        o = mimari.ozet(self.ayar)
        self.assertEqual((o.amac, o.amac_kaynak), ("Sesle bilgisayar kullanımı", f"karar {k.id}"))
        self.assertFalse(any("amaç" in x for x in o.isaretler))

    def test_amac_yoksa_isaret_ve_kart_acilmaz(self) -> None:
        (self.kok / "README.md").unlink()
        o = mimari.ozet(self.ayar)
        self.assertEqual(o.amac, "")
        self.assertTrue(o.isaretler[0].startswith("amaç yok"))
        with self.assertRaises(Exception) as b:
            mimari.fikir_ac(self.ayar, o)
        self.assertIn("amaç yok", str(b.exception))
        self.assertEqual(fikir.kartlar(self.ayar), [])

    def test_fikir_karti_merdiven_ve_oneri(self) -> None:
        o = mimari.ozet(self.ayar)
        k = mimari.fikir_ac(self.ayar, o)
        self.assertEqual((k.on.get("konu"), k.durum, k.boyut), ("mimari", "taslak", "M"))
        self.assertIn("Ses komutlarıyla", " ".join(k.bolumler["Amaç"]))
        ic = "\n".join(k.bolumler["İç tarama"])
        self.assertIn("- yönler: arayuz → api (4)", ic)
        self.assertIn("- işaret: döngü: api ↔ cekirdek", ic)
        self.assertEqual(mimari.fikir_ac(self.ayar, mimari.ozet(self.ayar)).id, k.id, "ikinci çağrı yeni kart açmaz")
        self.assertEqual(len(fikir.kartlar(self.ayar)), 1)
        cikti = mimari.metin(mimari.ozet(self.ayar))
        self.assertIn(f"yh fikir dogrula {k.id}", cikti)
        self.assertIn("cevap: uygun | kısmen | değil", cikti)
        self.assertNotIn("**Öneri", cikti)
        # Claude öneriyi yazar, kart kanıtlı olur: özet öneriyi gösterir
        n = not_ayristir(k.yol)
        i = n.satirlar.index("## Seçilen yol") + 1
        n.satirlar[i:i] = ["", "cevap: kısmen · kanıt: döngü api ↔ cekirdek · öneri: api çekirdeğe bağımlı tek yön"]
        not_yaz(k.yol, n.satirlar)
        fikir._durum_yaz(fikir.kart_oku(k.yol), "kanitli")
        cikti = mimari.metin(mimari.ozet(self.ayar))
        self.assertIn(f"**Öneri ({k.id}, kanitli):** cevap: kısmen", cikti)
        self.assertIn("backend (MOT-BAS-10b)", cikti)  # K-0168: hat sırası mimari → backend, bulgulara atlamaz
        self.assertEqual([s for s in dogrula(self.ayar) if s.seviye == "hata"], [])

    def test_cli(self) -> None:
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            kod = main(["--kok", str(self.kok), "yarim", "mimari", "--fikir"])
        self.assertEqual(kod, 0)
        self.assertIn("Mimari denetim 1/3", cikti.getvalue())
        self.assertEqual(len(fikir.kartlar(self.ayar)), 1)

    def test_duz_mimari_backend_yapi_zincire_yazar(self) -> None:
        """MOT-BAS-28: hat komutu bayraksız üç denetim düz çalışınca zincire kaydolur; bitiş kartı onları eksik saymaz."""
        from yolharitasi import bitis, zincir

        for eylem in ("mimari", "backend", "yapi"):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--kok", str(self.kok), "yarim", eylem]), 0, eylem)
        adimlar = zincir.oku(self.ayar)["adimlar"]
        self.assertEqual(
            {k for k in ("MOT-BAS-10a", "MOT-BAS-10b", "MOT-BAS-10c") if k in adimlar},
            {"MOT-BAS-10a", "MOT-BAS-10b", "MOT-BAS-10c"},
        )
        self.assertTrue(adimlar["MOT-BAS-10a"]["cikti"].startswith("# Mimari denetim 1/3"), adimlar["MOT-BAS-10a"]["cikti"])
        self.assertTrue(adimlar["MOT-BAS-10a"]["ozet"].startswith("Amaç:"), "özet başlık değil ilk içerik (MOT-BAS-53)")
        with contextlib.redirect_stdout(io.StringIO()):
            main(["--kok", str(self.kok), "yarim", "agac"])
        self.assertNotIn("MOT-BAS-2d", zincir.oku(self.ayar)["adimlar"], "hatta --uygula isteyen adım düz taslakta yazmaz")
        duz = [e for e in ("mimari", "backend", "yapi", "agac", "sira") if zincir.duz_adim(e)]
        self.assertEqual(duz, ["mimari", "backend", "yapi"])
        kayitsiz = ("MOT-BAS-2a", "MOT-BAS-26c", "MOT-BAS-2h")
        for kod in [k for k in zincir._kodlar() if k not in adimlar and k not in kayitsiz]:
            zincir.kaydet(self.ayar, kod, "g", f"çıktı {kod}")
        kart = bitis.kart(self.ayar, yaz=False)
        self.assertIsNotNone(kart)
        self.assertNotIn("Eksik", kart or "")
