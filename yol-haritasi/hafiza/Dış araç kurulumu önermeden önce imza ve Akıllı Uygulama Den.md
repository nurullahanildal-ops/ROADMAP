# Dış araç kurulumu önermeden önce imza ve Akıllı Uygulama Denetimi bakılır

- Tarih: 2026-12-01

## Belirti
[soylendi] git-town kurulumu üç kez kişiye soruldu (K-0151, K-0152, K-0161), üç dış sorun açıldı (S-0042, S-0043, S-0044); kurulum hiç çalışmadı, maddeler günlerce takıldı

## Sebep
[soylendi] Windows Akıllı Uygulama Denetimi açık (HKLM CI Policy VerifiedAndReputablePolicyState=1): imzasız exe ve msi konumdan bağımsız engellenir; soru seçenekleri 'elle kurarım'ı öneri yaptı, yol değişmedi

## Çözüm
[soylendi] Kurulum önermeden önce indirilen dosyada Get-AuthenticodeSignature; NotSigned ve denetim açıksa kurulum seçeneği önerilmez, mevcut araçla yol (burada düz git, K-0211) önerilir

## Nasıl yakalanır
[soylendi] Aynı dış sorun 2. kez açılıyorsa kurulumu yeniden sorma, yolu değiştir; araç sorusu açılırken denetim durumu ve imza satırı eklenir
