# Sağlayıcı Gitea ama origin GitHub kalınca Gitea ana dalı geride kalır

- Tarih: 2026-12-08

## Belirti
[soylendi] Gitea main 41 commit geride; laptop ls-remote eski main döndürdü; ekip sahiplik ref'leri ve laptop dalları yalnız GitHub'daydı

## Sebep
[soylendi] EKO-GIT-4d ayarı (saglayici = gitea) yazıldı ama iki makinede origin GitHub kaldı; Gitea ayrı 'gitea' uzak adıyla elle itiliyordu

## Çözüm
[soylendi] 2026-12-08 iki makinede: origin -> github, yeni origin Gitea (fetch); origin'e iki pushurl (Gitea + GitHub); önce yh/* dalları ve refs/yh/* Gitea'ya force'suz taşındı; main upstream origin/main

## Nasıl yakalanır
[soylendi] saglayici = gitea iken git remote get-url origin Gitea değilse ya da git ls-remote origin main ile github main farklıysa uyar
