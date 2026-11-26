"""Yarım projede mimari denetim, 3. soru (MOT-BAS-10c, F-0006): dosya yapısı ve çekirdek doğru mu.

`yh yarim yapi` salt okuma: projenin klasörlerini dosya düzeni çekirdeğiyle (MOT-BAS-1h, şablonun ya da projenin `[[duzen]]`
listesi) karşılaştırır. Her çekirdek klasör `var`, `eşdeğer` (başka adla var: `test/`, `lib/`, kod taşıyan klasör …) ya da `yok`.
Ayrıca kök düzeni (kökte dağınık kod / test / betik, kalabalık kök, README, `.gitignore`), CLAUDE.md (§12: yh bloğu, komutlar,
klasörler) ve git'te üretilen dosya taranır. Çıktının sonunda çekirdek önerisi: klasör iskeleti taslağı (var olan ad korunur,
değişim maliyeti; yalnız eksik çekirdek açılır).
`--uygula --dugum <ID>` bulguları `bulundu:: <ID>` madde olarak yazar (`ice:: denetim:yapi:…`, yeniden çalışınca eklemez). Kodu
taşıyan bulgu `büyük`: çekirdek klasöre ve içe aktarmalara dokunur, onaysız sıraya girmesin diye `kisi:: karar` kapısıyla yazılır;
tek turda kişiye sorulması MOT-BAS-10d.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from . import olay
from .ayar import Ayar
from .git import _git
from .harita import Harita
from .hata import YhHata
from .katman import DIL_UZANTI, _dosyalar

KONULAR = (
    ("cekirdek", "Çekirdek klasörler"),
    ("kok", "Kök düzeni"),
    ("claude", "CLAUDE.md"),
    ("uretilen", "Üretilen dosyalar"),
)
ANAHTAR_ON = "denetim:yapi:"
KANIT_SINIR = 3
KOK_KOD = 5  # kökte bu kadar (yapılandırma dışı) kod dosyası: dağınık
KOK_DOSYA = 25  # kökte bu kadar dosya: kalabalık
KOK_BETIK = 3  # kökte bu kadar betik: scripts/ önerilir
BUYUK_PROJE = 20  # bu kadar kod dosyasının üstünde belge klasörü beklenir

# Çekirdek klasörün başka adları (var olan ad korunur). `src` için ayrıca kod taşıyan üst klasörler eşdeğer sayılır.
ESDEGER = {
    "src": ("lib", "app", "source", "pkg", "packages", "internal", "cmd"),
    "tests": ("test", "__tests__", "spec", "specs", "testing"),
    "docs": ("doc", "documentation", "belgeler"),
    "scripts": ("script", "bin", "tools", "araclar"),
}
BETIK_UZANTI = (".sh", ".ps1", ".bat", ".cmd")
YAPILANDIRMA = re.compile(
    r"(?i)^(setup|conftest|manage|noxfile|tasks|fabfile|__init__|__main__)\.py$|\.config\.[cm]?[jt]s$|^(gulpfile|gruntfile)\.[jt]s$"
)
TEST_ADI = re.compile(r"(?i)(^test_.*\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$)")
URETILEN_KLASOR = {"node_modules", "dist", "build", "__pycache__", ".venv", "venv", "target", "coverage", ".pytest_cache"}
URETILEN_UZANTI = (".pyc", ".pyo", ".o", ".obj", ".class", ".exe", ".dll", ".so", ".dylib")
CLAUDE_ADLARI = ("CLAUDE.md", ".claude/CLAUDE.md")
README_ADLARI = ("README.md", "README.rst", "README.txt", "README")


@dataclass
class Bulgu:
    konu: str  # KONULAR anahtarı
    baslik: str
    oneri: str
    kanit: list[str] = field(default_factory=list)  # dosya ya da klasör/
    buyuk: bool = False  # kodu / çekirdek klasörü taşır: kişi kararı (MOT-BAS-10d)
    anahtar: str = ""

    @property
    def dosyalar(self) -> list[str]:
        return sorted({k.rstrip("/") for k in self.kanit if not k.startswith("(")})


@dataclass
class Cekirdek:
    yol: str  # şablondaki yol
    amac: str
    durum: str  # var | esdeger | yok
    karsilik: list[str]  # var olan klasör(ler)


@dataclass
class Denetim:
    cekirdek: list[Cekirdek]
    ozel: list[str]  # çekirdek dışı, kod taşıyan üst klasörler
    bulgular: list[Bulgu]
    iskelet: list[str]  # çekirdek önerisi satırları
    kod_sayisi: int


def _anahtar(konu: str, ad: str) -> str:
    return ANAHTAR_ON + konu + ":" + re.sub(r"[^\w.-]+", "-", ad.lower()).strip("-")[:60]


def _izlenen(ayar: Ayar) -> list[str] | None:
    """git'in izlediği dosyalar; git deposu değilse None."""
    if (_git(ayar.kok, "rev-parse", "--is-inside-work-tree") or "").strip() != "true":
        return None
    return [s for s in (_git(ayar.kok, "ls-files") or "").splitlines() if s]


def _kok_klasorleri(ayar: Ayar) -> set[str]:
    from .yarim import _harita_goreli

    hr = _harita_goreli(ayar).split("/")[0]
    return {p.name for p in ayar.kok.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name != hr}


def _kok_dosyalari(ayar: Ayar) -> list[str]:
    return sorted(p.name for p in ayar.kok.iterdir() if p.is_file() and not p.name.startswith("."))


def cekirdek_karsilastir(ayar: Ayar, klasorler: set[str], kod_dallari: list[str]) -> list[Cekirdek]:
    """Her çekirdek klasör: var | eşdeğer (başka adla) | yok."""
    from .hat import duzen_onerileri

    liste = duzen_onerileri(ayar)
    tum_esdeger = {e for y in liste for e in (y["yol"].strip("/"), *ESDEGER.get(y["yol"].strip("/"), ()))}
    sonuc: list[Cekirdek] = []
    for d in liste:
        yol = d["yol"].strip("/")
        ust = yol.split("/")[0]
        if (ayar.kok / yol).is_dir():
            sonuc.append(Cekirdek(yol, d["amac"], "var", [yol]))
            continue
        es = [e for e in ESDEGER.get(ust, ()) if e in klasorler]
        if ust == "src":  # kod taşıyan, başka çekirdeğe ait olmayan üst klasörler de kaynak kodun evi
            es += [k for k in kod_dallari if k not in tum_esdeger and k not in es]
        sonuc.append(Cekirdek(yol, d["amac"], "esdeger" if es else "yok", es))
    return sonuc


def denetle(ayar: Ayar) -> Denetim:
    from .yarim import KOK, _proje_dosyasi, dal_yollari, kod_dosyalari

    kod = kod_dosyalari(ayar)
    dallar, _ = dal_yollari(ayar, kod)
    kod_dallari = sorted({d.split("/")[0] for d in dallar if d != KOK})
    klasorler = _kok_klasorleri(ayar)
    cek = cekirdek_karsilastir(ayar, klasorler, kod_dallari)
    cek_yol = {e for c in cek for e in (c.yol.split("/")[0], *ESDEGER.get(c.yol.split("/")[0], ()), *c.karsilik)}
    ozel = [k for k in kod_dallari if k not in cek_yol]
    kok_dosya = _kok_dosyalari(ayar)
    tum = sorted(p.relative_to(ayar.kok).as_posix() for p in _dosyalar(ayar.kok))
    tum = [g for g in tum if _proje_dosyasi(ayar, g)]
    b: list[Bulgu] = []
    durum = {c.yol.split("/")[0]: c for c in cek}

    # --- kök düzeni: kökte dağınık kod (çekirdeğe taşımak büyük değişiklik)
    kok_kod = [g for g in kok_dosya if PurePosixPath(g).suffix.lower() in DIL_UZANTI and not YAPILANDIRMA.search(g)]
    kok_kod = [g for g in kok_kod if not TEST_ADI.search(g)]
    if len(kok_kod) >= KOK_KOD:
        src = durum.get("src")
        hedef = (src.karsilik[0] if src and src.karsilik else "src") + "/"
        b.append(
            Bulgu(
                "kok",
                f"Kod kökte dağınık: {len(kok_kod)} dosya",
                f"`{hedef}` altına taşı (içe aktarmalar ve giriş noktası değişir; önce test, sonra tek seferde)",
                kok_kod,
                buyuk=True,
            )
        )
    # --- testler
    testler = [g for g in tum if TEST_ADI.search(PurePosixPath(g).name)]
    kok_test = [g for g in testler if "/" not in g]
    t = durum.get("tests")
    if len(kok_test) >= 2:
        hedef = (t.karsilik[0] if t and t.karsilik else "tests") + "/"
        oneri = f"`{hedef}` altına taşı, test komutunu güncelle"
        b.append(Bulgu("kok", f"Testler kökte: {len(kok_test)} dosya", oneri, kok_test))
    # --- aynı işe iki klasör (test/ + tests/, doc/ + docs/)
    for c in cek:
        ust = c.yol.split("/")[0]
        ikiz = sorted({ust, *ESDEGER.get(ust, ())} & klasorler)
        if ust != "src" and len(ikiz) > 1:
            b.append(
                Bulgu(
                    "cekirdek",
                    f"Aynı işe iki klasör: {' + '.join(k + '/' for k in ikiz)}",
                    f"tek klasörde birleştir (`{ikiz[0]}/` ya da `{ust}/`), yolları güncelle",
                    [k + "/" for k in ikiz],
                )
            )
    # --- eksik çekirdek: yalnız gerektiğinde bulgu (küçük projede docs / scripts şart değil)
    for c in cek:
        if c.durum != "yok":
            continue
        ust = c.yol.split("/")[0]
        if ust in ("src", "tests"):
            continue  # kökte dağınık kod / test yukarıda; test dosyası hiç yoksa backend denetimi (MOT-BAS-10b) Test başlığı
        if ust == "docs":
            if len(kod) > BUYUK_PROJE:
                b.append(
                    Bulgu(
                        "cekirdek",
                        f"Belge klasörü yok ({len(kod)} kod dosyası)",
                        f"`{c.yol}/` aç: {c.amac or 'tasarım ve belgeler'} (mimari özet, kararlar)",
                        ["(docs/ yok)"],
                    )
                )
            continue
        if ust == "scripts":
            betik = [g for g in kok_dosya if g.lower().endswith(BETIK_UZANTI)]
            if len(betik) >= KOK_BETIK:
                b.append(Bulgu("kok", f"Betikler kökte: {len(betik)} dosya", f"`{c.yol}/` altına taşı", betik))
            continue
        b.append(Bulgu("cekirdek", f"Çekirdek klasör yok: {c.yol}/", f"`{c.yol}/` aç: {c.amac}", [f"({c.yol}/ yok)"]))
    # --- kök kalabalık, README, .gitignore
    if len(kok_dosya) > KOK_DOSYA:
        b.append(
            Bulgu(
                "kok",
                f"Kök kalabalık: {len(kok_dosya)} dosya",
                "yalnız manifest / README / lisans / yapılandırma kökte kalsın; gerisi çekirdek klasörlere",
                kok_dosya,
            )
        )
    if not any((ayar.kok / a).is_file() for a in README_ADLARI):
        b.append(Bulgu("kok", "README yok", "README.md: amaç, kurulum, çalıştırma (tek ekran)", ["(README yok)"]))
    izlenen = _izlenen(ayar)
    if izlenen is not None and not (ayar.kok / ".gitignore").is_file():
        oneri = ".gitignore aç: üretilen klasörler, sanal ortam, gizli dosyalar"
        b.append(Bulgu("kok", ".gitignore yok", oneri, ["(.gitignore yok)"]))
    # --- CLAUDE.md (§12)
    b += _claude_bulgulari(ayar, cek)
    # --- git'te üretilen dosya
    if izlenen:
        uretilen = [
            g for g in izlenen if any(p in URETILEN_KLASOR for p in g.split("/")[:-1]) or g.lower().endswith(URETILEN_UZANTI)
        ]
        if uretilen:
            klas = sorted({next((p + "/" for p in g.split("/")[:-1] if p in URETILEN_KLASOR), g) for g in uretilen})
            b.append(
                Bulgu(
                    "uretilen",
                    f"Üretilen dosya git'te: {len(uretilen)} dosya",
                    "git rm -r --cached + .gitignore'a ekle (dosya diskte kalır)",
                    klas,
                )
            )
    for x in b:
        x.anahtar = x.anahtar or _anahtar(x.konu, re.sub(r"\d+", "", x.baslik))  # sayılar değişse de anahtar aynı
    return Denetim(cek, ozel, b, iskelet(cek, ozel, b), len(kod))


def _claude_bulgulari(ayar: Ayar, cek: list[Cekirdek]) -> list[Bulgu]:
    from .katman import tarif
    from .saglik import BLOK_BAS

    yol = next((ayar.kok / a for a in CLAUDE_ADLARI if (ayar.kok / a).is_file()), None)
    if yol is None:
        return [
            Bulgu(
                "claude",
                "CLAUDE.md yok",
                "§12 taslağı: amaç, kararlar, klasörler, komutlar, sınır, kanıt + yh bloğu (yh hat duzen taslak biçimi)",
                ["(CLAUDE.md yok)"],
            )
        ]
    metin = yol.read_text(encoding="utf-8", errors="replace")
    eksik: list[str] = []
    if BLOK_BAS not in metin:
        eksik.append("yh bloğu")
    komut = [d["komut"] for d in tarif(ayar).values() if d.get("komut")]
    if komut and not any(k.split()[0] in metin for k in komut):
        eksik.append("komutlar")
    var = [k for c in cek for k in c.karsilik]
    if var and not any(re.search(rf"(?<![\w-]){re.escape(k)}/", metin) for k in var):
        eksik.append("klasörler")
    if not eksik:
        return []
    g = yol.relative_to(ayar.kok).as_posix()
    return [
        Bulgu(
            "claude",
            f"CLAUDE.md eksik: {', '.join(eksik)}",
            "eksikleri ekle (§12: kısa kural satırı; sıradaki iş / devir skill'de kalır)",
            [g],
        )
    ]


def iskelet(cek: list[Cekirdek], ozel: list[str], b: list[Bulgu]) -> list[str]:
    """Çekirdek önerisi: klasör iskeleti taslağı. Var olan ad korunur (değişim maliyeti); yalnız gereken çekirdek açılır."""
    st: list[str] = []
    for c in cek:
        if c.durum == "var":
            st.append(f"{c.yol}/ · {c.amac} · var")
        elif c.durum == "esdeger":
            st.append(f"{c.yol}/ · {c.amac} · eşdeğer: {', '.join(k + '/' for k in c.karsilik[:3])} (ad korunur)")
        elif any(f"`{c.yol}/`" in x.oneri for x in b):
            st.append(f"{c.yol}/ · {c.amac} · aç")
        else:
            st.append(f"{c.yol}/ · {c.amac} · gerek yok (şimdilik)")
    st += [f"{k}/ · projeye özgü · kalır" for k in ozel[:6]]
    return st


def cevap(d: Denetim, konu: str) -> str:
    bs = [x for x in d.bulgular if x.konu == konu]
    if not bs:
        return "temiz"
    n = sum(x.buyuk for x in bs)
    return f"{len(bs)} bulgu" + (f", {n} büyük" if n else "")


def _durum_adi(c: Cekirdek) -> str:
    if c.durum == "var":
        return "var"
    if c.durum == "esdeger":
        return "eşdeğer " + ", ".join(k + "/" for k in c.karsilik[:3])
    return "yok"


def metin(d: Denetim, yazildi: dict[str, Any] | None = None) -> str:
    st = ["# Mimari denetim 3/3: dosya yapısı (MOT-BAS-10c)", ""]
    st.append("**Çekirdek (MOT-BAS-1h):** " + " · ".join(f"{c.yol}/ {_durum_adi(c)}" for c in d.cekirdek))
    if d.ozel:
        st.append("**Projeye özgü:** " + ", ".join(k + "/" for k in d.ozel[:8]))
    st.append(f"Kod dosyası: {d.kod_sayisi}")
    for k, ad in KONULAR:
        st.append("")
        st.append(f"**{ad}:** {cevap(d, k)}")
        for x in (x for x in d.bulgular if x.konu == k):
            yer = ", ".join(x.kanit[:KANIT_SINIR]) + (f" (+{len(x.kanit) - KANIT_SINIR})" if len(x.kanit) > KANIT_SINIR else "")
            st.append(f"- [{'büyük' if x.buyuk else 'madde'}] {x.baslik}" + (f" · {yer}" if yer else "") + f" · öneri: {x.oneri}")
    st += ["", "**Çekirdek önerisi (klasör iskeleti taslağı):**"]
    st += [f"- {s}" for s in d.iskelet]
    st.append("")
    if yazildi is not None:
        st.append(
            f"Yazıldı: {yazildi['madde']} madde, {yazildi['buyuk']} büyük (kisi:: karar)"
            + (f" · zaten vardı: {yazildi['var']}" if yazildi["var"] else "")
        )
        st += [f"- {s}" for s in yazildi["satirlar"][:12]]
    elif d.bulgular:
        st.append(
            "Sıradaki: yh yarim yapi --uygula --dugum <ID> (madde → bulundu:: <ID>; büyük → kisi:: karar);"
            " kişiye tek turda soru MOT-BAS-10d"
        )
    else:
        st.append("Sıradaki: bulgular haritaya (MOT-BAS-10d), sonra boşluk analizi (MOT-BAS-2e)")
    return "\n".join(st)[:3072]


def _alan_sec(h: Harita, dosyalar: list[str], varsayilan: str) -> str:
    """Bulgunun alanı: ilk dosyasının dalına ait (MOT-BAS-2d `yol:`) alan notu; yoksa varsayılan."""
    from .yarim import KOK, dal_yolu

    yollar = {str(n.on.get("yol")): n.kod for n in h.notlar if isinstance(n.on.get("yol"), str) and n.kod}
    if not dosyalar or not yollar:
        return varsayilan
    return yollar.get(dal_yolu(dosyalar[0], [y for y in yollar if y != KOK]), varsayilan)


def uygula(ayar: Ayar, d: Denetim, dugum: str, alan: str | None = None) -> dict[str, Any]:
    """Bulguları `bulundu:: <dugum>` madde olarak yazar; büyük olan `kisi:: karar`. Var olan anahtara dokunmaz."""
    from . import islem

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    varsayilan = h.alan_bul(alan).kod if alan else dm.alan.kod
    var = {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
    sonuc: dict[str, Any] = {"madde": 0, "buyuk": 0, "var": 0, "satirlar": []}
    for x in d.bulgular:
        if x.anahtar in var:
            sonuc["var"] += 1
            continue
        hedef = _alan_sec(Harita.yukle(ayar), x.dosyalar, varsayilan)
        yer = ", ".join(x.kanit[:KANIT_SINIR])
        alanlar = {"not": f"denetim: {yer} · öneri: {x.oneri}" if yer else f"öneri: {x.oneri}", "ice": x.anahtar}
        if x.dosyalar:
            alanlar["dosyalar"] = ", ".join(x.dosyalar[:KANIT_SINIR])
        if x.buyuk:
            alanlar["kisi"] = "karar"
        kid = islem.ekle(ayar, hedef, x.baslik, bulundu=dm.id, alanlar=alanlar)
        sonuc["buyuk" if x.buyuk else "madde"] += 1
        sonuc["satirlar"].append(f"{'büyük' if x.buyuk else 'madde'} {kid.upper()}: {x.baslik}")
        var.add(x.anahtar)
    olay.yaz(ayar.durum_dizini, "yarim_yapi", dugum=dm.id, madde=sonuc["madde"], buyuk=sonuc["buyuk"], var=sonuc["var"])
    return sonuc


def calistir(ayar: Ayar, uygula_: bool, dugum: str | None, alan: str | None) -> str:
    d = denetle(ayar)
    if uygula_:
        if not dugum:
            raise YhHata("--uygula için --dugum <ID> gerekli (bulguların bulunduğu madde, bulundu::)")
        return metin(d, uygula(ayar, d, dugum, alan))
    return metin(d)
