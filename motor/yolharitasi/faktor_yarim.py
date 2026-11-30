"""Yarım projede faktör planı taslağı bulgulardan (F-0031, MOT-BAS-41a): var olan, öneri, değişim maliyeti.

`yh hat planlar yarim [<faktör>]` mimari denetimin üç sorusunun bulgularını (`yh yarim mimari / backend / yapi`, salt okuma)
`planlar/mimari.md` ve `planlar/backend.md` taslağına yazar. Yarım projede var olan mevcut karardır: plan onu `Bağlam`a yazar,
her bulguyu tek satırda `var olan · öneri · değişim maliyeti` olarak `Seçenekler` / `Yapı` / `Riskler`e koyar; kişi onaylamadan
karar değişmez (`Karar` boş kalır). Yalnız boş bölüm doldurulur (dolu bölüm Claude ya da kişinindir); onaylı ya da onaydan sonra
değişmiş plana dokunulmaz (imza bozulmaz). Plan dosyası yoksa ortak bölüm başlıklarıyla açılır. Değişim maliyeti kanıttaki
dosya sayısından: düşük (≤ 2), orta (≤ 9), yüksek (≥ 10 ya da çekirdek klasör taşıma: kişi kararı).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import faktor
from .ayar import Ayar
from .hata import YhHata

FAKTORLER = ("mimari", "backend")  # bulgusu olan faktörler; yapı bulguları mimari planın `Yapı` bölümüne
ROL = {"baglam": "Bağlam", "secenek": "Seçenekler", "yapi": "Yapı", "risk": "Riskler"}
IMLEC = "<!-- yh hat planlar yarim: yarım proje bulgusu; düzelt ya da sil, sonra yh hat planlar sor -->"
KANIT_SINIR = 3
SATIR_SINIR = 12  # bölüm başına bulgu satırı (fazlası sayıyla)


@dataclass
class Satir:
    konu: str
    var: str  # var olan (mevcut karar)
    oneri: str
    maliyet: str

    def md(self) -> str:
        return f"- **{self.konu}** · var olan: {self.var} · öneri: {self.oneri} · değişim maliyeti: {self.maliyet}"


def maliyet(dosya: int, buyuk: bool = False, sorun: bool = False) -> str:
    """Değişim maliyeti: dokunulan dosya sayısından düzey; çekirdek taşıma kişi kararı, sorun ertelenirse risk sürer."""
    duzey = "yüksek" if buyuk or dosya >= 10 else "orta" if dosya > 2 else "düşük"
    st = f"{duzey} ({dosya} dosya)" if dosya else duzey
    if buyuk:
        st += ", çekirdek klasör taşınır: kişi kararı"
    if sorun:
        st += ", ertelemek riski sürdürür"
    return st


def _yer(kanit: list[str]) -> str:
    if not kanit:
        return ""
    ek = f" (+{len(kanit) - KANIT_SINIR})" if len(kanit) > KANIT_SINIR else ""
    return " (" + ", ".join(kanit[:KANIT_SINIR]) + ek + ")"


def _dal(y: str) -> str:
    return "kök" if y == "." else f"{y}/"


def _mimari(ayar: Ayar) -> dict[str, list[str]]:
    from . import mimari, yapi

    o = mimari.ozet(ayar)
    baglam = ["Yarım projede var olan mevcut karardır; değişiklik kişinin onayıyla olur."]
    baglam.append(f"- amaç: {o.amac or '—'}" + (f" ({o.amac_kaynak})" if o.amac_kaynak else ""))
    if o.dallar:
        baglam.append("- dallar: " + " · ".join(f"{_dal(y)} {n} dosya / {s} satır" for y, n, s in o.dallar[:8]))
    if o.yonler:
        baglam.append("- bağımlılık yönü: " + " · ".join(f"{_dal(x)} → {_dal(y)} ({n})" for x, y, n in o.yonler[:5]))
    if o.kararlar:
        baglam.append("- koddan kararlar: " + " · ".join(f"{k}: {c}" for k, c in o.kararlar))
    sec: list[Satir] = []
    risk: list[Satir] = []
    kenar = {(x, y): n for x, y, n in o.yonler}
    for x, y in o.donguler:
        n = kenar.get((x, y), 0) + kenar.get((y, x), 0)
        sec.append(Satir("döngü", f"{_dal(x)} ↔ {_dal(y)} birbirini içe aktarıyor ({n} içe aktarma)",
                         "ortak parçayı alt katmana al, bağımlılık tek yönlü olsun", maliyet(n)))
    toplam = sum(s for _, _, s in o.dallar)
    if len(o.dallar) > 1 and toplam and o.dallar[0][2] / toplam > mimari.YIGILMA:
        y, n, s = o.dallar[0]
        sec.append(Satir("yığılma", f"kodun %{round(100 * s / toplam)}'i tek dalda: {_dal(y)} ({n} dosya)",
                         "dalı sorumluluğa göre alt dallara böl", maliyet(n)))
    giren = {g: n for g, n, _ in o.merkez}
    for g, s in o.buyuk:
        if g in giren:
            sec.append(Satir("tanrı modül", f"{g} {s} satır, {giren[g]} modül buna bağlı",
                             "sorumluluğa göre böl, dış arayüzü koru (bağlı modüller değişmesin)", maliyet(1 + giren[g])))
    if o.dallar and all(y == "." for y, _, _ in o.dallar) and sum(n for _, n, _ in o.dallar) > 8:
        n = sum(n for _, n, _ in o.dallar)
        sec.append(Satir("katman yok", f"bütün kod kökte ({n} dosya)", "katman klasörleri aç (Yapı bölümü)",
                         maliyet(n, buyuk=True)))
    if o.dallar and not any(k == "test" for k, _ in o.kararlar):
        risk.append(Satir("test", "test komutu bulunamadı", "mimari değişiklikten önce test komutu ve duman testi",
                          maliyet(0)))
    d = yapi.denetle(ayar)
    durum = {"var": "var", "esdeger": "eşdeğer", "yok": "yok"}
    yap = ["- çekirdek: " + " · ".join(
        f"{c.yol}/ {durum.get(c.durum, c.durum)}" + (f" ({', '.join(k + '/' for k in c.karsilik[:3])})" if c.karsilik else "")
        for c in d.cekirdek
    )]
    if d.ozel:
        yap.append("- projeye özgü: " + ", ".join(k + "/" for k in d.ozel[:8]))
    ad = dict(yapi.KONULAR)
    ys = [Satir(f"{ad.get(b.konu, b.konu)}: {b.baslik}", _var(b.kanit), b.oneri, maliyet(len(b.dosyalar), b.buyuk))
          for b in d.bulgular]
    return {"baglam": baglam, "secenek": _satirlar(sec), "yapi": yap + _satirlar(ys), "risk": _satirlar(risk)}


def _var(kanit: list[str]) -> str:
    return ("bulundu" + _yer(kanit)) if kanit else "bulundu"


def _satirlar(xs: list[Satir]) -> list[str]:
    st = [x.md() for x in xs[:SATIR_SINIR]]
    if len(xs) > SATIR_SINIR:
        st.append(f"- (+{len(xs) - SATIR_SINIR} bulgu: yh yarim mimari / backend / yapi)")
    return st


def _backend(ayar: Ayar) -> dict[str, list[str]]:
    from . import backend

    d = backend.denetle(ayar)
    baglam = ["Yarım projede var olan mevcut karardır; değişiklik kişinin onayıyla olur."]
    if d.backend:
        baglam.append("- backend: var · " + " · ".join(d.belirtiler))
    else:
        baglam.append("- backend: bulunamadı (çatı, uç nokta, ORM yok); gerekmiyorsa yh hat planlar gec backend --neden")
    if d.cati:
        baglam.append("- çatı: " + ", ".join(d.cati))
    if d.orm:
        baglam.append("- veri erişimi: " + ", ".join(d.orm))
    if d.rotalar:
        baglam.append(f"- uç nokta: {len(d.rotalar)} · " + ", ".join(f"{r[2].upper()} {r[3]}" for r in d.rotalar[:5]))
    yap = [f"- katman {k}: {len(v)} dosya" + _yer(sorted(v)) for k, v in sorted(d.katmanlar.items())]
    ad = dict(backend.KONULAR)
    sec: list[Satir] = []
    risk: list[Satir] = []
    for b in d.bulgular:
        s = Satir(f"{ad.get(b.konu, b.konu)}: {b.baslik}", _var(b.kanit), b.oneri,
                  maliyet(len(b.dosyalar), sorun=b.tur == "sorun"))
        (risk if b.tur == "sorun" else sec).append(s)
    return {"baglam": baglam, "secenek": _satirlar(sec), "yapi": yap, "risk": _satirlar(risk)}


def bulgular(ayar: Ayar, kod: str) -> dict[str, list[str]]:
    """Faktör → rol (baglam / secenek / yapi / risk) → bölüm satırları. Gizli değer yazılmaz (denetimler yalnız yer verir)."""
    if kod == "mimari":
        return _mimari(ayar)
    if kod == "backend":
        return _backend(ayar)
    raise YhHata(f"{kod}: yarım proje bulgusu yok (yalnız {', '.join(FAKTORLER)})")


def _bos(satirlar: list[str]) -> bool:
    return not any(s.strip() and not s.strip().startswith("<!--") for s in satirlar)


def doldur(ayar: Ayar, kod: str, icerik: dict[str, list[str]], dugum: str = "") -> tuple[str, list[str]]:
    """Plan taslağının boş bölümlerine içeriği yazar; başlık planda yoksa sona ekler. Dönüş: (durum, doldurulan bölümler).
    durum: yazildi | dokunulmadi (bölümler dolu) | onayli | degisti (son ikisinde dosyaya dokunulmaz)."""
    from .bicim import not_yaz

    d = faktor.durum(ayar, kod)
    if d in ("onayli", "degisti"):
        return d, []
    faktor.taslak_yaz(ayar, kod, dugum)
    yol = faktor.plan_yolu(ayar, kod)
    satirlar = yol.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    _, _, son = faktor._ayir("\n".join(satirlar))
    dolan: list[str] = []
    for rol, baslik in ROL.items():
        govde = icerik.get(rol) or []
        if not govde:
            continue
        bas = next((i for i in range(son, len(satirlar)) if satirlar[i].startswith("## ")
                    and satirlar[i][3:].strip().casefold() == baslik.casefold()), None)
        if bas is None:
            while satirlar and not satirlar[-1].strip():
                satirlar.pop()
            satirlar += ["", f"## {baslik}", "", IMLEC, *govde, ""]
            dolan.append(baslik)
            continue
        bit = next((i for i in range(bas + 1, len(satirlar)) if satirlar[i].startswith("## ")), len(satirlar))
        if not _bos(satirlar[bas + 1 : bit]):
            continue
        satirlar[bas + 1 : bit] = ["", IMLEC, *govde, ""]
        dolan.append(baslik)
    if not dolan:
        return "dokunulmadi", []
    while satirlar and not satirlar[-1].strip():
        satirlar.pop()
    not_yaz(yol, satirlar)
    return "yazildi", dolan


def _dugum(ayar: Ayar, kod: str) -> str:
    """Açık `planlar` aşamasında bu faktörün maddesi varsa kimliği (plan ön bilgisine `dugum:`); yoksa boş."""
    from . import hat_plan
    from .harita import Harita

    try:
        h = Harita.yukle(ayar)
        c = hat_plan._cocuk(h, hat_plan._asama(h), kod)
    except YhHata:
        return ""
    return str(c.id) if c is not None else ""


def calistir(ayar: Ayar, kod: str = "") -> str:
    """`yh hat planlar yarim [<faktör>]`: mimari ve backend planı taslağını yarım proje bulgularıyla doldurur."""
    tablo = faktor.kodlar(ayar)
    if kod:
        kod = kod.strip().lower()
        if kod not in FAKTORLER:
            raise YhHata(f"{kod}: yarım proje bulgusu yok (yalnız {', '.join(FAKTORLER)})")
        hedef = [kod]
    else:
        hedef = list(FAKTORLER)
    st = ["planlar yarim · yarım proje bulguları plan taslağına (var olan · öneri · değişim maliyeti)"]
    for f in hedef:
        if f not in tablo:
            st.append(f"  {f}: faktör tablosunda yok, atlandı (tablo: {', '.join(tablo)})")
            continue
        durum, dolan = doldur(ayar, f, bulgular(ayar, f), _dugum(ayar, f))
        yol = faktor.plan_yolu(ayar, f).relative_to(ayar.kok).as_posix()
        if durum == "yazildi":
            st.append(f"  {f}: {yol} · dolduruldu: {', '.join(dolan)}")
        elif durum == "dokunulmadi":
            st.append(f"  {f}: {yol} · bölümler dolu, dokunulmadı")
        else:
            st.append(f"  {f}: {yol} · plan {'onaylı' if durum == 'onayli' else 'onaydan sonra değişmiş'}, dokunulmadı")
    st.append("sıradaki: Karar bölümünü öneriyle yaz (var olan korunur mu, değişir mi), sonra yh hat planlar sor")
    return "\n".join(st)

