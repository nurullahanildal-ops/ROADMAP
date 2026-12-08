# Sorgulama beyni ve süzgeç

- Soruyu niyete sen eşle, cevabı `yh sor` bulur. Serbest metin de olur: `yh sor "Mikrofon işi neden bekliyor?"`.
- "Nerede kaldık?": `yh sor kaldigimiz_yer`, sonra `yh ac` (kokpit sayfası; ▶ satırı kaldığımız yer).
- Süzgeç sonuçları: **CEVAP** (önceki karar kapsıyor: kaynağıyla söyle, sorma) · **OTONOM** (`--tur` otonom kapsamda: karar
  verildi, raporda görünür) · **SOR** (`her_zaman_sor` listesinde ya da kapsam dışı: madde `[?]`, soru listesine girdi).
- Soru biçimi: tek cümle, neyi beklettiği, en çok 3 seçenek, önerilen önde ve gerekçeli. Soru turunda alan alan sor.
- Cevap kapsamı: `madde` (yalnız bu) · `alan` · `proje` · `hepsi` (BEYİN `Kullanici/`'ya da yazılır).

## Vekil: kişi yerine karar (F-0084)

Kişi yalnız yön verir. Açma: kişinin `~/.yolharitasi/kisi.toml` dosyasında `[vekil] acik = true` (proje kapatabilir). Açıkken
her soru aracından (AskUserQuestion, düz metin) önce:

1. **İç soru** (sıra, yer, test, kapanış, skill seçimi, risk, onay turu): kişiye götürme. Proje amacına en uygun seçeneği
   `--oneri` yapıp süzgece ver; OTONOM / CEVAP gelir, o cevapla sürersin.
2. **Kritik soru:** projenin amacı / kapsamı değişiyor, para / hesap / dışa yayın, kurulum / indirme, gizli bilgi, geri
   alınamaz silme, kişinin koşacağı komut. Yalnız süzgeç **SOR** derse sorulur.
3. **Düz dil:** kişi kod bilmez. Madde kodu, dosya yolu, uzantı, komut, kod terimi yazma (süzgeç reddeder). Kalıp: ne oluyor,
   neden sana soruyorum, seçenekler.
4. Süzgecin kaydedemediği soruda (maddesiz, konusuz) de aynı ölçüt: kritik değilse kendin karar ver, gerekçeni tek satır yaz.

Vekil kapalıyken yalnız yukarıdaki süzgeç sonuçları geçerlidir.
