"""Keşif katmanı (TASARIM §22.2, §23.1): kod haritası, sıcak noktalar, taban, `etki`, `kur --kesif`.

Keşif salt okumadır: projeye dosya yazmaz, proje kodunu / testlerini çalıştırmaz, ağ kullanmaz. Önbellek kurulum onayına kadar
kullanıcının klasöründe durur (`~/.yolharitasi/onbellek/<proje>/`).
"""

from __future__ import annotations

import ast
import contextlib
import re
import warnings
from pathlib import Path
from typing import Any

from . import olay
from .ayar import AYAR_ADI, Ayar
from .envanter import _junction_mi
from .git import _git as git_
from .git import onek
from .katman import ATLA, GIZLI_DESEN, _oku_json, _yaz_json, karma, onbellek_dizini, profil, sablon_oner
from .kur_git import kesif_satirlari

KOD_UZANTI = (".py", ".ts", ".tsx", ".js", ".mjs")
JS_IMPORT = re.compile(r"""(?:import\s[^'"]*?from\s*|import\s*\(|require\s*\()\s*['"](\.{1,2}/[^'"]+)['"]""")
PLAN_ADLARI = ("ROADMAP", "TODO", "CHANGELOG", "PLAN")
PLAN_KLASORLERI = (".planning", "openspec", "specs", ".kiro")
TAKIPCILER = {".beads": "beads", "backlog": "Backlog.md", ".taskmaster": "Task Master"}
KURAL_DOSYALARI = ("CLAUDE.md", "AGENTS.md", ".cursor/rules", ".claude")


def kullanici_onbellegi(kok: Path) -> Path:
    return Path.home() / ".yolharitasi" / "onbellek" / re.sub(r"[^\w.-]+", "_", kok.resolve().name)


def gecici_ayar(kok: Path) -> Ayar:
    """Kurulmamış proje için salt okuma ayarı (önbellek kullanıcı klasöründe)."""
    kok = kok.resolve()
    return Ayar(
        kok=kok,
        bicim=1,
        ad=kok.name,
        kod="",
        sablon="yazilim",
        kasa=kok,
        harita=kok / "yol-haritasi",
        kategoriler=[],
        kisi_gereken=[],
        korunan=[],
        korunan_hata=None,
        otonom_kapsam=[],
        her_zaman_sor=[],
        bitti_tanimi="",
        bitti_komut={},
        zaman_asimi=900,
        ham={"onbellek": {"yer": str(kullanici_onbellegi(kok))}},
        salt_okuma=True,
    )


def _alt_klasorler(d: Path) -> list[Path]:
    """Gizli ve atlanan klasörler ile bağlantılar (junction dahil) dışındaki alt klasörler."""
    try:
        return sorted(
            x for x in d.iterdir() if x.is_dir() and not _junction_mi(x) and x.name not in ATLA and not x.name.startswith(".")
        )
    except OSError:
        return []


def _dosyalar(kok: Path, sinir: int = 20000) -> list[Path]:
    """`katman._dosyalar` gibi, ama junction ve sembolik bağ klasörlerine girmez (kök dışına çıkılmaz)."""
    sonuc: list[Path] = []
    yigin = [kok]
    while yigin and len(sonuc) < sinir:
        try:
            for p in yigin.pop().iterdir():
                if p.name in ATLA or p.name.startswith(".") and p.is_dir():
                    continue
                if not p.is_dir():
                    sonuc.append(p)
                elif not _junction_mi(p):
                    yigin.append(p)
        except OSError:
            continue
    return sonuc


def plan_dosyalari(kok: Path) -> list[Path]:
    """Kökte ve bir alt klasörde (2. derinlik) ROADMAP / TODO / PLAN … dosyaları; CHANGELOG yalnız kökte."""
    sonuc: list[Path] = []
    for d in (kok, *_alt_klasorler(kok)):
        adlar = PLAN_ADLARI if d == kok else tuple(a for a in PLAN_ADLARI if a != "CHANGELOG")
        try:
            icerik = sorted(d.iterdir())
        except OSError:
            continue
        for x in icerik:
            # alt klasörde yalnız belge: `plan.py` gibi kod dosyası plan sayılmaz
            if x.is_file() and x.name.upper().startswith(adlar) and (d == kok or x.suffix.lower() in (".md", ".txt", "")):
                sonuc.append(x)
    return sonuc


def plan_klasorleri(kok: Path) -> list[tuple[Path, list[Path]]]:
    """Plan aracı klasörleri (.planning, openspec, specs, .kiro), kökte ve bir alt klasörde; .md içermeyen sayılmaz."""
    sonuc = []
    for d in (kok, *_alt_klasorler(kok)):
        for ad in PLAN_KLASORLERI:
            k = d / ad
            if not k.is_dir() or _junction_mi(k):
                continue
            md = sorted(p for p in _dosyalar(k, 2000) if p.suffix.lower() == ".md" and not GIZLI_DESEN.search(p.name))
            if md:
                sonuc.append((k, md))
    return sonuc


def _git(kok: Path, *argv: str) -> str:
    """Salt okuma git; alt klasör projesinde geçmiş / durum yalnız o klasörü görür (`git.kapsa`)."""
    return git_(kok, *argv) or ""


def kod_dosyalari(kok: Path, sinir: int = 6000) -> list[Path]:
    liste = _git(kok, "ls-files")
    if liste:
        yollar = [kok / s for s in liste.splitlines() if s.endswith(KOD_UZANTI)]
    else:
        yollar = [p for p in _dosyalar(kok) if p.suffix in KOD_UZANTI]
    return [p for p in yollar if p.is_file()][:sinir]


def _py_modul(kok: Path, p: Path) -> str:
    g = p.relative_to(kok).with_suffix("")
    parca = list(g.parts)
    if parca and parca[-1] == "__init__":
        parca.pop()
    return ".".join(parca)


def _py_ad_haritasi(kok: Path, dosyalar: list[Path]) -> dict[str, str]:
    """İçe aktarma adı → dosya. Sıra: kökten tam ad; paket kökünden ad (src düzeni, PYTHONPATH kökü:
    `motor/yolharitasi/cli.py` ← `yolharitasi.cli`); tek eşleşen son ek (en az iki parça, `__init__.py`'siz ad alanı).

    Paket kökü: dosyanın üstünde `__init__.py` taşıyan klasör zincirinin bittiği yer. Birden çok dosyaya düşen ad
    belirsizdir, kenar kurulmaz. Gevşek betik (paketsiz) yalnız tam adla eşleşir: `json` gibi std adları çalınmaz.
    """
    tam: dict[str, str] = {}
    ikincil: dict[str, set[str]] = {}
    for p in dosyalar:
        if p.suffix != ".py":
            continue
        g = p.relative_to(kok).as_posix()
        ad = _py_modul(kok, p)
        tam.setdefault(ad, g)
        parca = ad.split(".")
        d = p.parent
        while d != kok and (d / "__init__.py").is_file():
            d = d.parent
        paketli = d != p.parent or p.name == "__init__.py"
        derinlik = len(p.parent.relative_to(d).parts) + (0 if p.name == "__init__.py" else 1) if paketli else 0
        for i in range(1, len(parca)):
            son = parca[i:]
            if len(son) >= 2 or (paketli and len(son) == derinlik):
                ikincil.setdefault(".".join(son), set()).add(g)
    sonuc = {a: next(iter(v)) for a, v in ikincil.items() if len(v) == 1 and a not in tam}
    sonuc.update(tam)
    return sonuc


def _py_importlar(metin: str) -> list[tuple[str, int, int]]:
    """(ad, göreli seviye, satır)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            agac = ast.parse(metin)
    except (SyntaxError, ValueError):
        return []
    sonuc = []
    for d in ast.walk(agac):
        if isinstance(d, ast.Import):
            sonuc += [(a.name, 0, d.lineno) for a in d.names]
        elif isinstance(d, ast.ImportFrom):
            mod = d.module or ""
            sonuc += [(f"{mod}.{a.name}" if mod else a.name, d.level, d.lineno) for a in d.names]
    return sonuc


def importlar(kok: Path, p: Path, metin: str, py_modul: dict[str, str]) -> list[tuple[str, int]]:
    """Dosyanın proje içi içe aktarmaları: (hedef dosya, satır)."""
    sonuc: list[tuple[str, int]] = []
    if p.suffix == ".py":
        paket = _py_modul(kok, p).split(".")
        if p.name != "__init__.py":
            paket = paket[:-1]
        for ad, seviye, satir in _py_importlar(metin):
            tam = ".".join(paket[: len(paket) - seviye + 1] + ([ad] if ad else [])) if seviye else ad
            for aday in (tam, tam.rsplit(".", 1)[0]):
                if aday in py_modul:
                    sonuc.append((py_modul[aday], satir))
                    break
    else:
        for m in JS_IMPORT.finditer(metin):
            taban = (p.parent / m.group(1)).resolve()
            for son in ("", ".ts", ".tsx", ".js", "/index.ts", "/index.js"):
                ayol = Path(str(taban) + son)
                if ayol.is_file():
                    with contextlib.suppress(ValueError):
                        sonuc.append((ayol.relative_to(kok).as_posix(), metin.count("\n", 0, m.start(1)) + 1))
                    break
    return sonuc


def import_satiri(ayar: Ayar, kaynak: str, hedefler: set[str]) -> int:
    """`kaynak` dosyasında `hedefler`den birini içe aktaran ilk satır; yoksa 0."""
    kok = ayar.kok
    try:
        metin = (kok / kaynak).read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return 0
    py_modul = _py_ad_haritasi(kok, kod_dosyalari(kok))
    return min((s for h, s in importlar(kok, kok / kaynak, metin, py_modul) if h in hedefler and h != kaynak), default=0)


def kod_haritasi(ayar: Ayar, zorla: bool = False) -> dict[str, Any]:
    """Modüller ve içe aktarma ağı: stdlib asgari (ast + JS kalıbı). `graphify-out/` olsa da kendi ağımız kurulur.

    Yalnız karması değişen dosyalar yeniden ayrıştırılır.
    """
    kok = ayar.kok
    yol = onbellek_dizini(ayar) / "kod-haritasi.json"
    eski = {} if zorla else _oku_json(yol).get("dosyalar", {})
    dosyalar = kod_dosyalari(kok)
    py_modul = _py_ad_haritasi(kok, dosyalar)
    yeni: dict[str, Any] = {}
    yenilenen = 0
    for p in dosyalar:
        g = p.relative_to(kok).as_posix()
        ham = p.read_bytes()
        k = karma(ham)
        if g in eski and eski[g]["karma"] == k:
            yeni[g] = eski[g]
            continue
        yenilenen += 1
        metin = ham.decode("utf-8", errors="replace")
        hedefler = {h for h, _ in importlar(kok, p, metin, py_modul)}
        yeni[g] = {"karma": k, "satir": metin.count("\n") + 1, "import": sorted(hedefler - {g})}
    _yaz_json(yol, {"zaman": olay.simdi(), "dosyalar": yeni})
    giren: dict[str, int] = {}
    for v in yeni.values():
        for h in v["import"]:
            giren[h] = giren.get(h, 0) + 1
    onem = sorted(yeni, key=lambda g: (-giren.get(g, 0), -yeni[g]["satir"]))
    return {"kaynak": "stdlib", "moduller": yeni, "onem": onem, "giren": giren, "yenilenen": yenilenen}


def sicak_noktalar(ayar: Ayar, harita: dict[str, Any], sinir: int = 10) -> list[tuple[str, int, int]]:
    """Değişim sıklığı (son 500 commit) × boyut (Code Maat yöntemi, asgari)."""
    say: dict[str, int] = {}
    for s in _git(ayar.kok, "log", "-500", "--name-only", "--format=").splitlines():
        s = s.strip()
        if s:
            say[s] = say.get(s, 0) + 1
    moduller = harita.get("moduller", {})
    puan = [(g, n, int(moduller.get(g, {}).get("satir", 0))) for g, n in say.items() if g in moduller]
    return sorted(puan, key=lambda x: -(x[1] * max(1, x[2])))[:sinir]


def etki(ayar: Ayar, hedef: str) -> str:
    """`etki <dosya / ID>`: dosyayı içe aktaranlar (dolaylı) + o dosyalara dokunan maddeler + tabandaki durum."""
    from .harita import Harita
    from .sira import dosyalar

    harita = kod_haritasi(ayar)
    moduller: dict[str, Any] = harita.get("moduller", {})
    h = Harita.yukle(ayar) if (ayar.kok / AYAR_ADI).is_file() else None
    kaynaklar: list[str]
    if h is not None and hedef.lower() in h.maddeler:
        kaynaklar = dosyalar(h.maddeler[hedef.lower()])
    else:
        kaynaklar = [hedef.replace("\\", "/")]
    ters: dict[str, list[str]] = {}
    for g, v in moduller.items():
        for i in v["import"]:
            ters.setdefault(i, []).append(g)
    bas = {g for g in moduller for k in kaynaklar if g == k or g.startswith(k.rstrip("/") + "/")}
    etkilenen, yigin = set(bas), list(bas)
    while yigin:
        x = yigin.pop()
        for y in ters.get(x, []):
            if y not in etkilenen:
                etkilenen.add(y)
                yigin.append(y)
    st = [f"{hedef}: {len(bas)} dosya, {len(etkilenen - bas)} dolaylı etkilenen"]
    st += [f"- {g}" for g in sorted(etkilenen - bas)[:12]]
    if h is not None:
        maddeler = [
            m for m in h.maddeler.values() if any(d in etkilenen or any(d.startswith(e) for e in etkilenen) for d in dosyalar(m))
        ]
        bitmis = [m for m in maddeler if m.kutu == "x"]
        if maddeler:
            st.append("maddeler: " + ", ".join(f"{m.kod}[{m.kutu}]" for m in maddeler[:10]))
        if bitmis:
            st.append(f"! {len(bitmis)} biten madde yeniden doğrulanmalı: " + ", ".join(m.kod for m in bitmis[:5]))
    taban = _oku_json(onbellek_dizini(ayar) / "taban.json")
    if taban:
        sonuc = taban.get("sonuc", {})
        kirik = [a for a, v in sonuc.items() if not v.get("ok") and not v.get("eksik")]
        eksik = [a for a, v in sonuc.items() if not v.get("ok") and v.get("eksik")]
        durum = [f"{ad}: {', '.join(x)}" for ad, x in (("önceden kırık", kirik), ("kurulum eksik", eksik)) if x]
        st.append(f"taban ({str(taban.get('zaman', ''))[:10]}): " + (" · ".join(durum) or "temiz"))
    return "\n".join(st)[:2048]


def taban(ayar: Ayar, onay: bool, yeniden: bool = False) -> dict[str, Any]:
    """Testlerin, derlemenin ve lint'in kurulumdaki hâli (MOT-BAS-2c: `taban.al`). Proje kodu çalışır: yalnız kişi onayıyla
    (`--onay`), bir kez; varsa çalıştırmadan döner, yeniden almak `yeniden` ister."""
    from . import taban as taban_

    return taban_.al(ayar, onay, yeniden)


def kesif(kok: Path) -> str:
    """`yh kur --kesif`: ≤ 3 KB özet. Projeye yazmaz; önbellek ~/.yolharitasi/onbellek/<proje>/."""
    kok = kok.resolve()
    ayar = gecici_ayar(kok)
    p = profil(ayar)
    kh = kod_haritasi(ayar)
    st = [f"# Keşif: {kok.name}", ""]
    diller = ", ".join(f"{d} {n}" for d, n in list(p["diller"].items())[:5]) or "—"
    st.append(f"**Kimlik:** {diller} · manifest: {', '.join(p['manifestler'][:6]) or '—'}")
    ust = sorted(x.name + ("/" if x.is_dir() else "") for x in kok.iterdir() if x.name not in ATLA and not x.name.startswith("."))
    st.append(f"**Klasörler:** {' '.join(ust[:25])}")
    sab, neden = sablon_oner(kok)
    st.append(f"**Şablon önerisi:** {sab} ({neden}) · yh init --sablon {sab}")
    giris = [g for g in kh.get("onem", [])[:8]]
    if giris:
        st.append(f"**Önemli modüller:** {', '.join(giris)}")
    tarihler = _git(kok, "log", "--format=%cs").split()
    yas = tarihler[-1] if tarihler else ""
    sayi = _git(kok, "rev-list", "--count", "HEAD").strip()
    son = _git(kok, "log", "-30", "--format=%s").splitlines()
    dallar = [d.strip("* ").strip() for d in _git(kok, "branch").splitlines() if d.strip()]
    degisen = [s for s in _git(kok, "status", "--porcelain", "-uall").splitlines() if s.strip()]
    on = onek(kok)
    alt = f" · alt klasör: {on.rstrip('/')} (geçmiş yalnız bu klasör)" if on else ""
    if sayi and sayi != "0":
        st.append(f"**Durum:** {sayi} commit (ilk {yas or '?'}) · dal {len(dallar)} · commit'lenmemiş {len(degisen)}{alt}")
        st.append("**Son commit'ler:** " + " · ".join(s[:50] for s in son[:8]))
    elif on:
        st.append(f"**Durum:** bu klasörde commit yok, hepsi commit'lenmemiş ({len(degisen)}){alt}")
    else:
        st.append("**Durum:** git yok ya da commit yok")
    st += kesif_satirlari(kok)  # git durumu + kurulum düğmeleri (MOT-BAS-36b)
    st.append(
        f"**Komutlar:** {', '.join(f'{a}: `{k}`' for a, k in p['komutlar'].items()) or '—'}"
        + (" · CI var" if (kok / ".github" / "workflows").is_dir() else "")
    )
    bulunan = [x.relative_to(kok).as_posix() for x in plan_dosyalari(kok)]
    planlar = [a for a in bulunan if "/" not in a]
    alttaki = [a for a in bulunan if "/" in a]
    planlar += alttaki[:6] + ([f"+{len(alttaki) - 6} alt plan dosyası"] if len(alttaki) > 6 else [])
    planlar += [f"{k.relative_to(kok).as_posix()}/ ({len(md)})" for k, md in plan_klasorleri(kok)[:6]]
    if (kok / "docs" / "plans").is_dir():
        planlar.append(f"docs/plans ({len(list((kok / 'docs' / 'plans').glob('*.md')))})")
    hepsi = _dosyalar(kok, 50000)
    mdler = [x for x in hepsi if x.suffix == ".md"]
    adr = [x for x in mdler if re.search(r"(?i)(^|/)(adr|decisions?)", x.relative_to(kok).as_posix())][:200]
    if adr:
        planlar.append(f"ADR / karar ({len(adr)})")
    kutu = todo = 0
    for x in mdler:
        try:
            kutu += len(re.findall(r"(?m)^\s*[-*] \[ \]", x.read_text(encoding="utf-8", errors="replace")))
        except OSError:
            continue
    for x in kod_dosyalari(kok):
        try:
            todo += len(re.findall(r"\b(TODO|FIXME|HACK\b|shortcut:)", x.read_text(encoding="utf-8", errors="replace")))
        except OSError:
            continue
    takip = [ad for d, ad in TAKIPCILER.items() if (kok / d).exists()]
    st.append(
        f"**Plan kaynakları:** {', '.join(planlar) or '—'} · açık kutucuk {kutu} · TODO/FIXME/HACK {todo}"
        + (f" · takipçi: {', '.join(takip)}" if takip else "")
    )
    kurallar = [k for k in KURAL_DOSYALARI if (kok / k).exists()]
    st.append(f"**Ajan kuralları:** {', '.join(kurallar) or '—'}")
    adaylar = [kok, *(x for x in kok.iterdir() if x.is_dir() and x.name not in ATLA and not _junction_mi(x))]
    adaylar += [y for x in adaylar[1:] for y in x.iterdir() if y.is_dir() and y.name not in ATLA and not _junction_mi(y)]
    kasa = [(x.relative_to(kok).as_posix() or ".") for x in adaylar if (x / ".obsidian").is_dir()][:3]
    gizli = [x.relative_to(kok).as_posix() for x in hepsi if GIZLI_DESEN.search(x.name)][:8]
    st.append(
        f"**Ortam:** Obsidian kasası: {', '.join(kasa) or 'yok'} · çıktı: {', '.join(p['cikti_klasorleri']) or '—'}"
        f" · gizli (yalnız ad): {', '.join(gizli) or '—'} · korunan aday: {', '.join(p['korunan_adaylar']) or '—'}"
    )
    st.append("")
    st.append(f"Önbellek: {onbellek_dizini(ayar)} (projeye yazılmadı). Sonraki adım: kurulum planı (yh-kur skill'i).")
    metin = "\n".join(st)
    while len(metin.encode("utf-8")) > 3072:
        metin = metin[: len(metin) - 200]
    _yaz_json(onbellek_dizini(ayar) / "kesif.json", {"zaman": olay.simdi(), "ozet": metin})
    return metin
