"""Yarım hatta toplama (MOT-BAS-36a, F-0027, TASARIM §25 / §28): envanter, öneri, tek soru, onayla uygula.

`yh yarim topla --uygula --tur --dugum <ID>` hattın ayıklamadan önceki adımıdır. Git envanteri (dal, stash, worktree,
commit'siz iş) ve kopya / yedek klasörler çıkar (salt okuma, `_durum/toplama.json`), kalem başına öneri yazılır. Ölü ve kopya
kod taraması `uvx` / `npx` ister (ilk çalışmada ağdan indirir): hatta kendiliğinden koşmaz, kişi isteğiyle `yh toplama-olu`,
`yh toplama-kopyakod`; daha önce çıkmış kalemleri öneriye girer. Kararı verilmemiş kalemler tek soruda kişiye gider (karar
maddesi `ice:: topla:karar:<düğüm>:<imza>`; `--tur` ile onay turuna ertelenir). Önerisi `kişiye` olan kalem soruya girmez:
ne yapılacağı elle seçilir (kokpit toplama paneli). Cevap: `öneri` (hepsi onay) · `hiçbiri` (hepsi ret) ·
`<KALEM> ret, <KALEM> onay` (yazılmayan öneride). Cevap gelince (`--onay` ya da onay turu) kararlar
`_durum/toplama_onay.json`a yazılır, onaylı kalemler `toplama_uygula` ile uygulanır (arşiv etiketi + bundle önce, her
adımdan sonra taban testi, kırmızıda geri). Uygulama koşamazsa (taban komutu yok, git yok) neden yazılır, kararlar kalır.

Devir: açık git dalı toplama envanterindeyse ayıklama onu sormaz (`devredilen_dallar`), dalın yaprağına toplama kararı not
olarak yazılır: aynı dal iki kez sorulmaz. Git deposu değilse git kalemi çıkmaz, adım yine kaydolur.
"""

from __future__ import annotations

import hashlib
import re
from datetime import date
from typing import Any

from . import olay, toplama
from .ayar import Ayar
from .bicim import BITMIS
from .harita import Harita
from .hata import YhHata
from .metin import sade

KARAR_ON = "topla:karar:"
SECENEKLER = ["öneri", "hiçbiri", "değişiklikle: <KALEM> ret, <KALEM> onay …"]
HEPSI = frozenset({"oneri", "oneriyle", "hepsi", "tamami", "tumu", "onayla", "onay", "evet", "tamam", "olur", "uygula"})
HICBIRI = frozenset({"hicbiri", "hayir", "dokunma"})
KARAR_SOZ = {"onay": "onay", "onayla": "onay", "evet": "onay", "ret": "ret", "red": "ret", "reddet": "ret", "hayir": "ret"}
ELLE = "kisiye"
SONRAKI = "ayıklama (MOT-BAS-2f): yh yarim ayikla --uygula --tur --dugum <ID>"
OLU_IPUCU = "ölü / kopya kod: kişi isteğiyle yh toplama-olu, yh toplama-kopyakod (uvx / npx ilk çalışmada indirir)"


def _veri(ayar: Ayar) -> dict[str, Any]:
    v = toplama._json(toplama.veri_yolu(ayar))
    return v if isinstance(v, dict) else {}


def devredilen_dallar(ayar: Ayar) -> set[str]:
    """Toplama envanterindeki dal adları: ayıklama bunları sormaz (MOT-BAS-36a)."""
    return {
        str(k.get("ad"))
        for k in _veri(ayar).get("kalemler") or []
        if isinstance(k, dict) and k.get("tur") == "dal" and k.get("ad")
    }


def envanter_yaz(ayar: Ayar) -> dict[str, Any]:
    """Salt okuma envanter (git + kopya klasör) `toplama.json`a, sonra öneri. {git, kopya, notlar}."""
    from . import toplama_git, toplama_kopya, toplama_oneri

    if ayar.salt_okuma:
        raise YhHata("okuma kipinde toplama envanteri yazılmaz")
    notlar: list[str] = []
    zaman = olay.simdi()
    git = 0
    try:
        env = toplama_git.envanter(ayar)
    except YhHata as e:
        notlar.append(f"git kalemi yok: {e}")
    else:
        toplama_git.yaz(ayar, env, zaman)
        git = len(toplama_git.kalemler(env))
    kenv = toplama_kopya.envanter(ayar)
    toplama_kopya.yaz(ayar, kenv, zaman)
    toplama_oneri.oner(ayar)
    return {"git": git, "kopya": len(kenv["kopya"]), "notlar": notlar}


def sorulacak(ayar: Ayar) -> list[dict[str, Any]]:
    """Kararı verilmemiş, önerisi kişiye olmayan kalemler (envanter sırasıyla)."""
    p = toplama.panel(ayar)
    if p is None:
        return []
    return [k for k in p["kalemler"] if not k["karar"] and k["oneri"] != ELLE]


def elle(ayar: Ayar) -> list[dict[str, Any]]:
    p = toplama.panel(ayar)
    return [k for k in (p or {}).get("kalemler", []) if not k["karar"] and k["oneri"] == ELLE]


def imza(liste: list[dict[str, Any]]) -> str:
    return hashlib.sha256("\n".join(f"{k['id']}\t{k['oneri']}" for k in liste).encode("utf-8")).hexdigest()[:12]


def karar_maddesi(h: Harita, dugum: str) -> Any:
    did = h.madde(dugum).id
    acik = [
        m for m in h.maddeler.values() if str(m.deger("ice") or "").startswith(f"{KARAR_ON}{did}:") and h.etkin(m) not in BITMIS
    ]
    return acik[-1] if acik else None


def _soru_metni(liste: list[dict[str, Any]]) -> str:
    gruplar: dict[str, list[dict[str, Any]]] = {}
    for k in liste:
        gruplar.setdefault(k["oneri_ad"], []).append(k)
    parca = "; ".join(f"{ad} {len(g)}: " + ", ".join(f"{k['id']} ({k['neden']})" for k in g) for ad, g in gruplar.items())
    return (
        f"Dağınık işi toplama: {len(liste)} kalem için öneri: {parca}. Öneri uygulansın mı? Onaylanan kalem uygulanır: önce "
        "arşiv etiketi + bundle (geri alınır: yh toplama-geri), her adımdan sonra taban testi, kırmızıda adım geri. "
        "Cevap: öneri | hiçbiri | değişiklik (<KALEM> ret, <KALEM> onay; yazılmayan öneride kalır)."
    )[:1500]


def sor(ayar: Ayar, dugum: str) -> str:
    """Kararı verilmemiş kalemler tek soruda: karar maddesi açılır (ya da var olan yeniden sorulur)."""
    from . import islem
    from .bicim import alan_yaz, not_yaz
    from .bulgular import _alanlari_sil
    from .suzgec import suz

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    liste = sorulacak(ayar)
    if not liste:
        raise YhHata(f"{dm.kod}: sorulacak toplama kalemi yok (önce yh yarim topla --uygula)")
    km = karar_maddesi(h, dm.id)
    if km is not None and km.kutu == "?":
        raise YhHata(f"{km.kod} zaten kişide bekliyor (yh sor bekleyen_sorular)")
    im = imza(liste)
    if km is not None:
        _alanlari_sil(ayar, km.id, {"secenek", "oneri", "karar"})
    else:
        kid = islem.ekle(
            ayar,
            dm.alan.kod,
            f"Toplama kararı: {len(liste)} kalem dal · stash · commit'siz iş · kopya klasör ({dm.kod})",
            bulundu=dm.id,
            alanlar={
                "kisi": "karar",
                "ice": f"{KARAR_ON}{dm.id}:{im}",
                "not": "tek turda soru (MOT-BAS-36a)",
                "sade": "Dağınık iş tek ana dala toplanmadan önce kişi öneriyi onaylar.",
            },
        )
        km = Harita.yukle(ayar).madde(kid)
    suz(
        ayar,
        _soru_metni(liste),
        str(km.kod),
        list(SECENEKLER),
        SECENEKLER[0],
        tur="plan",
        konu="yarim_toplama",
        geri_donussuz=True,
    )
    with olay.Kilit(ayar.durum_dizini):
        mm = Harita.yukle(ayar).madde(km.id)
        alan_yaz(mm.alan.satirlar, mm, "imza", im)
        not_yaz(mm.alan.yol, mm.alan.satirlar)
    return f"{km.kod} [?] tek soru kişiye: {len(liste)} toplama kalemi"


def secimler(liste: list[dict[str, Any]], cevap: str) -> dict[str, str]:
    """Cevaptan kalem → onay | ret. Anlaşılmazsa YhHata."""
    t = [x.strip(".,:;!()") for x in re.split(r"[\s,;:]+", sade(cevap)) if x.strip(".,:;!()")]
    if not t:
        raise YhHata("cevap boş")
    oneri = {k["id"]: "onay" for k in liste}
    kodlar = {sade(k["id"]): k["id"] for k in liste}
    on_ek = t[0] in KARAR_SOZ and len(t) > 1 and t[1] in kodlar  # "ret: K K; onay: K" biçimi
    degis: dict[str, str] = {}
    bekleyen: list[str] = []
    secim = ""
    for x in t:
        if x in kodlar:
            if on_ek and secim:
                degis[kodlar[x]] = secim
            else:
                bekleyen.append(kodlar[x])
        elif x in KARAR_SOZ:
            if on_ek:
                secim = KARAR_SOZ[x]
            else:
                degis.update(dict.fromkeys(bekleyen, KARAR_SOZ[x]))
                bekleyen = []
    if degis:
        return {**oneri, **degis}
    if t[0] in HICBIRI:
        return dict.fromkeys(oneri, "ret")
    if t[0] in HEPSI:
        return oneri
    raise YhHata("cevap anlaşılmadı: öneri | hiçbiri | <KALEM> ret, <KALEM> onay")


def _dal_yapraklarina(ayar: Ayar, secim: dict[str, str], liste: list[dict[str, Any]], iz: str) -> int:
    """Kararı verilen dalın yarım yaprağına (`ice:: yarim:gitdal:<ad>`) toplama notu: ayıklama onu bir daha sormaz."""
    from . import islem

    adlar = {k["ad"]: k for k in liste if k["tur"] == "dal" and k["id"] in secim}
    n = 0
    for m in Harita.yukle(ayar).maddeler.values():
        ice = str(m.deger("ice") or "")
        k = adlar.get(ice.removeprefix("yarim:gitdal:")) if ice.startswith("yarim:gitdal:") else None
        if k is None or m.kutu not in " /":
            continue
        islem._alan(ayar, m.id, "not", f"toplama: {k['id']} {k['oneri_ad']}, karar {secim[k['id']]} ({iz})")
        n += 1
    return n


def _uygula(ayar: Ayar, dugum: str) -> str:
    from . import toplama_uygula

    try:
        s = toplama_uygula.uygula(ayar, onay=True, dugum=dugum)
    except (YhHata, PermissionError) as e:
        return f"uygulanmadı: {e}; kararlar kayıtlı, nedeni giderince: yh toplama-uygula --onay --dugum {dugum}"
    return toplama_uygula.metin(s)


def onay(ayar: Ayar, dugum: str) -> str:
    """Kişinin cevabını uygular: kalem kararları yazılır, karar maddesi kapanır, onaylılar `toplama_uygula` ile uygulanır."""
    from . import islem
    from .bilgi import kararlar_bul

    h = Harita.yukle(ayar)
    dm = h.madde(dugum)
    km = karar_maddesi(h, dm.id)
    if km is None:
        raise YhHata(f"{dm.kod}: açık toplama kararı yok (yh yarim topla --uygula --dugum {dm.kod})")
    if km.kutu == "?":
        raise YhHata(f'{km.kod} kişi cevabı bekliyor: yh cevap {km.kod} "öneri" | "hiçbiri" | "<KALEM> ret"')
    kid = km.deger("karar")
    if not kid:
        raise YhHata(f"{km.kod}: cevap yok; önce yh yarim topla --sor --dugum {dm.kod}")
    liste = sorulacak(ayar)
    if imza(liste) != str(km.deger("imza") or ""):
        raise YhHata(f"kalemler sorulduktan sonra değişti: yh yarim topla --sor --dugum {dm.kod} (yeniden)")
    secim = secimler(liste, kararlar_bul(ayar, str(kid)).cevap)
    iz = f"kişi {kid} {date.today().isoformat()}"
    for kalem, karar in secim.items():
        toplama.karar_yaz(ayar, kalem, karar, iz)
    dal = _dal_yapraklarina(ayar, secim, liste, iz)
    say = {s: sum(v == s for v in secim.values()) for s in ("onay", "ret")}
    ozet = f"{say['onay']} onay, {say['ret']} ret"
    islem._alan(ayar, km.id, "onay", iz)
    islem.bitti(ayar, km.id, f"kişi: {kid} · {ozet}")
    olay.yaz(ayar.durum_dizini, "yarim_topla_onay", dugum=dm.id, karar=kid, **say)
    st = [f"{km.kod} kapandı ({kid}): {ozet}" + (f" · {dal} dal yaprağına not" if dal else "")]
    st.append(_uygula(ayar, dm.kod) if say["onay"] else "uygulanacak onaylı kalem yok")
    st.append(f"Sıradaki: {SONRAKI}")
    return "\n".join(st)


def metin(sonuc: dict[str, Any] | None, liste: list[dict[str, Any]], elle_: list[dict[str, Any]], soru: str = "") -> str:
    st = ["# Toplama (MOT-BAS-36a)", ""]
    if sonuc is not None:
        st.append(f"Envanter: {sonuc['git']} git kalemi (dal, stash, worktree, commit'siz iş), {sonuc['kopya']} kopya klasör")
        st += [f"- {n}" for n in sonuc["notlar"]]
    st.append(f"Kararı bekleyen: {len(liste)} · elle seçilecek (öneri kişiye): {len(elle_)}")
    for k in liste[:40]:
        st.append(f"- {k['id']} [{k['tur']}] {k['ad'][:60]} · öneri: **{k['oneri_ad']}** ({k['neden']})")
    for k in elle_[:20]:
        st.append(f"- elle: {k['id']} [{k['tur']}] {k['ad'][:60]} ({k['neden']})")
    st.append(OLU_IPUCU)
    if soru:
        st.append(soru)
        st.append('Cevap: yh cevap <karar maddesi> "öneri" | "hiçbiri" | "<KALEM> ret"; sonra yh yarim topla --onay --dugum <ID>')
    elif sonuc is not None:
        st.append(f"Kişiye soru yok: kararı bekleyen kalem yok · sıradaki: {SONRAKI}")
    else:
        st.append("Sıradaki: yh yarim topla --uygula --dugum <ID> (envanter + öneri; kalemler tek soruda kişiye)")
    return "\n".join(st)[:4096]


def calistir(ayar: Ayar, dugum: str | None, uygula_: bool, sor_: bool, onay_: bool) -> str:
    if (uygula_ or sor_ or onay_) and not dugum:
        raise YhHata("--dugum <ID> gerekli (toplamanın bağlandığı madde, bulundu::)")
    if onay_:
        assert dugum
        return onay(ayar, dugum)
    if sor_:
        assert dugum
        return sor(ayar, dugum)
    if not uygula_:
        return metin(None, sorulacak(ayar), elle(ayar))
    assert dugum
    sonuc = envanter_yaz(ayar)
    liste = sorulacak(ayar)
    soru = ""
    if liste:
        h = Harita.yukle(ayar)
        km = karar_maddesi(h, dugum)
        if km is not None and (km.kutu == "?" or km.deger("karar")):
            soru = f"{km.kod} zaten soruldu: cevap bekliyor ya da yh yarim topla --onay --dugum {dugum}"
        else:
            soru = sor(ayar, dugum)
    return metin(sonuc, liste, elle(ayar), soru)
