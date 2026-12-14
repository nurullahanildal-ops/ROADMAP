# OpenCode token toplamı eksik ve kırılgan

`kullanim.py` içindeki `topla(ndjson)` OpenCode `run --format json` çıktısındaki `step_finish` parçalarının token
toplamını çıkarıyor. Sorunlar:

- JSON olmayan satırda (uyarı, boş satır) çöküyor; bu satırlar atlanmalı.
- Tür `step_finish` de `step-finish` de olabilir; tür üst düzeyde ya da `part` içinde olabilir.
- `reasoning` token'ları `cikti`ya eklenmeli.
- `tokens.cache.read` → `cache_okuma`, `tokens.cache.write` → `cache_yazma` toplanmıyor.
- Eksik alan 0 sayılmalı.

Örnek satır: `{"type":"step_finish","part":{"type":"step-finish","tokens":{"input":10,"output":2,"reasoning":1,"cache":{"read":5,"write":0}}}}`
