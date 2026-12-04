# Windows'ta Python'dan ssh çağrısı Git ssh'ine gider

- Tarih: 2026-12-04

## Belirti
Uzak komut 'Permission denied (publickey)'; elle PowerShell'den ssh çalışıyor.

## Sebep
PATH'te Git'in usr/bin/ssh.exe'si önde; Windows anahtar ajanını görmüyor.

## Çözüm
Windows'ta C:/Windows/System32/OpenSSH/ssh.exe açıkça çağrılır (uzak_ssh.ssh_komutu).

## Nasıl yakalanır
shutil.which('ssh') Git yolunu verir; sahte ssh testleri yakalamaz, gerçek makinede dene.
