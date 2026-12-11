# EKO-IDX-5a: indeksli yineleme hazırlığı (2026-12-11)

Durum: **ölçüm yapılmadı**. Karşılaştırma sonucu ve vektör DB kararı yok.

## Neden

Madde aynı üç görevin indeksle yinelenmesini istiyor. Bunun için üç yeni oturum gerekir; maddeyi yürüten alt ajan oturum
başlatamaz. Karar K-0903: üç iş yeni oturumlarda gerçekten tekrarlanır, ölçüm bitene kadar madde açık kalır. Eski okuma
çağrılarından benzetim üretilmez.

## Yineleme

| görev | başlangıç commit'i | taban okuma çağrısı | taban okuma baytı |
|---|---|---|---|
| EKO-IDX-2a | `0736ee33` | 9 | 29493 |
| EKO-VRZ-1a | `4ba66923` | 12 | 43500 |
| EKO-VRZ-3a | `fc9994d5` | 15 | 36927 |

- Her görev: başlangıç commit'inde ayrı kopya, `claude-sonnet-5-5`, aynı görev metni, tek oturum.
- Eski commit'lerde indeks kodu yok ya da eksik: indeks komutu güncel `motor/` ile, `--kok` eski kopyayı göstererek koşulur.
- Görev metnine eklenecek tek fark: okumadan önce `yh eko ara <sembol>` ile yer bul.
- Oturum indeksi hiç çağırmadıysa ölçüm sayılmaz.
- Ölçüm: tabandaki yöntem (`eko-idx-1b-taban.md`, «Yöntem»); aynı sütunlar.

## Okuma sınırı

Görev başına tek oturum: küçük farklar sonuç sayılmaz.

## Görev metni ve başlatma (EKO-IDX-8)

- Görev metni: tabandaki oturum kaydının ilk kullanıcı iletisi (`~/.claude/projects/c--Projeler-yol-haritasi/<oturum>*.jsonl`;
  oturumlar `eko-idx-1b-taban.json` içinde). Üç kayıt da 2026-12-11'de yerindeydi.
- **Dikkat:** metinlerdeki kök `C:\Projeler\yol-haritasi`. Başlatmadan önce hem `kök:` satırı hem `--kok` değeri eski kopyanın
  yoluyla değiştirilir; yoksa oturum o yoldaki depoya yazar.
- Her kopya depodan ayrı klasöre açılır (`git worktree add <klasör> <commit>`), oturum o klasörde başlatılır.
- Oturumları işçi başlatamaz (alt ajan sözleşmesi); kişi ya da sürücü başlatır. 2026-12-11 itibarıyla başlatılmadı, ölçüm yok.
