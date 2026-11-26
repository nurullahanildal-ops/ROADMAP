"""Harita: notları yükler, kimlik dizini, etkin durum, ağ ve döngü (TASARIM §4–§5)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .ayar import Ayar
from .bicim import BITMIS, Madde, Not, link_adi, not_ayristir
from .hata import YhHata


@dataclass(eq=False)
class Sorun:
    id: str
    yol: Path
    madde: str
    tur: str
    durum: str
    etiket: str
    cozum: str
    baslik: str


class Harita:
    def __init__(self, ayar: Ayar) -> None:
        self.ayar = ayar
        self.notlar: list[Not] = []
        self.maddeler: dict[str, Madde] = {}
        self.kopyalar: list[tuple[str, Path]] = []
        self.kategori_notlari: dict[str, Not] = {}
        self.sorunlar: dict[str, Sorun] = {}
        self._etkin: dict[int, str] = {}
        self._dongu: set[str] | None = None
        self._dongu_listesi: list[list[str]] = []

    @classmethod
    def yukle(cls, ayar: Ayar) -> Harita:
        h = cls(ayar)
        kok = ayar.harita
        katdir = kok / "kategoriler"
        if katdir.is_dir():
            for y in sorted(katdir.glob("*.md")):
                h.kategori_notlari[y.stem] = not_ayristir(y)
        alandir = kok / "alanlar"
        notlar = [not_ayristir(y) for y in alandir.rglob("*.md")] if alandir.is_dir() else []
        notlar.sort(key=lambda n: (ayar.kategori_sirasi(h.not_kategori_kodu(n)), str(n.yol).casefold()))
        h.notlar = notlar
        for n in notlar:
            for m in n.maddeler:
                if m.id in h.maddeler:
                    h.kopyalar.append((m.id, n.yol))
                else:
                    h.maddeler[m.id] = m
        sordir = kok / "sorunlar"
        if sordir.is_dir():
            for y in sorted(sordir.glob("S-*.md")):
                sn = not_ayristir(y)
                sid = sn.on_str("id") or y.stem.split(" ", 1)[0]
                h.sorunlar[sid] = Sorun(
                    id=sid,
                    yol=y,
                    madde=sn.on_str("madde").lower(),
                    tur=sn.on_str("sorun_turu"),
                    durum=sn.on_str("durum"),
                    etiket=sn.on_str("etiket"),
                    cozum=sn.on_str("cozum").lower(),
                    baslik=sn.baslik.removeprefix(sid).strip(),
                )
        return h

    # --- kategori ---

    def not_kategori_kodu(self, n: Not) -> str:
        bag = link_adi(n.on_str("kategori"))
        kn = self.kategori_notlari.get(bag)
        if kn is not None and kn.kod:
            return kn.kod
        for k in self.ayar.kategoriler:
            if bag and (k.ad == bag or k.kod == bag):
                return k.kod
        return n.kod.split("-", 1)[0] if n.kod else ""

    def kategori_adi(self, n: Not) -> str:
        kod = self.not_kategori_kodu(n)
        for k in self.ayar.kategoriler:
            if k.kod == kod:
                return k.ad
        return link_adi(n.on_str("kategori")) or kod

    # --- madde ---

    def madde(self, kimlik: str) -> Madde:
        m = self.maddeler.get(kimlik.strip().lower())
        if m is None:
            raise YhHata(f"madde yok: {kimlik}")
        return m

    def alan_bul(self, ad: str) -> Not:
        a = ad.strip()
        for n in self.notlar:
            if n.kod.lower() == a.lower() or n.yol.stem == a or n.baslik == a:
                return n
        raise YhHata(f"alan yok: {ad} (kod ya da not adı)")

    def kilometre(self, m: Madde) -> str:
        """Maddenin kilometre taşı: madde ya da üstünde `kilometre::`, yoksa alan notu (faz = kilometre taşı, K-0008)."""
        for x in [m, *self.atalar(m)]:
            v = x.deger("kilometre")
            if v:
                return link_adi(v)
        return link_adi(m.alan.on_str("kilometre"))

    def kilometre_bilgi(self) -> dict[str, tuple[int | None, str]]:
        """Kilometre adı → (sira, kapi). Not `kilometre/<ad>.md` ön bilgisinden; notu olmayan ad (None, "")."""
        bilgi: dict[str, tuple[int | None, str]] = {}
        kd = self.ayar.harita / "kilometre"
        if kd.is_dir():
            for p in sorted(kd.glob("*.md")):
                n = not_ayristir(p)
                s = n.on_str("sira")
                bilgi[p.stem] = (int(s) if s.isdigit() else None, n.on_str("kapi"))
        for x in [*(self.kilometre(m) for m in self.maddeler.values()), *(link_adi(n.on_str("kilometre")) for n in self.notlar)]:
            if x and x not in bilgi:
                bilgi[x] = (None, "")
        return dict(sorted(bilgi.items(), key=lambda kv: (kv[1][0] is None, kv[1][0] or 0, kv[0])))

    def atalar(self, m: Madde) -> list[Madde]:
        sonuc = []
        u = m.ust
        while u is not None:
            sonuc.append(u)
            u = u.ust
        return sonuc

    def etkin(self, m: Madde) -> str:
        """Üst madde durumu çocuklardan çıkar: hepsi bitmişse biter (TASARIM §4)."""
        anahtar = id(m)
        if anahtar in self._etkin:
            return self._etkin[anahtar]
        if not m.cocuklar:
            sonuc = m.kutu
        else:
            ks = [self.etkin(c) for c in m.cocuklar]
            if all(k in BITMIS for k in ks):
                sonuc = "x" if "x" in ks else "-"
            elif m.kutu in "?!-":
                sonuc = m.kutu
            elif any(k == "/" for k in ks):
                sonuc = "/"
            else:
                sonuc = " "
        self._etkin[anahtar] = sonuc
        return sonuc

    def bitmis(self, kimlik: str) -> bool:
        m = self.maddeler.get(kimlik)
        return m is not None and self.etkin(m) in BITMIS

    def yol_adi(self, m: Madde) -> str:
        zincir = [a.numara or a.kod for a in reversed(self.atalar(m))] + [m.numara or m.kod]
        return " › ".join([self.kategori_adi(m.alan), m.alan.baslik, *zincir])

    # --- ağ ---

    def kenarlar(self) -> dict[str, list[str]]:
        """A -> B: A, B'yi bekler (bağımlılık ya da üst maddenin çocuğu)."""
        k: dict[str, list[str]] = {}
        for m in self.maddeler.values():
            k[m.id] = [d for d in m.bagimli if d in self.maddeler] + [c.id for c in m.cocuklar]
        return k

    def dongu_listesi(self) -> list[list[str]]:
        self._dongu_hesapla()
        return self._dongu_listesi

    def dongude(self, kimlik: str) -> bool:
        self._dongu_hesapla()
        assert self._dongu is not None
        return kimlik in self._dongu

    def _dongu_hesapla(self) -> None:
        if self._dongu is not None:
            return
        kenar = self.kenarlar()
        indeks: dict[str, int] = {}
        dusuk: dict[str, int] = {}
        yigin: list[str] = []
        yiginda: set[str] = set()
        sayac = 0
        gruplar: list[list[str]] = []
        for kok in kenar:
            if kok in indeks:
                continue
            # yinelemesiz Tarjan
            is_yigini: list[tuple[str, int]] = [(kok, 0)]
            while is_yigini:
                v, i = is_yigini.pop()
                if i == 0:
                    indeks[v] = dusuk[v] = sayac
                    sayac += 1
                    yigin.append(v)
                    yiginda.add(v)
                devam = False
                komsular = kenar.get(v, [])
                while i < len(komsular):
                    w = komsular[i]
                    i += 1
                    if w not in indeks:
                        is_yigini.append((v, i))
                        is_yigini.append((w, 0))
                        devam = True
                        break
                    if w in yiginda:
                        dusuk[v] = min(dusuk[v], indeks[w])
                if devam:
                    continue
                if dusuk[v] == indeks[v]:
                    grup = []
                    while True:
                        w = yigin.pop()
                        yiginda.discard(w)
                        grup.append(w)
                        if w == v:
                            break
                    if len(grup) > 1 or v in kenar.get(v, []):
                        gruplar.append(sorted(grup))
                if is_yigini:
                    u = is_yigini[-1][0]
                    dusuk[u] = min(dusuk[u], dusuk[v])
        self._dongu_listesi = gruplar
        self._dongu = {x for g in gruplar for x in g}

    def ters_bagimli(self) -> dict[str, list[str]]:
        ters: dict[str, list[str]] = {}
        for m in self.maddeler.values():
            for d in m.bagimli:
                ters.setdefault(d, []).append(m.id)
        return ters
