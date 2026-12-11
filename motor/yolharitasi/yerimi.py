"""Yer imi (EKL-KUR-3a): bütün projelerin kaldığımız yeri tek kullanıcı dizininde (`~/.yolharitasi/yerimleri.jsonl`).

`basla`, `bitti` ve `devir` sonrası proje başına bir satır eklenir: yarım (`[/]`) iş, yoksa sıradaki. Açılış ve `kaldigimiz_yer`
başka projedeki yarım işi buradan görür; satır okunurken o projenin haritası yeniden yüklenir (eski yer imi yanıltmaz).
Yer imi yazılamazsa asıl komut bozulmaz.
"""

from __future__ import annotations

import json
import os
from contextlib import suppress
from datetime import datetime
from pathlib import Path
from typing import Any

from . import git, gizlilik, kutu
from .ayar import Ayar, yukle
from .harita import Harita
from .hata import YhHata

EN_COK = 300


def dosya() -> Path:
    """`YH_EV` (testler) yoksa kullanıcı dizini."""
    ev = os.environ.get("YH_EV")
    return (Path(ev) if ev else Path.home() / ".yolharitasi") / "yerimleri.jsonl"


def gecici_mi(satir: str) -> bool:
    """Yer imi satırının kökü sistemin geçici dizininde mi (deneme projesi kalıntısı)."""
    try:
        k = json.loads(satir)
    except ValueError:
        return False
    return isinstance(k, dict) and gizlilik._gecici_kok(str(k.get("kok") or ""))


def kalinti() -> int:
    """Gerçek yer imi dosyasındaki geçici satır sayısı; `YH_EV` verilmişse bakılmaz (orası zaten deneme dizini)."""
    yol = dosya()
    if os.environ.get("YH_EV") or not yol.is_file():
        return 0
    return sum(gecici_mi(s) for s in yol.read_text(encoding="utf-8", errors="replace").splitlines())


def _anahtar(kok: Path | str) -> str:
    return str(Path(kok).resolve()).lower()


def guncelle(ayar: Ayar) -> dict[str, Any] | None:
    gercek = not os.environ.get("YH_EV")
    if gercek and gizlilik._gecici_kok(str(ayar.kok)):
        return None  # MOT-BAS-156: deneme projesi kişinin yer imlerine girmez
    try:
        from .sira import imlec

        h = Harita.yukle(ayar)
        yarim = next((m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak), None)
        m = yarim or imlec(h)
        kayit = {
            "zaman": datetime.now().isoformat(timespec="seconds"),
            "proje": ayar.ad,
            "kok": str(ayar.kok.resolve()),
            "madde": m.kod if m else None,
            "baslik": m.baslik[:80] if m else "",
            "durum": "yarim" if yarim else "sirada",
            "commitlenmemis": len(git.commitlenmemis(ayar.kok)),
        }
        yol = dosya()
        yol.parent.mkdir(parents=True, exist_ok=True)
        satirlar = yol.read_text(encoding="utf-8").splitlines() if yol.is_file() else []
        if gercek:
            satirlar = [s for s in satirlar if not gecici_mi(s)]
        satirlar = [*satirlar[-(EN_COK - 1) :], json.dumps(kayit, ensure_ascii=False)]
        yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8", newline="\n")
        _eski_kopyalari_dusur(ayar)
        return kayit
    except (OSError, YhHata, ValueError):
        return None


def son_kayitlar() -> dict[str, dict[str, Any]]:
    yol = dosya()
    if not yol.is_file():
        return {}
    son: dict[str, dict[str, Any]] = {}
    for s in yol.read_text(encoding="utf-8").splitlines():
        try:
            k = json.loads(s)
        except ValueError:
            continue
        if isinstance(k, dict) and k.get("kok"):
            son[_anahtar(k["kok"])] = k
    return son


def _oku(kok: Path, *argv: str) -> str:
    return (git._git(kok, *argv) or "").strip()


def _eski_mi(eski: Path, yeni: Path) -> bool:
    """`yeni`, `eski`nin HEAD'ini içeren ve ilerisinde olan ayrı bir depo mu. Aynı deponun iş ağacı sayılmaz."""
    ortak = ("rev-parse", "--path-format=absolute", "--git-common-dir")
    bas = _oku(eski, "rev-parse", "HEAD")
    return (
        bool(bas)
        and _oku(yeni, "rev-parse", "HEAD") not in ("", bas)
        and _oku(yeni, *ortak) != _oku(eski, *ortak)
        and git._git(yeni, "merge-base", "--is-ancestor", bas, "HEAD") is not None
    )


def yeni_kopya(ayar: Ayar) -> Path | None:
    """Açılan klasör taşınmış projenin eski kopyası mı: yer imlerinde aynı proje adıyla başka bir klasör, bu kopyanın
    HEAD'ini içeren ve ilerisinde olan bir depodaysa o klasör, değilse None."""
    for anahtar, k in son_kayitlar().items():
        diger = Path(k["kok"])
        if anahtar != _anahtar(ayar.kok) and k.get("proje") == ayar.ad and diger.is_dir() and _eski_mi(ayar.kok, diger):
            return diger
    return None


def _eski_kopyalari_dusur(ayar: Ayar) -> None:
    """Taşıma sonrası (EKO-DSK-4b): bu projenin eski kopyasına bağlı yer imi satırları silinir, cevap bekleyen soruları
    cevapsız kapanır. Commit'lenmemiş değişikliği olan eski kopyaya dokunulmaz (orada iş sürüyor olabilir)."""
    bu = _anahtar(ayar.kok)
    sorular = [k for k in kutu.bekleyenler() if k.get("proje") == ayar.ad]
    adaylar = {_anahtar(k["kok"]): Path(k["kok"]) for k in [*son_kayitlar().values(), *sorular] if k.get("proje") == ayar.ad}
    eski = {
        anahtar
        for anahtar, kok in adaylar.items()
        if anahtar != bu and kok.is_dir() and _eski_mi(kok, ayar.kok) and not git.commitlenmemis(kok)
    }
    if not eski:
        return
    yol = dosya()
    kalan = []
    for s in yol.read_text(encoding="utf-8").splitlines():
        try:
            k = json.loads(s)
        except ValueError:
            k = None
        if not (isinstance(k, dict) and k.get("kok") and _anahtar(k["kok"]) in eski):
            kalan.append(s)
    yol.write_text("".join(s + "\n" for s in kalan), encoding="utf-8", newline="\n")
    for k in sorular:
        if _anahtar(k.get("kok", "")) in eski:
            with suppress(YhHata):  # arada cevaplanmış olabilir
                kutu.kapat(k["kimlik"], kaynak="eski-kopya")


def digerleri(ayar: Ayar) -> list[dict[str, Any]]:
    """Bu proje dışındaki projelerde yarım iş ya da commit'lenmemiş değişiklik; en yeni önce. Harita yeniden doğrulanır."""
    bu = _anahtar(ayar.kok)
    sonuc = []
    for anahtar, k in son_kayitlar().items():
        if anahtar == bu or not Path(k["kok"]).is_dir():
            continue
        try:
            oa = yukle(Path(k["kok"]))
            h = Harita.yukle(oa)
        except (OSError, YhHata, ValueError):
            continue
        yarim = next((m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak), None)
        degisen = len(git.commitlenmemis(oa.kok))
        if yarim is None and not degisen:
            continue
        sonuc.append(
            {
                **k,
                "madde": yarim.kod if yarim else k.get("madde"),
                "baslik": yarim.baslik[:80] if yarim else k.get("baslik", ""),
                "durum": "yarim" if yarim else "sirada",
                "commitlenmemis": degisen,
            }
        )
    return sorted(sonuc, key=lambda k: str(k.get("zaman", "")), reverse=True)


NEDEN = {
    1: "commit'lenmemiş yarım iş",
    2: "açılan projenin [/] işi",
    3: "son devir",
    4: "en çok iş açan",
}


def _acik_is(h: Harita) -> int:
    return sum(1 for m in h.maddeler.values() if m.yaprak and h.etkin(m) not in ("x", "-"))


def _aday(ayar: Ayar, kayit: dict[str, Any] | None) -> dict[str, Any] | None:
    try:
        h = Harita.yukle(ayar)
    except (OSError, YhHata, ValueError):
        return None
    from .sira import imlec

    yarim = next((m for m in h.maddeler.values() if m.kutu == "/" and m.yaprak), None)
    m = yarim or imlec(h)
    return {
        **(kayit or {}),
        "proje": ayar.ad,
        "kok": str(ayar.kok.resolve()),
        "madde": m.kod if m else None,
        "baslik": m.baslik[:80] if m else "",
        "durum": "yarim" if yarim else "sirada",
        "commitlenmemis": len(git.commitlenmemis(ayar.kok)),
        "acik": _acik_is(h),
    }


def sec(ayar: Ayar) -> tuple[dict[str, Any], int] | None:
    """Seçim kuralı (EKL-KUR-3b): commit'lenmemiş yarım iş > açılan projenin [/] işi > son devir > en çok iş açan.

    Tek öneri döner (kayıt, kural no 1-4); kalanlar `digerleri` ile 'Diğer:' satırına gider. Açılan proje her zaman aday.
    """
    adaylar = []
    bu = _anahtar(ayar.kok)
    kayitlar = son_kayitlar()
    for anahtar, k in kayitlar.items():
        if anahtar == bu or not Path(k["kok"]).is_dir():
            continue
        try:
            a = _aday(yukle(Path(k["kok"])), k)
        except (OSError, YhHata, ValueError):
            continue
        if a:
            adaylar.append(a)
    kendi = _aday(ayar, kayitlar.get(bu))
    if kendi:
        adaylar.append(kendi)
    adaylar = [a for a in adaylar if a["madde"]]
    if not adaylar:
        return None
    # 1. commit'lenmemiş değişikliği olan yarım iş (en çok dosya, sonra en yeni)
    if a1 := [a for a in adaylar if a["durum"] == "yarim" and a["commitlenmemis"]]:
        return max(a1, key=lambda a: (a["commitlenmemis"], str(a.get("zaman", "")))), 1
    # 2. açılan projenin [/] işi
    if kendi and kendi["durum"] == "yarim":
        return kendi, 2
    # 3. son devir: yer imi zamanı en yeni olan
    if a3 := [a for a in adaylar if a.get("zaman")]:
        return max(a3, key=lambda a: str(a["zaman"])), 3
    # 4. en çok açık iş
    return max(adaylar, key=lambda a: a["acik"]), 4


def satir(k: dict[str, Any]) -> str:
    ek = [("yarım" if k["durum"] == "yarim" else "sırada"), str(k.get("zaman", ""))[:16].replace("T", " ")]
    if k.get("commitlenmemis"):
        ek.insert(1, f"commit'lenmemiş {k['commitlenmemis']}")
    return f"{k['proje']} › {k.get('madde') or '-'} {str(k.get('baslik', ''))[:50]} ({', '.join(ek)})"


IPUCU = "İpucu: /yh <ID> | <proje> | <proje>:<ID> | <alan ya da kategori adı> seçimi doğrudan yapar"


def _projeler(ayar: Ayar) -> list[Path]:
    """Bilinen proje kökleri: açılan proje önce, sonra yer imindekiler."""
    kokler = [ayar.kok.resolve()]
    for k in son_kayitlar().values():
        p = Path(k["kok"])
        if p.is_dir() and _anahtar(p) not in {_anahtar(x) for x in kokler}:
            kokler.append(p.resolve())
    return kokler


def _proje_bul(ayar: Ayar, ad: str) -> Ayar | None:
    """Proje adı ya da klasör adı (büyük/küçük harf duyarsız). Birden çok eşleşme belirsizdir."""
    a = ad.strip().casefold()
    bulunan: list[Ayar] = []
    for kok in _projeler(ayar):
        try:
            oa = ayar if _anahtar(kok) == _anahtar(ayar.kok) else yukle(kok)
        except (OSError, YhHata, ValueError):
            continue
        if a in (oa.ad.casefold(), kok.name.casefold()):
            bulunan.append(oa)
    tam = [x for x in bulunan if x.kok.resolve().name.casefold() == a]
    if len(tam) == 1:
        return tam[0]
    if len(bulunan) > 1:
        raise YhHata(f"proje belirsiz: {ad} ({', '.join(str(x.kok) for x in bulunan)}); klasör adını yaz")
    return bulunan[0] if bulunan else None


def _kapsam(ayar: Ayar, h: Harita, metin: str) -> tuple[str, list[Any]] | None:
    """`metin` bu haritada ne: madde kimliği, alan (kod / not adı / başlık) ya da kategori (kod / ad)."""
    a = metin.strip().casefold()
    if not a:
        return None
    if a in h.maddeler:
        return "kimlik", [h.maddeler[a]]
    alanlar = [n for n in h.notlar if a in (n.kod.casefold(), n.yol.stem.casefold(), n.baslik.casefold())]
    if alanlar:
        return "alan", alanlar
    kodlar = {k.kod for k in ayar.kategoriler if a in (k.kod.casefold(), k.ad.casefold())}
    kodlar |= {kn.kod for ad, kn in h.kategori_notlari.items() if kn.kod and a in (ad.casefold(), kn.baslik.casefold())}
    if kodlar:
        return "kategori", [n for n in h.notlar if h.not_kategori_kodu(n) in kodlar]
    return None


def _madde_sec(h: Harita, tur: str, ogeler: list[Any]) -> Any:
    """Kapsamdaki iş: kimlik yaprak ise kendisi; değilse kapsamın yarım işi, yoksa sıradaki hazır yaprak."""
    from .sira import sirala

    if tur == "kimlik":
        if ogeler[0].yaprak:
            return ogeler[0]
        icinde: set[str] = set()
        yigin = list(ogeler[0].cocuklar)
        while yigin:
            x = yigin.pop()
            icinde.add(x.id)
            yigin.extend(x.cocuklar)
    else:
        notlar = {id(n) for n in ogeler}
        icinde = {x.id for x in h.maddeler.values() if id(x.alan) in notlar}
    yarim = next((x for x in h.maddeler.values() if x.kutu == "/" and x.yaprak and x.id in icinde), None)
    return yarim or next((x for x in sirala(h) if x.id in icinde), None)


def coz(ayar: Ayar, girdi: str) -> dict[str, Any] | None:
    """`/yh <girdi>` seçimi (EKL-KUR-3c): `<ID>` | `<proje>` | `<proje>:<ID>` | `<alan ya da kategori adı>`.

    Sıra: `proje:` öneki → açılan projede kimlik / alan / kategori → proje adı. Eşleşme yoksa None (girdi 'ek not' sayılır).
    Dönen kayıt: proje, kok, madde, baslik, durum, tur, komut (başlatma komutu; başka projede `--kok` ile).
    """
    g = girdi.strip()
    if not g:
        return None
    hedef: Ayar | None = None
    kalan = g
    if ":" in g and not Path(g).drive:
        sol, sag = g.split(":", 1)
        hedef = _proje_bul(ayar, sol)
        if hedef is not None:
            kalan = sag.strip()
    if hedef is None:
        h = Harita.yukle(ayar)
        if (kapsam := _kapsam(ayar, h, g)) is not None:
            hedef = ayar
        elif (pa := _proje_bul(ayar, g)) is not None:
            hedef, kalan = pa, ""
        else:
            return None
    h = Harita.yukle(hedef)
    if kalan:
        kapsam = _kapsam(hedef, h, kalan)
        if kapsam is None:
            raise YhHata(f"{hedef.ad} içinde yok: {kalan} (madde kimliği, alan ya da kategori adı)")
        tur = kapsam[0]
        m = _madde_sec(h, *kapsam)
    else:
        from .sira import imlec

        tur, m = "proje", imlec(h)
    baska = _anahtar(hedef.kok) != _anahtar(ayar.kok)
    on = f'yh --kok "{hedef.kok.resolve()}" ' if baska else "yh "
    return {
        "proje": hedef.ad,
        "kok": str(hedef.kok.resolve()),
        "madde": m.kod if m else None,
        "baslik": m.baslik[:80] if m else "",
        "durum": ("yarim" if m.kutu == "/" else "bitmis" if h.etkin(m) in ("x", "-") else "sirada") if m else "yok",
        "tur": tur,
        "baska_proje": baska,
        "komut": f"{on}basla {m.kod}" if m and m.kutu != "/" and h.etkin(m) not in ("x", "-") else "",
    }


def coz_metni(k: dict[str, Any]) -> str:
    if not k["madde"]:
        return f"seçim: {k['proje']} ({k['tur']}) — hazır madde yok"
    st = [f"seçim: {k['proje']} › {k['madde']} {k['baslik'][:60]} ({k['tur']}, {k['durum']})"]
    if k["baska_proje"]:
        st.append(f"kök: {k['kok']}")
    if k["komut"]:
        st.append(f"başlat: {k['komut']}")
    elif k["durum"] == "yarim":
        st.append("başlat: zaten [/], sürdür")
    return "\n".join(st)
