"""MOT-EKP-3: `yh kos` ekip kipinde (F-0067). Her makine GitHub klonundan bağımsız iş alır, birbirini engellemez.

Kip makineye özeldir: `git config yh.ekip ana|uye` (depoya girmez; `yh ekip kip`). Ayar yoksa koşu bit bit eskisi gibi.

- Her seçimde (3a): `git fetch`; ana dalda kapanmış maddelerin sahiplikleri bırakılır (`temizle`); seçim uzak
  sahiplikleri sayar (aynı madde, `sahiplik.cakisma` kuralı); seçilen madde `ekip.al` ile sahiplenilir, başka makine
  önce davrandıysa sonrakine geçilir.
- `uye` (laptop / başka geliştirici): madde `yh/<makine>/<id>` dalında yürür. Dal `origin/<ana>`'dan açılır; bu
  makinenin birleşmemiş önceki işi varsa onun üstüne açılır ve `origin/<ana>` içine birleştirilir (üretilen notlar
  MOT-EKP-2b sürücüsüyle çakışmaz).
- Kapanış (3b): `uye` işi commit'ler, dalı iter, `gh pr create` açar (gh yoksa elle PR yolu yazılır). Sahiplik PR
  birleşene dek kalır: madde ana dalda `[x]` görünce bir sonraki seçimde `temizle` bırakır (yoksa birleşmemiş madde
  öbür makinece yeniden seçilirdi). Dönen madde (`[ ]` / `[?]`) hemen bırakılır.
- `ana`: dal açmaz, ana dalda yürür; sahiplik kişi push edince `temizle` ile kalkar.
- `[git] saglayici = "gitea"` (EKO-GIT-5b): PR `gh` yerine Gitea REST v1 ile açılır ve `yh ekip al` açık PR listesini
  okur. PR kodu ve Gitea adres / token kuralı `saglayici.py`'dedir (EKO-GIT-12).
"""

from __future__ import annotations

import re
import subprocess
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from . import ekip
from .ayar import Ayar
from .hata import YhHata
from .saglayici import git_calistir as _git_calistir
from .saglayici import saglayici_oku, saglayici_olustur

ANAHTAR = "yh.ekip"
ROLLER = ("ana", "uye")
SECIM_DENEME = 5
AG_ZAMANI = 120


def _git(kok: Path, *argv: str, zaman: int = AG_ZAMANI, ortam: dict[str, str] | None = None) -> tuple[int, str, str]:
    return _git_calistir(kok, *argv, zaman=zaman, ek_ortam=ortam)


_MADDE_KONU = re.compile(r"^yh (?:ekip|gece|kos|elle)(?: al)?: ([A-Za-z]+-[A-Za-z]+-[0-9A-Za-z-]+)")


def birlesim_ortami(kok: Path, aralik: str, ana_yan: str, dal: str = "") -> dict[str, str]:
    """Not birleştirme sürücüsüne (`birlesim_surucu._tercih`) ana dalın hangi yan olduğu ve dalın kendi maddeleri
    (dal adı + aralıktaki `yh ekip|gece|kos|elle: KOD` commit'leri). 2026-12-10: iki makinenin aynı maddeye ayrı yazısı
    laptop dalını "elle çöz" diye kilitliyordu; artık dalın maddesinde dal, öbür birimde ana dal kazanır."""
    kodlar = {dal.rsplit("/", 1)[1].lower()} if dal.count("/") >= 2 else set()
    for konu in _git(kok, "log", "--format=%s", aralik, zaman=30)[1].splitlines():
        if m := _MADDE_KONU.match(konu):
            kodlar.add(m.group(1).lower())
    return {"YH_BIRLESIM_ANA": ana_yan, "YH_BIRLESIM_DAL_MADDE": ",".join(sorted(kodlar))}


def rol(kok: Path) -> str:
    """`ana` | `uye` | "" (kapalı)."""
    d = _git(kok, "config", "--get", ANAHTAR, zaman=20)[1].lower()
    return d if d in ROLLER else ""


def rol_yaz(kok: Path, yeni: str) -> str:
    if yeni in ("", "kapali", "kapalı"):
        _git(kok, "config", "--local", "--unset", ANAHTAR, zaman=20)
        return "ekip kipi kapalı: koşu eskisi gibi"
    if yeni not in ROLLER:
        raise YhHata(f"ekip kipi: ana | uye | kapali (verilen: {yeni})")
    if _git(kok, "remote", "get-url", ekip.uzak_adi(kok), zaman=20)[0] != 0:
        raise YhHata(f"ekip kipi için `{ekip.uzak_adi(kok)}` uzak deposu gerekir (git remote add {ekip.uzak_adi(kok)} <url>)")
    _git(kok, "config", "--local", ANAHTAR, yeni, zaman=20)
    from . import ayar as ayar_modulu
    from . import kurulum, uretilen

    a = ayar_modulu.yukle(kok)
    degisen = [".gitignore"] if kurulum._durum_yok_say(a) else []  # MOT-EKP-2a: eski kurulumda `_durum/` izlenmesin
    degisen += [d for d in uretilen.kur(a) if not d.startswith("git config")]  # MOT-EKP-2b: sürücü bu klonda da
    ne = "dal açmaz, ana dalda yürür" if yeni == "ana" else "her madde yh/<makine>/<id> dalında, kapanınca PR"
    ek = f" · commit'le: {', '.join(degisen)}" if degisen else ""
    if a.durum_dizini.is_relative_to(a.kok):
        durum = a.durum_dizini.relative_to(a.kok).as_posix()
        if _git(kok, "ls-files", "--", durum, zaman=20)[1]:
            ek += f" · `_durum/` hâlâ izleniyor: git rm -r --cached --quiet {durum}"
    return f"ekip kipi: {yeni} · makine {ekip.makine_adi(kok)} · {ne}{ek}"


def ana_dal(ayar: Ayar) -> str:
    from .birlestir import ana_dal as yerel

    return yerel(ayar) or "main"


def _uzak_ana(ayar: Ayar) -> str:
    return f"{ekip.uzak_adi(ayar.kok)}/{ana_dal(ayar)}"


def kapali_mi(ayar: Ayar, id_: str, ref: str = "") -> bool:
    """Madde `ref`te (öntanım `origin/<ana>`) `[x]` ya da `[-]` mi: harita notlarında `^id` satırı."""
    harita = ayar.harita.resolve().relative_to(ayar.kok.resolve()).as_posix()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", id_.lower()):
        return False
    desen = r"^[[:space:]]*- \[[xX-]\] .*\^" + id_.lower() + r"[[:space:]]*$"
    kod, cikti, _ = _git(ayar.kok, "grep", "-l", "-i", "-E", desen, ref or _uzak_ana(ayar), "--", harita, zaman=60)
    return kod == 0 and bool(cikti)


def temizle(ayar: Ayar, liste: list[ekip.Sahiplik]) -> tuple[list[ekip.Sahiplik], list[str]]:
    """Ana dalda kapanmış maddelerin sahiplikleri (hangi makinenin olursa olsun) bırakılır. Döner: kalanlar, notlar."""
    kalan, notlar = [], []
    for s in liste:
        if kapali_mi(ayar, s.id):
            try:
                ekip.birak(ayar.kok, s.id, zorla=True)
                notlar.append(f"ekip: {s.id.upper()} ana dalda kapanmış, sahipliği bırakıldı ({s.makine})")
                continue
            except YhHata as hata:
                notlar.append(f"ekip: {s.id.upper()} sahipliği bırakılamadı: {hata}"[:200])
        kalan.append(s)
    return kalan, notlar


def hazirla(ayar: Ayar) -> tuple[list[ekip.Sahiplik], str]:
    """Seçim öncesi: fetch + temizlik + uzak sahiplik listesi. Döner: (liste, DUR nedeni ya da "")."""
    kod, _, e = _git(ayar.kok, "fetch", "--quiet", "--prune", ekip.uzak_adi(ayar.kok))
    if kod != 0:
        return [], f"ekip: `git fetch {ekip.uzak_adi(ayar.kok)}` olmadı, sahiplik doğrulanamaz: {e[:160]}"
    try:
        liste = ekip.liste(ayar.kok)
    except YhHata as e2:
        return [], f"ekip: sahiplik listesi okunamadı: {e2}"[:200]
    from . import ekip_terk

    liste, _ = temizle(ayar, liste)
    return ekip_terk.isaretle(ayar, liste), ""


def dal_adi(ayar: Ayar, id_: str) -> str:
    return f"yh/{ekip.makine_adi(ayar.kok)}/{id_.lower()}"


def _temiz_mi(kok: Path) -> bool:
    return not _git(kok, "status", "--porcelain", "--untracked-files=normal", zaman=60)[1]


def kirli_yollar(kok: Path) -> list[str]:
    """Commit'lenmemiş dosyalar (değişen, silinen, izlenmeyen; yok sayılanlar hariç), kök-göreli."""
    degisen = _git(kok, "diff", "--name-only", "--no-renames", "-z", "HEAD", zaman=60)[1]
    yeni = _git(kok, "ls-files", "--others", "--exclude-standard", "-z", zaman=60)[1]
    return sorted({y for y in f"{degisen}\0{yeni}".split("\0") if y.strip()})


def yalniz_harita(ayar: Ayar, yollar: list[str]) -> bool:
    """Bütün yollar harita notu mu (`yol-haritasi/**.md`): hazırlığın sıralaması, üretilen notlar, kişinin notu.
    Bunlar işin dalına taşınır; kod değişikliği taşınmaz."""
    try:
        on = ayar.harita.resolve().relative_to(ayar.kok.resolve()).as_posix() + "/"
    except ValueError:
        return False
    return all(y.startswith(on) and y.endswith(".md") for y in yollar)


def _dal_maddesi(ayar: Ayar) -> str:
    """HEAD bu makinenin madde dalıysa (`yh/<makine>/<id>`) madde kimliği, değilse ""."""
    dal = _git(ayar.kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1]
    on = dal_adi(ayar, "")
    return dal[len(on):] if dal.startswith(on) else ""


def yarim_is(ayar: Ayar) -> bool:
    """Ağaçtaki değişiklik bu makinenin yarım işi mi: HEAD kendi madde dalı ve o madde `[/]` (zaman aşımı, kesilen
    sürücü; I-0021)."""
    from .harita import Harita

    m = Harita.yukle(ayar).maddeler.get(_dal_maddesi(ayar))
    return m is not None and m.kutu == "/"


def _yarimi_ayir(ayar: Ayar) -> str:
    """Dal değişecekken harita notu dışındaki yarım işi adlı stash'e alır, geri koymaz. Döner: not eki ya da ""."""
    yollar = [y for y in kirli_yollar(ayar.kok) if not yalniz_harita(ayar, [y])]
    if not yollar:
        return ""
    ad = f"yh yarim {_dal_maddesi(ayar)}"
    kod, _, e = _git(ayar.kok, "stash", "push", "--include-untracked", "--quiet", "-m", ad, "--",
                     *(f":(literal){y}" for y in yollar), zaman=60)
    if kod != 0:
        raise YhHata(f"ekip: yarım iş saklanamadı: {e[:200]}")
    return f"; yarım iş stash'te: {ad} (git stash list)"


def on_kosul(ayar: Ayar) -> str:
    """`uye` seçimden önce: çalışma ağacında harita notu dışında değişiklik olmamalı (dal değişecek; kendi `[/]`
    maddesinin dalındaki yarım iş sayılmaz), paralel yuva kapalı olmalı (ana kökte dal değişirken iş ağaçları
    birleşemez). Döner: DUR nedeni ya da ""."""
    if rol(ayar.kok) != "uye":
        return ""
    from .sahiplik import paralel_acik

    if paralel_acik(ayar):
        return "ekip: üye kipinde paralel yuva desteklenmez; tek ajanla koş (yh kos hiz 1)"
    if not yalniz_harita(ayar, kirli_yollar(ayar.kok)) and not yarim_is(ayar):
        return "ekip: çalışma ağacı temiz değil; önceki işi commit'le ya da geri al (dal açılamaz)"
    return ""


def _sakla(kok: Path, id_: str) -> bool:
    """Harita notu değişikliklerini dal değişimi için stash'e alır. Döner: saklandı mı."""
    if not kirli_yollar(kok):
        return False
    kod, _, e = _git(kok, "stash", "push", "--include-untracked", "--quiet", "-m", f"yh ekip {id_}", zaman=60)
    if kod != 0:
        raise YhHata(f"ekip: harita notu değişiklikleri saklanamadı: {e[:200]}")
    return True


def _geri_al(kok: Path) -> str:
    """Saklananı yeni dala geri koyar. Çakışırsa ağaç dalın hâline döner, değişiklik stash'te kalır (kayıp yok)."""
    kod, _, e = _git(kok, "stash", "pop", "--quiet", zaman=60)
    if kod == 0:
        return ""
    _git(kok, "reset", "--hard", "--quiet", zaman=60)
    return f"; harita notu değişiklikleri çakıştı, stash'te kaldı (git stash list): {e[:120]}"


def sahiplen(ayar: Ayar, id_: str, liste: list[ekip.Sahiplik]) -> str:
    """Maddeyi bu makineye yazar. Zaten bizimse zamanı tazeler. Başkası önce davrandıysa `ekip.SahipVar`."""
    biz = ekip.makine_adi(ayar.kok)
    dal = dal_adi(ayar, id_) if rol(ayar.kok) == "uye" else ana_dal(ayar)
    if any(s.id == id_.lower() and s.makine == biz for s in liste):
        return ekip.devral(ayar.kok, id_, dal).dal
    eski = next((s for s in liste if s.id == id_.lower() and s.terk == "madde"), None)
    yeni = ekip.yerine_gec(ayar.kok, eski, dal) if eski else ekip.al(ayar.kok, id_, dal)
    if terk := [f"{s.id} ({s.makine}, {s.terk})" for s in liste if s.terk]:
        from . import olay

        olay.yaz(ayar.durum_dizini, "ekip_terk", id=id_, devralindi=bool(eski), birakilan=terk[:10])
    return yeni.dal


def dal_ac(ayar: Ayar, id_: str) -> str:
    """`uye`: maddenin dalına geçer. Bu makinenin birleşmemiş işi varsa onun üstüne, yoksa `origin/<ana>`'dan.
    Döner: not satırı. Olmazsa `YhHata` (çalışma ağacı eski hâlinde kalır)."""
    kok, dal, uzak = ayar.kok, dal_adi(ayar, id_), _uzak_ana(ayar)
    if _git(kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1] == dal:
        return f"ekip: dal {dal} (sürüyor)"
    taban_ici = _git(kok, "merge-base", "--is-ancestor", "HEAD", uzak, zaman=30)[0] == 0
    taban = uzak if taban_ici else "HEAD"
    ayrilan = _yarimi_ayir(ayar)  # başka maddeye geçiliyor: yarım kod yeni dala taşınmaz
    sakli = _sakla(kok, id_)
    kod, _, e = _git(kok, "switch", "--quiet", "-C", dal, taban, zaman=60)
    if kod != 0:
        for _ in range(sakli + bool(ayrilan)):
            _git(kok, "stash", "pop", "--quiet", zaman=60)
        raise YhHata(f"ekip: {dal} dalı açılamadı: {e[:200]}")
    if taban_ici:
        return f"ekip: dal {dal} ← {uzak}" + (_geri_al(kok) if sakli else "") + ayrilan
    _birlestir(kok, uzak, sakli, "önceki işin üstüne")
    return f"ekip: dal {dal} ← önceki iş + {uzak}" + (_geri_al(kok) if sakli else "") + ayrilan


def _birlestir(kok: Path, uzak: str, sakli: bool, yer: str) -> None:
    """`uzak` HEAD'e birleşir. Çakışmada birleştirme geri alınır, saklanan geri konur, `YhHata` çakışan dosyaları söyler.
    Üye dalına ana dal birleşir: not çakışmasında ana dal kazanır, dalın kendi maddesinde dal (`birlesim_ortami`)."""
    dal = _git(kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1]
    ortam = birlesim_ortami(kok, f"{uzak}..HEAD", "onlar", dal)
    kod, c, e = _git(kok, "merge", "--quiet", "--no-edit", uzak, zaman=120, ortam=ortam)
    if kod == 0:
        return
    # Çakışan dosyalar stdout'a düşer; stderr çoğu kez boş (laptop 2026-12-06: "(çakışma): ; elle çöz").
    dosyalar = _git(kok, "-c", "core.quotepath=false", "diff", "--name-only", "--diff-filter=U", zaman=30)[1]
    _git(kok, "merge", "--abort", zaman=60)
    if sakli:
        _geri_al(kok)
    ayrinti = ", ".join(dosyalar.splitlines()[:5]) or e or c
    raise YhHata(f"ekip: {uzak} {yer} birleşmedi (çakışma): {ayrinti[:200]}; elle çöz")


def uye_esitle(ayar: Ayar) -> str:
    """Üye seçimi yerel haritayla yapar; ana makine bir maddeyi kapatıp itince sahiplik kalkar ama yerel harita bunu
    görmez, bitmiş iş yeniden seçilir (2026-12-07). `origin/<ana>` bu dala birleşir; harita notu değişiklikleri
    saklanıp geri konur. Döner: not ("" = zaten içeride). Çakışmada `YhHata`, ağaç eski hâlinde kalır."""
    kok, uzak = ayar.kok, _uzak_ana(ayar)
    if _git(kok, "merge-base", "--is-ancestor", uzak, "HEAD", zaman=30)[0] == 0:
        return ""
    sakli = _sakla(kok, "esitle")
    _birlestir(kok, uzak, sakli, "yerel dala")
    return f"ekip: {uzak} yerel dala birleşti" + (_geri_al(kok) if sakli else "")


def bosta_esitle(ayar: Ayar) -> bool:
    """Boşta bekleyen makine uzak ana dalı alır: eski haritayla beklerse çoktan cevaplanmış soruyu açık sanır, yeni işi
    görmez (laptop 2026-12-08, 11 commit geride boş durdu). `ana` da alır: başka oturum ana dala elle kapatıp itince
    ana sürücü eski haritayla "2 deneme kapanmadı" diye bekliyordu, ekip dalı alıp itmesi de reddediliyordu
    (masaüstü 2026-12-08). Kod değişikliği olan ağaca dokunulmaz. Döner: yeni commit geldi mi."""
    from . import engel_iz, olay

    r = rol(ayar.kok)
    if r not in ("uye", "ana"):
        return False
    kirli = kirli_yollar(ayar.kok)
    if not yalniz_harita(ayar, kirli):  # 2026-12-11: eskiden sessiz; makine eski haritayla bekliyordu
        engel_iz.yaz(ayar, "bosta_esitle", engel_iz.kirli_neden([y for y in kirli if not yalniz_harita(ayar, [y])]))
        return False
    engel_iz.sil(ayar, "bosta_esitle")
    try:
        if r == "ana":
            s, hata = _ana_bosta_al(ayar)
        else:
            kod, _, e = _git(ayar.kok, "fetch", "--quiet", ekip.uzak_adi(ayar.kok))
            s, hata = (uye_esitle(ayar), "") if kod == 0 else ("", f"fetch olmadı: {e}")
    except YhHata as e2:
        s, hata = "", str(e2)
    if s or hata:
        olay.yaz(ayar.durum_dizini, "ekip_bosta_esitle", sonuc=(s or hata)[:200])
    return bool(s)


def _ana_bosta_al(ayar: Ayar) -> tuple[str, str]:
    """`ana` `main`'de boşta: uzak ana dal ileride ise `ana_it` birleştirip iter. Döner: (not, hata); geride değilse
    ("", "")."""
    from . import engel_iz

    kok, ana = ayar.kok, ana_dal(ayar)
    bas = _git(kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1]
    if bas != ana:  # 2026-12-11: boşta başka dalda kalmış ana makine eskiden sessizce eşitlenmiyordu
        engel_iz.yaz(ayar, "ana_it", f"bu makine boşta {bas or '?'} dalında, {ana} değil: ana dal alınıp itilmiyor")
        return "", ""
    engel_iz.sil(ayar, "ana_it")
    kod, _, e = _git(kok, "fetch", "--quiet", ekip.uzak_adi(ayar.kok), ana)
    if kod != 0:
        return "", f"fetch olmadı: {e}"
    if _git(kok, "merge-base", "--is-ancestor", f"{ekip.uzak_adi(ayar.kok)}/{ana}", "HEAD", zaman=30)[0] == 0:
        return "", ""
    kirli = kirli_yollar(kok)
    if kirli:  # yalnız harita notu (`bosta_esitle` baktı): uzak aynı notu değiştirdiyse merge yerel değişikliği reddeder
        _git(kok, "add", "-A", "--", *kirli, zaman=60)
        _git(kok, "commit", "--quiet", "-m", "yh: harita notları (boşta eşitleme öncesi)", zaman=120)
    once = _git(kok, "rev-parse", "HEAD", zaman=20)[1]
    s = ana_it(ayar)
    if _git(kok, "rev-parse", "HEAD", zaman=20)[1] == once:
        return "", s or "ana dal birleşmedi"
    return s, ""


# Bu önekli commit'ler testten geçerek gelir (işçi kapanışı, ekip dalı sınaması); gerisi elle sayılır (S-0165).
SINANMIS_ONEK = ("yh gece:", "yh kos", "yh ekip")


def elle_yollar(ayar: Ayar) -> list[str]:
    """Ana dalda itilmeyi bekleyen elle commit'lerin harita dışı yolları."""
    aralik = f"{ekip.uzak_adi(ayar.kok)}/{ana_dal(ayar)}..HEAD"
    _, out, _ = _git(ayar.kok, "-c", "core.quotepath=false", "log", "--first-parent", "--no-merges", "--no-renames",
                     "--name-only", "--format=%x01%s", aralik, zaman=60)
    yollar: set[str] = set()
    for blok in out.split("\x01"):
        konu, *dosyalar = blok.strip().splitlines() or [""]
        if not konu.startswith(SINANMIS_ONEK):
            yollar |= {y for y in dosyalar if y and not yalniz_harita(ayar, [y])}
    return sorted(yollar)


def elle_kapi(ayar: Ayar, calistir: Callable[[str, Path], tuple[int, str]] | None = None) -> str:
    """Ana dal itilmeden önce: bekleyen elle commit kod / ayar değiştirdiyse HEAD geçici iş ağacında sınanır (kip
    `[ekip] sina`). Döner: "" = itilebilir; yoksa itmeme nedeni. Aynı uç commit en çok `OTO_AL_DENEME` kez sınanır."""
    from . import olay, yuva
    from .kos import _test_komutu, tam_takim_ozeti

    komut = _test_komutu(ayar)
    if not komut or ("discover -s tests" in komut and not (ayar.kok / "tests").is_dir()):
        return ""  # sınanacak test yok (öntanım komut, `tests/` yok): kapı itmeyi kilitlemez
    yollar = elle_yollar(ayar)
    if not yollar:
        return ""
    uc = _git(ayar.kok, "rev-parse", "HEAD", zaman=20)[1]
    redler = [k for k in olay.oku(ayar.durum_dizini) if k.get("olay") == "ekip_elle_red" and k.get("uc") == uc]
    if len(redler) >= OTO_AL_DENEME:
        return str(redler[-1].get("neden", "ekip: elle commit test KIRIK, itilmedi"))
    with yuva.asama(ayar, "elle commit sınanıyor"), _gecici_agac(ayar, "HEAD") as agac:
        if sina_kipi(ayar) == "etkilenen":
            komut = etkilenen_komut(ayar, agac, komut, yollar) or komut
        kod, cikti = (calistir or _komut_calistir)(komut, agac)
    oz = tam_takim_ozeti(cikti)
    if kod == 0 and (oz["test"] or not re.search(r"^Ran 0 tests|no tests ran", cikti, re.M)):
        return ""
    dusen = f" · düşen: {', '.join(oz['dusen'][:5])}" if oz.get("dusen") else ""
    neden = f"ekip: elle commit test KIRIK ({uc[:8]}), itilmedi{dusen}"
    gunluk = _kirik_yaz(ayar, "elle-commit", neden, hata_bloklari(cikti))
    neden += f" · ayrıntı: {gunluk}" if gunluk else ""
    olay.yaz(ayar.durum_dizini, "ekip_elle_red", uc=uc, neden=neden[:300])
    return neden


def ana_it(ayar: Ayar, calistir: Callable[[str, Path], tuple[int, str]] | None = None) -> str:
    """`ana` `main`'deyse: uzaktaki ana dal birleştirilir (üretilen notlar sürücüyle), sonra itilir (zorlamasız,
    K-0322). Döner: not; rol / dal uymazsa "". Çakışmada birleştirme geri alınır, itme yapılmaz. Sınanmamış elle commit
    test kapısından geçmezse de itilmez (`elle_kapi`)."""
    if rol(ayar.kok) != "ana":
        return ""
    kok, ana = ayar.kok, ana_dal(ayar)
    if _git(kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1] != ana:
        return ""
    kod, _, e = _git(kok, "fetch", "--quiet", ekip.uzak_adi(ayar.kok), ana)
    if kod != 0:
        return f"ekip: fetch olmadı, itilmedi: {e[:160]}"
    uzak = f"{ekip.uzak_adi(ayar.kok)}/{ana}"
    if _git(kok, "merge-base", "--is-ancestor", uzak, "HEAD", zaman=30)[0] != 0:
        kod, c, e = _git(kok, "merge", "--quiet", "--no-edit", uzak, zaman=120)
        if kod != 0:
            dosyalar = _git(kok, "-c", "core.quotepath=false", "diff", "--name-only", "--diff-filter=U", zaman=30)[1]
            _git(kok, "merge", "--abort", zaman=60)
            ayrinti = ", ".join(dosyalar.splitlines()[:5]) or e or c
            return f"ekip: {uzak} birleşmedi (çakışma), itilmedi: {ayrinti[:160]}"
    if neden := elle_kapi(ayar, calistir):
        return neden
    kod, _, e = _git(kok, "push", "--quiet", ekip.uzak_adi(ayar.kok), f"{ana}:{ana}")
    if kod != 0:
        return f"ekip: {ana} itilemedi: {e[:160]}"
    ayna = ekip.ayna_it(kok, f"{ana}:{ana}")  # merkez GitHub ise Gitea da güncel kalsın (olmazsa koşu aksamaz)
    return f"ekip: {ana} itildi" + (f" · {ayna}" if ayna else "")


def _pr_ac(ayar: Ayar, dal: str, baslik: str, govde: str) -> str:
    saglayici = saglayici_olustur(saglayici_oku(ayar.kok))
    return saglayici.pr_ac(ayar.kok, ekip.uzak_adi(ayar.kok), ana_dal(ayar), dal, baslik, govde)


def kapat(ayar: Ayar, id_: str, kod: str, baslik: str, kutu: str) -> list[str]:
    """Kayıttan sonra (3b). `kutu` maddenin son hâli. Döner: kişiye gösterilecek satırlar."""
    r = rol(ayar.kok)
    if not r:
        return []
    if kutu in (" ", "?"):  # döndü: başka makine alabilsin
        try:
            ekip.birak(ayar.kok, id_)
            return [f"ekip: {kod} döndü, sahiplik bırakıldı"]
        except YhHata as hata:
            return [f"ekip: {kod} sahipliği bırakılamadı: {hata}"[:200]]
    if kutu not in ("x", "-"):
        return []
    if r == "ana":
        return [f"ekip: {kod} kapandı; commit'ten sonra main itilir, sahiplik sonraki seçimde kalkar"]
    dal = dal_adi(ayar, id_)
    if _git(ayar.kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1] != dal:
        return [f"ekip: {kod} kapandı ama {dal} dalında değiliz; commit / PR yapılmadı"]
    satirlar = []
    _git(ayar.kok, "add", "-A", zaman=60)
    if _git(ayar.kok, "diff", "--cached", "--quiet", zaman=60)[0] != 0:
        k, _, e = _git(ayar.kok, "commit", "--quiet", "-m", f"yh ekip: {kod} {baslik}", zaman=120)
        if k != 0:
            return [f"ekip: {kod} commit olmadı: {e[:200]}"]
        satirlar.append(f"ekip: {kod} commit'lendi ({dal})")
    k, _, e = _git(ayar.kok, "push", "--quiet", "-u", ekip.uzak_adi(ayar.kok), f"{dal}:{dal}")
    if k != 0:
        return [*satirlar, f"ekip: {dal} itilemedi: {e[:200]}; sonra: git push -u {ekip.uzak_adi(ayar.kok)} {dal}"]
    satirlar.append(f"ekip: {dal} itildi")
    if ayna := ekip.ayna_it(ayar.kok, f"{dal}:{dal}"):
        satirlar.append(f"ekip: {ayna}")
    govde = f"yh ekip kipi: {kod} {baslik}\n\nMakine: {ekip.makine_adi(ayar.kok)}. Ana makinede `yh ekip al` sınar."
    satirlar.append("ekip: " + _pr_ac(ayar, dal, f"{kod} {baslik}", govde))
    return satirlar


# --- MOT-EKP-4a: ana makinede `yh ekip al`: açık ekip dalları, sınama, kişi onayıyla birleştirme ---------------------
SINA_ZAMANI = 1800


@dataclass
class EkipDali:
    dal: str  # uzak dal adı, ör. yh/laptop/mot-ekp-3a
    commit: int  # ana dalda olmayan commit sayısı
    son: str  # son commit iletisi
    cakisma: list[str]  # sürücülerle birleşmede çakışan dosyalar (boş = temiz)
    pr: str = ""  # yalnız PR listesi okuyan sağlayıcı (gitea): PR adresi, "yok" ya da okunamama nedeni


def _bekleyen_dallar(ayar: Ayar) -> list[str]:
    """Ana dala girmemiş ekip dalları (fetch ve çakışma sınaması yok; koruma sebebi için ucuz bakış)."""
    ana = ana_dal(ayar)
    _, cikti, _ = _git(ayar.kok, "for-each-ref", "--format=%(refname:short)", f"refs/remotes/{ekip.uzak_adi(ayar.kok)}/yh/*/*")
    sonuc = []
    for ref in cikti.splitlines():
        sayi = _git(ayar.kok, "rev-list", "--count", f"{ana}..{ref}", zaman=30)[1]
        if sayi.isdigit() and int(sayi) > 0:
            sonuc.append(ref.split("/", 1)[1])
    return sonuc


def dallar(ayar: Ayar, getir: bool = True) -> list[EkipDali]:
    """`origin/yh/*/*` dallarından ana dala henüz girmemiş olanlar."""
    if getir:
        kod, _, e = _git(ayar.kok, "fetch", "--quiet", "--prune", ekip.uzak_adi(ayar.kok))
        if kod != 0:
            raise YhHata(f"ekip al: `git fetch {ekip.uzak_adi(ayar.kok)}` olmadı: {e[:160]}")
    ana = ana_dal(ayar)
    _, cikti, _ = _git(ayar.kok, "for-each-ref", "--format=%(refname:short)", f"refs/remotes/{ekip.uzak_adi(ayar.kok)}/yh/*/*")
    sonuc = []
    for ref in cikti.splitlines():
        sayi = _git(ayar.kok, "rev-list", "--count", f"{ana}..{ref}", zaman=30)[1]
        if not sayi.isdigit() or int(sayi) == 0:
            continue
        son = _git(ayar.kok, "log", "-1", "--format=%s", ref, zaman=30)[1]
        ortam = birlesim_ortami(ayar.kok, f"{ana}..{ref}", "biz", ref.split("/", 1)[1])
        kod, agac, _ = _git(ayar.kok, "merge-tree", "--write-tree", "--name-only", "--no-messages", ana, ref, zaman=60,
                            ortam=ortam)
        cakisma = agac.splitlines()[1:] if kod == 1 else ([] if kod == 0 else ["(sınanamadı)"])
        sonuc.append(EkipDali(ref.split("/", 1)[1], int(sayi), son, cakisma))
    if sonuc:
        _pr_ekle(ayar, sonuc)
    return sonuc


def _pr_ekle(ayar: Ayar, liste: list[EkipDali]) -> None:
    """Sağlayıcının açık PR listesi dallara işlenir. Liste okunamazsa dallar yine gösterilir."""
    try:
        prler = saglayici_olustur(saglayici_oku(ayar.kok)).acik_prler(ayar.kok, ekip.uzak_adi(ayar.kok), ana_dal(ayar))
    except YhHata as hata:
        for d in liste:
            d.pr = f"okunamadı ({str(hata)[:100]})"
        return
    if prler is None:
        return
    for d in liste:
        d.pr = prler.get(d.dal, "yok")


def dallar_metni(liste: list[EkipDali]) -> str:
    if not liste:
        return "ekip al: birleşmeyi bekleyen ekip dalı yok"
    satirlar = [f"ekip al: {len(liste)} dal bekliyor"]
    for d in liste:
        durum = "temiz" if not d.cakisma else "ÇAKIŞMA: " + ", ".join(d.cakisma[:5])
        satirlar.append(f"- {d.dal} · {d.commit} commit · {d.son[:80]} · {durum}" + (f" · PR {d.pr}" if d.pr else ""))
    satirlar.append("Sına: yh ekip al sina <dal> · birleştir (kişi onayıyla): yh ekip al birlestir <dal>")
    return "\n".join(satirlar)


def _bul(ayar: Ayar, dal: str) -> EkipDali:
    for d in dallar(ayar):
        if d.dal == dal:
            return d
    raise YhHata(f"ekip al: {dal} bekleyen ekip dalları arasında yok (yh ekip al)")


BLOK_SATIR = 40  # düşen test başına saklanan en çok satır (MOT-KOS-134)
OLAY_BLOK = 10  # `ekip_oto_al_red` olayına giren en çok blok (günlük dosyasında hepsi)
SINA_GUNLUK = "ekip_al_kirik"  # durum dizininde klasör: dal başına son KIRIK sınamanın hata blokları
_BLOK_BASI = re.compile(r"^(?:FAIL|ERROR): ")
_BLOK_SONU = re.compile(r"^(?:={70}$|Ran \d+ tests? in |FAILED \(|OK(?: \(|$))")


def _kisalt(satirlar: list[str]) -> str:
    """Başlık ve asıl hata (son satırlar) kalır, ortası atılır."""
    if len(satirlar) > BLOK_SATIR:
        bas = 8
        son = BLOK_SATIR - bas - 1
        satirlar = [*satirlar[:bas], f"… ({len(satirlar) - bas - son} satır atlandı)", *satirlar[-son:]]
    return "\n".join(satirlar)


def hata_bloklari(cikti: str) -> list[str]:
    """MOT-KOS-134: test çıktısındaki her FAIL / ERROR bloğu, en çok `BLOK_SATIR` satır. Blok yoksa (çökme, zaman aşımı,
    unittest dışı araç) çıktının sonu tek blok."""
    bloklar: list[list[str]] = []
    acik: list[str] | None = None
    for s in cikti.splitlines():
        if _BLOK_BASI.match(s):
            acik = [s]
            bloklar.append(acik)
        elif _BLOK_SONU.match(s):
            acik = None
        elif acik is not None:
            acik.append(s)
    for b in bloklar:
        while len(b) > 1 and (not b[-1].strip() or set(b[-1]) == {"-"}):
            b.pop()
    if not bloklar and cikti.strip():
        bloklar = [cikti.strip().splitlines()[-BLOK_SATIR:]]
    return [_kisalt(b) for b in bloklar]


def _kirik_yaz(ayar: Ayar, dal: str, baslik: str, bloklar: list[str]) -> str:
    """Hata blokları `_durum/ekip_al_kirik/<dal>.log`a yazılır. Döner: dosya adı (yazılamazsa "")."""
    yol = ayar.durum_dizini / SINA_GUNLUK / (re.sub(r"[^\w.-]+", "-", dal) + ".log")
    try:
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text("\n\n".join([baslik, *bloklar]) + "\n", encoding="utf-8", newline="\n")
    except OSError:
        return ""
    return f"{SINA_GUNLUK}/{yol.name}"


@contextmanager
def _gecici_agac(ayar: Ayar, ref: str) -> Iterator[Path]:
    """`ref` ucunda geçici iş ağacı; çıkışta silinir. Geçici dalda açılır: dalsız (detached) HEAD'den klon alan testler
    `git pull`da yanıltıcı düşer."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="yh-ekip-al-", ignore_cleanup_errors=True) as gecici:
        agac = Path(gecici) / "agac"
        dal = f"yh-sina/{uuid.uuid4().hex[:12]}"
        kod, _, e = _git(ayar.kok, "worktree", "add", "--quiet", "-b", dal, str(agac), ref, zaman=300)
        if kod != 0:
            raise YhHata(f"ekip al: geçici iş ağacı açılamadı: {e[:200]}")
        try:
            yield agac
        finally:
            _git(ayar.kok, "worktree", "remove", "--force", str(agac), zaman=120)
            _git(ayar.kok, "branch", "--quiet", "-D", dal, zaman=30)


def sina(
    ayar: Ayar,
    dal: str,
    calistir: Callable[[str, Path], tuple[int, str]] | None = None,
    kirik: dict[str, object] | None = None,
) -> str:
    """Dal ana dala birleşmiş hâliyle geçici iş ağacında test edilir; ana kök değişmez. KIRIK sonuçta düşen testlerin hata
    blokları günlük dosyasına yazılır; `kirik` verilirse `hatalar` ve `gunluk` ona da konur (olay için)."""
    from .kos import _test_komutu, tam_takim_ozeti

    d = _bul(ayar, dal)
    if d.cakisma:
        return f"ekip al: {dal} çakışıyor ({', '.join(d.cakisma[:5])}); önce laptopta {ana_dal(ayar)} ile birleştirilmeli"
    komut = _test_komutu(ayar)
    if not komut:
        return f"ekip al: {dal} temiz birleşir; `[tarif] test` yok, test koşulmadı"
    with _gecici_agac(ayar, ana_dal(ayar)) as agac:
        ref = f"{ekip.uzak_adi(ayar.kok)}/{dal}"
        ortam = birlesim_ortami(agac, f"HEAD..{ref}", "biz", dal)
        kod, _, e = _git(agac, "merge", "--quiet", "--no-edit", ref, zaman=300, ortam=ortam)
        if kod != 0:
            return f"ekip al: {dal} geçici ağaçta birleşmedi: {e[:200]}"
        ek = ""
        if sina_kipi(ayar) == "etkilenen":
            secili = etkilenen_komut(ayar, agac, komut)
            if secili is None:  # sıfır test geçti sayılmaz (S-0161): tam takıma düşülür
                ek = " · bağlı test yok, tam takım koştu"
            elif secili == komut:
                ek = " · seçim komut satırına sığmadı, tam takım koştu"
            else:
                komut = secili
        kod, cikti = (calistir or _komut_calistir)(komut, agac)
    oz = tam_takim_ozeti(cikti)
    if kod == 0 and not oz["test"] and re.search(r"^Ran 0 tests|no tests ran", cikti, re.M):
        return f"ekip al: {dal} temiz birleşir; 0 test koştu, test koşulmadı{ek}"
    if kod != 0 and anada_da_duser(ayar, komut, oz, calistir):
        # 2026-12-10: ana dalda zaten düşen bekçi testi her laptop dalını KIRIK saydırdı, hiçbiri birleşmedi
        ek += f" · düşen test ana dalda da düşüyor (dalın suçu değil): {', '.join(oz['dusen'][:5])}"
        kod = 0
    sonuc = "geçti" if kod == 0 else "KIRIK"
    dusen = f" · düşen: {', '.join(oz['dusen'][:5])}" if oz.get("dusen") else ""
    metin = f"ekip al: {dal} birleşik hâlde test {sonuc} · {oz['test']} test, {oz['basarisiz']} başarısız{dusen}{ek}"
    if kod != 0:
        bloklar = hata_bloklari(cikti)
        gunluk = _kirik_yaz(ayar, dal, metin, bloklar)
        if kirik is not None:
            kirik.update(hatalar=bloklar[:OLAY_BLOK], gunluk=gunluk)
        metin += f" · ayrıntı: {gunluk}" if gunluk else ""
    return metin


def anada_da_duser(
    ayar: Ayar,
    komut: str,
    oz: dict[str, object],
    calistir: Callable[[str, Path], tuple[int, str]] | None = None,
) -> bool:
    """Birleşik ağaçta düşen testlerin hepsi ana dalın kendisinde de düşüyor mu? Yalnız o testler (unittest kimliğiyle)
    ana dalın geçici ağacında koşar; birkaç saniye. Düşen adların tamamı bilinmiyorsa (sayı > ad) ya da komut unittest
    değilse False: dal KIRIK kalır."""
    from .kos import _unittest_bicimi, tam_takim_ozeti

    ham = oz.get("dusen")
    adlar = [str(a) for a in ham] if isinstance(ham, list) else []
    basarisiz = oz.get("basarisiz")
    u = _unittest_bicimi(komut)
    if not adlar or not u or not isinstance(basarisiz, int) or basarisiz != len(adlar):
        return False
    kimlik = [m.group(1) for a in adlar if (m := re.search(r"\(([\w.]+)\)", a))]
    if len(kimlik) != len(adlar):
        return False
    with _gecici_agac(ayar, ana_dal(ayar)) as agac:
        kod, cikti = (calistir or _komut_calistir)(f"{u[0]} {' '.join(kimlik)}", agac)
    ana = tam_takim_ozeti(cikti)
    return kod != 0 and set(ana["dusen"]) >= set(adlar)


SINA_KIPLERI = ("tam", "etkilenen")


def sina_kipi(ayar: Ayar) -> str:
    """`[ekip] sina`: dal sınamasında koşan testler. `tam` (öntanım): bütün takım. `etkilenen`: yalnız dalın değiştirdiği
    dosyalara bağlı test modülleri (kişi isteği 2026-12-09: "gereksiz tam test koşma"); bağlı test yoksa bütün takım."""
    v = str(ayar.ham.get("ekip", {}).get("sina", "tam")).strip().lower()
    return v if v in SINA_KIPLERI else "tam"


def etkilenen_komut(ayar: Ayar, agac: Path, komut: str, yollar: list[str] | None = None) -> str | None:
    """Birleşik geçici ağaçta dalın değiştirdiği yollara bağlı testleri koşan komut; bağlı test yoksa None. Dalın getirdiği
    yeni test dosyası (ana kökte henüz yok) doğrudan seçilir. Bağlı test varsa `her_zaman` bekçileri de eklenir."""
    from .kos import etkilenen_testler, secili_komut

    if yollar is None:
        _, degisen, _ = _git(agac, "diff", "--name-only", "--no-renames", f"{ana_dal(ayar)}...HEAD", zaman=60)
        yollar = [y.strip() for y in degisen.splitlines() if y.strip()]
    testler = set(etkilenen_testler(ayar, yollar, komut))
    testler |= {y for y in yollar if re.fullmatch(r"tests/test_[^/]*\.py", y) and (agac / y).is_file()}
    if testler:  # boş seçim bekçilerle dolmaz: tam takıma düşer (S-0161)
        testler |= {y for y in her_zaman(ayar) if (agac / y).is_file()}
    secili = secili_komut(ayar, sorted(testler), komut)
    if secili is not None and len(secili) > KOMUT_SINIRI:
        # 2026-12-10: yüzlerce modüllük seçim cmd.exe'de "The command line is too long." verdi, 0 test KIRIK sayıldı;
        # laptop dalları hiç alınmadı, iki makinenin koşusu durdu. Sığmayan seçim tam takımdır (zaten çoğu takım).
        return komut
    return secili


KOMUT_SINIRI = 7000  # cmd.exe komut satırı sınırı 8191; ortam ve kabuk payı için altında kalınır


def her_zaman(ayar: Ayar) -> list[str]:
    """`[ekip] her_zaman`: etkilenen kipinde her dalda koşan test dosyaları (köke göreli). Bütün depoyu tarayan bekçi
    testi değişen dosyayı import etmez, bağdan seçilemez (S-0163)."""
    v = ayar.ham.get("ekip", {}).get("her_zaman", [])
    return [str(y).strip().replace("\\", "/") for y in v] if isinstance(v, list) else []


def _komut_calistir(komut: str, dizin: Path) -> tuple[int, str]:
    import os

    ortam = {**os.environ, "PYTHONPATH": str(dizin / "motor"), "PYTHONIOENCODING": "utf-8", "YH_TARAYICI": "0"}
    try:
        r = subprocess.run(
            komut, cwd=dizin, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
            stdin=subprocess.DEVNULL, timeout=SINA_ZAMANI, env=ortam, check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, f"zaman aşımı ({SINA_ZAMANI} sn)"
    return r.returncode, r.stdout + r.stderr


def _birlestirme_eylemi(ayar: Ayar, dal: str, ana: str) -> None:
    """P29: birleştirme eylem kaydına tersiz yazılır; `yh geri-al` yalnız `git revert -m 1` önerir, koşmaz."""
    from . import eylem, olay

    sha = _git(ayar.kok, "rev-parse", "--short", "HEAD", zaman=20)[1].strip()
    try:
        eylem.kaydet(ayar, eylem.BIRLESTIRME, {"dal": dal, "ana": ana, "sha": sha, "oneri": f"git revert -m 1 {sha}"})
    except (YhHata, OSError) as e:
        olay.yaz(ayar.durum_dizini, "eylem_kayit_hata", neden=str(e)[:200])


def birlestir(ayar: Ayar, dal: str) -> str:
    """Kişi onayıyla (komutu kişi verir): ana dalda `merge --no-ff`, üretilen notlar yeniden yazılır ve commit'lenir.
    Push kişiye kalır (`yh push`)."""
    from . import gorunum

    ana = ana_dal(ayar)
    if _git(ayar.kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1] != ana:
        raise YhHata(f"ekip al: önce {ana} dalına geç")
    if not _temiz_mi(ayar.kok):
        raise YhHata("ekip al: çalışma ağacı temiz değil; önce commit'le")
    d = _bul(ayar, dal)
    if d.cakisma:
        raise YhHata(f"ekip al: {dal} çakışıyor ({', '.join(d.cakisma[:5])}); birleştirilmedi")
    ref = f"{ekip.uzak_adi(ayar.kok)}/{dal}"
    ortam = birlesim_ortami(ayar.kok, f"HEAD..{ref}", "biz", dal)
    kod, _, e = _git(ayar.kok, "merge", "--quiet", "--no-ff", "-m", f"yh ekip al: {dal}", ref, zaman=300, ortam=ortam)
    if kod != 0:
        _git(ayar.kok, "merge", "--abort", zaman=60)
        raise YhHata(f"ekip al: {dal} birleşmedi, geri alındı: {e[:200]}")
    _birlestirme_eylemi(ayar, dal, ana)
    gorunum.uret(ayar)
    _git(ayar.kok, "add", "-A", "--", ayar.harita.relative_to(ayar.kok).as_posix(), zaman=60)
    ek = ""
    if _git(ayar.kok, "diff", "--cached", "--quiet", zaman=30)[0] != 0:
        _git(ayar.kok, "commit", "--quiet", "-m", "yh: harita notları (ekip al)", zaman=120)
        ek = " · üretilen notlar yenilendi"
    return f"ekip al: {dal} → {ana} birleşti ({d.commit} commit){ek} · push: yh push uygula (sahiplik push sonrası kalkar)"


OTO_AL_DENEME = 2
_ARAC_HATASI = " 0 test, 0 başarısız"  # hiç test koşmadan KIRIK: araç / kabuk hatası, dalın suçu değil


def _son_motor_degisimi(olaylar: list[dict[str, object]]) -> str:
    """Sürücünün "motor kodu değişti" diye son çıktığı zaman (ISO); yoksa ""."""
    return max(
        (
            str(k.get("zaman") or "")
            for k in olaylar
            if k.get("olay") == "kos_sur_bitti" and str(k.get("neden") or "").startswith("motor kodu değişti")
        ),
        default="",
    )


def _eski_arac_hatasi(red: dict[str, object], son_motor: str) -> bool:
    """Motor kodu değişmeden önce yazılmış 0 testlik KIRIK redi sayılmaz. 2026-12-10: "The command line is too long."
    iki laptop dalını iki kez reddetti; motor düzelince de aynı uç bir daha sınanmadı, iki makinenin koşusu bekler kaldı."""
    return _ARAC_HATASI in str(red.get("neden") or "") and str(red.get("zaman") or "") <= son_motor


def oto_al_acik(ayar: Ayar) -> bool:
    """`[ekip] oto_al = true` (kişi isteği 2026-12-06): ana makinenin gece koşusu bekleme turlarında ekip dallarını alır."""
    return bool(ayar.ham.get("ekip", {}).get("oto_al")) and rol(ayar.kok) == "ana"


def oto_al(
    ayar: Ayar,
    calistir: Callable[[str, Path], tuple[int, str]] | None = None,
    en_cok: int = 0,
    dur: Callable[[], bool] | None = None,
) -> list[str]:
    """Ana makine gece koşusunda öbür makineyi beklerken: bekleyen ekip dalları sınanır, geçen birleştirilir ve ana dal
    itilir (sahiplik sonraki seçimde kalkar, zincir ana dalda ilerler). Çakışan / kırık dal kişiye kalır; aynı uç commit
    bir daha sınanmaz (`ekip_oto_al_red`). Harita notu dışında kirli ağaçta hiçbir şey yapılmaz; sınama sürerken ağaç
    kod değişikliğiyle kirlenirse birleşim yapılmaz (kişinin yarım işi "harita notu" diye commit'lenmez).
    `en_cok` > 0: en çok bu kadar dal sınanır. `dur()` doğruysa (ör. bu makinede koşu başladı, motor kodu değişti)
    sınamadan ve birleşimden önce durulur.
    Döner: olay satırları."""
    from . import engel_iz, olay, yuva

    if not oto_al_acik(ayar):
        return []
    ana = ana_dal(ayar)
    # 2026-12-11: buradaki iki koruma sessizdi; `projeler/` kirliliği laptop dallarını saatlerce bekletti, sebep görünmedi
    bas = _git(ayar.kok, "rev-parse", "--abbrev-ref", "HEAD", zaman=20)[1]
    kirli = kirli_yollar(ayar.kok)
    engel = ""
    if bas != ana:
        engel = f"bu makine {bas or '?'} dalında, {ana} değil (dallar yalnız {ana}'de alınır)"
    elif kirli and not yalniz_harita(ayar, kirli):
        engel = engel_iz.kirli_neden([y for y in kirli if not yalniz_harita(ayar, [y])])
    if engel:
        bekleyen = _bekleyen_dallar(ayar)
        if bekleyen:
            engel_iz.yaz(ayar, "ekip_al", f"{len(bekleyen)} dal bekliyor ({', '.join(bekleyen[:2])}); {engel}")
        else:
            engel_iz.sil(ayar, "ekip_al")
        return []
    engel_iz.sil(ayar, "ekip_al")
    try:
        liste = dallar(ayar)
    except YhHata as e:
        return [str(e)[:200]]
    # 2026-12-10: laptop dalları üst üste yığılı. Alfabe sırasıyla her dal ayrı sınanınca (dal başına ~15 dk) alttaki kırık
    # commit hepsini kırdı, düzeltmeyi taşıyan uç dal sıraya gelmedi, masaüstü saatlerce madde alamadı. En çok commit
    # taşıyan uç önce sınanır; geçerse alttakiler onunla ana dala girer ve aşağıda atlanır.
    liste = sorted(liste, key=lambda d: -d.commit)
    from collections import Counter

    # yükte zamanlamaya duyarlı test yanlış kırmızı verebilir (MOT-KOS-80): aynı uç commit en çok OTO_AL_DENEME kez sınanır
    olaylar = olay.oku(ayar.durum_dizini)
    son_motor = _son_motor_degisimi(olaylar)
    red_sayisi = Counter(
        (k.get("dal"), k.get("uc"))
        for k in olaylar
        if k.get("olay") == "ekip_oto_al_red" and not _eski_arac_hatasi(k, son_motor)
    )
    reddedilen = {a for a, n in red_sayisi.items() if n >= OTO_AL_DENEME}
    satirlar: list[str] = []
    sinanan = 0
    from . import kos

    def kisi_dur() -> bool:  # kişi "Durdur" dedi: sıradaki dal sınanmaz (bir sınama ~15 dk; durdurma beklemesin)
        isaret = kos.dur_isareti(ayar)
        return isaret.exists() and kos._kisi_isareti(isaret)  # noqa: SLF001

    for d in liste:
        if kisi_dur():
            satirlar.append("ekip al: durdu (kişi durdurma istedi)")
            break
        uc = _git(ayar.kok, "rev-parse", f"{ekip.uzak_adi(ayar.kok)}/{d.dal}", zaman=20)[1]
        if (d.dal, uc) in reddedilen:
            continue
        if uc and _git(ayar.kok, "merge-base", "--is-ancestor", uc, ana, zaman=20)[0] == 0:
            continue  # daha uçtaki dalın birleşimiyle zaten geldi
        if en_cok and sinanan >= en_cok:
            break
        if dur and dur():  # ~15 dk'lık sınama başlamadan: koşu başladı ya da motor kodu değişti
            satirlar.append("ekip al: durdu (bu makinede koşu başladı)")
            break
        sinanan += 1
        kirik: dict[str, object] = {}
        if d.cakisma:
            neden = f"ekip al: {d.dal} çakışıyor ({', '.join(d.cakisma[:5])}); kişiye kaldı"
        else:
            with yuva.asama(ayar, f"ekip dalı sınanıyor: {d.dal}"):  # MOT-KOS-135: panel takılma sanmasın
                s = sina(ayar, d.dal, calistir, kirik)
            neden = "" if " test geçti " in s else s  # koşulmayan test geçti değildir: dal kişiye kalır
        if neden:
            olay.yaz(ayar.durum_dizini, "ekip_oto_al_red", dal=d.dal, uc=uc, neden=neden[:200], **kirik)
            satirlar.append(neden[:200])
            continue
        if dur and dur():
            satirlar.append("ekip al: durdu (bu makinede koşu başladı)")
            break
        if kisi_dur():
            satirlar.append("ekip al: durdu (kişi durdurma istedi; sınanan dal birleştirilmedi)")
            break
        kirli = kirli_yollar(ayar.kok)
        if kirli and not yalniz_harita(ayar, kirli):
            satirlar.append("ekip al: ağaçta kod değişikliği var, birleştirilmedi")
            break
        if kirli:  # yalnız harita notu: birleşimden önce commit'lenir
            _git(ayar.kok, "add", "-A", "--", *kirli, zaman=60)
            _git(ayar.kok, "commit", "--quiet", "-m", "yh: harita notları (ekip oto al öncesi)", zaman=120)
        with yuva.asama(ayar, f"ekip dalı birleştiriliyor: {d.dal}"):
            try:
                satirlar.append(birlestir(ayar, d.dal).split(" · push:")[0])
            except YhHata as e:
                olay.yaz(ayar.durum_dizini, "ekip_oto_al_red", dal=d.dal, uc=uc, neden=str(e)[:200])
                satirlar.append(str(e)[:200])
                continue
        if kapi := elle_kapi(ayar, calistir):  # birleşimle birlikte bekleyen elle commit de itilir (S-0165)
            satirlar.append(kapi[:200])
            olay.yaz(ayar.durum_dizini, "ekip_oto_al", dal=d.dal, uc=uc, itildi=False)
            break
        with yuva.asama(ayar, f"ekip dalı itiliyor: {d.dal}"):
            kod, _, hata = _git(ayar.kok, "push", "--quiet", ekip.uzak_adi(ayar.kok), f"{ana}:{ana}", zaman=120)
        satirlar.append(f"ekip al: {ana} itildi" if kod == 0 else f"ekip al: {ana} itilemedi: {hata[:160]}")
        if kod == 0 and (ayna := ekip.ayna_it(ayar.kok, f"{ana}:{ana}")):
            satirlar.append(f"ekip al: {ayna}")
        olay.yaz(ayar.durum_dizini, "ekip_oto_al", dal=d.dal, uc=uc, itildi=kod == 0)
    return satirlar
