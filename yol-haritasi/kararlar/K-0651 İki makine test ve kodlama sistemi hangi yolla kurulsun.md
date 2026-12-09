---
tur: karar
id: K-0651
kapsam: proje
kaynak: kisi
tarih: 2026-12-09
konu: fikir
---
# K-0651 İki makine test ve kodlama sistemi hangi yolla kurulsun?

- Soru: İki makine test ve kodlama sistemi hangi yolla kurulsun?
- Cevap: YH genişletilir (ikinci scheduler yok): sınama kuyruğu git ref'inde, karar koordinatörde (EKO-CKR-3a), yürütme var olan sürücüde. frozer/factory, snob, pytest-impacted fikirleri uyarlanır (kod alınmaz, yeni bağımlılık yok). Gitea Runner, Woodpecker, Buildkite, Bazel RBE temel yapılmaz. CI: GitHub dış kapı kalır, Gitea masaüstü koşusu gece tek koşuya iner (MOT-KOS-139e). Kişi, 2026-12-09.
