"""Araç ölçümü (EKL-KUR-6a): son N günün oturum kaydından kanca başına bayt, MCP sunucusu başına çağrı, skill çağrısı.

Salt okuma. Kayıt: `<~/.claude*>/projects/<kök, harf-rakam dışı '-'>/*.jsonl`. Kanca baytı = kancanın bağlama eklediği
metin (`hook_*` ekleri); aynı metin iki ekte geçerse bir kez sayılır. Token tahmini kaba: bayt / BAYT_TOKEN.

İki düzey (ders: token tasarrufu iki düzeyde ölçülür): bu modül yalnız ARAÇ ÇIKTISI düzeyini (bayt tahmini) ölçer; oturum
toplamını (usage) ölçmez. Kısa taze oturumda toplamı sabit bağlam belirler, bu yüzden buradaki sayı tek başına "oturum
şu kadar ucuz" diye yazılmaz; iki sayı ve sınırlarıyla birlikte verilir.
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Any

from .ayar import Ayar

BAYT_TOKEN = 3.5  # Türkçe + kod karışık metinde kaba bayt/token oranı
DUZEY_NOTU = "(araç çıktısı düzeyi, bayt tahmini; oturum toplamı değil)"
KANCA_EKLERI = ("hook_success", "hook_additional_context", "hook_system_message")


def kayit_dizinleri(ayar: Ayar) -> list[Path]:
    """Bu projenin oturum kaydı dizinleri (ana ve öteki hesap)."""
    ad = re.sub(r"[^A-Za-z0-9]", "-", str(ayar.kok))
    tabanlar = [Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects"] if os.environ.get("CLAUDE_CONFIG_DIR") else []
    tabanlar += sorted(Path.home().glob(".claude*/projects"))
    return [d for d in dict.fromkeys(t / ad for t in tabanlar) if d.is_dir()]


def _metinler(icerik: Any) -> list[str]:
    if isinstance(icerik, str):
        return [icerik]
    if isinstance(icerik, list):
        return [m for e in icerik for m in _metinler(e)]
    return []


def _zaman(deger: Any) -> datetime | None:
    try:
        z = datetime.fromisoformat(str(deger).replace("Z", "+00:00"))
    except ValueError:
        return None
    return z if z.tzinfo else z.replace(tzinfo=UTC)


SKILL_DOSYASI = re.compile(r"(?:^|[\\/])\.claude[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md$", re.IGNORECASE)


def skill_adi(b: Any) -> str | None:
    """`Skill` araç çağrısının skill adı (adsızsa "?"); başka araç bloğunda None. `Read` ile `.claude/skills/<ad>/SKILL.md`
    okumak da o skill'in kullanımıdır: işçinin Skill aracı yok, paketteki skill'i dosyasından okur (MOT-BAS-119)."""
    if not isinstance(b, dict) or b.get("type") != "tool_use":
        return None
    girdi = b.get("input")
    if b.get("name") == "Read":
        m = SKILL_DOSYASI.search(str(girdi.get("file_path") or "")) if isinstance(girdi, dict) else None
        return m.group(1) if m else None
    if b.get("name") != "Skill":
        return None
    return str(girdi.get("skill") or "?") if isinstance(girdi, dict) else "?"


def _dosya(yol: Path, kanca: Counter[str], mcp: Counter[str], skill: Counter[str], sinir: datetime | None) -> int:
    """Bir oturum dosyasını sayar; okunan kayıt sayısı döner. Bozuk satır atlanır."""
    sayilan = 0
    gorulen: set[tuple[str, str]] = set()
    try:
        with yol.open(encoding="utf-8", errors="replace") as f:
            satirlar = list(f)
    except OSError:
        return 0
    for satir in satirlar:
        try:
            k = json.loads(satir)
        except ValueError:
            continue
        if not isinstance(k, dict):
            continue
        z = _zaman(k.get("timestamp")) if k.get("timestamp") else None
        if sinir and z and z < sinir:
            continue
        sayilan += 1
        if k.get("type") == "attachment" and isinstance(k.get("attachment"), dict):
            ek = k["attachment"]
            if ek.get("type") in KANCA_EKLERI:
                ad = str(ek.get("hookName") or "?")
                for m in _metinler(ek.get("content")):
                    if (ad, m) not in gorulen:
                        gorulen.add((ad, m))
                        kanca[ad] += len(m.encode("utf-8"))
        elif k.get("type") == "assistant" and isinstance(k.get("message"), dict):
            icerik = k["message"].get("content")
            for b in icerik if isinstance(icerik, list) else []:
                if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                    continue
                ad = str(b.get("name") or "")
                if ad.startswith("mcp__"):
                    mcp[ad.split("__")[1]] += 1
                elif (sk := skill_adi(b)) is not None:
                    skill[sk] += 1
    return sayilan


def tahmin_token(bayt: int) -> int:
    return round(bayt / BAYT_TOKEN)


def olc(dizinler: list[Path], gun: int = 30, simdi: datetime | None = None) -> dict[str, Any]:
    """`{"gun", "oturum", "kanca": {ad: bayt}, "mcp": {sunucu: çağrı}, "skill": {ad: çağrı}, "kanca_token": {ad: tahmin}}`."""
    simdi = simdi or datetime.now(UTC)
    sinir = simdi - timedelta(days=gun)
    kanca: Counter[str] = Counter()
    mcp: Counter[str] = Counter()
    skill: Counter[str] = Counter()
    oturum = 0
    for d in dizinler:
        for y in sorted(d.glob("*.jsonl")):
            if _dosya(y, kanca, mcp, skill, sinir):
                oturum += 1
    return {
        "gun": gun,
        "oturum": oturum,
        "kanca": dict(kanca.most_common()),
        "mcp": dict(mcp.most_common()),
        "skill": dict(skill.most_common()),
        "kanca_token": {a: tahmin_token(b) for a, b in kanca.most_common()},
    }


def metin(r: dict[str, Any], en_cok: int = 8) -> str:
    st = [f"son {r['gun']} gün, {r['oturum']} oturum"]
    if r["kanca"]:
        kancalar = list(r["kanca"].items())[:en_cok]
        st.append("kanca: " + ", ".join(f"{a} {b} bayt (~{r['kanca_token'][a]} token)" for a, b in kancalar))
        st.append(DUZEY_NOTU)
    if r["mcp"]:
        st.append("MCP çağrı: " + ", ".join(f"{a} {n}" for a, n in list(r["mcp"].items())[:en_cok]))
    if r["skill"]:
        st.append("skill çağrı: " + ", ".join(f"{a} {n}" for a, n in list(r["skill"].items())[:en_cok]))
    return " · ".join(st)


# --- Gerçek token (EKO-IDX-1a; yöntem YAY-HER-13, K-0071) ---

EK_YUK = 13  # boş kontrol çağrısıyla ölçülen sabit araç ek yükü (token)


def _girdi_toplami(u: dict[str, Any]) -> int:
    return sum(int(u.get(a) or 0) for a in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def gercek_token(yol: Path, ek_yuk: int = EK_YUK) -> list[dict[str, Any]]:
    """Araç sonucu başına modelin gerçekten okuduğu token: `[{"arac", "bayt", "token"}]`.

    Ardışık iki API çağrısının girdi toplamı farkından önceki çağrının çıktısı ve `ek_yuk` çıkarılır. Yalnız tek araçlı
    ve arada başka bağlam (kullanıcı metni, ek) girmeyen çağrı sayılır; ötekiler atlanır, tahmin edilmez.
    """
    akis: dict[tuple[Any, Any], list[dict[str, Any]]] = {}
    with yol.open(encoding="utf-8", errors="replace") as f:
        for satir in f:
            try:
                k = json.loads(satir)
            except ValueError:
                continue
            if not isinstance(k, dict):
                continue
            cagrilar = akis.setdefault((k.get("isSidechain"), k.get("agentId")), [])
            m = k.get("message")
            icerik = m.get("content") if isinstance(m, dict) else None
            bloklar = [b for b in icerik if isinstance(b, dict)] if isinstance(icerik, list) else []
            if k.get("type") == "assistant" and isinstance(m, dict) and isinstance(m.get("usage"), dict):
                if not cagrilar or cagrilar[-1]["id"] != m.get("id"):
                    cagrilar.append({"id": m.get("id"), "araclar": {}, "bayt": 0, "kirli": False})
                cagrilar[-1]["usage"] = m["usage"]
                cagrilar[-1]["araclar"].update({b.get("id"): b.get("name") for b in bloklar if b.get("type") == "tool_use"})
            elif not cagrilar:
                continue
            elif k.get("type") == "user":
                if not bloklar or any(b.get("type") != "tool_result" for b in bloklar):
                    cagrilar[-1]["kirli"] = True
                for b in bloklar:
                    cagrilar[-1]["bayt"] += sum(
                        len(str(x.get("text") if isinstance(x, dict) else x).encode("utf-8"))
                        for x in (b["content"] if isinstance(b.get("content"), list) else [b.get("content") or ""])
                    )
            elif k.get("type") == "attachment":
                ek = k.get("attachment")
                if not (isinstance(ek, dict) and ek.get("type") == "hook_success" and not ek.get("content")):
                    cagrilar[-1]["kirli"] = True
    out = []
    for cagrilar in akis.values():
        for once, sonra in zip(cagrilar, cagrilar[1:], strict=False):
            if len(once["araclar"]) != 1 or once["kirli"]:
                continue
            fark = _girdi_toplami(sonra["usage"]) - _girdi_toplami(once["usage"])
            token = fark - int(once["usage"].get("output_tokens") or 0) - ek_yuk
            if token >= 0:
                out.append({"arac": next(iter(once["araclar"].values())), "bayt": once["bayt"], "token": token})
    return out


# --- Skill sağlığı (MOT-KOS-64a, F-0051): skill başına deneme sonucu ve token; eşikte sorun + süzgeçli soru ---

SKILL_EN_AZ = 3  # skill başına en az bu kadar sonuçlu deneme yoksa eşik bakılmaz
SKILL_ORAN_ESIGI = 0.5  # kapanmayan deneme oranı bu değere ulaşınca kişiye sorulur
SKILL_TOKEN_KATI = 2.0  # ortanca token, skill'siz denemelerin ortancasının bu katına ulaşınca kişiye sorulur
SKILLSIZ = "(skill yok)"
SORU_OLAYI = "skill_soru"
SKILL_SECENEKLERI = (
    "Güncelle: skill-creator eval ile ölç, açıklamayı ve talimatı düzelt",
    "Olduğu gibi kalsın",
    "Bu projede kullanma",
)


def _basari(k: dict[str, Any]) -> bool | None:
    """Koşu denemesinin sonucu: `kos_kaydet` tamam başarılı, `kos_deneme` başarısız; soru / iptal / bölme sayılmaz."""
    if k.get("olay") == "kos_deneme":
        return False
    if k.get("olay") == "kos_kaydet" and k.get("sonuc") == "tamam":
        return True
    return None


def skill_sagligi(kayit: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Olay günlüğündeki koşu denemeleri skill başına: `deneme`, `basarisiz`, `oran`, `ortanca_token`, `madde` (son başarısız,
    yoksa son madde kimliği). Denemenin `skill` alanı (işçi oturumunda çağrılan skill adları) sonucuyla birleşir; boş liste
    skill'siz denemedir ve `SKILLSIZ` anahtarında taban olur, alanı olmayan eski olay sayılmaz. `skill_soru` olayı o skill'in
    sayacını sıfırlar: soru sorulduktan sonra yalnız yeni denemeler sayılır."""
    ham: dict[str, dict[str, Any]] = {}
    for k in kayit:
        if k.get("olay") == SORU_OLAYI and k.get("skill"):
            ham.pop(str(k["skill"]), None)
            continue
        basari = _basari(k)
        sk = k.get("skill")
        if basari is None or not isinstance(sk, list):
            continue
        for ad in [str(x) for x in sk] or [SKILLSIZ]:
            d = ham.setdefault(ad, {"deneme": 0, "basarisiz": 0, "token": [], "madde": "", "basarisiz_madde": ""})
            d["deneme"] += 1
            kid = str(k.get("id") or "")
            d["madde"] = kid or d["madde"]
            if not basari:
                d["basarisiz"] += 1
                d["basarisiz_madde"] = kid or d["basarisiz_madde"]
            if isinstance(k.get("token"), int | float):
                d["token"].append(float(k["token"]))
    return {
        ad: {
            "deneme": d["deneme"],
            "basarisiz": d["basarisiz"],
            "oran": round(d["basarisiz"] / d["deneme"], 2),
            "ortanca_token": round(median(d["token"])) if d["token"] else None,
            "madde": d["basarisiz_madde"] or d["madde"],
        }
        for ad, d in ham.items()
    }


def esik_asanlar(saglik: dict[str, dict[str, Any]]) -> list[tuple[str, str]]:
    """Eşiği aşan skill'ler ve düz neden: en az `SKILL_EN_AZ` deneme ve kapanmayan oranı ≥ `SKILL_ORAN_ESIGI` ya da
    ortanca token ≥ skill'siz taban × `SKILL_TOKEN_KATI` (taban da en az `SKILL_EN_AZ` deneme ister)."""
    taban = saglik.get(SKILLSIZ)
    taban_token = taban["ortanca_token"] if taban and taban["deneme"] >= SKILL_EN_AZ else None
    sonuc = []
    for ad, d in sorted(saglik.items()):
        if ad == SKILLSIZ or d["deneme"] < SKILL_EN_AZ:
            continue
        neden = []
        if d["oran"] >= SKILL_ORAN_ESIGI:
            neden.append(f"{d['deneme']} denemenin {d['basarisiz']}'i kapanmadı")
        if taban_token and d["ortanca_token"] and d["ortanca_token"] >= SKILL_TOKEN_KATI * taban_token:
            kat = f"{d['ortanca_token'] / taban_token:.1f}".replace(".", ",")
            neden.append(f"ortanca {d['ortanca_token']} token, skill'siz işlerin {kat} katı")
        if neden:
            sonuc.append((ad, "; ".join(neden)))
    return sonuc


def skill_metni(saglik: dict[str, dict[str, Any]], en_cok: int = 8) -> str:
    """`yh kos olcum` için kısa döküm: skill başına deneme, kapanmayan, ortanca token."""
    if not saglik:
        return ""
    sirali = sorted(saglik.items(), key=lambda x: (x[0] == SKILLSIZ, -x[1]["oran"], x[0]))[:en_cok]
    return "skill sağlığı: " + ", ".join(
        f"{a} {d['basarisiz']}/{d['deneme']} kapanmadı" + (f" ~{d['ortanca_token']} token" if d["ortanca_token"] else "")
        for a, d in sirali
    )


def skill_denetle(ayar: Ayar, kayit: list[dict[str, Any]] | None = None) -> list[str]:
    """Eşiği aşan her skill için `skill` türü sorun açar (çözüm maddesi P2, başarısız madde bağlanmaz) ve çözüm maddesinde
    süzgeçli soru sorar: "bu skill güncellensin mi?". Önceki karar varsa süzgeç cevaplar, madde `[?]` olmaz. Skill dosyasına
    dokunmaz: güncellemeyi kişi onayıyla ana oturum yapar. Döner: kişiye gösterilecek satırlar."""
    from . import islem, olay, suzgec
    from .harita import Harita
    from .hata import YhHata

    kayit = kayit if kayit is not None else olay.oku(ayar.durum_dizini)
    saglik = skill_sagligi(kayit)
    satirlar: list[str] = []
    for ad, neden in esik_asanlar(saglik):
        h = Harita.yukle(ayar)
        if any(s.durum == "acik" and s.tur == "skill" and f"«{ad}»" in s.baslik for s in h.sorunlar.values()):
            continue
        try:
            m = h.madde(saglik[ad]["madde"])
        except YhHata:
            continue
        s = islem.sorun(
            ayar, m.id, f"Skill sağlığı: «{ad}» eşik aştı", "skill", cozum="yeni",
            belirti=f"{neden} (eşik: en az {SKILL_EN_AZ} deneme, kapanmayan ≥ %{round(SKILL_ORAN_ESIGI * 100)} "
            f"ya da token ≥ skill'siz × {SKILL_TOKEN_KATI:g})",
        )
        soru = f"«{ad}» skill'i kullanılan işlerde {neden}. Bu skill güncellensin mi?"
        r = suzgec.suz(ayar, soru, s["cozum"], list(SKILL_SECENEKLERI), SKILL_SECENEKLERI[0], konu="skill")
        olay.yaz(ayar.durum_dizini, SORU_OLAYI, skill=ad, sorun=s["sorun"], id=m.id, sonuc=r.karar)
        cevap = f"soru {s['cozum']} (yh sor bekleyen_sorular)" if r.karar == "SOR" else f"önceki karar: {r.metin}"
        satirlar.append(f"SKILL «{ad}»: {neden}; sorun {s['sorun']}, {cevap}")
    return satirlar


# --- Tekrarlayan iş türünde skill üretme önerisi (MOT-KOS-64b, F-0051) ---

URETIM_EN_AZ = 5  # aynı iş türünde skill'siz biten bu kadar iş birikince skill üretimi önerilir
URETIM_OLAYI = "skill_uretim_soru"
URETIM_SECENEKLERI = (
    "Üret: skill-creator ile bu iş türü için proje skill'i kur",
    "Gerek yok, skill'siz sürsün",
    "Sonra sor",
)


def is_turu(kimlik: str) -> str:
    """İş türü = madde kimliğinin alan öneki (`be-ses-12`, `be-ses-12a` → `be-ses`); numarasız kimlik olduğu gibi kalır.
    Harfli alt madde (`71a`) da aynı türdendir; yoksa her alt madde ayrı tür sayılır, eşik dolmaz (MOT-BAS-119)."""
    ad = kimlik.lower()
    on, _, son = ad.rpartition("-")
    return on if on and re.fullmatch(r"\d+[a-z]*", son) else ad


def tekrar_turleri(kayit: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Skill'siz (boş `skill` listeli) biten işler iş türü başına: `sayi`, `madde` (son iş). Alanı olmayan eski olay sayılmaz;
    `skill_uretim_soru` olayı o türün sayacını sıfırlar, aynı iş iki kez sayılmaz."""
    ham: dict[str, dict[str, Any]] = {}
    for k in kayit:
        if k.get("olay") == URETIM_OLAYI and k.get("tur"):
            ham.pop(str(k["tur"]), None)
            continue
        kid = str(k.get("id") or "")
        if not kid or _basari(k) is not True or k.get("skill") != []:
            continue
        d = ham.setdefault(is_turu(kid), {"sayi": 0, "kimlikler": set(), "madde": ""})
        if kid not in d["kimlikler"]:
            d["kimlikler"].add(kid)
            d["sayi"] += 1
        d["madde"] = kid
    return {t: {"sayi": d["sayi"], "madde": d["madde"]} for t, d in ham.items()}


def uretim_adaylari(kayit: list[dict[str, Any]]) -> list[tuple[str, int]]:
    """Skill üretimi önerilecek iş türleri: (tür, skill'siz biten iş sayısı), sayısı en az `URETIM_EN_AZ` olanlar."""
    return sorted((t, d["sayi"]) for t, d in tekrar_turleri(kayit).items() if d["sayi"] >= URETIM_EN_AZ)


# MOT-BAS-155 (ders: Skill önerisi maddesi .claude yazımında kişiye bağlı): skill çözüm maddesi `.claude/skills` yazar
_SKILL_MADDESI = re.compile(r"^Çözüm: Skill (önerisi|sağlığı): «([^»]+)»")


def skill_maddesi(baslik: str) -> tuple[str, str] | None:
    """Skill sorunundan doğan çözüm maddesi: (`önerisi` | `sağlığı`, iş türü ya da skill adı); başka madde None."""
    m = _SKILL_MADDESI.match(baslik.strip())
    return (m.group(1), m.group(2)) if m else None


def skill_paket_satiri(ayar: Ayar, baslik: str) -> str:
    """Skill maddesinin paket satırı: skill zaten varsa (commit durumu ile) yeniden yazılmaz; yoksa ya da güncellenecekse
    ana oturum doğrudan yazar, kişiye kopyalama komutu verilmez (EKO-KSF-10). Skill maddesi değilse boş."""
    from .koruma import _git

    bulunan = skill_maddesi(baslik)
    if bulunan is None:
        return ""
    tur, ad = bulunan
    yol = f".claude/skills/{ad}/SKILL.md"
    var = (ayar.kok / yol).is_file()
    if var and tur == "önerisi":
        rc, durum = _git(ayar.kok, "status", "--porcelain", "--", yol)
        izli, _ = _git(ayar.kok, "ls-files", "--error-unmatch", "--", yol)
        commit = "commit'li" if rc == 0 and izli == 0 and not durum.strip() else "commit'siz"
        return f"skill var: {yol} ({commit}) · yeniden yazma; içeriğini ve andığı yolları doğrula, `yh bitti`"
    return (
        f"skill yazımı: {yol} korunan yol · ana oturum doğrudan yazar, andığı yolları denetle, `yh bitti`; kişiye "
        "kopyalama komutu verme · yazım reddedilirse dolanma, `yh sor` ile izin iste · description yalnız paket kodu "
        f"kalıbıyla tetikler (`{ad.upper()}-`), modül / dosya adı tetik yazılmaz; CLAUDE.md kuralı tekrarlanmaz"
    )


def uretim_oner(ayar: Ayar, kayit: list[dict[str, Any]] | None = None) -> list[str]:
    """Her aday iş türü için `skill` türü sorun açar ve süzgeçli soru sorar: "bu iş türü için skill üretilsin mi?".
    Skill'i kendisi üretmez: üretimi kişi onayıyla ana oturum skill-creator ile yapar. Döner: kişiye gösterilecek satırlar."""
    from . import islem, olay, suzgec
    from .harita import Harita
    from .hata import YhHata

    kayit = kayit if kayit is not None else olay.oku(ayar.durum_dizini)
    turler = tekrar_turleri(kayit)
    satirlar: list[str] = []
    for tur, sayi in uretim_adaylari(kayit):
        if (ayar.kok / ".claude" / "skills" / tur / "SKILL.md").is_file():
            continue  # MOT-BAS-119: bu türün skill'i zaten kurulu; yeniden üretim önerilmez
        h = Harita.yukle(ayar)
        if any(s.durum == "acik" and s.tur == "skill" and f"«{tur}» iş türü" in s.baslik for s in h.sorunlar.values()):
            continue
        try:
            m = h.madde(turler[tur]["madde"])
        except YhHata:
            continue
        s = islem.sorun(
            ayar, m.id, f"Skill önerisi: «{tur}» iş türü tekrarlıyor", "skill", cozum="yeni",
            belirti=f"{sayi} iş skill'siz bitti (eşik: {URETIM_EN_AZ}); aynı tür işe özel skill süreyi kısaltabilir",
        )
        soru = f"«{tur}» iş türünde {sayi} iş skill'siz bitti. Bu tür için skill üretilsin mi?"
        r = suzgec.suz(ayar, soru, s["cozum"], list(URETIM_SECENEKLERI), URETIM_SECENEKLERI[0], konu="skill")
        olay.yaz(ayar.durum_dizini, URETIM_OLAYI, tur=tur, sorun=s["sorun"], id=m.id, sonuc=r.karar)
        cevap = f"soru {s['cozum']} (yh sor bekleyen_sorular)" if r.karar == "SOR" else f"önceki karar: {r.metin}"
        satirlar.append(f"SKILL ÖNERİSİ «{tur}»: {sayi} iş skill'siz; sorun {s['sorun']}, {cevap}")
    return satirlar


# --- Makine profili (MOT-KOS-139a): işçi sayısına göre test süresi, CPU ve RAM ölçümü kayda girer ---

PROFIL_DOSYASI = "makine-profil.jsonl"


def ram_gb() -> float | None:
    """Toplam RAM (GB); öğrenilemezse None. Yalnız standart kitaplık."""
    try:
        if os.name == "nt":
            import ctypes

            class _Bellek(ctypes.Structure):
                _fields_ = [("uzunluk", ctypes.c_ulong), ("yuk", ctypes.c_ulong), ("toplam", ctypes.c_ulonglong),
                            ("bos", ctypes.c_ulonglong), ("sw_t", ctypes.c_ulonglong), ("sw_b", ctypes.c_ulonglong),
                            ("sa_t", ctypes.c_ulonglong), ("sa_b", ctypes.c_ulonglong), ("g", ctypes.c_ulonglong)]

            b = _Bellek()
            b.uzunluk = ctypes.sizeof(_Bellek)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(b)):
                return None
            return float(round(b.toplam / 1024**3, 1))
        sysconf: Any = getattr(os, "sysconf")  # noqa: B009
        return float(round(sysconf("SC_PAGE_SIZE") * sysconf("SC_PHYS_PAGES") / 1024**3, 1))
    except (OSError, ValueError, AttributeError):
        return None


def makine_adi() -> str:
    import platform

    return platform.node() or "bilinmiyor"


def profil_kaydi(isci: int, sure_sn: float, test_sayisi: int | None = None, sha: str = "", cpu_yuk: float | None = None,
                 makine: str | None = None, simdi: datetime | None = None) -> dict[str, Any]:
    """Tek ölçüm: bu makinede `isci` işçiyle tam takım `sure_sn` sürdü. cpu_yuk: ortalama CPU yüzdesi (biliniyorsa)."""
    return {
        "zaman": (simdi or datetime.now(UTC)).isoformat(),
        "makine": makine or makine_adi(),
        "cpu": os.cpu_count(),
        "ram_gb": ram_gb(),
        "isci": isci,
        "sure_sn": round(sure_sn, 1),
        "test": test_sayisi,
        "sha": sha,
        "cpu_yuk": cpu_yuk,
    }


def profil_yaz(ayar: Ayar, kayit: dict[str, Any]) -> Path:
    yol = ayar.durum_dizini / PROFIL_DOSYASI
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return yol


def profil_oku(ayar: Ayar) -> list[dict[str, Any]]:
    yol = ayar.durum_dizini / PROFIL_DOSYASI
    if not yol.is_file():
        return []
    sonuc: list[dict[str, Any]] = []
    for satir in yol.read_text(encoding="utf-8").splitlines():
        try:
            k = json.loads(satir)
        except ValueError:
            continue
        if isinstance(k, dict) and isinstance(k.get("makine"), str) and isinstance(k.get("isci"), int) \
                and isinstance(k.get("sure_sn"), int | float):
            sonuc.append(k)
    return sonuc


def profil_ozeti(kayit: list[dict[str, Any]]) -> dict[str, dict[int, float]]:
    """Makine → {işçi sayısı: en son ölçülen süre (sn)}."""
    o: dict[str, dict[int, float]] = {}
    for k in sorted(kayit, key=lambda x: str(x.get("zaman", ""))):
        o.setdefault(k["makine"], {})[k["isci"]] = float(k["sure_sn"])
    return o


def profil_metni(kayit: list[dict[str, Any]]) -> str:
    if not kayit:
        return "makine profili yok"
    son = {k["makine"]: k for k in sorted(kayit, key=lambda x: str(x.get("zaman", "")))}
    satirlar = []
    for makine, sureler in sorted(profil_ozeti(kayit).items()):
        k = son[makine]
        ram = f", {k['ram_gb']} GB" if k.get("ram_gb") else ""
        dizi = ", ".join(f"{i} işçi {round(s)} sn" for i, s in sorted(sureler.items(), reverse=True))
        satirlar.append(f"{makine} ({k.get('cpu')} çekirdek{ram}): {dizi}")
    return "\n".join(satirlar)


def en_iyi_isci(kayit: list[dict[str, Any]], makine: str) -> int | None:
    """Bu makinede ölçülen en kısa süreli işçi sayısı; ölçüm yoksa None."""
    s = profil_ozeti(kayit).get(makine)
    return min(s, key=lambda i: s[i]) if s else None
