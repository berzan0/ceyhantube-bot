# Ceyhan Tube botu: kurulum

Bot GitHub sunucularında çalışır; bilgisayarın kapalı olabilir.
Anahtarları kimseye gönderme ve dosyalara yazma. Yalnızca GitHub "Secrets" alanına gir.

## 1. Facebook sayfası
Instagram profesyonel hesabını bir Facebook sayfasına bağla
(Instagram > Ayarlar > Hesaplar Merkezi, ya da Facebook sayfa ayarları > Bağlı hesaplar).

## 2. Meta uygulaması ve token
1. https://developers.facebook.com adresinde bir "Business" uygulaması oluştur.
2. https://developers.facebook.com/tools/explorer adresinde uygulamanı seç ve şu izinleri ekle:
   `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`,
   `pages_show_list`, `pages_read_engagement`, `business_management`.
   Sonra "Generate Access Token" de.
3. https://developers.facebook.com/tools/debug/accesstoken adresinde "Extend Access Token" ile uzun süreli token al.
4. Explorer'a uzun süreli tokenı yapıştırıp `me/accounts?fields=name,access_token,instagram_business_account`
   sorgusunu çalıştır.
   - `access_token` (sayfanınki) = **IG_TOKEN**
   - `instagram_business_account.id` = **IG_USER_ID**

## 3. Gemini anahtarı (yazıları yazan model)
https://aistudio.google.com/apikey adresinden anahtar oluştur = **GEMINI_API_KEY**.
Ücretsiz kota sınırlarını aynı sitede kontrol et.

## 4. GitHub
1. https://github.com adresinde **public** bir depo aç (ör. `ceyhantube-bot`).
   Instagram görseli herkese açık adresten indirdiği için public olmalı.
   Kod, logo ve görseller herkese görünür; Secrets görünmez.
2. PowerShell'de:

```powershell
cd "E:\ceyhan tube"
```
```powershell
git init -b main
```
```powershell
git add -A
```
```powershell
git commit -m "ilk kurulum"
```
```powershell
git remote add origin https://github.com/KULLANICI_ADIN/ceyhantube-bot.git
```
```powershell
git push -u origin main
```

3. Depo > Settings > Secrets and variables > Actions > **Secrets**: `IG_TOKEN`, `IG_USER_ID`, `GEMINI_API_KEY`.

## 5. Önce deneme, sonra yayın
1. Actions sekmesi > paylas > **Run workflow**. Paylaşım yapılmaz; depodaki `taslak/` klasörüne görsel ve açıklama düşer.
2. Birkaç taslağı kontrol et.
3. Beğendiysen: Settings > Secrets and variables > Actions > **Variables** > `PUBLISH` = `1`.
4. Durdurmak için `PUBLISH` değişkenini sil.

## Haber kaynakları (`config.json` > `sources`)
- Ceyhan Belediyesi ve Adana Büyükşehir açık.
- Toros Gazetesi, 5 Ocak Gazetesi ve İlkhaber açık. Yayına geçmeden önce her birinden yazılı izin al;
  izin vermeyen siteyi `"enabled": false` ekleyerek kapat.
- Yeni site eklemek için bir `rss` satırını kopyala. `keywords` bölge dışı haberleri eler.
- Ceyhan geçen haberlere öncelik verilir.
- Instagram kapalı. Meta `instagram_manage_insights` iznini verirse `"enabled": false` kısmını sil.
- Taslak denemesi için yalnızca `GEMINI_API_KEY` yeterli. Yayın için `IG_TOKEN` ve `IG_USER_ID` de gerekir.

## Ayarlar (`config.json`)
Kullanıcı adı (`handle`), günlük sınır, saat aralığı, hashtagler, iletişim satırı.
Paylaşım saatleri: `.github/workflows/paylas.yml`.

- Günlük sınır 10. Açıklamada kaynak ve link yoktur (`source_link`: `true` yapılırsa haber linki eklenir).
- Haberde uygun ek fotoğraf varsa gönderi kaydırmalı olur (`max_photos`, en fazla 10).

## Bilinmesi gerekenler
- Okunamayan kaynak kayıtta `[atlandı]` görünür.
- Video ve hikâye kullanılmaz. Üzerinde başka sayfanın logosu veya yazısı olan fotoğraflar elenir,
  bu yüzden bazı günler 5'ten az paylaşım olabilir.
- Model hata yapabilir. Özellikle asayiş haberlerini ara sıra kontrol et.
- GitHub zamanlanmış işleri bazen gecikmeli çalıştırır. Depoda 60 gün hiç hareket olmazsa zamanlamayı kapatır.
- Token geçersiz olursa (şifre değişikliği vb.) 2. adımı tekrarla.
