# Yeni .claude/agents tipi açık oturumda yüklenmez

- Tarih: 2026-11-27

## Belirti
[soylendi] Agent subagent_type yh-isci: Agent type 'yh-isci' not found (dosya yazıldıktan hemen sonra, aynı oturum)

## Sebep
[soylendi] Claude Code ajan tiplerini oturum açılışında okur; oturum içinde yazılan .claude/agents/*.md o oturumda görünmez

## Çözüm
[soylendi] Tipi yazan madde deneme kabulünü yeni oturuma bırakır; kos.md/yh-kos: tip yoksa general-purpose + sözleşme yedeği

## Nasıl yakalanır
[soylendi] MOT-KOS-4 (2026-11-27); Agent hata iletisindeki mevcut tip listesi
