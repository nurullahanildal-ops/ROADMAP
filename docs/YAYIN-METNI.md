# Yayın metni (taslak)

GitHub sayfası için. Kaynak: YAY-HER-1g (README), YAY-HER-1m (tarayıcıyla paylaşım). Bu metinde başka bir projeye ya da kişiye ait bilgi yok;
öyle kalmalı (YAY-HER-1d).

## About (≤ 350 karakter)

TR:

> Claude Code için yol haritası skill'i: Obsidian notlarından sıradaki işi, kaldığın yeri ve sorunları çıkarır. Her işi kanıtla
> kapatır, oturum sonunda SONRAKİ ADIM kartı verir. Fikirden plana başlangıç hattı, kod kapısı, alt ajanla plan yürütücü. Yalnız
> Python standart kitaplığı.

EN:

> Roadmap skill for Claude Code: turns Obsidian notes into the next task, where-we-left-off and issue flow. Closes every task with
> evidence and ends each session with a NEXT STEP card. Idea-to-plan pipeline, code gate, subagent plan runner. Pure Python stdlib.

Topics: `claude-code` `claude-skill` `obsidian` `roadmap` `project-management` `ai-agents` `python`

## README girişi

```markdown
# yol-haritasi (`yh`)

Kişi yeni bir projeye başlarken ya da yarım projede kaybolmuşken ona yol gösterir. Doğru planı kurar, doğru analizi yapar, doğru soruyu sorar. Dosyaları düzenler, projenin ana haritasını gösterir; kişi uyurken plan ilerler. Bir konuda ayrıntılı plan çıkarır, benzerlerini bularak proje mimarisine yardım eder. Büyük yarım projelerde yol gösterir ve token tasarrufu sağlar. Projeyle ilgili araştırma yaparak fikri geliştirir.

Yeni sohbette `/yh` yaz; Claude kaldığın yeri söyler, sıradaki işi alır, kanıtla kapatır ve sonunda ne yapacağını
yazan SONRAKİ ADIM kartını verir. Harita Obsidian notlarında durur; durumu motor tutar, Claude notları ayrıştırmaz.

## Ne işe yarar

- **Yeni proje:** başlangıç hattı fikirden plana götürür; plan bitmeden kod başlamaz.
- **Yarım proje:** "projeme kur" der; önce salt okuma keşif, var olan planlar maddeye çevrilir.
- **Kişi uyurken:** gece sürücüsü maddeleri sırayla yürütür, sabah raporu ve toplu soru bırakır.
- **Token tasarrufu:** her oturum kalınan yerden, en az okumayla; madde paketi ≤ 2 KB, tasarımın yalnız gereken bölümü.

- **Kaldığın yer:** oturum açılınca son iş, sıradaki iş ve yarım iş kendiliğinden gelir.
- **Roadmap notu:** projenin içindekiler sayfası. Biten üstü çizili, yarım `--`, yeni ★, şimdi ▶.
  Ayrıca soy ağacı (`Harita.canvas`) ve bitiş tahmini (`Bitiş`).
- **Kanıtsız bitti yok:** madde commit, test ya da ölçümle kapanır; doğrulama geçmezse sorun açılır.
- **Toplu soru:** kişiye soru seçenekli ve önerili gelir, bir kez cevaplanır, bir daha sorulmaz.
- **Başlangıç hattı:** fikir → amaç ve kapsam → benzer yazılım → kararlar → dallar → maddeler → dosya düzeni.
  Plan bitmeden kod başlamaz (kod kapısı).
- **Fikir hattı:** "şunu ekleyelim" dersin; fikir araştırılır (projede var mı, hazır açık kaynak var mı),
  kanıtıyla haritada doğru yere konur.
- **Plan yürütücü:** maddeleri alt ajan zinciriyle sırayla yürütür; her madde için model ve eforu kendisi seçer;
  kişi gerekince durur, soruları tek turda sorar.
- **Projeme kur:** başka projeye önce salt okuma keşif, sonra onaylı kurulum planı. Onaysız dosya yazılmaz.

## Kısa yollar

| Komut | Ne yapar |
|---|---|
| `/yh` | Kaldığın yerden sür (boş = devam) |
| `/yh <ID>` | O maddeyi başlat |
| `/yh sorular` | Bekleyen soruları tek turda sor |
| `/yh pano` | İlerleme + Obsidian'da Roadmap |
| `/yh <not>` | Önceki çıktıya ek not |
| `/yh-fikir <not>` | Yeni fikir: soru turu, araştırma, haritaya yerleştirme |
| `/yh-kos` | Plan yürütücü: kişi gerekene kadar alt ajan zinciri |
| "projeme kur" | `yh-kur` skill'i: keşif + kurulum planı |

Sık kullanılan motor komutları: `yh sor kaldigimiz_yer` · `yh sira` · `yh basla` · `yh bitti <ID> --kanit "…"` ·
`yh ekle` · `yh sorun` · `yh devir` · `yh hat durum` · `yh kos durum` · `yh kos sur` · `yh dogrula` · `yh saglik`

## Kurulum

Gerekli: Python 3.11+ (yalnız standart kitaplık), Claude Code, Obsidian (görünüm için, isteğe bağlı).

    /plugin marketplace add <repo-url>
    /plugin install yh@yol-haritasi

VS Code eklentisinde kullanıcı düzeyi kurulum: `py -3.12 kur_kullanici.py`
```

Yayından önce güncellenecekler: `/yh-agir` satırı MOT-KOS-15 ile kalktı (tabloda yok); kurulum satırı YAY-HER-1e (çok platform)
bitince genelleşir; lisans satırı YAY-HER-1f kararından sonra eklenir.
