"""Kısa metin görünümleri: `simdi` (≤ 1 KB), `goster` (≤ 2 KB), `SIMDI.md` (TASARIM §6, §11)."""

from __future__ import annotations

import contextlib
import re
from pathlib import Path
from typing import Any

from . import BICIM, olay
from .ayar import Ayar
from .bicim import BITMIS, KUTULAR, Madde, not_yaz
from .harita import Harita
from .sira import bekleme_nedeni, havuzda, imlec, sirala

UYARI_ISARETI = "<!-- yh:uretildi"


def _kisalt(metin: str, sinir: int) -> str:
    b = metin.encode("utf-8")
    if len(b) <= sinir:
        return metin
    return b[: sinir - 4].decode("utf-8", errors="ignore") + " …"


def sayilar(h: Harita) -> dict[str, int]:
    yap = [m for m in h.maddeler.values() if m.yaprak and not havuzda(h, m)]
    return {
        "toplam": len([m for m in yap if m.kutu != "-"]),
        "biten": len([m for m in yap if m.kutu == "x"]),
        "soru": len([m for m in h.maddeler.values() if m.kutu == "?"]),
        "engelli": len([m for m in h.maddeler.values() if m.kutu == "!"]),
        "acik_sorun": len([s for s in h.sorunlar.values() if s.durum == "acik"]),
    }


def simdi(h: Harita, otomatik: bool = False) -> str:
    s = sayilar(h)
    yuzde = (100 * s["biten"] // s["toplam"]) if s["toplam"] else 0
    satirlar = [f"{h.ayar.ad} · %{yuzde} ({s['biten']} / {s['toplam']})"]
    m = imlec(h, otomatik)
    if m is None:
        satirlar.append("▶ sırada hazır madde yok")
    else:
        durum = "yapılıyor" if m.kutu == "/" else "sırada"
        satirlar.append(f"▶ {m.kod} {m.baslik} · {durum}")
        satirlar.append(f"  {h.yol_adi(m)}")
    ek = []
    if s["soru"]:
        ek.append(f"{s['soru']} soru bekliyor")
    if s["engelli"]:
        ek.append(f"{s['engelli']} engelli")
    if s["acik_sorun"]:
        ek.append(f"{s['acik_sorun']} açık sorun")
    if ek:
        satirlar.append("  " + " · ".join(ek))
    return _kisalt("\n".join(satirlar), 1024)


def goster(h: Harita, m: Madde, otomatik: bool = False) -> str:
    st = [f"{m.kod} [{m.kutu}] {m.baslik}", f"  {h.yol_adi(m)}", f"  not: {m.alan.yol.name}#^{m.blok or m.id}"]
    if m.cocuklar:
        st.append(f"  etkin durum: {KUTULAR.get(h.etkin(m), h.etkin(m))}")
    neden = bekleme_nedeni(h, m, otomatik)
    if m.kutu in " /" and m.yaprak:
        st.append("  hazır" if neden is None else f"  bekliyor: {neden}")
    for d in m.bagimli:
        dm = h.maddeler.get(d)
        st.append(f"  bağımlı: {dm.kod if dm else d} [{h.etkin(dm) if dm else '?'}]")
    for ad, degerler in m.alanlar.items():
        for v in degerler:
            st.append(f"  {ad}:: {v}")
    for c in m.cocuklar:
        st.append(f"  - [{h.etkin(c)}] {c.kod} {c.baslik}")
    from .katman import dersler
    from .sira import dosyalar

    for d in dersler(h.ayar, dosyalar(m)):
        st.append(f"  ders: {d}")
    for s in h.sorunlar.values():
        if s.madde == m.id or s.cozum == m.id:
            st.append(f"  sorun: {s.id} ({s.tur}, {s.durum}) {s.baslik}")
    return _kisalt("\n".join(st), 2048)


def _link(m: Madde) -> str:
    return f"[[{m.alan.yol.stem}#^{m.blok or m.id}|{m.kod}]]"


def simdi_md(h: Harita, otomatik: bool = False) -> str:
    s = sayilar(h)
    yuzde = (100 * s["biten"] // s["toplam"]) if s["toplam"] else 0
    st = [
        f"{UYARI_ISARETI} bicim={BICIM} · elle düzenleme: `yh uret` üstüne yazar -->",
        "# Şimdi",
        "",
        f"{h.ayar.ad} · %{yuzde} ({s['biten']} / {s['toplam']} yaprak) · güncellendi {olay.simdi()}",
        "",
    ]
    m = imlec(h, otomatik)
    if m is None:
        st.append("▶ Sırada hazır madde yok.")
    else:
        durum = "yapılıyor" if m.kutu == "/" else "sırada"
        st.append(f"▶ **{_link(m)}** {m.baslik} · {durum}")
        st.append(f"  {h.yol_adi(m)}")
    sira = sirala(h, otomatik)
    if sira:
        st += ["", "## Sırada", ""]
        for i, x in enumerate(sira[:10], 1):
            st.append(f"{i}. {_link(x)} {x.baslik}")
    sorular = [x for x in h.maddeler.values() if x.kutu == "?"]
    if sorular:
        st += ["", "## Kişi kararı bekliyor", ""]
        st += [f"- {_link(x)} {x.deger('soru') or x.baslik}" for x in sorular]
    kapili = [
        (x, n)
        for x in h.maddeler.values()
        if x.yaprak and x.kutu in " /" and (n := bekleme_nedeni(h, x, otomatik)) and n.startswith("kapı")
    ]
    if kapili:
        st += ["", "## Kişi onayı bekliyor (kapı)", ""]
        st += [f"- {_link(x)} {x.baslik} · {n}" for x, n in kapili]
    engelli = [x for x in h.maddeler.values() if x.kutu == "!"]
    if engelli:
        st += ["", "## Engelli", ""]
        st += [f"- {_link(x)} {x.baslik} · {x.deger('sorun') or x.deger('bekle') or ''}" for x in engelli]
    sorunlar = [x for x in h.sorunlar.values() if x.durum == "acik"]
    if sorunlar:
        st += ["", "## Açık sorunlar", ""]
        st += [f"- [[{x.yol.stem}]] ({x.tur})" for x in sorunlar]
    dongu = h.dongu_listesi()
    if dongu:
        st += ["", "## Döngü (yh dogrula)", ""]
        st += ["- " + " -> ".join(h.maddeler[g].kod for g in grup) for grup in dongu]
    biten = [x for x in h.maddeler.values() if x.yaprak and x.kutu in BITMIS]
    st += ["", f"Biten / iptal yaprak: {len(biten)}"]
    return "\n".join(st)


def motorlar_md(ozet: list[dict[str, Any]]) -> list[str]:
    """Roadmap'teki salt okunur MOTORLAR bloğu (F-0062, MOT-PRJ-3a): motor başına tek satır (%, yarım, sıradaki, soru)
    ve motorun Roadmap'ine bağlantı. Kopya madde yok: maddeler motorun kendi haritasında kalır."""
    st = ["## Motorlar", "", "Salt okunur; maddeler her motorun kendi haritasında. Değiştirmek için: `yh --kok <motor> …`.", ""]
    if not ozet:
        return [*st, 'Motor yok: sürücü ayarına `[[motor]] ad = "…" kok = "…"` ekle.']
    for d in ozet:
        if not d.get("kurulu"):
            st.append(f"- **{d['ad']}** · {d.get('hata', 'yh kurulu değil')}")
            continue
        parca = [f"%{d['yuzde']} ({d['biten']} / {d['toplam']})"]
        parca.append(f"yarım {', '.join(d['yarim'])}" if d["yarim"] else "yarım yok")
        parca.append(f"sıradaki {d['imlec']} {d['imlec_baslik']}".rstrip() if d["imlec"] else "sıradaki yok")
        parca.append(f"{d['soru']} soru")
        bag = f" · [harita](<{Path(d['harita']).as_uri()}>)" if d.get("harita") else ""
        st.append(f"- **{d['ad']}** · {' · '.join(parca)}{bag}")
    return st


def _motorlar_yaz(ayar: Ayar) -> None:
    """Motor varsa Roadmap'e `motorlar` bloğu yazılır; motor yoksa yalnız önceden yazılmış blok güncellenir."""
    from . import haritaveri
    from .katman import BLOK_BAS, blok_yaz

    r = ayar.harita / "Roadmap.md"
    ozet = haritaveri.motorlar(ayar)
    if not ozet and not (r.is_file() and BLOK_BAS.format(ad="motorlar") in r.read_text(encoding="utf-8")):
        return
    blok_yaz(r, "motorlar", motorlar_md(ozet), [f"# Roadmap · {ayar.ad}", ""])


_DAMGA_RE = re.compile(r" · güncellendi \S+$")


def _simdi_yaz(yol: Path, satirlar: list[str]) -> None:
    """SIMDI.md'yi yalnız içerik değiştiyse yazar: tek fark "güncellendi" damgasıysa dosyaya dokunmaz. Her commit
    sonrası panelin `uret`i yalnız damgayı değiştirip ağacı kirletiyordu (`yh ekip al` temiz ağaç ister)."""
    try:
        eski = yol.read_text(encoding="utf-8").split("\n")
    except OSError:
        eski = []
    if [_DAMGA_RE.sub("", x) for x in eski] == [_DAMGA_RE.sub("", x) for x in [*satirlar, ""]]:
        return
    not_yaz(yol, satirlar)


def uret(ayar: Ayar, otomatik: bool = False, maddeler: bool = False) -> list[Path]:
    """SIMDI.md + Roadmap.md + Bitiş.md + Harita.canvas + 00 Proje Tanıtımı.md (§11.4) + `_durum/harita.json` (F-0012;
    okuma kipinde yazılmaz). Hattın `maddeler` aşaması başladıysa (MOT-BAS-1g) Harita.canvas alt dal seviyesini her
    üretimde taşır."""
    from . import cizim, harita_sayfa, haritaveri

    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        yol = ayar.harita / "SIMDI.md"
        _simdi_yaz(yol, simdi_md(h, otomatik).split("\n"))
        veri = haritaveri.yaz(ayar, h, otomatik)
        yedek = ayar.durum_dizini / harita_sayfa.DOSYA
        if veri and yedek.is_file():  # MOT-HRT-5b: yedek sayfa daha önce açıldıysa panelle birlikte yenilenir
            harita_sayfa.yaz(ayar, h, otomatik)
        cizilen = cizim.uret(ayar, h, maddeler or cizim.agac_maddeli(h))
        _motorlar_yaz(ayar)  # MOT-PRJ-3a: cizim Roadmap'in kendi bloğunu yazdıktan sonra
        grafik_yolu = None
        if veri and (ayar.harita / "eko").is_dir():  # EKO-CKR-2a: eko isteğe bağlı
            from .eko import grafik

            with contextlib.suppress(OSError):  # grafik yazılamazsa öteki görünümler düşmez
                grafik_yolu = grafik.yaz(ayar.harita / "eko")
        return [yol, *cizilen, *([veri] if veri else []), *([grafik_yolu] if grafik_yolu else [])]
