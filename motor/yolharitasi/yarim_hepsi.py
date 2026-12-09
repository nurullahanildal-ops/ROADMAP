"""`yh yarim --hepsi` (MOT-BAS-46, K-0154): yarım hattın bütün adımları `yarim.SIRA` sırasıyla tek komutla.

Her adım kendi hat komutuyla çalışır (aynı zincir kaydı, aynı onay turu); kişili sorular `--tur` ile ertelenir, kişisiz adımlar
sürer. Kayıtlı ve bayat olmayan adım atlanır: yeniden koşunca kalan yerden sürer; okuduğu dosyalar o günden beri commit'le
değişen adım bayattır, yeniden koşar (MOT-DVR-11b). Takılınca durur, adımı ve nedeni yazar:
komut hatası, yazılmayan zincir kaydı, ajan çıktısı bekleyen sorgu bulgusu, kişi cevabı bekleyen onay turu. Biten adımın
`hat:: yarim` maddesi kapanır: kos bu maddeleri sürerken paketteki yol bu komuttur. Çıktı adım başına tek satır; ayrıntı
zincir kaydında (`_durum/yarim.json`).

Derinlik profili (MOT-DVR-13a): `--derinlik hizli | standart | tam` yalnız `yarim.PROFILLER` alt kümesini koşar, seçim
kayda yazılır. Verilmemişse kayıttaki geçerlidir. İlk koşuda kayıt da yoksa keşif boyutundan öneri çıkar; öneri tamdan
küçükse o profille koşulur ve seçim onay turuna sorulur: daha büyüğü seçilirse sonraki koşu eksik adımları tamamlar.
Kesinleşen profilin dışında kalan adım maddeleri nedeniyle iptal edilir.
"""

from __future__ import annotations

import contextlib
import io
import shlex
from collections.abc import Callable
from dataclasses import dataclass

from . import zincir
from .ayar import Ayar
from .bicim import BITMIS
from .harita import Harita
from .hata import YhHata

KAYITSIZ = ("MOT-BAS-2a", "MOT-BAS-26c", "MOT-BAS-2h")  # zincire yazılmayan adımlar: her koşuda çalışır
AMAC = "MOT-BAS-2b"  # ağaçtan önce: düğüm yoksa soru düğümsüz ertelenir
TUR = "MOT-BAS-26c"
KOMUT = "yh yarim --hepsi"
OZET = 110

Calistir = Callable[[list[str]], int]  # yh argv'si (kök eklenmiş) -> çıkış kodu; stdout / stderr yakalanır


@dataclass
class Adim:
    kod: str
    ad: str
    durum: str  # tamam | atlandı | takıldı
    not_: str = ""


@dataclass
class Sonuc:
    adimlar: list[Adim]
    takilan: Adim | None = None
    sonra: str = ""
    derinlik: str = "tam"


def _derinlik(ayar: Ayar, secim: str) -> tuple[str, int]:
    """Koşunun profili; ikinci değer, öneri onay turuna sorulacaksa kod dosyası sayısı, yoksa 0."""
    from . import onaytur
    from .yarim import derinlik_onerisi

    v = zincir.oku(ayar)
    if secim:
        onaytur.derinlik_dusur(ayar)
        v = zincir.oku(ayar)
    elif v.get("derinlik"):
        return str(v["derinlik"]), 0
    n = 0
    if not secim:
        # profil kaydı olmayan yarıdaki zincir (eski kayıt) daraltılmaz
        secim, n = ("tam", 0) if v["adimlar"] else derinlik_onerisi(ayar)
    v["derinlik"] = secim
    zincir.yaz(ayar, v)
    return secim, n if secim != "tam" else 0


def _derinlik_sor(ayar: Ayar, oneri: str, n: int) -> None:
    from . import onaytur
    from .yarim import PROFILLER

    soru = (
        f"Devralma derinliği: projede {n} kod dosyası, hat `{oneri}` profiliyle ({len(PROFILLER[oneri])} adım) koşuyor. "
        f"Hangisi kalsın? Daha büyüğü seçilirse eksik adımlar sonraki koşuda tamamlanır."
    )
    onaytur.ertele(ayar, "derinlik", soru, list(PROFILLER), oneri)


def _derinlik_acik(ayar: Ayar) -> bool:
    from . import onaytur

    return any(k.get("konu") == "derinlik" for _, k in onaytur.bekleyenler(ayar))


def kurulum(ayar: Ayar) -> str:
    """Var olan kurulum düğümünün kodu (açmaz); yoksa boş."""
    from .yarim import KURULUM_ANAHTAR

    h = Harita.yukle(ayar)
    return next((m.kod for m in h.maddeler.values() if KURULUM_ANAHTAR in m.alanlar.get("ice", [])), "")


def argv(komut: str, dugum: str, yol: str) -> list[str]:
    """Hat komutunu argv'ye çevirir: `yh` düşer, `<ID>` düğüm, `<yol>` proje kökü; düğüm yoksa `--dugum <ID>` çıkar."""
    parca = shlex.split(komut)[1:]
    if not dugum and "<ID>" in parca:
        i = parca.index("<ID>")
        bas = i - 1 if i and parca[i - 1] == "--dugum" else i
        del parca[bas : i + 1]
    return [dugum if p == "<ID>" else yol if p == "<yol>" else p for p in parca]


def _ilk(metin: str) -> str:
    for s in metin.splitlines():
        if s := " ".join(s.split()):
            return s if len(s) <= OZET else s[: OZET - 1] + "…"
    return ""


def _neden(cikti: str, hata: str, kod: int) -> str:
    satirlar = [s.strip() for s in hata.splitlines() if s.strip()]
    yh = [s[4:] for s in satirlar if s.startswith("yh: ")]
    if yh:
        return yh[-1]
    if satirlar:
        return satirlar[-1][:300]
    son = [s.strip() for s in cikti.splitlines() if s.strip()]
    return (son[-1][:300] if son else "") or f"çıkış kodu {kod}"


def _kos(calistir: Calistir, arg: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            kod = calistir(arg)
        except YhHata as e:
            print(f"yh: {e}", file=err)
            kod = 2
        except SystemExit as e:  # argparse
            kod = e.code if isinstance(e.code, int) else 2
    return kod, out.getvalue(), err.getvalue()


def adim_maddelerini_kapat(ayar: Ayar, yapilan: set[str]) -> list[str]:
    """Kurulumun `hat:: yarim` çocuklarından adımı biteni kanıtla kapatır (sırayla; bağımlılık açıksa orada durur).
    Kesinleşen derinlik profilinin dışındaki adımın maddesi iptal edilir (MOT-DVR-13a)."""
    from . import islem
    from .yarim import PROFILLER, SIRA

    dugum = kurulum(ayar)
    if not dugum:
        return []
    h = Harita.yukle(ayar)
    cocuk = {c.deger("asama"): c for c in h.madde(dugum).cocuklar if c.deger("hat") == "yarim"}
    yol = (ayar.durum_dizini / zincir.DOSYA).relative_to(ayar.kok).as_posix()
    kapanan: list[str] = []
    derinlik = str(zincir.oku(ayar).get("derinlik") or "tam")
    kesin = not _derinlik_acik(ayar)
    for kod, _, ad in SIRA:
        m = cocuk.get(kod.lower())
        disi = kod not in PROFILLER[derinlik]
        if m is None or (kod not in yapilan and not (disi and kesin)):
            continue
        if Harita.yukle(ayar).madde(m.id).kutu in BITMIS:
            continue
        if kod not in yapilan:
            islem.iptal(ayar, m.id, f"derinlik profili {derinlik}: adım koşulmaz")
            continue
        try:
            islem.bitti(ayar, m.id, f"dosya: {yol} · {KOMUT}: {ad} ({kod}) tamam")
        except YhHata:
            break  # önceki adım maddesi açık (ör. onay turu kişide): sıra korunur
        kapanan.append(m.kod)
    return kapanan


def yurut(ayar: Ayar, calistir: Calistir, derinlik: str = "") -> Sonuc:
    """Profilin adımlarını sırayla yürütür; ilk takılmada durur."""
    from .yarim import PROFILLER

    secim, sorulacak = _derinlik(ayar, derinlik)
    if sorulacak:
        _derinlik_sor(ayar, secim, sorulacak)
    s = _yurut(ayar, calistir, PROFILLER[secim])
    s.derinlik = secim
    return s


def _yurut(ayar: Ayar, calistir: Calistir, profil: tuple[str, ...]) -> Sonuc:
    from . import onaytur
    from .yarim import SIRA

    proje = str(ayar.kod_kok)  # `<yol>`: bakılan proje, harita deposu değil (EKO-CKR-16)
    zincir.tazele(ayar)
    yapilan = {k for k, a in zincir.oku(ayar)["adimlar"].items() if not a.get("bayat")}
    adimlar: list[Adim] = []
    for kod, komut, ad in SIRA:
        if kod not in profil:
            continue
        kayit = zincir.oku(ayar)["adimlar"].get(kod)
        if kod not in KAYITSIZ and kayit and not kayit.get("bayat"):
            adimlar.append(Adim(kod, ad, "atlandı", "kayıtlı" + (" · onay turunda" if kayit.get("onay") else "")))
            continue
        dugum = ""
        if "<ID>" in komut:
            dugum = kurulum(ayar)
            if not dugum and kod != AMAC:
                try:
                    from .yarim import kurulum_dugumu

                    dugum = kurulum_dugumu(ayar)
                except YhHata as e:
                    t = Adim(kod, ad, "takıldı", str(e))
                    adimlar.append(t)
                    return Sonuc(adimlar, t, "önceki adımı tamamla")
        arg = argv(komut, dugum, proje)
        rc, cikti, hata = _kos(calistir, arg)
        if rc != 0:
            t = Adim(kod, ad, "takıldı", _neden(cikti, hata, rc))
            adimlar.append(t)
            return Sonuc(adimlar, t, f"nedeni gider, sonra: {KOMUT}")
        if kod not in KAYITSIZ:
            k = zincir.oku(ayar)["adimlar"].get(kod)
            if not k or k.get("bayat"):
                t = Adim(kod, ad, "takıldı", f"zincir kaydı yazılmadı (yh {' '.join(arg)})")
                adimlar.append(t)
                return Sonuc(adimlar, t, "adımın komutunu elle çalıştırıp çıktısına bak")
        yapilan.add(kod)
        not_ = _ilk(cikti)
        if kod not in KAYITSIZ and (zincir.oku(ayar)["adimlar"].get(kod) or {}).get("onay"):
            not_ = "onay turuna ertelendi · " + not_
        adimlar.append(Adim(kod, ad, "tamam", not_))
        if kod == TUR and onaytur.bekleyenler(ayar):
            adimlar[-1].durum = "takıldı"
            adimlar[-1].not_ = f"kişi onayı bekliyor ({len(onaytur.bekleyenler(ayar))} konu) · {not_}"
            adim_maddelerini_kapat(ayar, yapilan)
            return Sonuc(adimlar, adimlar[-1], f"kişi `yh cevap` ile cevaplasın, sonra: {KOMUT}")
        adim_maddelerini_kapat(ayar, yapilan)
    return Sonuc(adimlar)


def metin(s: Sonuc, kart: str | None = None) -> str:
    from .yarim import PROFILLER, SIRA

    toplam = len(PROFILLER[s.derinlik])
    ek_ = "" if toplam == len(SIRA) else f" · derinlik {s.derinlik} ({toplam}/{len(SIRA)}; hepsi: {KOMUT} --derinlik tam)"
    st = [f"yarım hat --hepsi: {len(s.adimlar)}/{toplam} adım{ek_}"]
    for i, a in enumerate(s.adimlar, 1):
        ek = f" · {a.not_}" if a.not_ and a is not s.takilan else ""  # takılanın nedeni bir kez, sonda
        st.append(f"{i:2}. {a.ad} ({a.kod}): {a.durum}{ek}")
    if s.takilan is not None:
        st.append(f"takıldı: {s.takilan.ad} ({s.takilan.kod}): {s.takilan.not_}")
        if s.sonra:
            st.append(f"sonra: {s.sonra}")
    else:
        st.append(f"hat bitti: {'bütün' if toplam == len(SIRA) else 'profilin bütün'} adımları sırayla koştu")
    if kart:
        st.append(kart)
    return "\n".join(st)
