# Proje planları karşılaştırması (EKO-KSF-4a)

Tarih: 2026-12-06. Kaynak: F-0072. Madde: EKO-KSF-4a.  
Girdi: `yol-haritasi/rapor/c-diski-envanteri.md` (EKO-KSF-2a), `yol-haritasi/rapor/siniflandirma-hedef.md` (EKO-KSF-2b).

## Projeler

| Proje | İlerleme | Sıradaki | Açık sorun |
|---|---|---|---|
| yol-haritasi | %89 (928/1040) | EKO-KSF-4a (bu) | 4 |
| Doublepc | %77 (28/36) | ALT-UZAK-1a | 0 |

## Doublepc planları → Ekosistem fazı eşlemesi

| Alan | Kod | Durum | Ekosistem fazı | Not |
|---|---|---|---|---|
| Envanter | ALT-ENV | ✅ Bitti (3/3) | FAZ 0 EKO-KSF | Donanım/ağ envanteri; c-diski-envanteri.md ile tamamlayıcı |
| Kablo ve Deskflow | ALT-KVM | ✅ Bitti (5/5) | FAZ 2 EKO-KTL | Fiziksel bağlantı ön koşulu karşılandı |
| SSH yönetim | ALT-SSH | ✅ Bitti (4/4) | FAZ 2 EKO-KTL | SSH tüneli ön koşulu karşılandı |
| LocalSend dosya | ALT-DOSYA | ✅ Bitti (5/5) | FAZ 2 EKO-KTL | Yerel dosya aktarımı ön koşulu karşılandı |
| Uzak geliştirme | ALT-UZAK | ⏳ Açık (1/4) | FAZ 2 EKO-KTL | ALT-UZAK-1a sırada (VS Code Remote SSH) |
| Kaynak izleme | ALT-IZLE | ⏳ Açık (0/1) | FAZ 8 EKO-VRZ | VAREZ arbiter için ön bilgi |
| Görev dağıtımı | ALT-DAGIT | ⏳ Açık (0/1) | FAZ 8 EKO-VRZ | VAREZ compute altyapısı |
| Dağıtık AI deneyi | ALT-DAI | ⏳ Açık (0/1) | FAZ 8 EKO-VRZ | Donanım sınırı araştırması |
| Compute Manager | BE-CM | ⏳ Açık (0/1) | FAZ 8 EKO-VRZ | EKO-VRZ öncülü |
| VAREZ CORE enteg. | BE-VAREZ | ⏳ Açık (0/1) | FAZ 8 EKO-VRZ | EKO-VRZ ana hedefi |
| Oyun ve yayın | ALT-YAYIN | ⏳ Açık (0/1) | — | Ekosistem dışı (kişisel) |

## yol-haritasi planları → Ekosistem fazı eşlemesi

| Kategori | Durum | Ekosistem fazı | Not |
|---|---|---|---|
| EKO (Ekosistem) | Aktif | FAZ 0–9 | Ekosistem planının ta kendisi |
| MOT (Motor) | Aktif | FAZ 4 EKO-BYN, FAZ 5 EKO-IDX | Motor geliştirme; beyin ve indeks fazlarına altyapı |
| EKL (Eklenti) | Aktif | FAZ 7 EKO-KPT | Kokpit fazına altyapı |
| YAY (Yayın) | Son evre | — | Ekosistem dışı |

## FAZ 2 EKO-KTL ön koşul durumu

FAZ 2 (sıra 3) başlamadan Doublepc'ten beklenen altyapı:

| Ön koşul | Durum |
|---|---|
| Ethernet + Wi-Fi bağlantısı (ALT-KVM) | ✅ Hazır |
| SSH tüneli (ALT-SSH) | ✅ Hazır |
| Yerel dosya aktarımı (ALT-DOSYA) | ✅ Hazır |
| VS Code Remote SSH (ALT-UZAK-1a) | ⏳ Eksik — sıradaki madde |

FAZ 2 başlamadan ALT-UZAK-1a'nın kapanması gerekiyor.

## FAZ 8 EKO-VRZ ön koşul durumu

FAZ 8 (sıra 5) başlamadan Doublepc'ten beklenen altyapı:

| Ön koşul | Kod | Durum |
|---|---|---|
| Kaynak izleme ajanı | ALT-IZLE | ⏳ Açık |
| Görev dağıtımı (laptop ucu) | ALT-DAGIT | ⏳ Açık |
| Dağıtık AI sınır testi | ALT-DAI | ⏳ Açık |
| Compute Manager (kural tabanlı) | BE-CM | ⏳ Açık |
| VAREZ CORE compute önerisi | BE-VAREZ | ⏳ Açık |

FAZ 8 henüz uzak (sıra 5); EKO-GIT (sıra 2), EKO-KTL (sıra 3), EKO-CKR (sıra 4) kapandıktan sonra başlar.

## Çakışma ve boşluklar

**Çakışma yok.** İki proje roldür: yol-haritasi beyin (plan, kayıt, karar), Doublepc yürütme altyapısı (compute, SSH, KVM).

**Boşluklar:**
- Doublepc'te CLAUDE.md yok → EKO-CKR (FAZ 3) şablondan oluşturulacak.
- Doublepc `eko/` kayıt dizini yok → EKO-CKR (FAZ 3) kurulacak.
- ALT-YAYIN ve ALT-DAI ekosistem dışı; sıra 5'e kadar beklemeye alınabilir.

## Özet

- Doublepc FAZ 2 ön koşullarının 3/4'ünü karşıladı; ALT-UZAK-1a kaldı.
- Doublepc FAZ 8 (EKO-VRZ) için 5 açık maddesi var; hepsi sıra 5'e kadar tamamlanabilir.
- İki proje arasında çakışma yok; yh EKO fazlarını sürerken Doublepc altyapıyı hazırlar.
- Ekosistem dışı maddeler (ALT-YAYIN, örtüşmeyen ALT-DAI) fazdışı bırakılabilir.
