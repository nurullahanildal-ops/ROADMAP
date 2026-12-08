"""MOT-EKP-2b: harita notları için git birleştirme sürücüsü (iki makinenin dalı çakışmadan birleşsin).

Git çağırır: `<python> birlesim_surucu.py <kip> %O %A %B` (ortak ata, bizimki, onlarınki). Sonuç `%A`'ya yazılır;
çıkış 0 = birleşti, 1 = gerçek çakışma (işaretler `git merge-file` biçiminde).

Kip `uretilen` (Roadmap.md, SIMDI.md, Bitiş.md, 00 Proje Tanıtımı.md): `<!-- yh:AD -->` bloğu yoksa dosyanın tümü kod
üretir, bizimki kalır; blok varsa `not` kipiyle aynı.

Kip `not` (alan, fikir, karar notları):
- `<!-- yh:AD -->` … `<!-- /yh:AD -->` bloklarının içi kod üretir: bizimki kalır (`yh uret` yeniden yazar).
- Ön bilgideki üretilen anahtarlar (`ilerleme:`) bizimki kalır.
- Not madde birimlerine bölünür (kutu satırı + altındaki üst bilgi satırları; anahtar `^id`); her birim üç yollu
  karşılaştırılır: yalnız bir yanda değişen o yandan alınır. Böylece aynı alanda yan yana iki maddenin kapanması
  (kanıt satırı öbürünün kutusuna bitişik) çakışmaz. İki yanda farklı değişen birim gerçek çakışmadır: o zaman
  dosyanın tümü `git merge-file` ile birleşir.

Paket dışından da koşar: yalnız standart kitaplık, göreli içe aktarma yok.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BLOK = re.compile(r"(<!-- yh:([\w-]+)[^>]*-->)(.*?)(<!-- /yh:\2 -->)", re.S)
KUTU = re.compile(r"^(\s*)- \[.\] (.*)$")
KUTU_PARCA = re.compile(r"^(\s*- \[)(.)(\].*)$", re.S)
SAYAC = re.compile(r"^\s*- bulunan:: ")
KIMLIK = re.compile(r"\^([\w-]+)\s*$|\[id:: *([\w-]+)\]")
URETILEN_ANAHTAR = ("ilerleme",)
# İki makine aynı maddeye aynı soruyu kendi numarasıyla yazabilir (S-0130 / S-0131): numarasız hâlleri aynıysa tek soru.
NUMARA = re.compile(r"\b([SKF])-\d{3,6}\b")
KIPLER = ("uretilen", "not")


class Cakisma(Exception):
    pass


def bloklar(metin: str) -> dict[str, str]:
    return {m.group(2): m.group(3) for m in BLOK.finditer(metin)}


def bosalt(metin: str) -> str:
    """Blok içleri boşalır, işaretler kalır: blok dışı farklar karşılaştırılır."""
    return BLOK.sub(lambda m: m.group(1) + "\n" + m.group(4), metin)


def doldur(metin: str, ic: dict[str, str]) -> str:
    return BLOK.sub(lambda m: m.group(1) + ic.get(m.group(2), "\n") + m.group(4), metin)


def _on_bilgi(satirlar: list[str]) -> tuple[int, int]:
    """Ön bilgi aralığı [1, son): ilk satır `---` ise kapanan `---`ya kadar; yoksa (0, 0)."""
    if satirlar and satirlar[0].rstrip("\r\n") == "---":
        for i in range(1, len(satirlar)):
            if satirlar[i].rstrip("\r\n") == "---":
                return 1, i
    return 0, 0


def uretilen_anahtarlar(metin: str, kaynak: str) -> str:
    """`metin`in ön bilgisindeki üretilen anahtarlar `kaynak`takinin değerini alır (çakışma kaynağı olmasın)."""
    k = kaynak.splitlines(keepends=True)
    m = metin.splitlines(keepends=True)
    kb, ks = _on_bilgi(k)
    mb, ms = _on_bilgi(m)
    deger = {s.split(":", 1)[0]: s for s in k[kb:ks] if s.split(":", 1)[0] in URETILEN_ANAHTAR}
    for i in range(mb, ms):
        a = m[i].split(":", 1)[0]
        if a in deger:
            m[i] = deger[a]
    return "".join(m)


def birimler(metin: str) -> list[tuple[str, str]]:
    """(anahtar, metin) birimleri, sırayla. Madde birimi: kutu satırı + daha içerideki kutusuz satırlar. Arada kalan
    serbest metin bir önceki birime bağlı ayrı birimdir. Anahtar tekrarlanırsa `Cakisma` (güvenli yola dönülür)."""
    sonuc: list[tuple[str, list[str]]] = [("serbest:", [])]
    girinti = -1
    onceki = ""
    for s in metin.splitlines(keepends=True):
        k = KUTU.match(s.rstrip("\r\n"))
        if k:
            g = KIMLIK.search(k.group(2))
            anahtar = "madde:" + (g.group(1) or g.group(2) if g else k.group(2).strip())
            sonuc.append((anahtar, [s]))
            girinti, onceki = len(k.group(1)), anahtar
        elif girinti >= 0 and s.strip() and len(s) - len(s.lstrip()) > girinti:
            sonuc[-1][1].append(s)
        else:
            if girinti >= 0 or not sonuc[-1][0].startswith("serbest:"):
                sonuc.append((f"serbest:{onceki}", []))
            girinti = -1
            sonuc[-1][1].append(s)
    cikti = [(a, "".join(s)) for a, s in sonuc if s or a == "serbest:"]
    anahtarlar = [a for a, _ in cikti]
    if len(set(anahtarlar)) != len(anahtarlar):
        raise Cakisma("tekrarlanan birim")
    return cikti


def _satir_birlestir(bv: str | None, ov: str, tv: str, a: str) -> str:
    """İki yanda değişen birim: satır sayısı üçünde de aynıysa satır satır üç yollu (kutu bir yanda, üst bilgi öbür
    yanda değişti); değilse ya da aynı satır iki yanda farklıysa `Cakisma`."""
    if bv is None:
        raise Cakisma(a)
    b, o, t = (x.splitlines(keepends=True) for x in (bv, ov, tv))
    if not a.startswith("madde:"):
        return "".join(_satirlar(b, o, t, a))
    # `bulunan::` sayacını kod yazar: karşılaştırmaya girmez, bizimki (yoksa onlarınki) kalır
    sayac = next((s for x in (o, t) for s in x if SAYAC.match(s)), "")
    b, o, t = ([s for s in x if not SAYAC.match(s)] for x in (b, o, t))
    # kutu bir yanda kapandı, başlık / bağ öbür yanda değişti: kutu işareti ayrı karşılaştırılır
    kb, ko, kt = (KUTU_PARCA.match(x[0]) for x in (b, o, t))
    if not (kb and ko and kt):
        raise Cakisma(a)
    bas = "".join(_satirlar(list(kb.groups()), list(ko.groups()), list(kt.groups()), a))
    govde = _satirlar(b[1:], o[1:], t[1:], a)
    if sayac and govde and not govde[-1].endswith("\n"):
        govde[-1] += "\n"
    return bas + "".join(govde) + sayac


def _satirlar(b: list[str], o: list[str], t: list[str], a: str) -> list[str]:
    """Üç yollu: yalnız bir yan değiştiyse o yan; ikisi de değiştiyse eşit uzunlukta satır satır."""
    if o == t or t == b:
        return o
    if o == b:
        return t
    if not len(b) == len(o) == len(t):
        raise Cakisma(a)
    sonuc = []
    for bs, os_, ts in zip(b, o, t, strict=True):
        if os_ == ts or ts == bs:
            sonuc.append(os_)
        elif os_ == bs:
            sonuc.append(ts)
        else:
            raise Cakisma(a)
    return sonuc


def birim_birlestir(ata: str, biz: str, onlar: str) -> str:
    """Birim düzeyinde üç yollu birleşme; iki yanda farklı değişen birim `Cakisma`."""
    b, o, t = dict(birimler(ata)), birimler(biz), birimler(onlar)
    od, td = dict(o), dict(t)
    sonuc: list[str] = []
    for a, ov in o:
        bv, tv = b.get(a), td.get(a)
        if tv is None:  # onlar sildi (ya da yalnız bizde yeni)
            if bv is not None and ov != bv:
                raise Cakisma(a)
            if bv is None:
                sonuc.append(a)
            continue
        if ov == tv or tv == bv or NUMARA.sub(r"\1-#", ov) == NUMARA.sub(r"\1-#", tv):
            sonuc.append(a)  # numarası ayrı, içeriği aynı birim: bizimki kalır
        elif ov == bv:
            sonuc.append(a)
            od[a] = tv
        else:
            sonuc.append(a)
            od[a] = _satir_birlestir(bv, ov, tv, a)
    for a, bv in b.items():  # biz sildik, onlar değiştirdi
        if a not in od and a in td and td[a] != bv:
            raise Cakisma(a)
    onceki = ""
    for a, tv in t:  # yalnız onlarda yeni birimler: onlardaki öncülünün arkasına
        if a not in b and a not in od:
            yer = sonuc.index(onceki) + 1 if onceki in sonuc else 0
            sonuc.insert(yer, a)
            od[a] = tv
        if a in od:
            onceki = a
    return "".join(od[a] for a in sonuc)


def _oku(yol: str) -> str:
    return Path(yol).read_bytes().decode("utf-8", errors="surrogateescape")


def _yaz(yol: str, metin: str) -> None:
    Path(yol).write_bytes(metin.encode("utf-8", errors="surrogateescape"))


def _merge_file(ata: str, biz: str, onlar: str) -> tuple[str, bool]:
    with tempfile.TemporaryDirectory(prefix="yh-birlesim-") as d:
        yollar = []
        for ad, metin in (("biz", biz), ("ata", ata), ("onlar", onlar)):
            p = os.path.join(d, ad)
            _yaz(p, metin)
            yollar.append(p)
        r = subprocess.run(
            ["git", "merge-file", "-L", "biz", "-L", "ata", "-L", "onlar", *yollar], capture_output=True, check=False
        )
        if r.returncode < 0 or r.returncode > 127:
            raise RuntimeError(r.stderr.decode("utf-8", errors="replace").strip() or "git merge-file başarısız")
        return _oku(yollar[0]), r.returncode == 0


def birlestir(ata: str, biz: str, onlar: str, kip: str = "uretilen") -> tuple[str, bool]:
    """(sonuç, temiz mi). Çakışma çözülemezse `git merge-file` sonucu (işaretli) döner."""
    ic = {**bloklar(onlar), **bloklar(biz)}
    if kip == "uretilen" and not bloklar(biz):
        return biz, True
    kaynak = bosalt(biz)
    ata, onlar, biz = uretilen_anahtarlar(bosalt(ata), kaynak), uretilen_anahtarlar(bosalt(onlar), kaynak), kaynak
    try:
        sonuc, temiz = birim_birlestir(ata, biz, onlar), True
    except Cakisma:
        sonuc, temiz = _merge_file(ata, biz, onlar)
    return doldur(sonuc, ic), temiz


def main(argv: list[str]) -> int:
    for akis in (sys.stdout, sys.stderr):  # cp1252 konsolda Türkçe print UnicodeEncodeError vermesin
        reconfigure = getattr(akis, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    if len(argv) != 4 or argv[0] not in KIPLER:
        print("kullanım: birlesim_surucu.py uretilen|not %O %A %B", file=sys.stderr)
        return 2
    kip, o, a, b = argv
    sonuc, temiz = birlestir(_oku(o), _oku(a), _oku(b), kip)
    _yaz(a, sonuc)
    return 0 if temiz else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
