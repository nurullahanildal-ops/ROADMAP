# EKO-DSK-29: C:\VarezSecrets erişim ve eşitleme denetimi (2026-12-10)

Klasör içeriği okunmadı. Yalnız `icacls` çıktısı ve klasör meta verisi; öge adları yazılmadı.

## icacls (klasör)

```
C:\VarezSecrets BUILTIN\Administrators:(OI)(CI)(F)
                NT AUTHORITY\SYSTEM:(OI)(CI)(F)
                DESKTOP-HFSB1E9\USER:(OI)(CI)(F)
```

## Meta veri

- Sahip: DESKTOP-HFSB1E9\USER (oturum kullanıcısı).
- Üst klasörden izin devralma kapalı.
- Alttaki 5 ögenin izinleri de yalnız aynı üç hesap; bağlantı (junction / symlink) yok; klasörün kendisi de bağlantı değil.
- OneDrive kökü `C:\Users\USER\OneDrive`; klasör bunun dışında.
- OneDrive hesap kaydı (HKCU) listelenmedi; Dosya Geçmişi ayar klasörü yok.

## Sonuç

- Erişim: kişinin kullanıcısı + SYSTEM + Administrators (Windows yönetim hesapları). Başka kullanıcıya izin yok.
- Eşitleme: OneDrive dışında.
- Denetlenmeyen: üçüncü taraf yedek programları, Windows sistem görüntüsü / geri yükleme noktaları.

## Bağ

VAREZ `DECISIONS.md` S7 güvenlik işiyle ilgili. O depoya yazılmadı.
