# GitHub Actions — %100 Ücretsiz, Kartsız Günlük Bulut Otomasyonu Rehberi

Bu yöntemle **kredi kartı girmeden, VPS kiralamadan ve 0 TL maliyetle** her sabah **08:00 (TR)**'de GitHub'ın ücretsiz **4 vCPU / 16 GB RAM**'li Ubuntu sunucusunda 3 kanalın videoları otomatik üretilir ve paylaşılır!

---

## Adım 1 — GitHub'da 1 Adet Özel (Private) Repo Aç
1. [github.com/new](https://github.com/new) sayfasına gir.
2. **Repository name:** `content-factory` yaz.
3. **Private** (Özel) seçeneğini işaretle *(kodların ve durum dosyaların sadece sana özel kalır)*.
4. **Create repository** butonuna bas.

---

## Adım 2 — Projeni Repo'ya Gönder (Tek Seferlik)
Bilgisayarında PowerShell açıp şu komutları çalıştır (`KULLANICI_ADIN` yerine kendi GitHub adını yaz):

```powershell
cd C:\Users\Berkay\.gemini\antigravity\scratch\content-factory
git init
git branch -M main
git add .
git commit -m "feat: 3-channel automated content factory"
git remote add origin https://github.com/KULLANICI_ADIN/content-factory.git
git push -u origin main
```
> **Güvenlik garantisi:** `.gitignore` sayesinde büyük `.mp4` videolar, geçici dosyalar ve `secrets/` / `tokens/` / `.env` klasörleri **asla GitHub'a yüklenmez** — toplam repo boyutu sadece **~5 MB**'dır!

---

## Adım 3 — İlk Canlı Bulut Testini Başlat (1 Tık!)
1. GitHub reponda üst menüden **Actions** sekmesine tıkla.
2. Soldan **"Daily 3-Channel Content Factory (Free Cloud Runner)"** seç.
3. Sağdaki **Run workflow** butonuna tıkla:
   - İlk hızlı test için `channel`: **`kanal_3_ingilizce`** seçip **Run workflow** de (~2 dakikada biter!).
   - İşlem yeşil tik ✅ olunca en alttaki **`daily-videos-1`** kutusuna tıklayıp bulutta üretilen 60 FPS videonu + hazır açıklamasını indirebilirsin!
4. Bundan sonra her sabah **08:00 (TR)**'de **otomatik** çalışıp 3 kanalın günlük videosunu üretir *(sıra takibi `state/*.json` ile korunur, aynı hikâye/kart asla tekrar etmez)*.

---

## Adım 4 — Otomatik Paylaşım Anahtarlarını Ekleme (İstediğin Zaman)
Repo → **Settings → Secrets and variables → Actions → New repository secret** kısmından istediğin platformları tek tek aktif edebilirsin:
- **YouTube (3 Marka Kanalı):** Bilgisayarında `python publisher\auth_youtube.py --channel kanal_1_fizik` (diğer 2 kanal için de) çalıştırdıktan sonra oluşan `tokens/youtube_kanal_*.json` dosyalarının içeriğini sırasıyla `YT_TOKEN_FIZIK`, `YT_TOKEN_BILGI`, `YT_TOKEN_INGILIZCE` secret olarak ekle + `config/channels.json`'da `"enabled": true` yap.
- **Telegram (Telefona Otomatik Teslim):** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_FIZIK`, `TELEGRAM_CHAT_BILGI`, `TELEGRAM_CHAT_INGILIZCE`.
- **Instagram & TikTok:** `IG_TOKEN_FIZIK`, `IG_TOKEN_BILGI`, `IG_TOKEN_INGILIZCE`, `TIKTOK_TOKEN_FIZIK`.
