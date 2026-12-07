---
tur: karar
id: K-0403
kapsam: proje
kaynak: kisi
tarih: 2026-12-07
konu: sorgu
---
# K-0403 Ekosistem kararları (K-0324 kararı, K-0325 kararı, TASARIM §32) genel yol haritası motorunu tek kişinin şirket altyapısına bağlıyor; motorda sabit değerler var (Gitea localhost:3000, SSH 2222, KATILIM_MAKINE='laptop'). 'Motor kodu belli bir projeye bağlanmaz' kuralıyla çelişir; açık işin ~131/146'sı bu altyapıya gidiyor.?

- Soru: Ekosistem kararları (K-0324 kararı, K-0325 kararı, TASARIM §32) genel yol haritası motorunu tek kişinin şirket altyapısına bağlıyor; motorda sabit değerler var (Gitea localhost:3000, SSH 2222, KATILIM_MAKINE='laptop'). 'Motor kodu belli bir projeye bağlanmaz' kuralıyla çelişir; açık işin ~131/146'sı bu altyapıya gidiyor.?
- Cevap: Sabitler ayara taşınsın (Gitea adresi / portu, SSH portu, katılım makinesi adı .yolharitasi.toml'dan okunur, öntanımsız); eko paketi isteğe bağlı olsun. Ekosistem planı bu haritada kalır (K-0324, K-0325 kişi kararı), ayrı depoya taşınmaz.

<!-- yh:baglar -->
## Bağlar (yh üretti)
- Maddeler: [[FAZ 1 Ortak Git altyapısı 4 — Masaüstünde LAN'a özel Gitea, sağlayıcı adaptörü#^eko-git-27|EKO-GIT-27]]
<!-- /yh:baglar -->
