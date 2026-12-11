# Taşınan depoda eski klasörden yazılmaz

- Tarih: 2026-12-11

## Belirti
Depo yeni yere taşındıktan sonra oturum eski klasörde açıldı; yh kapat eski kopyaya yazdı

## Sebep
Eski klasör karantinaya kadar yerinde duruyor, kanca ve imleç hâlâ çalışıyor; açılış satırı hangi kopyada olduğunu söylemiyor

## Çözüm
İşe başlamadan git -C <yeni yol> log -1 ile iki kopyayı karşılaştır; eski kopyadaki kendi değişikliğini git diff + git apply -R ile geri al, işi yeni yerde yap

## Nasıl yakalanır
Açılışta .yolharitasi.toml yolu ile ~/.claude.json proje kaydı farklıysa uyar; eski klasörde git status kirliyse dur
