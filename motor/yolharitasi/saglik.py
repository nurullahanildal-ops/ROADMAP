"""`yh saglik` (TASARIM §14) ve `yh uyarla` (CLAUDE.md ↔ skill farkı, §12). Sağlık bildirir, sessizce düzeltmez."""

from __future__ import annotations

import difflib
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from . import bolunme, git, gizlilik, olay, yerimi
from .ayar import Ayar
from .bicim import link_adi
from .dogrula import NOT_SINIRI
from .harita import Harita
from .katman import _oku_json, _yaz_json, belge_dizini, onbellek_dizini
from .metin import kokler

YARIM_GUN = 3
SORU_GUN = 7
SKILL_KOKU = Path(__file__).resolve().parent.parent.parent / "skills"
BLOK_BAS, BLOK_SON = "<!-- yh:basla -->", "<!-- yh:bitir -->"
YH_BLOGU = [
    BLOK_BAS,
    "## Yol haritası (yh)",
    "- Sıradaki iş / kaldığımız yer / sonraki oturum / dosya yeri: `/yh` ve `yh` komutları; ayrıntı skill'de, burada"
    " tekrar edilmez.",
    "- Oturum sonunda `yh devir` kartı olduğu gibi konur.",
    "- Hata çözülünce ya da yöntem oturunca `yh ders ekle` (projenin `hafiza/` klasörü); BEYİN bağlıysa yalnız okunur.",
    BLOK_SON,
]


def _son_olay(olaylar: list[dict[str, Any]], kimlik: str, adlar: tuple[str, ...]) -> datetime | None:
    for k in reversed(olaylar):
        if k.get("id") == kimlik and k.get("olay") in adlar:
            try:
                return datetime.fromisoformat(str(k["zaman"]))
            except (KeyError, ValueError):
                return None
    return None


def kaynak_kaymasi(ayar: Ayar, h: Harita) -> tuple[list[str], list[str]]:
    """Bağlı plan bölümü sonradan değişti mi (`kaynak:: [[dosya#bölüm]]`); kırık bağlantılar."""
    dizin = belge_dizini(ayar)["dosyalar"]
    gecmis_yol = onbellek_dizini(ayar) / "kaynak-karma.json"
    gecmis = _oku_json(gecmis_yol)
    kayan, kirik = [], []
    for m in h.maddeler.values():
        for v in m.alanlar.get("kaynak", []):
            for bag in re.findall(r"\[\[([^\]]+)\]\]", v):
                dosya_adi = link_adi(f"[[{bag}]]")
                bolum = bag.split("#", 1)[1].split("|")[0] if "#" in bag else ""
                if dosya_adi.startswith("F-") or dosya_adi.startswith("S-"):
                    continue
                belge = next((g for g in dizin if Path(g).stem == dosya_adi), None)
                if belge is None:
                    if not any(n.yol.stem == dosya_adi for n in h.notlar):
                        kirik.append(f"{m.kod}: {bag}")
                    continue
                if not bolum:
                    continue
                b = next((x for x in dizin[belge]["bolumler"] if x["baslik"].startswith(bolum) or bolum in x["baslik"]), None)
                if b is None:
                    kirik.append(f"{m.kod}: {bag} (bölüm yok)")
                    continue
                anahtar = f"{m.id}|{bag}"
                if anahtar in gecmis and gecmis[anahtar] != b["karma"]:
                    kayan.append(f"{m.kod}: {bag}")
                gecmis.setdefault(anahtar, b["karma"])
    if not ayar.salt_okuma:
        _yaz_json(gecmis_yol, gecmis)
    return kayan, kirik


def cift_kural(ayar: Ayar, claude_md: Path | None = None) -> list[str]:
    """Aynı kural CLAUDE.md, SKILL.md, reference ve ayarda iki kez mi (başlık + anahtar sözcük, §12.5)."""
    claude_md = claude_md or ayar.kok / "CLAUDE.md"
    if not claude_md.is_file():
        return []

    def basliklar(metin: str) -> list[str]:
        return [s.lstrip("#").strip() for s in metin.splitlines() if s.startswith("#")]

    cmd = basliklar(claude_md.read_text(encoding="utf-8"))
    skill = []
    for p in sorted(SKILL_KOKU.rglob("*.md")) if SKILL_KOKU.is_dir() else []:
        skill += [(p.relative_to(SKILL_KOKU).as_posix(), b) for b in basliklar(p.read_text(encoding="utf-8"))]
    sonuc = []
    for a in cmd:
        ka = kokler(a)
        for yer, b in skill:
            kb = kokler(b)
            if ka and kb and len(ka & kb) / len(ka | kb) >= 0.6:
                sonuc.append(f'CLAUDE.md "{a}" ≈ {yer} "{b}" (öneri: skill\'de kalsın, CLAUDE.md tek satır)')
    return sonuc


CTX_ISARET = "[ctx:atla]"


def ctx_yamasi(ev: Path | None = None) -> list[str]:
    """context-mode eklentisi kuruluysa Agent kancası `[ctx:atla]` işaretini tanıyor mu (MOT-KOS-8).

    Yama eklenti güncellemesinde kaybolur; kayıpta auto mod alt ajan çağrısını onaylamaz, kişi yokken zincir durur.
    Eklenti yoksa uyarı yok. Her sürümün en yenisine bakılır.
    """
    ev = ev or Path.home()
    sonuc = []
    for taban in sorted(ev.glob(".claude*/plugins/cache/context-mode/context-mode")):
        surumler = sorted((d for d in taban.iterdir() if d.is_dir()), key=lambda d: d.stat().st_mtime)
        if not surumler:
            continue
        yol = surumler[-1] / "hooks" / "core" / "routing.mjs"
        try:
            var = CTX_ISARET in yol.read_text(encoding="utf-8")
        except OSError:
            continue
        if not var:
            sonuc.append(
                f"context-mode yaması yok ({surumler[-1].name}, {yol}): Agent istemine `{CTX_ISARET}` tanıyan satır "
                "eklenmeli; yoksa kişi yokken auto mod alt ajan onayı düşer (ders: context-mode Agent istemini değiştirir)"
            )
    return sonuc


def kurulu_kopya() -> list[str]:
    """Kullanıcı düzeyi kurulu komut / skill kopyası depodan eski, eksik ya da fazlaysa tek satır (EKL-KUR-5)."""
    import sys

    depo = Path(__file__).resolve().parents[2]
    if not (depo / "kur_kullanici.py").is_file():
        return []
    sys.path.insert(0, str(depo))
    try:
        import kur_kullanici
    finally:
        sys.path.remove(str(depo))
    satir = kur_kullanici.kurulu_uyarisi(depo)
    return [satir] if satir else []


AD_DOSYA_SINIRI = 10


def kurulum_kalintisi(ayar: Ayar) -> list[str]:
    """MOT-BAS-156: yarım projeye kurulumda görülen artıklar: geçici yer imi, bayat CANLI.md, öteki proje adı."""
    from . import kos  # döngü olmasın diye burada

    st: list[str] = []
    if n := yerimi.kalinti():
        st.append(f"geçici yer imi kalıntısı: {n} satır ({yerimi.dosya()}); sonraki yer imi yazımı ayıklar")
    canli_not = kos.adim_notu_yolu(ayar)
    try:
        yuruyor = "# Şimdi yürüyen" in canli_not.read_text(encoding="utf-8", errors="replace")
    except OSError:
        yuruyor = False
    if yuruyor and (not kos.canli_oku(ayar) or kos.canli_bayat(ayar)):
        st.append(f"bayat CANLI.md: 'Şimdi yürüyen' yazıyor ama koşu yok ya da bayat ({canli_not})")
    adlar = gizlilik.oteki_adlar(ayar.kok, (ayar.ad, ayar.harita.name))
    notlar = gizlilik.adli_notlar(ayar.harita, adlar)
    st += [f"öteki proje adı geçiyor: {x}" for x in notlar[:AD_DOSYA_SINIRI]]
    if len(notlar) > AD_DOSYA_SINIRI:
        st.append(f"öteki proje adı geçiyor: {len(notlar) - AD_DOSYA_SINIRI} dosya daha")
    return st


def saglik(ayar: Ayar, cift: bool = False) -> list[str]:
    h = Harita.yukle(ayar)
    olaylar = olay.oku(ayar.durum_dizini)
    simdi = datetime.now().astimezone()
    st: list[str] = []
    for m in h.maddeler.values():
        if m.kutu == "/" and m.yaprak:
            z = _son_olay(olaylar, m.id, ("basla",))
            if z and simdi - z > timedelta(days=YARIM_GUN):
                st.append(f"uzun yarım: {m.kod} {(simdi - z).days} gündür [/]")
        if m.kutu == "?":
            z = _son_olay(olaylar, m.id, ("soru", "sorun", "yeniden_oneri"))
            if z and simdi - z > timedelta(days=SORU_GUN):
                st.append(f"uzun bekleyen soru: {m.kod} {(simdi - z).days} gün")
        if m.yaprak and m.kutu == "x" and not m.deger("kanit"):
            st.append(f"kanıtsız [x]: {m.kod}")
        if bol := bolunme.oneri(m, ayar):
            st.append(bol)
    for n in h.notlar:
        if n.bayt > NOT_SINIRI and not n.bolunemez:
            st.append(f"8 KB üstü alan: {n.yol.name} ({n.bayt // 1024} KB) — bölünmeli")
    kayan, kirik = kaynak_kaymasi(ayar, h)
    st += [f"kaynak kayması (yeniden doğrula): {x}" for x in kayan]
    st += [f"kırık bağlantı: {x}" for x in kirik]
    harita_on = ayar.harita.relative_to(ayar.kok).as_posix() + "/"
    sahipli = {p.strip().strip("`") for m in h.maddeler.values() for v in m.alanlar.get("dosyalar", []) for p in v.split(",")}
    sahipsiz = [
        d
        for d in git.commitlenmemis(ayar.kok)
        if not d.startswith(harita_on) and not any(d == s or d.startswith(s.rstrip("/") + "/") for s in sahipli if s)
    ]
    if sahipsiz:
        st.append(f"sahipsiz değişiklik: {len(sahipsiz)} dosya (yh sor sahipsiz)")
    vendor = ayar.kok / str(ayar.ham.get("dosya", {}).get("vendor", "vendor"))
    if vendor.is_dir():
        for d in vendor.iterdir():
            if d.is_dir() and not any((d / ad).exists() for ad in ("LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE")):
                st.append(f"vendor lisans yok: {d.name}")
    son_commit = git.son_commit(ayar.kok)
    if son_commit:
        degisen = set(_degisen_dosyalar(ayar.kok, son_commit["sha"]))
        for m in h.maddeler.values():
            if m.kutu == "x" and any(p.strip() in degisen for v in m.alanlar.get("dosyalar", []) for p in v.split(",")):
                st.append(f"etki: biten {m.kod} dosyası son commit'te değişti — yeniden doğrula")
    from . import arac  # EKL-KUR-6e: projede yazısında anılmayan skill / kanca / MCP varsa hatırlat (yazmaz)

    if kapat := arac.tara(ayar)["kapat"]:
        st.append(f"araç denetimi: {len(kapat)} kapatma adayı bağlam yiyor (yh arac denetle)")
    st += kurulum_kalintisi(ayar)
    from . import yerel  # P38: yerel model üste çok kaçıyorsa (%20 ve üstü) hatırlat

    st += yerel.saglik_uyarisi(ayar)
    st += ctx_yamasi()
    st += kurulu_kopya()
    if cift:
        st += cift_kural(ayar)
    if not ayar.salt_okuma:
        olay.yaz(ayar.durum_dizini, "saglik", uyari=len(st))
    return st


def _degisen_dosyalar(kok: Path, sha: str) -> list[str]:
    from .kesif import _git

    return [s.strip() for s in _git(kok, "show", "--name-only", "--format=", sha).splitlines() if s.strip()]


# --- uyarla (§12.4) ---


def _tasinacak(ayar: Ayar) -> dict[str, str]:
    """Taşınacak CLAUDE.md bölümleri projenin toml'unda: `[uyarla.tasinacak]` (bölüm no = açıklama). Motor listeyi taşımaz."""
    ham = ayar.ham.get("uyarla", {}).get("tasinacak", {})
    return {str(k): str(v) for k, v in ham.items()} if isinstance(ham, dict) else {}


def uyarla(ayar: Ayar, claude_md: Path | None = None) -> tuple[str, Path]:
    """CLAUDE.md'ye `yh` bloğunu ve taşınacak bölümleri gösteren farkı hazırlar; CLAUDE.md'ye dokunmaz."""
    claude_md = claude_md or ayar.kok / "CLAUDE.md"
    eski = claude_md.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n") if claude_md.is_file() else []
    yeni = list(eski)
    if BLOK_BAS in yeni and BLOK_SON in yeni:
        i, j = yeni.index(BLOK_BAS), yeni.index(BLOK_SON)
        yeni[i : j + 1] = YH_BLOGU
    else:
        hedef = next((i for i, s in enumerate(yeni) if s.startswith("## ") and i > 0), len(yeni))
        yeni[hedef:hedef] = [*YH_BLOGU, ""]
    tasinacak = _tasinacak(ayar)
    bolumler = []
    for s in eski:
        m = re.match(r"^## (\d+[a-z]?)\. (.+)$", s)
        if m and m.group(1) in tasinacak:
            bolumler.append(f"- §{m.group(1)} {m.group(2)}: {tasinacak[m.group(1)]}")
    fark = "\n".join(difflib.unified_diff(eski, yeni, "CLAUDE.md (şimdi)", "CLAUDE.md (öneri)", lineterm="", n=2))
    from .bicim import not_yaz
    from .bilgi import klasor

    yol = klasor(ayar, "plan") / f"CLAUDE-uyarla-{date.today().isoformat()}.md"
    not_yaz(
        yol,
        [
            "---",
            "tur: yeniden",
            "konu: CLAUDE.md uyarlaması",
            "durum: oneri",
            "---",
            "# CLAUDE.md ↔ skill uyarlaması (§12)",
            "",
            "Kişi onaylamadan CLAUDE.md değişmez.",
            "",
            "## Fark (yalnız yh bloğu)",
            "",
            "```diff",
            *fark.split("\n"),
            "```",
            "",
            "## Taşınması önerilen bölümler",
            "",
            *(bolumler or ["- yok"]),
        ],
    )
    olay.yaz(ayar.durum_dizini, "uyarla", not_=yol.name)
    return fark, yol


def uyarla_uygula(ayar: Ayar, claude_md: Path | None = None) -> Path:
    """Kişi onayından sonra: yalnız işaretli `yh` bloğunu yazar (en çok 6 satır). Öteki bölümler elle / ayrı onayla."""
    claude_md = claude_md or ayar.kok / "CLAUDE.md"
    satirlar = claude_md.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    if BLOK_BAS in satirlar and BLOK_SON in satirlar:
        i, j = satirlar.index(BLOK_BAS), satirlar.index(BLOK_SON)
        satirlar[i : j + 1] = YH_BLOGU
    else:
        hedef = next((i for i, s in enumerate(satirlar) if s.startswith("## ") and i > 0), len(satirlar))
        satirlar[hedef:hedef] = [*YH_BLOGU, ""]
    crlf = b"\r\n" in claude_md.read_bytes()
    claude_md.write_text("\n".join(satirlar), encoding="utf-8", newline="\r\n" if crlf else "\n")
    olay.yaz(ayar.durum_dizini, "uyarla_uygulandi", dosya=str(claude_md))
    return claude_md
