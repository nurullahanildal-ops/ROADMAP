"""Bilgi dosyaları: karar (K-NNNN), plan, rapor (TASARIM §8.3, §10). Yer ve ad ayardan gelir."""

from __future__ import annotations

import re
import subprocess
import zlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import adlandir, olay
from .ayar import Ayar
from .bicim import not_ayristir, not_yaz
from .harita import Harita
from .hata import YhHata
from .metin import kisa_ad

KAPSAMLAR = ("madde", "alan", "proje", "hepsi")


@dataclass
class Karar:
    id: str
    yol: Path
    soru: str
    cevap: str
    kapsam: str
    konu: str
    dugum: str
    kaynak: str
    tarih: str
    imza: str = ""  # ön cevapta (MOT-KOS-34c) cevap anındaki madde imzası; madde değişince cevap bayatlar


def klasor(ayar: Ayar, tur: str) -> Path:
    """Bilgi klasörü: `[bilgi] <tur>` ayarı (harita köküne göreli) ya da harita içinde varsayılan ad."""
    bilgi = ayar.ham.get("bilgi", {})
    varsayilan = {"karar": "kararlar", "plan": "planlar", "rapor": "raporlar", "fikir": "fikirler"}[tur]
    ad = bilgi.get(f"{tur}_klasoru")
    return (ayar.kok / str(ad)) if ad else ayar.harita / varsayilan


def sonraki_no(kok: Path, en: int) -> int:
    """`en`den büyük, bu makineye ayrılmış ilk K / S numarası (MOT-EKP-11). Ekip kipi kapalıysa `en + 1`.

    Dallara bakmak yetmez: iki makine birbirinin itilmemiş kaydını göremez. Bu yüzden `ana` tek numara alır; `uye` çift
    numaraların makine adından seçilen beşte birini (sonu 0, 2, 4, 6 ya da 8). İki üye aynı rakama düşerse
    `git config yh.numara <rakam>` ile ayrılır.
    """
    from . import ekip

    rol = ekip.makine_rolu(kok)
    if not rol:
        return en + 1
    adim, kalan = 2, 1
    if rol == "uye":
        elle = ekip._git(kok, "config", "--get", "yh.numara")[1]
        adim = 10
        kalan = int(elle) if elle in ("0", "2", "4", "6", "8") else 2 * (zlib.crc32(ekip.makine_adi(kok).encode()) % 5)
    return en + 1 + (kalan - en - 1) % adim


def _sonraki(kok: Path, klasor_yolu: Path, onek: str, ek_adlar: list[str] | None = None) -> str:
    adlar = [y.name for y in klasor_yolu.glob(f"{onek}-*.md")] if klasor_yolu.is_dir() else []
    en = 0
    for ad in adlar + (ek_adlar or []):
        m = re.match(rf"{onek}-(\d+)", ad)
        if m:
            en = max(en, int(m.group(1)))
    return f"{onek}-{sonraki_no(kok, en):04d}"


def _dal_dosyalari(kok: Path, klasor_yolu: Path) -> list[str]:
    """HEAD'e alınmamış `yh/*` ve uzak dallardaki klasör dosya adları (EKO-KSF-18: iki makine aynı K numarasını vermesin).

    Ağa çıkmaz: yalnız son `fetch` ile gelen refler. git yoksa, depo değilse ya da klasör depo dışındaysa boş.
    """
    if not klasor_yolu.is_relative_to(kok):
        return []
    yol = klasor_yolu.relative_to(kok).as_posix()

    def git(*argv: str) -> list[str]:
        try:
            r = subprocess.run(
                ["git", "-C", str(kok), "-c", "core.quotepath=false", *argv], capture_output=True, text=True,
                encoding="utf-8", errors="replace", check=False, timeout=30, stdin=subprocess.DEVNULL,
            )
        except (OSError, subprocess.TimeoutExpired):
            return []
        return r.stdout.splitlines()

    refler = git("for-each-ref", "--no-merged", "HEAD", "--format=%(refname)", "refs/heads", "refs/remotes")
    return [
        satir.rsplit("/", 1)[-1]
        for ref in refler
        if "/yh/" in ref or ref.startswith("refs/remotes/")
        for satir in git("ls-tree", "-r", "--name-only", ref, "--", yol)
    ]


def kararlar(ayar: Ayar) -> list[Karar]:
    d = klasor(ayar, "karar")
    sonuc: list[Karar] = []
    if not d.is_dir():
        return sonuc
    for y in sorted(d.glob("K-*.md")):
        n = not_ayristir(y)
        govde = n.satirlar[n.govde_basi :]

        def satir(ad: str, govde: list[str] = govde) -> str:
            for s in govde:
                if s.startswith(f"- {ad}:"):
                    return s.split(":", 1)[1].strip()
            return ""

        sonuc.append(
            Karar(
                id=n.on_str("id") or y.stem.split(" ", 1)[0],
                yol=y,
                soru=satir("Soru"),
                cevap=satir("Cevap"),
                kapsam=n.on_str("kapsam") or "madde",
                konu=n.on_str("konu"),
                dugum=n.on_str("dugum").lower(),
                kaynak=n.on_str("kaynak"),
                tarih=n.on_str("tarih"),
                imza=n.on_str("imza"),
            )
        )
    return sonuc


def karar_yaz(
    ayar: Ayar,
    soru: str,
    cevap: str,
    kapsam: str = "madde",
    dugum: str = "",
    konu: str = "",
    kaynak: str = "kisi",  # kisi | operator (otonom profil / kapsam) | vekil (MOT-BEY-12b) | kod
    secenekler: list[str] | None = None,
    gerekce: str = "",
    imza: str = "",
) -> Karar:
    if kapsam not in KAPSAMLAR:
        raise YhHata(f"kapsam {' | '.join(KAPSAMLAR)}")
    if not soru.strip() or not cevap.strip():
        raise YhHata("karar için soru ve cevap gerekli")
    from . import gizlilik

    adlar = gizlilik.oteki_adlar(ayar.kok, (ayar.ad, ayar.harita.name))  # MOT-BAS-156: öteki proje adı kasaya girmez
    soru, cevap, gerekce = (gizlilik.maskele(x, adlar) for x in (soru, cevap, gerekce))
    secenekler = [gizlilik.maskele(x, adlar) for x in secenekler or []]
    d = klasor(ayar, "karar")
    kid = _sonraki(ayar.kok, d, "K", _dal_dosyalari(ayar.kok, d))
    on = adlandir.ONAY_RE.match(soru.strip())
    ad = adlandir.karar_adi(kid, soru.strip(), adlandir.madde_basligi(ayar, on[1]) if on else "")
    yol = d / f"{_kimliksiz(ayar, ad)}.md"
    st = ["---", "tur: karar", f"id: {kid}", f"kapsam: {kapsam}", f"kaynak: {kaynak}", f"tarih: {date.today().isoformat()}"]
    if dugum:
        st.append(f"dugum: {dugum}")
    if konu:
        st.append(f"konu: {konu}")
    if imza:
        st.append(f"imza: {imza}")
    st += ["---", f"# {kid} {soru.strip()}", "", f"- Soru: {soru.strip()}", f"- Cevap: {cevap.strip()}"]
    if secenekler:
        st.append(f"- Seçenekler: {' | '.join(secenekler)}")
    if gerekce:
        st.append(f"- Gerekçe: {gerekce}")
    not_yaz(yol, st)
    olay.yaz(ayar.durum_dizini, "karar", karar=kid, id=dugum or None, kaynak=kaynak, kapsam=kapsam)
    beyin = ayar.baglayici("beyin")
    if kapsam == "hepsi" and beyin:
        hedef = beyin / "Kullanici" / f"yh-{ayar.kod or ayar.ad}-{kid}.md"
        if not hedef.exists():
            not_yaz(hedef, [f"# {ayar.ad} {kid}: {soru.strip()}", "", f"- Cevap: {cevap.strip()}", f"- Kaynak: {yol}"])
    return kararlar_bul(ayar, kid)


def ders_yaz(ayar: Ayar, baslik: str, belirti: str, sebep: str, cozum: str, yakala: str = "") -> Path:
    """Projenin kendi hafızasına ders yazar: not + `00_INDEX.md` satırı. BEYİN'e yazılmaz, yalnız okunur (K-0012)."""
    alanlar = {"başlık": baslik, "belirti": belirti, "sebep": sebep, "çözüm": cozum}
    for ad, v in alanlar.items():
        if not v.strip():
            raise YhHata(f"ders için {ad} gerekli")
    kok = ayar.baglayici("hafiza")
    if kok is None:
        raise YhHata('`.yolharitasi.toml` içinde [baglayicilar] hafiza = "yol-haritasi/hafiza" yok; ders yazılamaz')
    ad = kisa_ad(baslik, 60)
    if not ad:
        raise YhHata("ders başlığı dosya adı olamıyor")
    yol = kok / f"{ad}.md"
    if yol.exists():
        raise YhHata(f"ders zaten var: {yol} (üstüne yazılmaz)")
    from .hafiza import tahmin_satiri

    def tahmin(metin: str) -> list[str]:  # P12: yazılan ders çıkarımdır; kişi `yh hafiza onayla` ile kural yapar
        return [tahmin_satiri(s, "yh ders ekle") for s in metin.strip().splitlines() if s.strip()]

    st = [
        f"# {baslik.strip()}",
        "",
        f"- Tarih: {date.today().isoformat()}",
        "",
        "## Belirti",
        *tahmin(belirti),
        "",
        "## Sebep",
        *tahmin(sebep),
        "",
        "## Çözüm",
        *tahmin(cozum),
    ]
    if yakala.strip():
        st += ["", "## Nasıl yakalanır", *tahmin(yakala)]
    not_yaz(yol, st)
    indeks = kok / "00_INDEX.md"
    satir = f"- [[{ad}]] — {belirti.strip().splitlines()[0][:80]}"
    onceki = indeks.read_text(encoding="utf-8").rstrip("\n").splitlines() if indeks.is_file() else ["# Hafıza dersleri", ""]
    indeks_yaz(indeks, onceki + [satir])
    olay.yaz(ayar.durum_dizini, "ders", ders=ad)
    return yol


# Açılış bütçesi 25 KB (TASARIM §17, tests/test_acilis_butcesi_86): CLAUDE.md + SIMDI.md + bu dizin. Dizin her derste
# büyüyordu, küçülten yoktu; 2026-12-10'da bütçe ana dalda aşıldı, laptopun bütün ekip dalları birleşik hâlde kırıldı.
INDEKS_SINIR = 18 * 1024
ARSIV_NOTU = "Eski dersler `arsiv/00_INDEX.md`'de (açılışta okunmaz; notları bu klasörde)."


def indeks_yaz(indeks: Path, satirlar: list[str], sinir: int = INDEKS_SINIR) -> int:
    """Ders dizinini yazar. `sinir` baytı aşarsa en eski ders satırları `arsiv/00_INDEX.md` sonuna taşınır (alt klasör:
    `hafiza/*.md` okuyucularına ve açılışa görünmez, ders notu yerinde kalır). Döner: taşınan satır sayısı."""
    satirlar = [s for s in satirlar if s != ARSIV_NOTU]
    arsiv = indeks.parent / "arsiv" / "00_INDEX.md"
    ilk = next((i for i, s in enumerate(satirlar) if s.startswith("- [[")), None)

    def boyut(ss: list[str]) -> int:
        return len(("\n".join(ss) + "\n").encode("utf-8"))

    tasinan: list[str] = []
    # Boyut, arşiv notu yerine konmuş hâlde ölçülür (2026-12-11: notsuz ölçülüp not sonra eklenince dizin sınırı aştı).
    if ilk is not None and (arsiv.is_file() or boyut(satirlar) > sinir):
        bas = satirlar[:ilk]
        while bas and not bas[-1].strip():  # baştaki boş satırlar her yazımda birikmesin
            bas.pop()
        ust = [*bas, "", ARSIV_NOTU, ""]
        govde = satirlar[ilk:]
        while boyut(ust + govde) > sinir and sum(s.startswith("- [[") for s in govde) > 1:
            tasinan.append(govde.pop(next(i for i, s in enumerate(govde) if s.startswith("- [["))))
        if tasinan or arsiv.is_file():  # arşiv yoksa olmayan dosyayı gösteren not yazılmaz
            satirlar = ust + govde
    if tasinan:
        eski = arsiv.read_text(encoding="utf-8").rstrip("\n").splitlines() if arsiv.is_file() else []
        not_yaz(arsiv, (eski or ["# Arşivlenmiş dersler (açılışta okunmaz)", ""]) + tasinan)
    not_yaz(indeks, satirlar)
    return len(tasinan)


def kararlar_bul(ayar: Ayar, kid: str) -> Karar:
    for k in kararlar(ayar):
        if k.id == kid.upper():
            return k
    raise YhHata(f"karar yok: {kid}")


def _kimliksiz(ayar: Ayar, ad: str) -> str:
    """Dosya adından kişinin görünen adını at (MOT-HRT-42): ad içerikte serbest, dosya adında değil (bekçi testleri)."""
    from . import gizlilik

    for k in gizlilik.kamu_kimligi(ayar.kok):
        if re.fullmatch(r"[\w-]+", k):
            ad = re.sub(rf"(?<![\w-]){re.escape(k)}(?![\w-])", " ", ad, flags=re.I)
    return re.sub(r"\s+", " ", ad).strip()


def _ad_kalibi(ayar: Ayar, kimlik: str, kisa: str) -> str:
    kalip = str(ayar.ham.get("bilgi", {}).get("ad_kalibi", "{id}-{kisa}.md"))
    return kalip.format(id=kimlik, kisa=kisa)


def plan_ac(ayar: Ayar, kimlik: str) -> tuple[Path, bool]:
    """Maddenin plan notu: varsa yolu, yoksa açar (ön bilgide `dugum`)."""
    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    d = klasor(ayar, "plan")
    for y in d.glob(f"{m.kod}-*.md") if d.is_dir() else []:
        return y, False
    yol = d / _ad_kalibi(ayar, m.kod, kisa_ad(m.baslik, 40).replace(" ", "-").lower())
    not_yaz(
        yol,
        [
            "---",
            "tur: plan",
            f"dugum: {m.id}",
            f"tarih: {date.today().isoformat()}",
            "---",
            f"# {m.kod} {m.baslik}",
            "",
            f"- Madde: [[{m.alan.yol.stem}#^{m.blok or m.id}|{m.kod}]]",
            f"- Kabul: {m.deger('kabul') or '—'}",
            "",
            "## Uygulama planı",
            "",
            "## Riskler",
            "",
        ],
    )
    olay.yaz(ayar.durum_dizini, "plan", id=m.id, yol=str(yol.relative_to(ayar.kok)).replace("\\", "/"))
    return yol, True


def rapor_ac(ayar: Ayar, kimlik: str) -> Path:
    h = Harita.yukle(ayar)
    m = h.madde(kimlik)
    olaylar = [k for k in olay.oku(ayar.durum_dizini) if k.get("id") == m.id or k.get("id") in {c.id for c in m.cocuklar}]
    d = klasor(ayar, "rapor")
    yol = d / f"{m.kod}-rapor-{date.today().isoformat()}.md"
    st = [
        "---",
        "tur: rapor",
        f"dugum: {m.id}",
        f"tarih: {date.today().isoformat()}",
        "---",
        f"# Rapor: {m.kod} {m.baslik}",
        "",
        f"- Yer: {h.yol_adi(m)}",
        f"- Durum: [{h.etkin(m)}]",
        f"- Kanıt: {m.deger('kanit') or '—'}",
        "",
        "## Olaylar",
        "",
    ]
    st += [
        f"- {k.get('zaman', '')} {k.get('olay', '')} {k.get('id', '')} {k.get('kanit', '') or k.get('neden', '') or ''}".rstrip()
        for k in olaylar
    ] or ["- yok"]
    if m.cocuklar:
        st += ["", "## Alt maddeler", ""] + [
            f"- [{h.etkin(c)}] {c.kod} {c.baslik} · {c.deger('kanit') or ''}" for c in m.cocuklar
        ]
    not_yaz(yol, st)
    olay.yaz(ayar.durum_dizini, "rapor", id=m.id)
    return yol
