"""VAREZ + Yol Haritası tek ortak AI ajan yürütme çekirdeği (`yh_ajan`).

Desteklenen sağlayıcılar:
- `claude`      — Claude Code CLI (`claude -p --output-format stream-json`)
- `gemini`      — Antigravity Gemini 4 CLI (`agy -p`) veya resmi `gemini` CLI
- `codex`       — OpenAI Codex CLI (`codex exec --json -`)
- `opencode`    — OpenCode CLI (`opencode run --format json`, OmniRoute + yerel modeller)
- `direct_http` — Loopback OpenAI-uyumlu HTTP (`127.0.0.1:8091` Qwen4, `1234` LM Studio, `20128` OmniRoute)
"""

from .adaptorler import (
    ClaudeAdaptoru,
    CodexAdaptoru,
    DirectHTTPAdaptoru,
    GeminiAdaptoru,
    OpenCodeAdaptoru,
    adaptor_al,
    claude_stream_json_cevir,
)
from .guvenlik import YasakYolBekcisi, arac_yolu_bul, gizli_icerir_mi, guvenli_calistir, temiz_ortam
from .kota import KotaDefteri, ev_dizini, kasa_anahtar_oku, kisi_ayar_oku
from .secici import (
    SaglikOnbellegi,
    YetenekDefteri,
    adaylari_puanla,
    canli_yerel_uc_bul,
    gorev_profili_cikar,
    yerel_llm_sinifla,
)
from .tipler import (
    CLI_MOTORLAR,
    DIS_KATMANLAR,
    GUVENILIR_CLI_MOTORLAR,
    IS_TURLERI,
    KADEMELER,
    KATMAN_SIRASI,
    MOTORLAR,
    SOZLESME_SURUMU,
    VARSAYILAN_OTO_SIRA,
    YEREL_KATMANLAR,
    AdaySkoru,
    AjanHatasi,
    AjanIstegi,
    AjanOlay,
    AjanSonucu,
    GorevProfili,
    OlayDinleyici,
    RotaAdayi,
    RotaKarari,
    SaglayiciAdaptoru,
    SaglayiciDurumu,
)
from .yerel_dongu import DirectToolLoop
from .yonlendirici import YonlendirmePolitikasi, calistir, devir_paketi_hazirla, rotala, yokla_hepsi

__all__ = [
    "CLI_MOTORLAR",
    "DIS_KATMANLAR",
    "GUVENILIR_CLI_MOTORLAR",
    "IS_TURLERI",
    "KADEMELER",
    "KATMAN_SIRASI",
    "MOTORLAR",
    "SOZLESME_SURUMU",
    "VARSAYILAN_OTO_SIRA",
    "YEREL_KATMANLAR",
    "AdaySkoru",
    "AjanHatasi",
    "AjanIstegi",
    "AjanOlay",
    "AjanSonucu",
    "ClaudeAdaptoru",
    "CodexAdaptoru",
    "DirectHTTPAdaptoru",
    "DirectToolLoop",
    "GeminiAdaptoru",
    "GorevProfili",
    "KotaDefteri",
    "OlayDinleyici",
    "OpenCodeAdaptoru",
    "RotaAdayi",
    "RotaKarari",
    "SaglayiciAdaptoru",
    "SaglayiciDurumu",
    "SaglikOnbellegi",
    "YasakYolBekcisi",
    "YetenekDefteri",
    "YonlendirmePolitikasi",
    "adaylari_puanla",
    "adaptor_al",
    "arac_yolu_bul",
    "calistir",
    "canli_yerel_uc_bul",
    "claude_stream_json_cevir",
    "devir_paketi_hazirla",
    "ev_dizini",
    "gizli_icerir_mi",
    "gorev_profili_cikar",
    "guvenli_calistir",
    "kasa_anahtar_oku",
    "kisi_ayar_oku",
    "rotala",
    "temiz_ortam",
    "yerel_llm_sinifla",
    "yokla_hepsi",
]
