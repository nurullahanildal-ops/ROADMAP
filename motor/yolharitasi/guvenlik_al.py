"""Genel denetim sonucu: `yh guvenlik al [findings.json | DIZIN] [--dugum ID]` (MOT-BAS-39d, F-0030).

Denetim aracının (security-audit skill, 39b/39c) yazdığı findings.json okunur, kayıtlı `guvenlik` sorunlarıyla eşlenir:
- **Şema hoşgörülü:** kök liste ya da `{"findings": [...]}`. Bulgu alanları: `id`, `title` (`name`, `summary`), `severity`
  (critical/high/medium/low/info), karar `status` / `verdict` / `validation` (dize ya da `{"status": …}`), yer `file` /
  `path` + `line` ya da `location(s)`, kayıt kimliği `prior_id` / `previous_id` / `registered_id` / `ref(s)` /
  `references` (yoksa başlık + açıklamadaki `S-NNNN`). Gizli değer okunmaz, kayda açıklama yazılmaz: başlık + yer, maskeli.
- **Karar:** confirmed (gerçek, hâlâ var) · refuted / false positive (gerçek değil) · fixed (düzeldi). Öteki (belirsiz)
  bulgu işlenmez, sayılır.
- **Kayıtlı açık eşleme** (sorun kaydına `dogrulama:`): açık kayıt + confirmed `dogrulandi`, + refuted `curutuldu` (durum
  açık kalır, kapatmak kişiye), + fixed yazılmaz (kapatılabilir diye gösterilir). Kapanmış kayıt + fixed `dogrulandi`
  (düzeltme doğrulandı), + refuted `curutuldu`, + confirmed geri gelmiş açıktır: yeni kayıt (gerileme).
- **Yeni açık:** kimliksiz confirmed bulgu `guvenlik` sorunu olarak denetim maddesine açılır (ciddiyet eşlenir, yoksa
  `orta`); aynı başlıkta açık kayıt varsa yeni kayıt açılmaz, o kayıt doğrulanır. Kritik açık maddeyi durdurur.
- **Kanıtla kapanış:** kritik açık yoksa ve doğrulanacak her kayıt (önceki açık + düzeldi) eşlendiyse denetim maddesi
  `ölçüm:` kanıtıyla `yh bitti` olur; değilse eksik söylenir, madde açık kalır. Olay `guvenlik_al`.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import olay, sonmadde
from .ayar import Ayar
from .bicim import BITMIS
from .guvenlik import _anahtar, acikler
from .guvenlik_paket import DOGRULANACAK, maskele
from .harita import Harita, Sorun
from .hata import YhHata
from .islem import CIDDIYETLER

AL_OLAY = "guvenlik_al"
SONUC_DOSYA = "findings.json"
CIDDIYET_ESLE = {
    "critical": "kritik", "kritik": "kritik",
    "high": "yuksek", "yuksek": "yuksek", "yüksek": "yuksek",
    "medium": "orta", "moderate": "orta", "orta": "orta",
    "low": "dusuk", "info": "dusuk", "informational": "dusuk", "dusuk": "dusuk", "düşük": "dusuk",
}  # fmt: skip
GERCEK = {"confirmed", "true_positive", "valid", "verified", "vulnerable", "exploitable", "still_present", "open", "dogrulandi"}
CURUK = {"refuted", "false_positive", "invalid", "rejected", "not_reproducible", "not_vulnerable", "curutuldu"}
DUZELDI = {"fixed", "resolved", "remediated", "patched", "not_present", "duzeldi"}
KIMLIK_ALAN = ("prior_id", "previous_id", "registered_id", "prior", "ref", "refs", "references", "kayit", "sorun")
_SID_RE = re.compile(r"\bS-\d{4,}\b")


@dataclass
class Bulgu:
    kimlik: str
    baslik: str
    ciddiyet: str
    karar: str  # gercek | curuk | duzeldi | "" (belirsiz)
    yer: str
    kayitlar: list[str] = field(default_factory=list)


def _metin(d: dict[str, Any], *adlar: str) -> str:
    for ad in adlar:
        v = d.get(ad)
        if isinstance(v, (str, int, float)) and str(v).strip():
            return str(v).strip()
    return ""


def _karar(d: dict[str, Any]) -> str:
    ham: Any = ""
    for ad in ("status", "verdict", "validation", "state", "result"):
        v = d.get(ad)
        if isinstance(v, dict):
            v = _metin(v, "status", "verdict", "result", "state")
        if isinstance(v, str) and v.strip():
            ham = v
            break
    else:
        if isinstance(d.get("false_positive"), bool):
            ham = "false_positive" if d["false_positive"] else "confirmed"
        elif isinstance(d.get("confirmed"), bool):
            ham = "confirmed" if d["confirmed"] else ""
    k = re.sub(r"[\s-]+", "_", str(ham).strip().casefold())
    return "gercek" if k in GERCEK else "curuk" if k in CURUK else "duzeldi" if k in DUZELDI else ""


def _tek_yer(v: Any) -> str:
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, dict):
        dosya = _metin(v, "file", "path", "filename", "uri")
        satir = _metin(v, "line", "start_line", "startLine", "line_start")
        return f"{dosya}:{satir}" if dosya and satir else dosya
    return ""


def _yer(d: dict[str, Any]) -> str:
    yerler = [y for y in (_tek_yer(d),) if y]
    for ad in ("location", "locations", "file_path"):
        v = d.get(ad)
        for x in v if isinstance(v, list) else [v]:
            if (y := _tek_yer(x)) and y not in yerler:
                yerler.append(y)
    return ", ".join(yerler[:3]) + (f" (+{len(yerler) - 3})" if len(yerler) > 3 else "")


def _kayitlar(d: dict[str, Any]) -> list[str]:
    bulunan: list[str] = []
    for ad in KIMLIK_ALAN:
        v = d.get(ad)
        for x in v if isinstance(v, list) else [v]:
            if isinstance(x, str):
                bulunan += _SID_RE.findall(x)
    if not bulunan:
        bulunan = _SID_RE.findall(" ".join(_metin(d, a) for a in ("id", "title", "name", "description", "summary")))
    return list(dict.fromkeys(bulunan))


def coz(veri: Any) -> list[Bulgu]:
    """findings.json verisi → bulgular. Kök liste ya da `findings` / `results` listesi; sözlük olmayan öğe atlanır."""
    liste = veri.get("findings", veri.get("results")) if isinstance(veri, dict) else veri
    if not isinstance(liste, list):
        raise YhHata("findings.json tanınmadı: kök liste ya da {\"findings\": [...]} olmalı")
    sonuc: list[Bulgu] = []
    for i, d in enumerate(liste, 1):
        if not isinstance(d, dict):
            continue
        ciddiyet = CIDDIYET_ESLE.get(_metin(d, "severity", "ciddiyet", "risk").casefold(), "")
        baslik = maskele(_metin(d, "title", "name", "summary", "rule", "type") or f"Denetim bulgusu {i}")
        sonuc.append(
            Bulgu(_metin(d, "id", "finding_id") or f"#{i}", baslik[:120], ciddiyet, _karar(d), maskele(_yer(d)), _kayitlar(d))
        )
    return sonuc


def dosya_bul(ayar: Ayar, m: Any, yol: str) -> Path:
    """Verilen dosya / dizin (dizinse içindeki findings.json); yoksa maddenin `cikti::` dizini."""
    if not yol:
        cikti = m.deger("cikti") if m is not None else ""
        if not cikti:
            raise YhHata("findings.json yolu yok: yh guvenlik al <findings.json> (ya da önce yh guvenlik paket)")
        yol = cikti
    p = Path(yol).expanduser()
    if not p.is_absolute():
        p = ayar.kok / p
    if p.is_dir():
        p = p / SONUC_DOSYA
    if not p.is_file():
        raise YhHata(f"findings.json bulunamadı: {p.as_posix()}")
    return p


def oku(p: Path) -> list[Bulgu]:
    try:
        veri = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise YhHata(f"findings.json okunamadı: {p.as_posix()} ({e})") from e
    return coz(veri)


def _isle(ayar: Ayar, h: Harita, dm: Any, b: Bulgu, sayac: dict[str, int], eslenen: set[str]) -> str:
    """Tek bulgu: kayıtlı açığa eşle ya da yeni sorun aç. Döner: çıktı satırı."""
    kayitli = [s for sid in b.kayitlar if (s := h.sorunlar.get(sid)) is not None and s.tur == "guvenlik"]
    bas = f"- {b.kimlik} [{b.ciddiyet or '?'}] {b.baslik}" + (f" · {b.yer}" if b.yer else "")
    if not b.karar:
        sayac["belirsiz"] += 1
        return f"{bas} · karar yok/belirsiz: işlenmedi"
    if not kayitli and b.karar == "gercek":
        anahtar = _anahtar(b.baslik)
        ayni = next(
            (s for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik" and _anahtar(s.baslik) == anahtar),
            None,
        )
        if ayni is not None:
            kayitli = [ayni]
    if kayitli:
        st = []
        for s in kayitli:
            st.append(_esle(s, b, sayac, eslenen))
            if s.durum != "acik" and b.karar == "gercek":
                st[-1] += " · " + _yeni(ayar, dm, b, sayac, f"gerileme: {s.id} kapanmıştı")
        return f"{bas} · " + " · ".join(st)
    if b.karar != "gercek":
        sayac["atlanan"] += 1
        bilinmeyen = f" (kayıt yok: {', '.join(b.kayitlar)})" if b.kayitlar else ""
        return f"{bas} · {'çürütüldü' if b.karar == 'curuk' else 'düzeldi'}, kayıtlı değil{bilinmeyen}: kayıt açılmadı"
    return f"{bas} · {_yeni(ayar, dm, b, sayac, '')}"


def _esle(s: Sorun, b: Bulgu, sayac: dict[str, int], eslenen: set[str]) -> str:
    from .islem import _on_ayarla

    eslenen.add(s.id)
    if s.durum == "acik":
        if b.karar == "duzeldi":
            sayac["kapatilabilir"] += 1
            return f"{s.id} açık, denetim düzeldi diyor: doğrula, yh kapat {s.id}"
        deger = "dogrulandi" if b.karar == "gercek" else "curutuldu"
    else:
        if b.karar == "gercek":
            if s.dogrulama:  # önceki "düzeltme doğrulandı" artık geçmez
                _on_ayarla(s.yol, "dogrulama", "gerileme")
            sayac["gerileme"] += 1
            return f"{s.id} kapanmıştı, açık hâlâ var"
        deger = "dogrulandi" if b.karar == "duzeldi" else "curutuldu"
    _on_ayarla(s.yol, "dogrulama", deger)
    sayac[deger] += 1
    return f"{s.id} {'doğrulandı' if deger == 'dogrulandi' else 'çürütüldü'}"


def _yeni(ayar: Ayar, dm: Any, b: Bulgu, sayac: dict[str, int], ek: str) -> str:
    from . import islem

    ciddiyet = b.ciddiyet if b.ciddiyet in CIDDIYETLER else "orta"
    yer = b.yer or "yer belirtilmedi"
    r = islem.sorun(
        ayar,
        dm.id,
        b.baslik,
        "guvenlik",
        ciddiyet=ciddiyet,
        belirti=f"{yer}: {b.baslik}" + (f" · {ek}" if ek else ""),
        kanit=f"yh guvenlik al (denetim bulgusu {b.kimlik})",
    )
    sayac["yeni"] += 1
    cozum = f" · çözüm {r['cozum']}" if r.get("cozum") else ""
    return f"yeni {r['sorun']} [{ciddiyet}]{cozum}" + ("" if b.ciddiyet else " (ciddiyet yoktu: orta)")


def al(ayar: Ayar, yol: str = "", dugum: str = "") -> str:
    """`yh guvenlik al [findings.json | DIZIN] [--dugum ID]`: bulguları eşler, yeni açığı kaydeder; kritik açık yoksa ve
    doğrulanacak her kayıt eşlendiyse denetim maddesini ölçüm kanıtıyla kapatır."""
    from . import islem

    h = Harita.yukle(ayar)
    m = sonmadde.bul(h, sonmadde.DENETIM)
    dm = h.madde(dugum) if dugum else m
    if dm is None:
        raise YhHata("genel güvenlik denetimi maddesi yok: yh guvenlik denetim --alan <KAT-ALAN> ya da --dugum <ID>")
    if m is not None and h.etkin(m) in BITMIS and not dugum:
        raise YhHata(f"{m.kod} kapandı: denetim sonucu yeniden alınmaz (yeni denetim için --dugum <ID>)")
    if m is not None and not dugum:
        cevap = sonmadde.cevabi(ayar, m)
        if not cevap:
            raise YhHata(f"{m.kod}: kapsam cevapsız; önce yh basla {m.kod}, sonra yh guvenlik paket")
        if sonmadde.kapsam(cevap) == "atla":
            raise YhHata(f"{m.kod}: kişi denetimi atladı ({cevap}); sonuç alınmaz, kapanış: yh guvenlik denetim")
    p = dosya_bul(ayar, m, yol)
    bulgular = oku(p)
    once = {s.id for d in DOGRULANACAK for s in acikler(h)[d]}
    sayac = dict.fromkeys(("dogrulandi", "curutuldu", "yeni", "gerileme", "kapatilabilir", "belirsiz", "atlanan"), 0)
    eslenen: set[str] = set()
    st = [_isle(ayar, Harita.yukle(ayar), dm, b, sayac, eslenen) for b in bulgular]
    h = Harita.yukle(ayar)
    kritik = [s.id for s in h.sorunlar.values() if s.tur == "guvenlik" and s.durum == "acik" and s.ciddiyet == "kritik"]
    eksik = sorted(once - eslenen)
    ozet = (
        f"{len(bulgular)} bulgu · eşlenen kayıt {len(once & eslenen)}/{len(once)} · doğrulandı {sayac['dogrulandi']}"
        f" · çürütüldü {sayac['curutuldu']} · yeni {sayac['yeni']} · gerileme {sayac['gerileme']}"
        f" · belirsiz {sayac['belirsiz']}"
    )
    olay.yaz(ayar.durum_dizini, AL_OLAY, dugum=dm.id, dosya=p.as_posix(), kritik=len(kritik), eksik=len(eksik), **sayac)
    son = [f"Denetim sonucu: {p.as_posix()} · {ozet}", *st]
    if eksik:
        son.append(f"eşlenmeyen kayıt {len(eksik)}: {', '.join(eksik[:10])} (denetim bunlara karar vermedi)")
    if sayac["kapatilabilir"]:
        son.append("denetim düzeldi dediği açık kayıtlar: düzeltmeyi gör, yh kapat <S-…>")
    hedef = m if m is not None and not dugum else None
    if hedef is None:
        return "\n".join(son)
    neden = (
        f"kritik açık {len(kritik)} ({', '.join(kritik[:5])}): düzelt, yh kapat <S-…>, sonra yeniden yh guvenlik al"
        if kritik
        else f"eşlenmeyen kayıt {len(eksik)}: denetim her kayıtlı açığa karar vermeli" if eksik else ""
    )
    if neden:
        son.append(f"{hedef.kod} açık kalır: {neden}")
        return "\n".join(son)
    h = Harita.yukle(ayar)
    if h.madde(hedef.id).kutu not in " /":
        son.append(f"{hedef.kod} [{h.madde(hedef.id).kutu}]: kapatılmadı (bitti yalnız [ ] / [/] için)")
        return "\n".join(son)
    kanit = f"ölçüm: findings.json {ozet}"
    try:
        islem.bitti(ayar, hedef.id, kanit)
    except YhHata as e:  # eşleme yazıldı; kapı / bağımlılık kapanışı bekletir
        son.append(f"{hedef.kod} kapatılmadı: {e} · sonra: yh bitti {hedef.kod} --kanit \"{kanit}\"")
        return "\n".join(son)
    son.append(f"{hedef.kod} kapandı · kanıt: {kanit}")
    return "\n".join(son)
