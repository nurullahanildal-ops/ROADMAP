# Dış sorun düzeltmesi bir makinede kalınca kanıt CI koşusu hiç gelmez

- Tarih: 2026-12-08

## Belirti
[soylendi] Teşhis 'dış' sorunu açık kalır: düzeltme hazır ama yeni CI koşusu ve run linki yok (S-0111, 6. kez 'dis')

## Sebep
[soylendi] Düzeltme yalnız çalışma ağacında ya da birleşmemiş ekip dalında; main'e push edilmeden CI tetiklenmez

## Çözüm
[soylendi] Düzeltmeyi ayrı commit'le main'e it, yeşil run linkiyle sorunu kapat (yh kapat S-... --not <run>); ekip dalı varsa önce yh ekip al

## Nasıl yakalanır
[soylendi] yh kos durum 'senden bekleyen: ... yalnız bu bilgisayarda' ya da gh run list'te son main commit'inin koşusu yoksa
