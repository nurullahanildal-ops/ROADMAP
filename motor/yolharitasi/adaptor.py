"""Sağlayıcıdan bağımsız ince `/yh*` adaptör üreteci (Antigravity, OpenCode, Codex, resmi `claude -p`).

Komut mantığı kopyalanmaz: her adaptör yalnızca ilgili kanonik skill/komut belgesini ve tek `yh` Python CLI /
`--json` sözleşmesini çağıran ince bir yönlendiricidir.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEPO = Path(__file__).resolve().parent.parent.parent

AKISLAR: tuple[tuple[str, str, str, str], ...] = (
    (
        "yh",
        "Kaldığın yerden sür, harita/plan eksikse amaca göre yh-kur başlat, işi kanıtla kapat",
        "commands/yh.md",
        "yh kur --tespit --json · yh sor durum --json · yh sor kaldigimiz_yer · yh sec <girdi> --basla · yh devir",
    ),
    (
        "yh-kos",
        "Koşu yönetimi: başlat, durum izle, durdur veya hız ayarla",
        "commands/yh-kos.md",
        "yh kos devret --kip gece · yh kos durum · yh kos dur --kisi · yh kos hiz <1|2|3|oto>",
    ),
    (
        "yh-kur",
        "Projeyi salt okuma tespit/keşfet ve amaca göre kişi onayıyla yol haritasına kaydet",
        "skills/yh-kur/SKILL.md",
        'yh kur --tespit <yol> --json · yh kur --kesif <yol> · yh kur --otomatik <yol> --amac "<amaç>" --onay · yh yarim --hepsi'
        ' · yh proje ekle <yol> --grup <grup> · yh proje izin-esitle',
    ),
    (
        "yh-fikir",
        "Yeni fikri salt-okuma araştır, soru turuyla netleştir ve haritaya yerleştir",
        "commands/yh-fikir.md",
        "yh proje coz · yh sor benzer · yh sor --kisiye · yh fikir · yh fikir dogrula · yh fikir yerlestir",
    ),
    (
        "yh-soru",
        "Ters giden konuyu kanıtla teşhis et, kök nedeni bul ve fikre devret",
        "commands/yh-soru.md",
        "yh teshis · yh sor --kisiye · yh sorgula bulgu --dosya · yh sorgula uygula",
    ),
    (
        "yh-sorgula",
        "Yanlış kararı ve yanıltıcı belgeyi kod yazılmadan kanıtla yakala",
        "commands/yh-sorgula.md",
        "yh sorgula tara · yh sorgula paket --ajan · yh sorgula bulgu --dosya · yh sorgula uygula",
    ),
    (
        "yh-yapilanlar",
        "Yapılanları sade Türkçe ile özetle ve teknik terim denetiminden geçir",
        "commands/yh-yapilanlar.md",
        "yh yapilanlar [--tum] --json · yh yapilanlar --denetle",
    ),
    (
        "yh-ikinci",
        "Canlı koşuyu durdurmadan seçilen maddeyi çakışma denetimiyle yürüt",
        "commands/yh-ikinci.md",
        "yh ikinci <KOD> --denetle --json · yh ikinci <KOD> [--onay] · yh bitti <KOD> --kanit",
    ),
)


@dataclass(frozen=True)
class SaglayiciProfili:
    kimlik: str
    ad: str
    plan_araci: str
    soru_araci: str
    alt_ajan: str
    katman_notu: str


SAGLAYICILAR: dict[str, SaglayiciProfili] = {
    "antigravity": SaglayiciProfili(
        kimlik="antigravity",
        ad="Antigravity (Gemini 4 Neon / Hydrogen)",
        plan_araci="Salt okuma inceleme yap; planı özetle ve kullanıcı onayı olmadan yazma.",
        soru_araci="Önce `yh sor --kisiye` süzgecini çalıştır; yalnız `SOR` gelenleri `ask_question` ile tek turda sor.",
        alt_ajan="Bilgi asimetrisi veya uzun araştırma gerektiğinde `invoke_subagent` kullan.",
        katman_notu="Varsayılan katman: `k1_hydrogen` (hızlı) / `k2_neon` (derin).",
    ),
    "opencode": SaglayiciProfili(
        kimlik="opencode",
        ad="OpenCode (Yerel Qwen4-35B-A3B + OmniRoute)",
        plan_araci="Salt okuma keşif/plan özeti üret; kullanıcı onayı gelmeden dosya değiştirme.",
        soru_araci="Önce `yh sor --kisiye` çalıştır; `SOR` gelenleri numaralı metin listesiyle sor.",
        alt_ajan="Ayrı inceleme gerektiğinde yerel `Qwen4-35B-A3B` (`127.0.0.1:8091`) veya `OmniRoute` tek-tur çağrısı kullan.",
        katman_notu="Varsayılan katman: `k0a_yerel` / `k0b_omniroute`.",
    ),
    "codex": SaglayiciProfili(
        kimlik="codex",
        ad="Codex CLI",
        plan_araci="Yazım öncesi salt okuma kontrolü ve kısa plan özeti ver; onaysız yan etki üretme.",
        soru_araci="`yh sor --kisiye` sonucunda `SOR` çıkarsa net seçeneklerle kullanıcıya sor ve dur.",
        alt_ajan="Gerekirse yalıtılmış tek-tur alt görev aç; sonucu JSON sözleşmesiyle `yh`'ye aktar.",
        katman_notu="Varsayılan katman: `k3b_codex`.",
    ),
    "claude-p": SaglayiciProfili(
        kimlik="claude-p",
        ad="Resmi claude -p (Non-Interactive CLI)",
        plan_araci="Etkileşimsiz modda salt okuma adımları yürüt; onay gerektiren yazımlarda `SOR` üretip dur.",
        soru_araci="`yh sor --kisiye` → `OTONOM`/`CEVAP` ise devam et, `SOR` ise soruyu kutuya bırak ve dur.",
        alt_ajan="Sürücü alt oturumu (`YH_KOS_SURUCU=1`) tek maddeyi kanıtla kapatır; alt ajan zinciri açmaz.",
        katman_notu="Varsayılan katman: `k3a_claude`.",
    ),
}


def adaptor_metni(saglayici: str, akis: str, yh_komut: str = "py -3 <ROADMAP>/yh.py") -> str:
    """Tek bir (sağlayıcı, akış) çifti için ince adaptör Markdown metni üretir (mantık kopyalamaz)."""
    if saglayici not in SAGLAYICILAR:
        raise ValueError(f"bilinmeyen sağlayıcı: {saglayici}")
    bul = next((x for x in AKISLAR if x[0] == akis), None)
    if bul is None:
        raise ValueError(f"bilinmeyen akış: {akis}")
    ad, ozet, kaynak, cli_uc = bul
    p = SAGLAYICILAR[saglayici]
    return "\n".join([
        "---",
        f"description: \"/{ad} ({p.ad}) — {ozet}\"",
        f"provider: {p.kimlik}",
        f"canonical: {kaynak}",
        "---",
        "",
        f"# /{ad} — {p.ad} İnce Adaptörü",
        "",
        f"- **Tek kaynak akış:** `{kaynak}` + `skills/yh/SKILL.md` (`skills/yh/reference/saglayicilar.md`).",
        f"- **CLI / JSON sözleşmesi:** `{yh_komut}` → `{cli_uc}`.",
        f"- **Plan ve onay:** {p.plan_araci}",
        f"- **Soru turu:** {p.soru_araci}",
        f"- **Alt ajan:** {p.alt_ajan}",
        f"- **Yönlendirme:** {p.katman_notu} Yıkıcı git/silme/push işlemleri onaysız çalışmaz.",
        "",
    ])


def hepsini_uret(hedef_kok: Path | None = None, yh_komut: str = "py -3 <ROADMAP>/yh.py") -> list[Path]:
    """Bütün sağlayıcılar ve 8 `/yh*` akışı için ince adaptör dosyalarını yazar."""
    kok = hedef_kok or (DEPO / "araclar" / "adaptorler")
    yazilan: list[Path] = []
    for saglayici in SAGLAYICILAR:
        dizin = kok / saglayici
        dizin.mkdir(parents=True, exist_ok=True)
        for akis, _, _, _ in AKISLAR:
            yol = dizin / f"{akis}.md"
            yol.write_text(adaptor_metni(saglayici, akis, yh_komut), encoding="utf-8", newline="\n")
            yazilan.append(yol)
    return yazilan
