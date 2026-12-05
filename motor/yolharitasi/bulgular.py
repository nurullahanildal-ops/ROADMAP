"""Yarım projede mimari denetim: bulgular haritaya (MOT-BAS-10d, F-0006).

Üç sorunun (10a mimari, 10b backend, 10c dosya yapısı) bulguları tek ölçütle ayrılır:
- küçük düzeltme: doğrudan madde (`bulundu:: <düğüm>`), sıraya girer;
- büyük mimari değişiklik: birden çok harita alanına dokunur, kod çekirdeğinin klasörünü (src ya da karşılığı) taşır /
  birleştirir, ya da denetimin kendisi büyük işaretler (kökteki kodu çekirdeğe taşımak, mimari öneri). `kisi:: karar`
  kapısıyla yazılır, onaysız sıraya girmez.
Backend sorunları (gizli bilgi, SQL f-dizesi …) ölçüte girmez: engel + P0 çözüm olarak kalır (10b).

Büyük maddeler tek turda kişiye sorulur: ayrı bir karar maddesi (`kisi:: karar`, `ice:: denetim:karar:…`) bütün listeyi tek
soruda taşır. Cevap `yh cevap <karar maddesi> "hepsi" | "hiçbiri" | "<kodlar>"`; `yh yarim bulgular --onay` onaylananlara
`onay::` yazar (kapı açılır), ötekileri iptal eder, karar maddesini kapatır. Liste sorulduktan sonra değişirse onay geçmez.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from . import olay
from .ayar import Ayar
from .bicim import BITMIS
from .harita import Harita
from .hata import YhHata
from .metin import sade

ANAHTAR_ON = "denetim:mimari:"
KARAR_ON = "denetim:karar:"
KANIT_SINIR = 3
BOSLUK = "boşluk analizi (MOT-BAS-2e), denetim bitince"  # F-0006: 2e denetimden sonra
SECENEKLER = ["hepsi", "hiçbiri", "yalnız şu kodlar: …"]
HEPSI = frozenset({"hepsi", "tamami", "tumu", "onayla", "onay", "evet", "tamam", "olur"})
HICBIRI = frozenset({"hicbiri", "hayir", "red", "reddet", "yok"})


@dataclass
class Olcut:
    """Küçük / büyük ölçütü: dokunduğu harita alanı ve kod çekirdeği klasörü."""

    varsayilan: str
    yollar: dict[str, str]  # MOT-BAS-2d dal notu `yol:` → alan kodu
    cekirdek: set[str]  # kod çekirdeği: src ve karşılıkları (lib/, app/, kod taşıyan motor/ …)

    @classmethod
    def kur(cls, ayar: Ayar, h: Harita, varsayilan: str, cekirdek: list[Any] | None = None) -> Olcut:
        if cekirdek is None:
            from . import yapi

            cekirdek = yapi.denetle(ayar).cekirdek
        kod = {"src"} | {k for c in cekirdek if c.yol.split("/")[0] == "src" for k in c.karsilik}
        yollar = {str(n.on.get("yol")): n.kod for n in h.notlar if isinstance(n.on.get("yol"), str) and n.kod}
        return cls(varsayilan, yollar, kod)

    def alan(self, dosya: str) -> str:
        from .yarim import KOK, dal_yolu

        if not self.yollar:
            return self.varsayilan
        return self.yollar.get(dal_yolu(dosya, [y for y in self.yollar if y != KOK]), self.varsayilan)

    def alanlar(self, dosyalar: list[str]) -> list[str]:
        return sorted({self.alan(g) for g in dosyalar}) if dosyalar else [self.varsayilan]

    def neden(self, dosyalar: list[str], kanit: list[str], bayrak: str = "") -> str:
        """Büyükse nedeni, küçükse boş."""
        if bayrak:
            return bayrak
        cek = [k for k in kanit if k.endswith("/") and k.rstrip("/").split("/")[0] in self.cekirdek]
        if cek:
            return "kod çekirdeği klasörü: " + ", ".join(cek[:KANIT_SINIR])
        al = self.alanlar(dosyalar)
        if len(al) > 1:
            return f"{len(al)} alan: " + ", ".join(al[:KANIT_SINIR])
        return ""


def yaz(
    ayar: Ayar,
    olc: Olcut,
    dugum: str,
    baslik: str,
    oneri: str,
    kanit: list[str],
    dosyalar: list[str],
    anahtar: str,
    neden: str,
) -> str:
    """Tek bulguyu madde olarak yazar (`bulundu::`, `ice::`); büyükse `kisi:: karar` + nedeni nota. Madde kodunu döner."""
    from . import islem

    yer = ", ".join(kanit[:KANIT_SINIR])
    not_ = (f"denetim: {yer} · " if yer else "") + f"öneri: {oneri}" + (f" · büyük: {neden}" if neden else "")
    alanlar = {"not": not_, "ice": anahtar}
    if dosyalar:
        alanlar["dosyalar"] = ", ".join(dosyalar[:KANIT_SINIR])
    if neden:
        alanlar["kisi"] = "karar"
    return islem.ekle(ayar, olc.alan(dosyalar[0]) if dosyalar else olc.varsayilan, baslik, bulundu=dugum, alanlar=alanlar)


# --- mimari (10a) bulguları: işaretlerden yalnız düzeltme gerektirenler; öneri kartı (kanıtlı) büyük


@dataclass
class Bulgu:
    baslik: str
    oneri: str
    kanit: list[str] = field(default_factory=list)
    bayrak: str = ""  # denetimin kendisi büyük dediyse nedeni
    anahtar: str = ""

    @property
    def dosyalar(self) -> list[str]:
        return sorted({k.rstrip("/") for k in self.kanit if not k.startswith("(")})


def _anahtar(ad: str) -> str:
    return ANAHTAR_ON + re.sub(r"[^\w.-]+", "-", ad.lower()).strip("-")[:60]


def _kart_onerisi(kart: Any) -> tuple[str, str]:
    """Kanıtlı mimari kartının Seçilen yol'u: (cevap, öneri); cevap uygun | kısmen | değil."""
    if kart is None or kart.durum not in ("kanitli", "yerlesti"):
        return "", ""
    yol = kart.secilen_yol() or ""
    c = re.search(r"cevap:\s*(uygun|kısmen|kismen|değil|degil)", yol, re.I)
    o = re.search(r"öneri:\s*(.+)", yol, re.I | re.S)
    cevap = sade(c.group(1)) if c else ""
    return {"kismen": "kısmen", "degil": "değil"}.get(cevap, cevap), " ".join((o.group(1) if o else yol).split())


def mimari_bulgulari(ayar: Ayar) -> list[Bulgu]:
    from . import mimari

    o = mimari.ozet(ayar)
    b: list[Bulgu] = []
    for x, y in o.donguler:
        b.append(
            Bulgu(
                f"Dallar arası döngü: {mimari._yer(x)} ↔ {mimari._yer(y)}",
                "bağımlılığı tek yöne çevir: ortak parçayı alt katmana al ya da arayüzle kır",
                [f"{x}/", f"{y}/"],
                anahtar=_anahtar(f"dongu-{'-'.join(sorted((x, y)))}"),
            )
        )
    # MOT-DVR-29: dosya düzeyi döngü; anahtar grubun ilk modülüne bağlı (en kısa yol değişse de madde yinelenmez)
    for yol, boy, kanit in o.modul_donguleri[: mimari.DONGU_SINIR]:
        grup = f" (grupta {boy} modül)" if boy > len(yol) - 1 else ""
        ozet = hashlib.sha1(yol[0].encode("utf-8")).hexdigest()[:8]
        b.append(
            Bulgu(
                f"Modül döngüsü: {' → '.join(yol)}{grup}",
                "içe aktarmayı tek yöne çevir: ortak parçayı ayrı modüle al ya da arayüzle kır"
                + (f" (içe aktarma: {kanit})" if kanit else ""),
                list(dict.fromkeys(yol)),
                anahtar=_anahtar(f"modul-dongu-{ozet}-{yol[0]}"),
            )
        )
    merkez = {g for g, _, _ in o.merkez}
    for g, s in o.buyuk:
        if g in merkez:
            b.append(
                Bulgu(
                    f"Tanrı modül adayı: {g}",
                    f"sorumluluklarına göre böl ({s} satır); önce ona bağlı modüllerin testi",
                    [g],
                    anahtar=_anahtar(f"tanri-{g}"),
                )
            )
    cevap, oneri = _kart_onerisi(o.kart)
    if cevap in ("kısmen", "değil") and oneri:
        b.append(
            Bulgu(
                f"Mimari öneri ({o.kart.id}): {oneri[:90]}",
                oneri[:400],
                [f"({o.kart.id})"],
                bayrak=f"mimari amaca {cevap} uygun: yöntem değişikliği",
                anahtar=_anahtar(f"oneri-{o.kart.id}"),
            )
        )
    return b


# --- hepsi bir arada


def taslak(ayar: Ayar, dugum: str, alan: str | None = None) -> list[dict[str, Any]]:
    """Üç denetimin bulguları, ölçütle: {kaynak, baslik, tur (sorun | küçük | büyük), neden, anahtar, var}. Yazmaz."""
    from . import backend, yapi

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    yd = yapi.denetle(ayar)
    olc = Olcut.kur(ayar, h, h.alan_bul(alan).kod if alan else dm.alan.kod, yd.cekirdek)
    var = {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
    sonuc: list[dict[str, Any]] = []

    def koy(kaynak: str, baslik: str, tur: str, neden: str, anahtar: str) -> None:
        sonuc.append({"kaynak": kaynak, "baslik": baslik, "tur": tur, "neden": neden, "anahtar": anahtar, "var": anahtar in var})

    for m in mimari_bulgulari(ayar):
        n = olc.neden(m.dosyalar, m.kanit, m.bayrak)
        koy("mimari", m.baslik, "büyük" if n else "küçük", n, m.anahtar)
    bd = backend.denetle(ayar)
    for x in bd.bulgular if bd.backend else []:
        n = "" if x.tur == "sorun" else olc.neden(x.dosyalar, x.kanit)
        koy("backend", x.baslik, "sorun" if x.tur == "sorun" else ("büyük" if n else "küçük"), n, x.anahtar)
    for y in yd.bulgular:
        n = olc.neden(y.dosyalar, y.kanit, "kökteki kodu çekirdeğe taşır (içe aktarmalar değişir)" if y.buyuk else "")
        koy("yapi", y.baslik, "büyük" if n else "küçük", n, y.anahtar)
    return sonuc


def uygula(ayar: Ayar, dugum: str, alan: str | None = None, oneri: str = "") -> dict[str, Any]:
    """Üç denetimin bulgularını yazar (var olana dokunmaz), sonra bekleyen büyükleri tek soruda kişiye sorar."""
    from . import backend, yapi

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    varsayilan = h.alan_bul(alan).kod if alan else dm.alan.kod
    yd = yapi.denetle(ayar)
    olc = Olcut.kur(ayar, h, varsayilan, yd.cekirdek)
    r: dict[str, Any] = {"madde": 0, "buyuk": 0, "sorun": 0, "var": 0, "satirlar": []}
    var = {v for m in h.maddeler.values() for v in m.alanlar.get("ice", [])}
    for m in mimari_bulgulari(ayar):
        if m.anahtar in var:
            r["var"] += 1
            continue
        n = olc.neden(m.dosyalar, m.kanit, m.bayrak)
        kid = yaz(ayar, olc, dm.id, m.baslik, m.oneri, m.kanit, m.dosyalar, m.anahtar, n)
        r["buyuk" if n else "madde"] += 1
        r["satirlar"].append(f"{'büyük' if n else 'madde'} {kid.upper()}: {m.baslik}")
        var.add(m.anahtar)
    bd = backend.denetle(ayar)
    if bd.backend:
        rb = backend.uygula(ayar, bd, dm.id, alan, olc)
        for k in ("madde", "buyuk", "sorun", "var"):
            r[k] += rb.get(k, 0)
        r["satirlar"] += rb["satirlar"]
    ry = yapi.uygula(ayar, yd, dm.id, alan, olc)
    for k in ("madde", "buyuk", "var"):
        r[k] += ry[k]
    r["satirlar"] += ry["satirlar"]
    olay.yaz(ayar.durum_dizini, "yarim_bulgular", dugum=dm.id, madde=r["madde"], buyuk=r["buyuk"], sorun=r["sorun"])
    h = Harita.yukle(ayar)
    r["soru"] = durum(h, dm.id) or (sor(ayar, dm.id, oneri) if bekleyen(h, dm.id) else "")
    return r


# --- tek turda kişiye


def bekleyen(h: Harita, dugum: str) -> list[Any]:
    """Onay bekleyen büyük bulgular: düğümde bulunmuş, `kisi:: karar`, açık, onaysız denetim maddeleri."""
    from .sira import onayli

    did = h.madde(dugum).id
    return sorted(
        (
            m
            for m in h.maddeler.values()
            if m.deger("bulundu") == did
            and m.deger("kisi") == "karar"
            and h.etkin(m) not in BITMIS
            and not onayli(m)
            and str(m.deger("ice") or "").startswith("denetim:")
            and not str(m.deger("ice")).startswith(KARAR_ON)
        ),
        key=lambda m: m.kod,
    )


def imza(liste: list[Any]) -> str:
    return hashlib.sha256("\n".join(f"{m.id}\t{m.baslik}" for m in liste).encode("utf-8")).hexdigest()[:12]


def karar_maddesi(h: Harita, dugum: str) -> Any:
    """Düğümün açık karar maddesi (son sorulan); yoksa None."""
    did = h.madde(dugum).id
    acik = [
        m for m in h.maddeler.values() if str(m.deger("ice") or "").startswith(f"{KARAR_ON}{did}:") and h.etkin(m) not in BITMIS
    ]
    return acik[-1] if acik else None


def _soru_metni(liste: list[Any]) -> str:
    satir = "; ".join(f"{m.kod} {m.baslik[:70]} ({_neden(m)})" for m in liste)
    return (
        f"Mimari denetim {len(liste)} büyük değişiklik önerdi (onaysız sıraya girmez): {satir}. Hangileri sıraya girsin? "
        "Cevap: hepsi | hiçbiri | yalnız şu kodlar"
    )


def _neden(m: Any) -> str:
    n = str(m.deger("not") or "")
    return n.split("büyük: ", 1)[1] if "büyük: " in n else "kişi kararı"


def _alanlari_sil(ayar: Ayar, kimlik: str, adlar: set[str]) -> None:
    from .bicim import ALAN_SATIRI_RE, not_yaz

    with olay.Kilit(ayar.durum_dizini):
        m = Harita.yukle(ayar).madde(kimlik)
        satirlar = m.alan.satirlar
        for i in sorted(m.alan_satirlari, reverse=True):
            a = ALAN_SATIRI_RE.match(satirlar[i])
            if a and a["ad"].lower() in adlar:
                del satirlar[i]
        not_yaz(m.alan.yol, satirlar)


def durum(h: Harita, dugum: str) -> str:
    """Düğümün kişi sorusu: '' (soru yok / gerek yok) ya da bekleyen adım."""
    km = karar_maddesi(h, dugum)
    if km is None:
        return ""
    if km.kutu == "?":
        return f"{km.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)"
    if km.deger("karar"):
        return f"{km.kod} cevabı uygulanmayı bekliyor: yh yarim bulgular --onay --dugum {dugum} (liste değiştiyse --sor)"
    return ""


def sor(ayar: Ayar, dugum: str, oneri: str = "") -> str:
    """Bekleyen büyük bulguların hepsi tek soruda: karar maddesi açılır (ya da var olan yeniden sorulur), soru ona bağlanır."""
    from . import islem
    from .bicim import alan_yaz, not_yaz
    from .suzgec import suz

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    liste = bekleyen(h, dm.id)
    if not liste:
        raise YhHata(f"{dm.kod}: onay bekleyen büyük bulgu yok")
    km = karar_maddesi(h, dm.id)
    if km is not None and km.kutu == "?":
        raise YhHata(f"{km.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    im = imza(liste)
    if km is not None:  # yeniden soru: eski cevap / seçenekler silinir (liste değişti)
        _alanlari_sil(ayar, km.id, {"secenek", "oneri", "karar"})
    if km is None:
        kid = islem.ekle(
            ayar,
            dm.alan.kod,
            f"Mimari denetim kararı: {len(liste)} büyük değişiklik sıraya girsin mi ({dm.kod})",
            bulundu=dm.id,
            alanlar={"kisi": "karar", "ice": f"{KARAR_ON}{dm.id}:{im}", "not": "tek turda soru (MOT-BAS-10d)"},
        )
        km = Harita.yukle(ayar).madde(kid)
    secenekler = list(SECENEKLER)
    if oneri:
        oneri = next((s for s in secenekler if sade(s).startswith(sade(oneri).split()[0])), "")
        if not oneri:
            raise YhHata(f"öneri seçeneklerden biri olmalı: {' | '.join(SECENEKLER)}")
    soru = _soru_metni(liste)
    suz(ayar, soru, str(km.kod), secenekler, oneri or secenekler[0], tur="mimari", konu="mimari_denetim", geri_donussuz=True)
    with olay.Kilit(ayar.durum_dizini):
        hh = Harita.yukle(ayar)
        mm = hh.madde(km.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", im)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{km.kod} [?] tek soru kişiye: {len(liste)} büyük değişiklik ({', '.join(m.kod for m in liste)})"


def onay(ayar: Ayar, dugum: str) -> str:
    """Kişinin cevabını uygular: onaylanana `onay::` (kapı açılır), ötekine iptal; karar maddesi kapanır."""
    from . import islem
    from .bilgi import kararlar_bul

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    km = karar_maddesi(h, dm.id)
    if km is None:
        raise YhHata(f"{dm.kod}: açık karar maddesi yok (yh yarim bulgular --uygula --dugum {dm.kod})")
    if km.kutu == "?":
        raise YhHata(f'{km.kod} kişi cevabı bekliyor: yh cevap {km.kod} "hepsi" | "hiçbiri" | "<kodlar>"')
    kid = km.deger("karar")
    if not kid:
        raise YhHata(f"{km.kod}: cevap yok; önce yh yarim bulgular --sor --dugum {dm.kod}")
    liste = bekleyen(h, dm.id)
    if imza(liste) != str(km.deger("imza") or ""):
        raise YhHata(f"liste sorulduktan sonra değişti: yh yarim bulgular --sor --dugum {dm.kod} (yeniden)")
    metin = sade(kararlar_bul(ayar, str(kid)).cevap)
    ilk = metin.split()[0].strip(".,:;!") if metin.split() else ""
    kodlar = {m.kod.upper() for m in liste if re.search(rf"(?<![\w-]){re.escape(sade(m.kod))}(?![\w-])", metin)}
    if ilk in HEPSI:
        secilen = {m.kod.upper() for m in liste}
    elif ilk in HICBIRI:
        secilen = set()
    elif kodlar:
        secilen = kodlar
    else:
        raise YhHata(f"cevap anlaşılmadı ({kid}): hepsi | hiçbiri | madde kodları; yeniden sor: yh yarim bulgular --sor")
    bugun = date.today().isoformat()
    for m in liste:
        if m.kod.upper() in secilen:
            islem._alan(ayar, m.id, "onay", f"kişi {kid} {bugun}")
        else:
            islem.iptal(ayar, m.id, f"kişi {kid}: büyük değişiklik sıraya girmedi")
    islem._alan(ayar, km.id, "onay", f"kişi {kid} {bugun}")
    islem.bitti(ayar, km.id, f"kişi: {kid} · {len(secilen)} onay, {len(liste) - len(secilen)} iptal")
    olay.yaz(ayar.durum_dizini, "yarim_bulgular_onay", dugum=dm.id, karar=kid, onay=len(secilen), iptal=len(liste) - len(secilen))
    onaylar = ", ".join(sorted(secilen)) or "—"
    return f"{km.kod} kapandı ({kid}): {len(secilen)} onay ({onaylar}), {len(liste) - len(secilen)} iptal · sıradaki: {BOSLUK}"


def metin(t: list[dict[str, Any]], yazildi: dict[str, Any] | None = None) -> str:
    st = ["# Mimari denetim: bulgular haritaya (MOT-BAS-10d)", ""]
    say = {k: sum(1 for x in t if x["tur"] == k) for k in ("küçük", "büyük", "sorun")}
    st.append(f"**Bulgular:** {say['küçük']} küçük, {say['büyük']} büyük (kisi:: karar), {say['sorun']} sorun (engel + P0)")
    st.append("**Ölçüt:** büyük = birden çok harita alanı · kod çekirdeği klasörü (src ya da karşılığı) · denetimin büyük dediği")
    for x in t[:30]:
        ek = f" · {x['neden']}" if x["neden"] else ""
        st.append(f"- [{x['tur']}] ({x['kaynak']}) {x['baslik'][:90]}{ek}" + (" · yazılı" if x["var"] else ""))
    st.append("")
    if yazildi is not None:
        st.append(
            f"Yazıldı: {yazildi['madde']} madde, {yazildi['buyuk']} büyük (kisi:: karar), {yazildi['sorun']} sorun;"
            f" {yazildi['var']} zaten vardı"
        )
        st += [f"- {s}" for s in yazildi["satirlar"][:20]]
        st.append(yazildi["soru"] or f"Kişiye soru yok: bekleyen büyük değişiklik yok · sıradaki: {BOSLUK}")
        if yazildi["soru"]:
            st.append(
                'Cevap: yh cevap <karar maddesi> "hepsi" | "hiçbiri" | "<kodlar>"; sonra yh yarim bulgular --onay --dugum <ID>'
            )
    else:
        st.append("Sıradaki: yh yarim bulgular --uygula --dugum <ID> (küçük → madde; büyük → kisi:: karar + tek soru)")
    return "\n".join(st)[:4096]


def calistir(ayar: Ayar, dugum: str | None, alan: str | None, uygula_: bool, sor_: bool, onay_: bool, oneri: str) -> str:
    if not dugum:
        raise YhHata("--dugum <ID> gerekli (bulguların bulunduğu madde, bulundu::)")
    if onay_:
        return onay(ayar, dugum)
    if sor_:
        return sor(ayar, dugum, oneri)
    t = taslak(ayar, dugum, alan)
    return metin(t, uygula(ayar, dugum, alan, oneri) if uygula_ else None)
