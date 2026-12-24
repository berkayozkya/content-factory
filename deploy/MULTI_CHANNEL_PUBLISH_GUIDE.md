# 3 Kanal × 3 Platform — Ban Yemeden Resmi API Otomasyon Rehberi

Bu sistem **sıfır tarayıcı botu (Selenium/Playwright yok)** kullanır; yalnızca her platformun **resmi, onaylı API'leriyle** ve **her kanal için tamamen izole token dosyalarıyla** çalışır.

## 3 Marka Kanalın Yapısı (`config/channels.json`)
1. **`kanal_1_fizik`** *(Global EN)* → 5 kilitli Fizik simülasyon formatı
2. **`kanal_2_bilgi_soru`** *(TR)* → Tek günlerde **Gizem & Soru-Cevap**, çift günlerde **Veri Yarışı** *(istersen `--both-kanal2` ile her gün ikisini birden üretir!)*
3. **`kanal_3_ingilizce`** *(TR)* → Günlük 3 kart İngilizce (Ava HD & Brian HD)

> **Ban Koruması Kuralları:**
> - Kanallar arası paylaşım öncesi otomatik rastgele insan beklemesi (`45–180 sn` jitter).
> - `output/logs/published_history.json` ile aynı videonun iki kez yüklenmesi imkânsızdır.
> - Her kanalın kendi izole token dosyası vardır; yanlış kanala video gitmez.

---

## 1. YouTube Shorts — 3 Kanalı Bağlama (%100 Ücretsiz Resmi API)

1. [console.cloud.google.com](https://console.cloud.google.com) üzerinde ücretsiz 1 proje oluştur.
2. **APIs & Services → Library** kısmından **YouTube Data API v3**'ü etkinleştir.
3. **OAuth consent screen** (External → Test Users kısmına kendi Google mailini ekle) ayarlayıp **Credentials → Create OAuth Client ID → Desktop App** indir.
4. İndirdiğin JSON dosyasını şu konuma kaydet:
   ```text
   content-factory/secrets/google_client_secret.json
   ```
5. Kendi bilgisayarında 3 kanalın her biri için **1 kez** yetki ver (tarayıcıda açılan pencerede ilgili Marka Kanalını seç):
   ```powershell
   python publisher\auth_youtube.py --channel kanal_1_fizik
   python publisher\auth_youtube.py --channel kanal_2_bilgi_soru
   python publisher\auth_youtube.py --channel kanal_3_ingilizce
   ```
6. `config/channels.json` içinde 3 kanalın `"youtube": { "enabled": true }` ayarını aç. *(VPS'e geçerken `secrets/` ve `tokens/` klasörlerini sunucuya kopyalaman yeterli!)*

*(Ücretsiz kota: Günde 10.000 birim = 6 video/gün. 3 kanalımız sadece 4.800 birim kullanır → ömür boyu 0 TL!)*

---

## 2. Instagram Reels — 3 Hesabı Bağlama (%100 Ücretsiz Meta Graph API)

1. 3 Instagram hesabını da ücretsiz **Profesyonel (İçerik Üretici / İşletme)** hesaba çevirip her birini ayrı bir Facebook Sayfasına bağla.
2. [developers.facebook.com](https://developers.facebook.com) üzerinden ücretsiz bir uygulama oluşturup `instagram_content_publish` izniyle her hesap için uzun ömürlü token + `ig_user_id` al.
3. `config/.env.example` dosyasını `config/.env` olarak kopyala ve 3 token'ı gir (`IG_TOKEN_FIZIK`, `IG_TOKEN_BILGI`, `IG_TOKEN_INGILIZCE`).
4. `config/channels.json` içinde `public_media_base_url` (VPS'in HTTPS adresi veya ücretsiz Cloudflare R2) ve her kanalın `ig_user_id` bilgisini yazıp `"instagram": { "enabled": true }` yap.

---

## 3. TikTok — Ban Yemeden Paylaşım (2 Güvenli Yol)

TikTok veri merkezi IP'sinden botla yapılan girişleri anında **0 izlenme (shadowban)** yapar. Bu yüzden sistemde 2 güvenli yöntem hazır:

- **Yol A — Resmi TikTok Inbox / Taslak API (`mode: "inbox_draft"`):**
  - Video otomatik olarak ilgili TikTok hesabının **Taslaklar (Inbox)** kutusuna düşer; telefonuna bildirim gelir, **1 tıkla "Yayınla"** dersin (**%0 shadowban**).
  - Tokenları `config/.env` dosyasına (`TIKTOK_TOKEN_FIZIK`, `TIKTOK_TOKEN_BILGI`, `TIKTOK_TOKEN_INGILIZCE`) yazıp `enabled: true` yap.
- **Yol B — Telegram Bot ile Telefona Otomatik Teslim (İlk 2 Hafta Isınma İçin En İyisi!):**
  - `@BotFather`'dan 30 saniyede 1 ücretsiz bot aç, 3 kanal için 3 ayrı Telegram grubu/sohbeti kur ve `config/.env` içine yaz.
  - Her sabah 3 video + kopyala-yapıştır başlıklar doğrudan telefonuna düşer; 10 saniyede organik mobil IP'den TikTok/Reels paylaşırsın!

---

## 4. Hızlı Durum Kontrolü

```powershell
# Üretim planını ve ortamı kontrol et (video üretmez):
python daily_factory.py --dry-run

# 3 kanal × 3 platform token durumunu kontrol et (yükleme yapmaz):
python publisher\publish_daily.py --dry-run
```
