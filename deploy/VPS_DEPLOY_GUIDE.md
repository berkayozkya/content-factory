# Content Factory — Sanal Sunucu (VPS) & Tam Günlük Otomasyon Rehberi

Bu paket **4 kilitli kanalın tamamını** (Fizik EN, Veri Yarışı EN, Günlük İngilizce TR, Gizem & Bilgi Yarışması TR) **sıfır GPU'lu, %100 CPU'lu herhangi bir Linux veya Windows sanal sunucuda (VPS)** her gün otomatik çalıştıracak şekilde hazırlanmıştır.

---

## 1. Önerilen Sanal Sunucu (VPS) Özellikleri
- **İşlemci:** 2–4 vCPU *(GPU gerekmez — sistem `h264_nvenc` bulamazsa otomatik `libx264 -preset veryfast` moduna geçer!)*
- **RAM:** 2 GB minimum *(4 GB rahat)*
- **Disk:** 20–40 GB SSD *(geçici `*_raw.mp4` ve `.wav` dosyaları her kanaldan sonra otomatik silinir; 14 günden eski günlük paketler otomatik temizlenir)*
- **İşletim Sistemi:** Ubuntu 22.04 / 24.04 LTS *(en ucuz & en kararlı)* veya Windows Server
- **Ücretsiz / Ucuz Seçenekler:**
  - **Oracle Cloud Always Free:** 4 ARM vCPU + 24 GB RAM + 200 GB Disk (**\$0 / ay**)
  - **Hetzner Cloud (CX22 / CPX21):** 2–3 vCPU + 4 GB RAM (**~€4–5 / ay**)

---

## 2. Linux VPS'e Tek Komutla Kurulum (Ubuntu / Debian)

1. `content-factory` klasörünü sunucuya yükle (SCP / SFTP / Git):
   ```bash
   scp -r content-factory user@SUNUCU_IP:/opt/content-factory
   ```
2. Sunucuya bağlanıp tek kurulum scriptini çalıştır (her gün sabah **08:00** için):
   ```bash
   cd /opt/content-factory
   chmod +x deploy/setup_linux_vps.sh
   ./deploy/setup_linux_vps.sh 08
   ```
   Bu komut sırasıyla `ffmpeg`, yazı tipleri, Python sanal ortamı, tüm bağımlılıkları kurar, `--dry-run` sağlık testini yapar ve **günlük `cron` görevini** otomatik kaydeder.

### Manuel Test Komutları
```bash
# Tüm 4 kanalı hemen şimdi üret:
.venv/bin/python -u daily_factory.py --move --keep-days 14

# Sadece tek bir kanalı test et (ör. İngilizce):
.venv/bin/python -u daily_factory.py --channel english
```

---

## 3. Windows VPS veya Bu Bilgisayarda Otomatik Zamanlayıcı

PowerShell'de `content-factory` klasöründe şu tek komutu çalıştır (her gün **08:00**):
```powershell
powershell -ExecutionPolicy Bypass -File deploy\setup_windows_scheduler.ps1 -RunHour 8 -RunMinute 0
```
- Kaldırmak için: `deploy\setup_windows_scheduler.ps1 -Remove`
- Hemen test etmek için: `Start-ScheduledTask -TaskName ContentFactoryDaily4Channels`

---

## 4. Günlük Çıktı Yapısı (Paylaşıma Hazır Paket)

Her gün otomatik olarak şu klasör oluşur:
```text
output/daily_ready/2026-12-23/
├── 01_physics_en/
│   ├── 01_physics_en_....mp4
│   ├── post_caption.txt      # Kopyala-yapıştır başlık + açıklama + hashtagler
│   └── meta.json
├── 02_bar_race_en/
│   └── ...
├── 03_daily_english_tr/
│   └── ...
├── 04_mystery_quiz_tr/
│   └── ...
└── manifest.json             # Günlük özet (süre, boyut, hatalar)
```

---

## 5. Opsiyonel: Bildirim & Otomatik Paylaşım Bağlantısı

- **Discord / Slack Bildirimi:** Ortam değişkenine `FACTORY_WEBHOOK_URL="https://discord.com/api/webhooks/..."` verirsen, her sabah 4 video bittiğinde telefonuna anında bildirim düşer.
- **Google Drive / Bulut Senkronizasyonu (Telefondan 10 sn'de paylaşmak için):** Sunucuya ücretsiz `rclone` kurup `cron` sonuna `rclone copy output/daily_ready gdrive:ContentFactory` eklediğinde, her sabah videoların başlıklarıyla birlikte doğrudan Google Drive'ına düşer.
- **Tam Otomatik YouTube Shorts Yükleme:** YouTube Data API v3 ücretsizdir (günde 6 video ücretsiz kota); 4 kanalının OAuth token'ları bağlandığında `manifest.json` üzerinden otomatik yükleme scripti doğrudan eklenebilir.
