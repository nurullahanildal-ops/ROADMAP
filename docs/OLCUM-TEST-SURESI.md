# Tam takım süresi ve kırık oranı (MOT-VRM-25, 2026-12-07)

16 çekirdekli masaüstü, deponun geçici kopyası, her modül ayrı süreç (`--durations 0`).

## Süre

| Koşu | Süreç | Test | Süre |
| --- | --- | --- | --- |
| Taban: sürücü, gece kipi | 4 | 3492 | 521 sn |
| Gündüz kipi | 4 | 3517 | 311 sn |
| Gündüz kipi | 8 | 3517 | 205 sn |
| Gece kipi (`YH_YAVAS_TEST=1`) | 8 | 3520 | 272 sn |

Tabana göre %48 kısa. Değişen tek şey süreç sayısı: ayar yoksa çekirdeğin yarısı, 4–8.
Hiçbir test silinmedi ya da atlanmadı. Sürücünün kendi koşusuyla süre ayrıca doğrulanmalı (yük altında uzayabilir).

En uzun modüller (sn): `test_kos` 182, `test_yarim_hepsi` 147, `test_hat` 114, `test_yarim_uctan_uca` 95, `test_yarim_dagnik_uctan_uca` 73, `test_ekip_kos` 68, `test_oto_genislik_77c` 60, `test_ekip_al` 59. Süreyi artık en uzun modül belirliyor; daha fazla kazanç için `test_kos` bölünmeli.

## En yavaş 30 test (gece kipi, 8 süreç)

| sn | test |
| --- | --- |
| 89.7 | `test_yarim_uctan_uca.TamZincirTesti.test_butun_zincir_bitise_varir` |
| 84.4 | `test_yarim_hepsi.GercekKomutTesti.test_tek_komut_hattin_sonuna` |
| 72.7 | `test_yarim_dagnik_uctan_uca.DaginikYarimTesti.test_zincir_sona_varir_ayar_yerinde` |
| 34.8 | `test_oto_genislik_77c.OtoGenislikTesti.test_seri_ile_oto_olcum` |
| 25.3 | `test_oto_genislik_77c.OtoGenislikTesti.test_genislik_3_1_2` |
| 18.8 | `test_yarim_hepsi.GercekKomutTesti.test_bayraksiz_kucuk_proje_hizli_biter` |
| 12.8 | `test_hiz_75b.HizKosuTesti.test_hiz_azalir_sonraki_dolumda` |
| 12.3 | `test_paralel_kapanis_81.ParalelKapanisTesti.test_6_is_3_yuva` |
| 11.9 | `test_paralel_kapanis_81.ParalelKapanisTesti.test_5_is_2_yuva` |
| 11.8 | `test_hiz_75b.HizKosuTesti.test_hiz_artar_sonraki_dolumda` |
| 11.3 | `test_hat.HatTesti.test_dal_basina_kapi_tam_dal_surer_eksik_bekler` |
| 9.1 | `test_esdongu_71c.BirlesmeyenCakismaTesti.test_kapanmis_birlesmemis_isle_cakisan_beklemede` |
| 9.0 | `test_onaytur.OnayTuruTesti.test_cevap_gelince_zincir_kaldigi_yerden_surer` |
| 8.9 | `test_uctan_uca_paralel_72b.UctanUcaParalelTesti.test_uc_madde_iki_birlesir_biri_seriye_doner` |
| 8.7 | `test_yarim_hepsi.SahteKosuTesti.test_takilinca_adimi_ve_nedeni_yazar_sonra_kaldigi_yerden` |
| 8.7 | `test_sorgu_zincir.SorguZinciriTesti.test_acik_kritik_kod_kapisini_kapali_tutar` |
| 8.7 | `test_paralel_guvence_78.SurucuTesti.test_baskasinin_dosyasi_birlesmez_seri_doner` |
| 8.6 | `test_paralel_kapanis_81.ParalelKapanisTesti.test_hiz_secimle_basla_arasinda_iner` |
| 8.6 | `test_limit_dur_71d.LimitDurTesti.test_limitte_yeni_is_acilmaz_eldekiler_biter_hepsi_birlikte_bekler` |
| 8.5 | `test_denetci_93a.SurucuCanliTesti.test_kesisen_sonraki_is_birlesmez_seriye_doner` |
| 8.3 | `test_yarim_hepsi.SahteKosuTesti.test_hepsi_sirayla_kosar_ve_maddeleri_kapatir` |
| 8.1 | `test_esdongu_71c.EsDonguTesti.test_birlesim_cakismasi_seri_yeniden_dener` |
| 8.0 | `test_kos.KosTesti.test_sur_gece_dali_madde_basi_commit` |
| 8.0 | `test_paralel_guvence_78.SurucuTesti.test_dal_farki_okunamazsa_birlesmez` |
| 7.9 | `test_esdongu_71c.EsDonguTesti.test_iki_yuva_ayni_anda_cakisan_beklemede` |
| 7.9 | `test_yarim_hepsi.SahteKosuTesti.test_onay_turu_kiside_iken_durur` |
| 7.6 | `test_kos.BayrakOlayTesti.test_sur_gece_dali_madde_basi_commit` |
| 7.5 | `test_hat.KilometreTesti.test_hesap_kalemler_gizli_lisans_onay_env` |
| 7.3 | `test_onaytur.OnayTuruTesti.test_konu_yoksa_tur_kapanir` |
| 7.2 | `test_yuva_ozet_77a.SurucuOzetTesti.test_surucu_ozet_yazar` |

## Yinelenen kapsam

Gövdesi birebir aynı testler. Her çiftte sınıfın hazırlığı başka dosyayı hedefliyor: kapsam yinelenmiyor, silinmedi.

- `test_gitea_dump` / `test_gitea_kur`: `test_ascii`
- `test_gitea_duvar` / `test_gitea_kur`: `test_dosya_var`, `test_kullanici_onay_isteniyor`
- `test_sablon_icerik` / `test_sablon_ticaret`: `test_dis_eylem_kisi_kapisinda`, `test_tablolar_tutarli`

## Kırık oranı (son 10 tam takım, 12-07 17:37–21:50)

5 geçti, 5 kırık (%50).

- 4 kırık: `test_kur` `test_guncelle_kurulumu_kaynaktan_ceker`, dördünde de olayda `commitsiz` işareti var.
- 1 kırık: `test_limit_dur_71d`, uzak makinede (laptop, 1733 sn).
