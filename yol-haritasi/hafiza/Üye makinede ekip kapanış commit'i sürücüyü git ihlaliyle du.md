# Üye makinede ekip kapanış commit'i sürücüyü git ihlaliyle durdurur

- Tarih: 2026-12-06

## Belirti
[soylendi] Laptop (ekip üye) koşusu MOT-EKP-5a bitince 'DUR git ihlali: HEAD hareket etti: commit: yh ekip: MOT-EKP-5a …' ile durdu; madde dalda [x] ama dal itilmedi, sahiplik kalktı sanıldı

## Sebep
[soylendi] İşçinin 'yh kos kaydet'i ekip_kos.kapat ile madde dalına 'yh ekip: KOD' commit'i atar; koruma.ihlal_izi yalnız sürücü birleşimini (merge yh/is/) kabul ediyordu. İşçinin git push'u da kancada reddedildi, dal uzakta yoktu

## Çözüm
[soylendi] koruma.ihlal_izi 'commit: yh ekip: ' önekli reflog kayıtlarını kabul eder (aefc8eb0). Takılan dal elle itilir (git push -u origin yh/<makine>/<id>), ana makinede yh ekip al sina + birlestir

## Nasıl yakalanır
[soylendi] test_koruma.test_ekip_kapanis_commiti_ihlal_degil; olaylar.jsonl'da kos_git_ihlal iz 'commit: yh ekip:' ile başlıyorsa bu ders
