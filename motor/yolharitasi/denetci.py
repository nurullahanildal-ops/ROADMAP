"""MOT-KOS-93: paralel denetleyici. Birden çok yuva aynı anda yürürken dosya karışmasını canlı izler.

93a, canlı dosya çakışması: bir yuva iş ağacını dala commit'lediğinde dalın gerçek farkı (ortak atadan dala) o an yürüyen
öteki yuvaların iş ağacında dokunduğu dosyalarla (commit'li + commit'siz + izlenmeyen) kıyaslanır. Plan listesi
(`dosyalar::` / tahmin) yanılabilir; bu denetim gerçek yazıya bakar. Kesişen öteki iş "sonraki iş"tir: sürücü onu
birleştirmez, madde seriye (ana kökte, tek başına) döner. Böylece çakışma birleşimde (iş bitip deneme yandıktan sonra)
değil, ilk commit anında yakalanır.

Yoksayılan yollar `paralel_sinir` ile aynı: harita kasası, denetim dışı klasörler, `[paralel] ortak` dosyaları, iş ağacı
işareti.

93b, sağlık turu (`saglik_turu`); 93c, onarım sınırı (`onarim_siniri`): aynı onarım iki kez gerekirse koşu tek ajana
iner, sorun açılır, kişiye tek satır uyarı olayı yazılır.

93d, açılış kapısı (`acilis_genisligi`): paralel sınaması (`yh kos sina`) geçmeden ikinci yuva açılmaz; kişinin açık
`[kos] paralel` sayısı da kapıdan geçer (`[kos] acilis_kapisi = false` kapıyı kaldırır). Rapor (`rapor_satiri`):
son koşunun ilk paralel işleri ve denetleyicinin yaptıkları `yh kos durum` çıktısına tek satır yazılır.

MOT-KOS-104d, uzak yuva sağlığı (sağlık turunun parçası): SSH erişimi, uzak çalışma ağacı (canlılık) ve son adım
zamanı yoklanır. Düşen işin ssh süreci durdurulur; madde `paralel:: hayir` alır: uzağa bir daha gitmez, yerelde tek
başına yeniden koşar. Sürücünün yürütmediği düşen işin yuvası boşalır, madde kuyruğa döner.
"""

from __future__ import annotations

import re
import subprocess
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from . import is_agaci, paralel_sinir, sahiplik, uzak, uzak_ssh
from . import makine as makine_modulu
from .ayar import Ayar
from .makine import Makine


def _g(kok: Path, *argv: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", "-C", str(kok), *argv], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    return r.returncode, r.stdout


def _yollar(cikti: str) -> set[str]:
    return {y.replace("\\", "/") for y in cikti.split("\0") if y}


def canli_dosyalar(kok: Path, wt: Path) -> set[str] | None:
    """İş ağacının şu ana dek dokunduğu dosyalar: açık dalla ortak atadan bu yana commit'li ve commit'siz değişenler,
    izlenmeyen yeniler. Git okunamazsa None (iş ağacı kalkmış ya da bozuk)."""
    rc, ana = _g(kok, "rev-parse", "HEAD")
    if rc != 0 or not ana.strip():
        return None
    rc, taban = _g(wt, "merge-base", "HEAD", ana.strip())
    if rc != 0 or not taban.strip():
        return None
    rc, fark = _g(wt, "diff", "--name-only", "-z", "--no-renames", taban.strip())  # taban → çalışma ağacı
    if rc != 0:
        return None
    rc2, yeni = _g(wt, "ls-files", "--others", "--exclude-standard", "-z")
    if rc2 != 0:
        return None
    return (_yollar(fark) | _yollar(yeni)) - {is_agaci.ISARET}


def _yoksay(ayar: Ayar) -> tuple[str, tuple[str, ...], list[str]]:
    from .kos import DENETIM_DISI, _harita_goreli

    ortak = [p.strip().strip("/").lstrip("./") for p in sahiplik.ortak_dosyalar(ayar)]
    return _harita_goreli(ayar), DENETIM_DISI, ortak


def kesisim(ayar: Ayar, fark: Iterable[str], oteki: Iterable[str]) -> list[str]:
    """İki yol kümesinin denetlenen ortak yolları (sıralı)."""
    harita, disi, ortak = _yoksay(ayar)
    sonuc = []
    for yol in set(fark) & set(oteki):
        if (harita and yol.startswith(harita)) or any(s in f"/{yol}" for s in disi) or paralel_sinir._icinde(yol, ortak):
            continue
        if yol == is_agaci.ISARET:
            continue
        sonuc.append(yol)
    return sorted(sonuc)


def canli_cakisma(ayar: Ayar, kod: str, digerleri: Iterable[tuple[str, Path]]) -> dict[str, list[str]]:
    """{öteki kod: ortak dosyalar}. `kod`: commit'lenen yuvanın maddesi; `digerleri`: o an yürüyen öteki yuvaların
    (kod, iş ağacı). Dal farkı ya da öteki ağaç okunamazsa o kıyas atlanır (yazma sınırı denetimi birleşimde ayrıca
    körlüğü yakalar, MOT-BAS-116)."""
    fark = paralel_sinir.dal_farki(ayar.kok, kod)
    if not fark:
        return {}
    yollar = {y for _, y in fark}
    sonuc: dict[str, list[str]] = {}
    for oteki, wt in digerleri:
        if oteki == kod or not wt.exists():
            continue
        canli = canli_dosyalar(ayar.kok, wt)
        if canli and (ortak := kesisim(ayar, yollar, canli)):
            sonuc[oteki] = ortak
    return sonuc


# --- MOT-KOS-93b: sağlık turu ---------------------------------------------------------------------------------------

YUVA_SURE = 3 * 3600  # sn: yuvada bu kadar süre hiç araç adımı yoksa takılmış sayılır (`[kos] yuva_sure`)
KILIT_BAYAT = 120.0  # sn: pid'siz kilit dosyası bu yaştan eskiyse artık


def _yuva_sure(ayar: Ayar) -> float:
    try:
        return float(ayar.ham.get("kos", {}).get("yuva_sure", YUVA_SURE))
    except (AttributeError, TypeError, ValueError):
        return float(YUVA_SURE)


def _durdur(pid: int) -> None:
    import contextlib
    import os

    with contextlib.suppress(OSError, subprocess.SubprocessError):
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30, check=False)
        else:
            os.kill(pid, 9)


def _int(x: object) -> int:
    try:
        return int(str(x or 0))
    except (TypeError, ValueError):
        return 0


def _kuyruga_al(ayar: Ayar, kod: str) -> bool:
    """Kodu `kod` olan `[/]` maddeyi başlamamış (`[ ]`) yapar; madde kuyruğa döner. Kilit altında (MOT-KOS-86)."""
    from . import islem, olay
    from .harita import Harita

    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = next((x for x in h.maddeler.values() if x.kod.upper() == kod.upper()), None)
        if m is None or m.kutu != "/":
            return False
        islem._kutu(ayar, m.id, " ")
    return True


def _kilit_artigi(ayar: Ayar, canli: Callable[[int], bool], simdi: float) -> list[Path]:
    from . import olay

    artik = []
    for ad in (olay.KILIT, olay.ARSIV_KILIT):
        y = ayar.durum_dizini / ad
        try:
            metin = y.read_text(encoding="utf-8").strip()
            yas = simdi - y.stat().st_mtime
        except OSError:
            continue
        pid = _int(metin) if metin.isdigit() else 0
        if (pid and not canli(pid)) or (not pid and yas > KILIT_BAYAT):
            artik.append(y)
    return artik


def _bayat_dallar(kok: Path, agaclar: set[str], canli_kod: set[str]) -> list[tuple[str, int]]:
    """İş ağacı kalmamış, canlı olmayan `yh/is/*` dalları ve HEAD'den ileri commit sayıları."""
    rc, cikti = _g(kok, "for-each-ref", "--format=%(refname:short)", f"refs/heads/{is_agaci.DAL_ONEK}")
    if rc != 0:
        return []
    sonuc = []
    for d in cikti.split():
        kod = d[len(is_agaci.DAL_ONEK) :].upper()
        if kod in canli_kod or kod in agaclar:
            continue
        rc, n = _g(kok, "rev-list", "--count", f"HEAD..{d}")
        if rc == 0 and n.strip().isdigit():
            sonuc.append((kod, int(n.strip())))
    return sonuc


# --- MOT-KOS-104d: uzak yuva sağlığı --------------------------------------------------------------------------------

UZAK_KOPMA_ESIGI = 2  # art arda bu kadar turda SSH yanıtsız: bağlantı kopuk (`[kos] uzak_kopma_esigi`)
UZAK_SESSIZ = 600.0  # sn: uzak çalışma ağacı yok ve bu kadar süredir adım yok: uzak iş ölü (`[kos] uzak_sessiz`)
UZAK_ADIM_SURE = 1800.0  # sn: bağlantı olsa da bu kadar süre adım yok: süre aşımı (`[kos] uzak_adim_sure`)
UZAK_YOKLAMA_ZAMANI = 30.0
UZAK_DOSYASI = "uzak_saglik.json"  # yuva başına art arda yanıtsız yoklama sayısı

Yokla = Callable[[Makine, str], uzak_ssh.Sonuc]


def _kos_sayi(ayar: Ayar, ad: str, varsayilan: float) -> float:
    try:
        return float(ayar.ham.get("kos", {}).get(ad, varsayilan))
    except (AttributeError, TypeError, ValueError):
        return float(varsayilan)


def uzak_betigi(m: Makine, kod: str) -> str:
    """Salt okur yoklama: işin uzak çalışma ağacı (`uzak_yuva` adlandırması) duruyor mu."""
    ad = re.sub(r"[^a-z0-9_-]", "-", kod.lower())
    kalip = uzak._ps(m.cikti.replace("\\", "/").rstrip("/") + f"/is-{ad}-*")
    return f"if(Test-Path -Path {kalip}){{'YH|agac|var'}}else{{'YH|agac|yok'}};'YH|son|ok'"


def _uzak_yokla(m: Makine, bt: str) -> uzak_ssh.Sonuc:
    return uzak_ssh.calistir(m, bt, dizin=m.cikti, zaman_asimi=UZAK_YOKLAMA_ZAMANI)


def _uzak_durum(ayar: Ayar, m: Makine, kod: str, sessiz: float, yanitsiz: int, yokla: Yokla) -> tuple[str, int]:
    """Dönüş: (düşme nedeni, boş: iş sürüyor sayılır; art arda yanıtsız yoklama sayısı)."""
    from .hata import YhHata

    try:
        s = yokla(m, uzak_betigi(m, kod))
        satirlar = {x.strip() for x in s.cikti.splitlines()} if s.tamam else set()
        hata = s.hata or s.cikti or f"kod {s.kod}"
    except (YhHata, OSError) as e:
        satirlar, hata = set(), str(e)
    if "YH|son|ok" not in satirlar:
        yanitsiz += 1
        if yanitsiz < max(1, int(_kos_sayi(ayar, "uzak_kopma_esigi", UZAK_KOPMA_ESIGI))):
            return "", yanitsiz
        return f"{m.ad}: SSH bağlantısı koptu ({yanitsiz} yoklama): {hata[-120:]}", yanitsiz
    if "YH|agac|yok" in satirlar and sessiz > _kos_sayi(ayar, "uzak_sessiz", UZAK_SESSIZ):
        return f"{m.ad}: uzak iş yaşamıyor ({int(sessiz)} sn adım yok, çalışma ağacı yok)", 0
    if sessiz > _kos_sayi(ayar, "uzak_adim_sure", UZAK_ADIM_SURE):
        return f"{m.ad}: uzak işte {int(sessiz)} sn adım yok", 0
    return "", 0


def _yerelde_tek(ayar: Ayar, kod: str) -> None:
    """Düşen uzak iş: madde `paralel:: hayir` olur (uzağa gitmez, tek başına yürür). Kilit altında."""
    from . import islem, olay
    from .harita import Harita

    with olay.Kilit(ayar.durum_dizini):
        h = Harita.yukle(ayar)
        m = next((x for x in h.maddeler.values() if x.kod.upper() == kod.upper()), None)
        if m is not None and not sahiplik.paralel_hayir(m):
            islem._alan(ayar, m.id, "paralel", "hayir")


def uzak_turu(
    ayar: Ayar,
    yuvalar: Iterable[dict[str, object]],
    simdi: float,
    canli: Callable[[int], bool],
    yokla: Yokla | None = None,
) -> dict[int, str]:
    """İşçisi (yerel ssh süreci) yaşayan uzak yuvaları yoklar. Dönüş: {yuva no: düşme nedeni}. İşçi pid'i henüz
    yazılmamış yuva (hazırlık / itme) yoklanmaz; uzak yuva yoksa makine dosyasına ve ağa dokunulmaz."""
    from .hata import YhHata

    adaylar = [y for y in yuvalar if y.get("makine") and _int(y.get("pid")) and canli(_int(y.get("pid")))]
    if not adaylar:
        return {}
    try:
        makineler = makine_modulu.yukle(ayar.ham)
    except YhHata:
        return {}
    eski = _json_oku(ayar, UZAK_DOSYASI)
    yeni: dict[str, dict[str, object]] = {}
    dusen: dict[int, str] = {}
    for y in adaylar:
        k, kod, m = _int(y.get("yuva")), str(y.get("kod") or "").upper(), makineler.get(str(y.get("makine")))
        if m is None or not m.cikti:
            continue
        anahtar = f"{k}|{kod}|{_int(y.get('pid'))}"
        son = max(float(str(y.get(a) or 0)) for a in ("baslangic", "arac_zaman", "arac_bitti"))
        neden, yanitsiz = _uzak_durum(
            ayar, m, kod, simdi - son, _int(eski.get(anahtar, {}).get("yanitsiz")), yokla or _uzak_yokla
        )
        if neden:
            dusen[k] = neden
        elif yanitsiz:
            yeni[anahtar] = {"yanitsiz": yanitsiz}
    if yeni != eski:
        _json_yaz(ayar, UZAK_DOSYASI, yeni)
    return dusen


def saglik_turu(
    ayar: Ayar,
    canli_kod: Iterable[str] = (),
    saat: Callable[[], float] = time.time,
    pid_canli: Callable[[int], bool] | None = None,
    durdur: Callable[[int], None] = _durdur,
    uzak_yokla: Yokla | None = None,
) -> list[dict[str, str]]:
    """Paralel koşunun artıklarını bulur ve temizler; her biri `saglik_temizlendi` olayı olur. Döner: rapor satırları
    ({tur, kod, neden, sonuc}).

    - ölü işçi: yuvanın işçi pid'i (yoksa yuvayı açan sürücü pid'i) yaşamıyor → yuva boşalır, madde `[ ]`.
    - düşen uzak iş (MOT-KOS-104d, `uzak_turu`): işçi durdurulur, yuva oturumu kapanır, madde `paralel:: hayir`
      (yerelde tek başına).
    - süresi aşan yuva: `YUVA_SURE` boyunca adım yok → işçi durdurulur, yuva boşalır, madde `[ ]`.
    - kilit artığı: sahibi ölü (ya da pid'siz ve eski) harita / arşiv kilidi silinir.
    - bayat iş ağacı: canlı yuvası olmayan, işareti eskimiş ağaç kalkar (commit'siz işi olan kalır); maddesi `[ ]`.
    - bayat dal: ağacı ve yuvası olmayan `yh/is/*` dalı ileri commit'siz ise silinir; commit'li dal korunur (seri deneme).

    `canli_kod`: çağıranın (sürücü) o an gerçekten yürüttüğü işler. Bunlar ölü sayılmaz, ağaç / dalları dokunulmaz; süresi
    aşmışsa yalnız işçisi durdurulur (yuvayı sürücünün kendi bitişi boşaltır)."""
    from . import olay, yuva

    canli = pid_canli or olay.pid_canli
    simdi = saat()
    korunan = {k.upper() for k in canli_kod}
    sure = _yuva_sure(ayar)
    rapor: list[dict[str, str]] = []
    kuyruk: set[str] = set()

    def kayit(tur: str, kod: str, neden: str, sonuc: str) -> None:
        rapor.append({"tur": tur, "kod": kod, "neden": neden, "sonuc": sonuc})
        olay.yaz(ayar.durum_dizini, "saglik_temizlendi", tur=tur, kod=kod, neden=neden, sonuc=sonuc)

    # 1-2. yuvalar
    yasayan_yuva: set[str] = set()
    yuvalar = yuva.liste(ayar)
    dusen = uzak_turu(ayar, yuvalar, simdi, canli, uzak_yokla)
    for yk in yuvalar:
        k, kod = _int(yk.get("yuva")), str(yk.get("kod") or "").upper()
        isci, sahip = _int(yk.get("pid")), _int(yk.get("surucu_pid"))
        son = max(float(yk.get(a) or 0) for a in ("baslangic", "arac_zaman", "arac_bitti"))
        asim = simdi - son > sure
        if k in dusen:
            _yerelde_tek(ayar, kod)  # durdurmadan önce: sürücü yeniden seçerken kural hazır olsun
            durdur(isci)
            # MOT-KOS-112: sahiplik kilidi `oturum_sn` beklemeden açılır (durdurduktan sonra: geç olay kapanışı bozmasın)
            sahiplik.oturum_kapat(ayar, str(yk.get("oturum") or ""), str(yk.get("id") or ""), dusen[k])
            if kod in korunan:  # yuvayı sürücünün kendi bitişi boşaltır
                yasayan_yuva.add(kod)
                kayit("uzak_dustu", kod, dusen[k], "işçi durduruldu, iş yerelde tek başına")
            else:
                yuva.kapat(ayar, k, saat)
                kuyruk.add(kod)
                kayit("uzak_dustu", kod, dusen[k], f"yuva {k} boşaldı, iş yerelde tek başına")
            continue
        if kod in korunan:
            if asim and isci and canli(isci):
                durdur(isci)
                kayit("suresi_asan", kod, f"{int(simdi - son)} sn adım yok", "işçi durduruldu")
            yasayan_yuva.add(kod)
            continue
        olu = (isci and not canli(isci)) or (not isci and sahip and not canli(sahip))
        if not olu and not asim:
            yasayan_yuva.add(kod)
            continue
        if asim and isci and canli(isci):
            durdur(isci)
        tur = "olu_isci" if olu else "suresi_asan"
        neden = f"pid {isci or sahip} yaşamıyor" if olu else f"{int(simdi - son)} sn adım yok"
        yuva.kapat(ayar, k, saat)
        kuyruk.add(kod)
        kayit(tur, kod, neden, f"yuva {k} boşaldı")

    # 3. kilit artığı
    for y in _kilit_artigi(ayar, canli, simdi):
        try:
            y.unlink()
        except OSError:
            continue
        kayit("kilit_artigi", "", y.name, "silindi")

    # 4. bayat iş ağacı (canlı yuvası olanlar korunur)
    for r in is_agaci.bayat_temizle(ayar.kok, simdi, canli=korunan | yasayan_yuva):
        kod = r.get("kod", "")
        kayit("bayat_agac", kod, r.get("neden", ""), r.get("durum", ""))
        if r.get("durum") == "kapandi":
            kuyruk.add(kod)

    # 5. bayat dal
    agaclar = {p.name.upper() for p in is_agaci.listele(ayar.kok)}
    for kod, ileri in _bayat_dallar(ayar.kok, agaclar, korunan | yasayan_yuva):
        if ileri:
            continue  # dalda iş var: seri deneme bunu kullanır, silinmez
        _g(ayar.kok, "branch", "-q", "-D", is_agaci.dal(kod))
        kayit("bayat_dal", kod, "ileri commit yok", "dal silindi")

    # yeniden kuyruğa
    for kod in sorted(kuyruk - korunan - yasayan_yuva):
        if kod and _kuyruga_al(ayar, kod):
            olay.yaz(ayar.durum_dizini, "saglik_kuyruga", kod=kod)
            rapor.append({"tur": "kuyruga", "kod": kod, "neden": "temizlik", "sonuc": "[ ]"})
    # MOT-KOS-93c: aynı onarım tekrar ediyorsa koşu tek ajana iner
    rapor.extend(onarim_siniri(ayar, rapor, saat))
    return rapor


# --- MOT-KOS-93c: onarım sınırı -------------------------------------------------------------------------------------

ONARIM_ESIGI = 2  # aynı onarım (tür + madde) bu kadar kez gerekirse koşu tek ajana iner (`[kos] onarim_esigi`)
ONARIM_DOSYASI = "onarim_sayac.json"
_ONARIM_DISI = {"kuyruga", "onarim_siniri"}


def _onarim_esigi(ayar: Ayar) -> int:
    try:
        return max(1, int(ayar.ham.get("kos", {}).get("onarim_esigi", ONARIM_ESIGI)))
    except (AttributeError, TypeError, ValueError):
        return ONARIM_ESIGI


def _json_oku(ayar: Ayar, dosya: str) -> dict[str, dict[str, object]]:
    import json

    try:
        v = json.loads((ayar.durum_dizini / dosya).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: d for k, d in v.items() if isinstance(d, dict)} if isinstance(v, dict) else {}


def _json_yaz(ayar: Ayar, dosya: str, v: dict[str, dict[str, object]]) -> None:
    import json

    yol = ayar.durum_dizini / dosya
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(v, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def _sorun_ac(ayar: Ayar, kod: str, tur: str, sayi: int, neden: str) -> str:
    """Tekrar eden onarım için madde üzerinde kayıt sorunu (`borc`: madde bağlanmaz, kutusu değişmez). Madde yoksa ""."""
    from . import islem
    from .hata import YhHata

    if not kod:
        return ""
    try:
        r = islem.sorun(
            ayar, kod, f"Onarım sınırı: {tur} {sayi} kez", "borc", etiket="onarim_siniri",
            belirti=f"sağlık turu aynı onarımı {sayi} kez yaptı ({tur}: {neden}); koşu tek ajana indi",
        )
    except (YhHata, KeyError, OSError):
        return ""
    return str(r.get("sorun", ""))


def onarim_siniri(
    ayar: Ayar, rapor: Iterable[dict[str, str]], saat: Callable[[], float] = time.time
) -> list[dict[str, str]]:
    """Sağlık turunun onarımlarını (tür + madde) sayar; aynı onarım `ONARIM_ESIGI` kez olunca bir kez: hız `1` yazılır
    (koşu sonraki dolumda tek ajana iner, kişi `yh kos hiz` ile geri açar), madde varsa üzerinde sorun açılır,
    `onarim_siniri` olayına kişiye tek satır uyarı yazılır. Döner: tetiklenen uyarı satırları ({tur, kod, neden, sonuc})."""
    from . import olay, yuva

    esik = _onarim_esigi(ayar)
    sayac = _json_oku(ayar, ONARIM_DOSYASI)
    cikti: list[dict[str, str]] = []
    degisti = False
    for r in rapor:
        tur, kod = r.get("tur", ""), r.get("kod", "").upper()
        if not tur or tur in _ONARIM_DISI:
            continue
        anahtar = f"{tur}|{kod}"
        d = sayac.setdefault(anahtar, {"sayi": 0})
        d["sayi"] = sayi = _int(d.get("sayi")) + 1
        d["son"] = saat()
        degisti = True
        if sayi < esik or d.get("tetik"):
            continue
        d["tetik"] = saat()
        onceki = yuva.genislik(ayar)
        yuva.hiz_yaz(ayar, "1", saat)
        sid = _sorun_ac(ayar, kod, tur, sayi, r.get("neden", ""))
        kim = f" {kod}" if kod else ""
        uyari = (
            f"onarım sınırı: {tur}{kim} {sayi} kez; koşu tek ajana indi ({onceki}→1)"
            + (f", sorun {sid}" if sid else "")
            + " · geri açmak için: yh kos hiz oto"
        )
        olay.yaz(ayar.durum_dizini, "onarim_siniri", tur=tur, kod=kod, sayi=sayi, sorun=sid or None, uyari=uyari)
        cikti.append({"tur": "onarim_siniri", "kod": kod, "neden": f"{tur} {sayi} kez", "sonuc": uyari})
    if degisti:
        _json_yaz(ayar, ONARIM_DOSYASI, sayac)
    return cikti


# --- MOT-KOS-93d: açılış kapısı ve rapor ----------------------------------------------------------------------------

ACILIS_IZLE = 5  # koşunun ilk bu kadar paralel işi raporda izlenir (`[kos] acilis_izle`)
_CAKISMA = ("canli_cakisma_seri", "yazma_cakisma")
_SAGLIK = ("saglik_temizlendi", "saglik_kuyruga")
SINAMASIZ = "sınamasız açıldı:"


def _kapi_acik(ayar: Ayar) -> bool:
    try:
        return ayar.ham.get("kos", {}).get("acilis_kapisi", True) is not False
    except AttributeError:
        return True


def _acilis_izle(ayar: Ayar) -> int:
    try:
        return max(1, int(ayar.ham.get("kos", {}).get("acilis_izle", ACILIS_IZLE)))
    except (AttributeError, TypeError, ValueError):
        return ACILIS_IZLE


def acilis_genisligi(ayar: Ayar) -> tuple[int, str]:
    """(yuva sayısı, neden): `yuva.genislik_neden` + açılış kapısı. Sayı > 1 iken paralel sınaması geçmedi ya da eskidiyse
    1 döner, neden `açılış kapısı:` ile başlar. Oto kip zaten sınamaya bakar; kapı kişinin açık sayısını da tutar.
    Hiç sınama yoksa kişinin açık sayısı açılır (seçim bilerek yapılmış sayılır), neden `SINAMASIZ` ile başlar; rapor
    bunu uyarı olarak gösterir."""
    from . import paralel_sinama, yuva

    n, neden = yuva.genislik_neden(ayar)
    if n <= 1 or not _kapi_acik(ayar):
        return n, neden
    ok, sinama = paralel_sinama.gecti(ayar)
    if ok:
        return n, neden
    if not paralel_sinama._oku(ayar, paralel_sinama.SINAMA):
        return n, f"{SINAMASIZ} {neden}; {sinama}"
    return 1, f"açılış kapısı: {n} yuva istendi, tek ajan; {sinama}"


def _son_kosu(olaylar: list[dict[str, object]]) -> list[dict[str, object]]:
    bas = next((i for i in range(len(olaylar) - 1, -1, -1) if olaylar[i].get("olay") == "kos_sur_basla"), None)
    return [] if bas is None else olaylar[bas:]


def rapor_satiri(ayar: Ayar, olaylar: list[dict[str, object]] | None = None) -> str:
    """Son koşuda denetleyicinin satırı ("" = söylenecek yok): kapı kapandıysa nedeni; paralel iş varsa ilk
    `ACILIS_IZLE` işin sonucu ve koşu boyunca çakışma / sağlık onarımı / onarım sınırı sayıları."""
    from . import olay

    if olaylar is None:
        try:
            olaylar = olay.oku(ayar.durum_dizini, arsiv=False)
        except OSError:
            return ""
    kosu = _son_kosu(olaylar)
    if not kosu:
        return ""
    kapi = next((k for k in reversed(kosu) if k.get("olay") == "acilis_kapisi"), None)
    sinamasiz = next((k for k in reversed(kosu) if k.get("olay") == "acilis_sinamasiz"), None)
    isler = [k for k in kosu if k.get("olay") == "kos_sur_tur" and k.get("yuva") is not None]
    if kapi is None and sinamasiz is None and not isler:
        return ""
    parca: list[str] = []
    if kapi is not None:
        parca.append(f"açılış kapısı kapalı ({str(kapi.get('neden', ''))[:120]})")
    if sinamasiz is not None:
        parca.append("uyarı: paralel sınamasız açıldı (yh kos sina)")
    if isler:
        izle = _acilis_izle(ayar)
        ilk = isler[:izle]
        tamam = sum(1 for k in ilk if k.get("sonuc") == "TAMAM")
        yuvalar = len({k.get("yuva") for k in isler})
        parca.append(f"ilk paralel işler {len(ilk)}/{izle} izlendi, {tamam} tamam ({yuvalar} yuva)")

    def say(adlar: tuple[str, ...]) -> int:
        return sum(1 for k in kosu if k.get("olay") in adlar)

    parca.append(
        f"çakışma {say(_CAKISMA)} · sağlık onarımı {say(_SAGLIK)} · onarım sınırı {say(('onarim_siniri',))}"
        + (f" · tur hatası {h}" if (h := say(("saglik_hata",))) else "")
    )
    return "denetçi: " + " · ".join(parca)
