"""yh yapilanlar: koşularda / elle yapılanların olgu dökümü, amaca göre gruplu (MOT-GOR-4b).

Motor yalnız olgu toplar (K-0058); sade dili ajan yazar (MOT-GOR-4d). Aralık: `kos_sur_basla` olayı varsa son başlayan
koşu, yoksa önceki `kos_sur_bitti`'den sonrası (MOT-GOR-4a)."""

from __future__ import annotations

import contextlib
import re
from pathlib import Path
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import BITMIS, Madde
from .bilgi import kararlar_bul
from .harita import Harita
from .hata import YhHata
from .onaytur import dis_ozet


def aralik(kayit: list[dict[str, Any]], tum: bool) -> list[dict[str, Any]]:
    """`--tum`: bütün günlük. Yoksa son koşu (MOT-GOR-4a): son `kos_sur_basla`dan bitişine ya da şimdiye; bitişten sonra
    sohbet içi koşu varsa (ardışık `kos_kaydet` bloğu) o blok; `kos_sur_basla` yoksa (eski günlük) önceki bitişten sonrası."""
    if tum:
        return kayit

    def sohbet(bas: int) -> int | None:
        for j in range(bas, len(kayit)):
            if kayit[j].get("olay") == "kos_kaydet":
                return j
        return None

    adlar = [k.get("olay") for k in kayit]
    for i in range(len(kayit) - 1, -1, -1):
        if adlar[i] == "kos_sur_basla":
            son = next((j for j in range(i + 1, len(kayit)) if adlar[j] == "kos_sur_bitti"), None)
            if son is None:
                return kayit[i:]
            j = sohbet(son + 1)
            return kayit[j:] if j is not None else kayit[i : son + 1]
    bitisler = [i for i, a in enumerate(adlar) if a == "kos_sur_bitti"]
    if bitisler:
        j = sohbet(bitisler[-1] + 1)
        if j is not None:
            return kayit[j:]
    if len(bitisler) >= 2:
        return kayit[bitisler[-2] + 1 :]
    return kayit


def _amac(satirlar: list[str]) -> str:
    for s in satirlar:
        m = re.match(r"\s*\**Amaç:?\**:?\s*(.+)", s)
        if m:
            return m[1].strip()
    return ""


def _kilometre_amaci(h: Harita, ad: str) -> str:
    if not ad:
        return ""
    for p in (h.ayar.harita / "kilometre").glob("*.md") if (h.ayar.harita / "kilometre").is_dir() else []:
        if p.stem == ad:
            met = p.read_text(encoding="utf-8").splitlines()
            return _amac(met) or ""
    return ""


def _zincir(h: Harita, m: Madde) -> dict[str, Any]:
    ana = h.ayar.ana_dal(m.alan.kod)
    km = h.kilometre(m)
    return {
        "kod": m.kod,
        "baslik": m.baslik,
        "ust": [a.baslik for a in reversed(h.atalar(m))],
        "alan": m.alan.baslik,
        "alan_amaci": _amac(m.alan.satirlar[m.alan.govde_basi :]),
        "kilometre": km,
        "kilometre_amaci": _kilometre_amaci(h, km),
        "ana_dal": ana.ad if ana else "",
        "sade": m.deger("sade") or "",
    }


def bayrakli(h: Harita, kayit: list[dict[str, Any]]) -> list[str]:
    """MOT-KOS-63b (F-0044): `bayrak: bulgu|uyum` bırakan işçi çıkışları; `KOD: bayrak — not` (madde başına son kayıt)."""
    son: dict[str, str] = {}
    for k in kayit:
        if k.get("olay") in ("kos_kaydet", "kos_deneme") and k.get("bayrak"):
            m = h.maddeler.get(str(k.get("id")))
            kod = m.kod if m else str(k.get("id"))
            not_ = " ".join(str(k.get("bayrak_not") or "").split())
            son[kod] = f"{kod}: {k['bayrak']}" + (f" — {not_}" if not_ else "")
    return list(son.values())


_DIS_SORU = re.compile(r"dış eylem onayı\. (.*)\. Yalnız bu eylem bir kez yapılsın mı", re.DOTALL)


def dis_eylemler(ayar: Ayar, h: Harita, kayit: list[dict[str, Any]]) -> list[dict[str, str]]:
    """MOT-KOS-101a (F-0057): kapının izin verdiği dış eylemler (`dis_eylem_onay`, geçerli), her biri ayrı satır.
    İçerik karar kaydındaki onaylanan metindir; karar yoksa maddenin güncel notu okunur ve öyle işaretlenir.
    MOT-KOS-109: onayın harcandığı komut (`dis_eylem_komut`, maskeli) aynı maddenin satırına eklenir."""
    sonuc: list[dict[str, str]] = []
    komutsuz: dict[str, dict[str, str]] = {}
    for k in kayit:
        if k.get("olay") == "dis_eylem_komut":
            satir = komutsuz.pop(str(k.get("id")), None)
            if satir is not None:
                satir["komut"] = str(k.get("komut", ""))
            continue
        if k.get("olay") != "dis_eylem_onay" or not k.get("gecerli"):
            continue
        m = h.maddeler.get(str(k.get("id")))
        karar = str(k.get("karar") or "")
        ozet_ = ""
        if karar:
            try:
                bulunan = _DIS_SORU.search(kararlar_bul(ayar, karar).soru)
                ozet_ = bulunan[1] if bulunan else ""
            except YhHata:
                pass
        if not ozet_:
            ozet_ = f"{dis_ozet(m)} (güncel nottan)" if m else "içerik bulunamadı"
        sonuc.append({"zaman": str(k.get("zaman", "")), "madde": m.kod if m else str(k.get("id", "")),
                      "karar": karar, "ozet": " ".join(ozet_.split()), "komut": ""})
        komutsuz[str(k.get("id"))] = sonuc[-1]
    return sonuc


def topla(ayar: Ayar, tum: bool = False) -> dict[str, Any]:
    h = Harita.yukle(ayar)
    kayit = aralik(olay.oku(ayar.durum_dizini), tum)

    def madde(k: Any) -> Madde | None:
        return h.maddeler.get(str(k))

    biten: dict[str, dict[str, Any]] = {}
    iptal: list[dict[str, Any]] = []
    sorunlar: list[dict[str, Any]] = []
    kararlar: list[dict[str, Any]] = []
    askida: list[str] = []
    denenen: set[str] = set()
    for k in kayit:
        ad = k.get("olay")
        m = madde(k.get("id"))
        if ad == "bitti" and m is not None:
            biten[m.id] = {**_zincir(h, m), "kanit": str(k.get("kanit") or m.deger("kanit") or "")}
        elif ad == "iptal" and m is not None:
            iptal.append({**_zincir(h, m), "neden": str(k.get("neden", ""))})
        elif ad == "sorun":
            sid = str(k.get("sorun", ""))
            s = h.sorunlar.get(sid)
            sorunlar.append({"sorun": sid, "madde": m.kod if m else str(k.get("id", "")), "tur": k.get("tur"),
                             "baslik": s.baslik if s else "", "durum": s.durum if s else "?"})
        elif ad == "cevap":
            kararlar.append({"karar": k.get("karar"), "madde": m.kod if m else str(k.get("id", ""))})
        elif ad == "kos_askiya":
            askida.append(str(k.get("maddeler", "")))
        elif ad in ("kos_deneme", "kos_sur_tur") and m is not None and (ad == "kos_deneme" or k.get("sonuc") != "TAMAM"):
            denenen.add(m.id)
    bayrakli_maddeler = bayrakli(h, kayit)
    kapanmayan = sorted(m.kod for i in denenen if (m := madde(i)) and i not in biten and h.etkin(m) not in BITMIS)
    sayim = {"bitti": 0, "iptal": 0, "acik": 0}
    for m in h.maddeler.values():
        if m.cocuklar:
            continue
        e = h.etkin(m)
        sayim["bitti" if e == "x" else "iptal" if e == "-" else "acik"] += 1
    gruplar: dict[str, list[dict[str, Any]]] = {}
    for b in biten.values():
        gruplar.setdefault(b["kilometre_amaci"] or b["alan_amaci"] or b["alan"], []).append(b)
    # Vekil kararları (MOT-BEY-14b): oturumda vekil tarafından verilen, kişi tarafından değiştirilmemiş kararlar
    son_vekil_i: dict[str, int] = {}
    for i, k in enumerate(kayit):
        if k.get("olay") == "vekil_karari" and k.get("id"):
            son_vekil_i[str(k["id"])] = i
    gecersiz_vekil: set[str] = set()
    for i, k in enumerate(kayit):
        if k.get("olay") == "cevap" and k.get("id"):
            mid = str(k["id"])
            if mid in son_vekil_i and i > son_vekil_i[mid]:
                gecersiz_vekil.add(mid)
    vekil_kararlari: list[dict[str, Any]] = []
    for k in kayit:
        if k.get("olay") != "vekil_karari":
            continue
        mid = str(k.get("id") or "")
        if mid in gecersiz_vekil:
            continue
        mk = madde(k.get("id"))
        kod = mk.kod if mk else (mid or "proje")
        karar_id = str(k.get("karar", ""))
        cevap_metni = ""
        if karar_id:
            with contextlib.suppress(YhHata):
                cevap_metni = kararlar_bul(ayar, karar_id).cevap
        vekil_kararlari.append({"madde": kod, "karar": karar_id, "cevap": cevap_metni})
    return {
        "tum": tum,
        "olay_sayisi": len(kayit),
        "biten": list(biten.values()),
        "amaca_gore": gruplar,
        "iptal": iptal,
        "askida": askida,
        "sorunlar": sorunlar,
        "kararlar": kararlar,
        "kapanmayan": kapanmayan,
        "bayrakli": bayrakli_maddeler,
        "dis_eylemler": dis_eylemler(ayar, h, kayit),
        "ilerleme": sayim,
        "vekil_kararlari": vekil_kararlari,
    }


def metin(v: dict[str, Any]) -> str:
    st = [f"# yapilanlar ({'baştan beri' if v['tum'] else 'son koşu'}; {v['olay_sayisi']} olay)", ""]
    for amac, ms in v["amaca_gore"].items():
        st.append(f"## Amaç: {amac}")
        for b in ms:
            yol = " › ".join([b["alan"], *b["ust"], b["baslik"]])
            st.append(f"- {b['kod']} {b['sade'] or yol}")
            st.append(f"  kanıt: {b['kanit'] or '-'}" + (f" · dal: {b['ana_dal']}" if b["ana_dal"] else ""))
        st.append("")
    if not v["amaca_gore"]:
        st += ["Biten madde yok.", ""]
    if v.get("vekil_kararlari"):
        st.append("## Senin yerine verdiğim kararlar")
        for vk in v["vekil_kararlari"]:
            cevap = vk.get("cevap") or vk["karar"]
            st.append(f"- {vk['madde']}: {cevap}")
        st.append("")
    if v.get("dis_eylemler"):
        st.append("## Dış eylemler (izin verilen)")
        for e in v["dis_eylemler"]:
            karar = f" · karar {e['karar']}" if e["karar"] else ""
            st.append(f"- {e['zaman']} {e['madde']}{karar}: {e['ozet']}")
            if e.get("komut"):
                st.append(f"  komut: {e['komut']}")
        st.append("")
    for b in v["iptal"]:
        st.append(f"- İptal {b['kod']}: {b['neden']}")
    for s in v["sorunlar"]:
        st.append(f"- Sorun {s['sorun']} ({s['tur']}, {s['durum']}) {s['madde']}: {s['baslik']}")
    for k in v["kararlar"]:
        st.append(f"- Karar {k['karar']} ({k['madde']})")
    if v["askida"]:
        st.append(f"- Kişi için askıda: {', '.join(v['askida'])}")
    if v["kapanmayan"]:
        st.append(f"- Kapanmayan: {', '.join(v['kapanmayan'])}")
    for b in v.get("bayrakli", []):
        st.append(f"- Bayrak {b}")
    p = v["ilerleme"]
    st.append(f"- İlerleme: {p['bitti']} bitti · {p['iptal']} iptal · {p['acik']} açık")
    return "\n".join(st) + "\n"


# --- MOT-GOR-4c: Obsidian notu ---------------------------------------------------------------------------------------
OLGU_BAS, OLGU_SON = "<!-- yh:olgu -->", "<!-- /yh:olgu -->"
SADE_BAS, SADE_SON = "<!-- yh:sade -->", "<!-- /yh:sade -->"
SADE_BOS = "_Sade anlatım henüz yazılmadı; ajan yazar (MOT-GOR-4d)._"


def not_yolu(ayar: Ayar, tum: bool) -> Path:
    return ayar.harita / "rapor" / ("Tüm yapılanlar.md" if tum else "Yapılanlar.md")


def _blok(met: str, bas: str, son: str) -> str | None:
    i, j = met.find(bas), met.find(son)
    if i < 0 or j < i:
        return None
    return met[i + len(bas) : j].strip("\n")


def not_yaz(ayar: Ayar, v: dict[str, Any]) -> Path:
    """Notu yazar. Olgu bloğu her seferinde koddan yenilenir; sade anlatım bloğu (ajan) ve bloklar dışı metin korunur."""
    yol = not_yolu(ayar, bool(v["tum"]))
    olgu = metin(v).rstrip("\n")
    onceki = yol.read_text(encoding="utf-8") if yol.exists() else ""
    sade = _blok(onceki, SADE_BAS, SADE_SON)
    olgu_blok = f"{OLGU_BAS}\n{olgu}\n{OLGU_SON}"
    if _blok(onceki, OLGU_BAS, OLGU_SON) is not None:
        i = onceki.index(OLGU_BAS)
        j = onceki.index(OLGU_SON) + len(OLGU_SON)
        yeni = onceki[:i] + olgu_blok + onceki[j:]
    else:
        baslik = "Tüm yapılanlar" if v["tum"] else "Yapılanlar"
        sade_blok = f"{SADE_BAS}\n{sade if sade is not None else SADE_BOS}\n{SADE_SON}"
        yeni = f"# {baslik}\n\n## Sade anlatım\n\n{sade_blok}\n\n## Olgular (kod yazar, elle değiştirme)\n\n{olgu_blok}\n"
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(yeni, encoding="utf-8", newline="\n")
    return yol


def ozet(v: dict[str, Any], yol: Path, azami: int = 10) -> str:
    """Terminal özeti: en çok `azami` satır."""
    p = v["ilerleme"]
    st = [f"yapılanlar ({'baştan beri' if v['tum'] else 'son koşu'}): {len(v['biten'])} biten · {len(v['iptal'])} iptal · "
          f"{len(v['sorunlar'])} sorun · {len(v['kapanmayan'])} kapanmayan",
          f"ilerleme: {p['bitti']} bitti · {p['iptal']} iptal · {p['acik']} açık"]
    if v.get("dis_eylemler"):
        st[0] += f" · {len(v['dis_eylemler'])} dış eylem"
    gr = list(v["amaca_gore"].items())
    for amac, ms in gr[: azami - 4]:
        st.append(f"- {amac[:70]}: {len(ms)} madde ({', '.join(b['kod'] for b in ms[:3])}{' …' if len(ms) > 3 else ''})")
    if len(gr) > azami - 4:
        st.append(f"- … {len(gr) - (azami - 4)} amaç daha")
    st.append(f"not: {yol}")
    return "\n".join(st[:azami]) + "\n"


# --- MOT-GOR-4d: sade bölüm denetimi ---------------------------------------------------------------------------------
_YASAK = (
    ("madde kodu", re.compile(r"\b[A-ZÇĞİÖŞÜ]{2,4}-[A-ZÇĞİÖŞÜ]{2,4}-\d+[a-z]?\b|\b[KFSD]-\d{3,4}\b")),
    ("dosya yolu", re.compile(r"\b[\w.-]+\.(?:py|md|json|jsonl|toml|canvas|html|txt)\b|\b[\w.-]+/[\w.-]+/?[\w.-]*")),
    ("fonksiyon adı", re.compile(r"\b\w+\(\)|`[^`\n]*`|\byh\s+[a-zçğıöşü]+")),
)


def sade_denetle(ayar: Ayar, tum: bool) -> list[str]:
    """Notun sade bloğundaki ihlalleri `satır: tür: parça` olarak döndürür (madde kodu, dosya yolu, fonksiyon / komut adı).
    Blok yoksa ya da yazılmamışsa (yer tutucu) bir ihlal olarak bildirilir."""
    yol = not_yolu(ayar, tum)
    if not yol.exists():
        return [f"not yok: {yol}"]
    sade = _blok(yol.read_text(encoding="utf-8"), SADE_BAS, SADE_SON)
    if sade is None or sade.strip() in ("", SADE_BOS):
        return ["sade anlatım yazılmamış"]
    sonuc: list[str] = []
    for n, satir in enumerate(sade.splitlines(), 1):
        for tur, kalip in _YASAK:
            for m in kalip.finditer(satir):
                sonuc.append(f"{n}: {tur}: {m.group(0)}")
    return sonuc
