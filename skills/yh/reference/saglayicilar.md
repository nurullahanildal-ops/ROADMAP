# Sağlayıcıdan Bağımsız `/yh` Protokol Eşlemesi

Tüm `/yh`, `/yh-kos`, `/yh-kur`, `/yh-fikir`, `/yh-soru`, `/yh-sorgula`, `/yh-yapilanlar`, `/yh-ikinci` akışları tek çekirdek `yh` Python CLI / `--json` sözleşmesini çağırır. Komut mantığı kopyalanmaz; her sağlayıcı yalnızca kendi araç primitifini aşağıdaki eşlemeye göre kullanır:

| Soyut Adım | Claude Code | Antigravity (`Gemini 4 Neon` / `Hydrogen`) | OpenCode (`Qwen4-35B-A3B` + `OmniRoute`) | Codex / Resmi `claude -p` |
|---|---|---|---|---|
| **CLI Çağrısı** | `py -3 <ROADMAP>/yh.py …` | `run_command` → `py -3 <ROADMAP>/yh.py …` | shell tool → `py -3 <ROADMAP>/yh.py …` | shell / CLI → `py -3 <ROADMAP>/yh.py …` |
| **Durum / Harita JSON** | `yh sor durum --json` | `yh sor durum --json` | `yh sor durum --json` | `yh sor durum --json` |
| **Salt-Okuma Plan → Onay** | `EnterPlanMode` → `ExitPlanMode` | Yalnız okuma araçlarıyla plan sun, açık onay bekle | Salt okuma özeti yaz, numaralı onay al | `--kuru` / salt okuma plan çıktısı (onaysız yazma yok) |
| **Soru Turu** | `yh sor --kisiye …` → `AskUserQuestion` | `yh sor --kisiye …` → `ask_question` | `yh sor --kisiye …` → numaralı metin sorusu | `yh sor --kisiye …` → yapılandırılmış soru çıktısı (`SOR` ise dur) |
| **Alt Ajan / Bilgi Asimetrisi** | `Agent` / `claude -p` | `invoke_subagent` (`research` / `self`) | Yerel `Qwen4-35B-A3B` / `OmniRoute` tek-tur alt çağrı | Ayrı non-interactive `codex` / `claude -p` oturumu |
| **Güvenlik Sınırı** | Kanca + `yh` CLI | `yh` CLI doğrulaması + açık onay (push/silme/kurulum yok) | `yh` CLI doğrulaması + yıkıcı git yasak | `yh` CLI doğrulaması + `--onay` olmadan yan etki yok |

## Kurallar

1. **Tek kaynak:** İş mantığı `motor/yolharitasi/` ve `skills/yh/` içindedir; sağlayıcı dosyaları (`araclar/adaptorler/<saglayici>/`) yalnızca 10–18 satırlık ince yönlendiricilerdir.
2. **Model bağımsızlığı:** `yh kos yurut <ID> --oturum <katman>` çağrısında sağlayıcı adı yerine `.yolharitasi.toml [yonlendirme]` katmanı (`k0a_yerel`, `k0b_omniroute`, `k1_hydrogen`, `k2_neon`, `k3a_claude`, `k3b_codex`) geçilebilir.
3. **JSON önceliği:** Makine/ajan okumalarında her zaman `--json` uçları (`yh sor durum --json`, `yh sor projeler --json`, `yh kutu --json`, `yh gorevler --json`, `yh ikinci <ID> --denetle --json`, `yh operasyon --json`) tercih edilir.
