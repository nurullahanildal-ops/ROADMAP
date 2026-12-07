LAPTOP KATILIMI HAZIR — İKİNCİ WINDOWS 11 BİLGİSAYARDA `/yh-kos` BAŞLAT.

Adımlar sırayla, laptopta PowerShell ile uygulanır.

## Önce: açık ön koşul (masaüstünde)

**Ortak depo 2026-12-07'de Gitea'da yoktu** (`rapor/laptop-denetim.md`); masaüstünde de `origin` hâlâ GitHub.
Aşağıdaki adımlar, `varez/yol-haritasi` açılıp aktarılmadan çalışmaz. Aktarım: TASARIM §32 "ROADMAP aktarımı".
Laptoptan sınama: `git ls-remote git@gitea:varez/yol-haritasi.git main` bir satır döndürmeli.

## Bu laptop için (denetimde bulunan durum)

Klon, makine adı (`laptop`), rol (`uye`) ve Gitea erişimi zaten var. Bu yüzden **1–4. adımlar yerine** şunlar uygulanır:

1. Claude Code'u güncelle (2.1.191 eski): `claude update`
2. Commit'siz dosyaları (denetimde 9) ayrı dalda sakla, ana dala dön:

       cd C:\Projeler\yol-haritasi
       git status --short
       git switch -c yh/laptop/katilim-oncesi
       git add -A
       git commit -m "laptop: katilim oncesi yerel harita degisiklikleri"
       git switch main

   Bu dal birleştirilmeden silinmez; K-0420 / K-0430 numaraları masaüstüyle çakışabilir.
3. Anahtar adını denetimin beklediği ada kopyala (var olan `gitea_varez` Gitea'da kayıtlı):

       Copy-Item "$HOME\.ssh\gitea_varez" "$HOME\.ssh\id_gitea_laptop"
       Copy-Item "$HOME\.ssh\gitea_varez.pub" "$HOME\.ssh\id_gitea_laptop.pub"

   Sonra `$HOME\.ssh\config` içinde `Host gitea` altındaki `IdentityFile` satırını `~/.ssh/id_gitea_laptop` yap.
4. Uzağı Gitea'ya çevir ve güncelle:

       git remote rename origin github
       git remote add origin git@gitea:varez/yol-haritasi.git
       git fetch origin
       git branch --set-upstream-to=origin/main main
       git pull --ff-only

5. Denetle: `py -3 kur_kullanici.py --katilim`. Sonra aşağıdaki 5. ve 6. adım.

Aşağıdaki 1–4. adımlar yalnız sıfırdan kurulacak bir makine içindir.

## Bilgiler

- Gitea adresi: `http://10.77.0.1:3000` (web), SSH portu 2222
- Depo: `git@gitea:varez/yol-haritasi.git`
- Makine adı: `laptop` · rol: `uye` (masaüstü `ana`)
- Git kimliği: VAREZ · varez.3d.company@gmail.com

## 1. Kurulumlar

Windows 11, Git, OpenSSH istemcisi, Python 3.11+, Claude Code ve VS Code gerekir. yh'yi kur, eksikleri denetle
(her kurulum tek tek sorulur):

    git clone https://github.com/nurullahanildal-ops/ROADMAP "$HOME\.yol-haritasi"; py -3 "$HOME\.yol-haritasi\kur.py"
    py -3 "$HOME\.yol-haritasi\kur_kullanici.py" --eksikleri-kur

## 2. SSH anahtarı

    New-Item -ItemType Directory -Force "$HOME\.ssh"
    ssh-keygen -t ed25519 -f "$HOME\.ssh\id_gitea_laptop" -C gitea-laptop
    Get-Content "$HOME\.ssh\id_gitea_laptop.pub"

Yalnız `.pub` içeriğini Gitea › Settings › SSH Keys'e ekle; özel anahtar makineden çıkmaz.
Anahtara parola verirsen `ssh-add` ile ssh-agent'a ekle; yoksa `BatchMode` yüzünden git bağlanamaz.
`$HOME\.ssh\config` dosyasına:

    Host gitea
        HostName 10.77.0.1
        Port 2222
        User git
        BatchMode yes
        IdentityFile ~/.ssh/id_gitea_laptop

Sına (ilk bağlantıda parmak izini doğrula; masaüstü açık ve aynı ağda olmalı):

    ssh -T -o BatchMode=no gitea

## 3. Klon

    git clone git@gitea:varez/yol-haritasi.git "C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP"
    cd "C:\VAREZ-SIRKET\00-YOL-HARITASI\ROADMAP"
    git config user.name "VAREZ"
    git config user.email "varez.3d.company@gmail.com"

Klon zaten varsa yeniden klonlama ve taşıma (K-0342): `git remote set-url origin git@gitea:varez/yol-haritasi.git`

## 4. Makine adı ve rol

Klonun içinde:

    git config yh.makine laptop
    py -3 yh.py ekip kip uye
    py -3 kur_kullanici.py --katilim

## 5. Test

    py -3 -m unittest discover -s tests -t .
    uvx ruff check .
    uvx --python 3.12 mypy motor

## 6. Başlat

Klonda Claude Code'u aç, `/yh-kos` yaz. İlk görevler: EKO-KTL-2a, EKO-KTL-2b, EKO-KTL-3a.
