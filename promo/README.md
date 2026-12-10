# Depo içi taşıma – kurumsal tanıtım filmi

Kurum içi ekranlar, yönetim sunumları ve ziyaretçi tanıtımları için 16:9, 1920×1080 tanıtım filmi.
Ses yok, metinler ekran kapalıyken de anlaşılacak şekilde ekrana yerleştirilmiş.

## Çıktılar

| Dosya | Açıklama |
|---|---|
| `cikti/tanitim_filmi.mp4` | Final film (repoya eklenmedi, `.gitignore`'da; ayrıca teslim edildi). H.264, yuv420p, 1920×1080, 30 fps, ~40,8 sn, ses yok |
| `content/metinler.json` | **Tüm metinler ve sahne zamanlaması** (tek düzenlenebilir içerik dosyası) |
| `build/build.py` | Filmi FFmpeg + Pillow ile derleyen betik |

## Kaynaklar

Orijinal çekimler (12 × `.mov`, toplam ~140 MB) bu depoya eklenmedi; betik onları şu konumdan okur:

```
/root/.claude/uploads/7c071fb1-6e0d-59a7-998b-7a910ac61420/
```

Farklı bir konumda çalışıyorsanız `SOURCE_DIR` ortam değişkeniyle belirtin. Dosya adları
`content/metinler.json` içindeki `dosya` alanlarında yazılı.
Orijinal çekimlere hiçbir değişiklik yapılmaz; betik yalnızca okur.

Kaynaklar HLG/HDR (bt2020, 10-bit) kaydedilmiş; betik bunları SDR bt709'a tonemap ederek dönüştürür.

## Metinleri değiştirme

`content/metinler.json` dosyasını UTF-8 olarak düzenleyin:

- `sahneler[].metin`: tam kadraj sahnelerindeki alt yazı (en fazla iki satır önerilir).
- `sahneler[].baslik` / `alt_baslik`: açılış ve kapanış kartındaki yazılar.
- `sahneler[].baslangic` / `sure`: kaynak klipten alınacak aralık ve sahnenin süresi (saniye).
- `sahneler[].kirpma_y`: dikey kaynaktan 16:9 bant alınırken üst kenar (piksel). Robot kadrajın dışına çıkarsa değiştirin.
- Renkler: `renk` (`arka_plan`, `metin`, `vurgu`). Font: `font`.

Sahne sırası dosyadaki sırayla belirlenir. Süre değişirse film toplam süresi buna göre değişir.

## Yeniden render alma

Proje kökünden (`Deneme/`):

```bash
python3 promo/build/build.py
```

Farklı kaynak klasörü için:

```bash
SOURCE_DIR=/yol/klasor python3 promo/build/build.py
```

Gereksinimler: `ffmpeg` / `ffprobe` (zscale ve xfade filtreleri dahil), Python 3 ve Pillow.
Çalışma dosyaları `build/_work/` altında oluşur ve her çalıştırmada silinir.

## Kurgu notu

Kaynakların tamamı dikey (9:16, 1080×1920 kayıt) çıktı; brief'teki "sonraki çekimler yatay" varsayımı
dosyalarla eşleşmiyor. Bu yüzden:

- **Açılış:** dikey çekim (IMG_5651) tam yükseklikte solda, sağda başlık alanı. Sonraki yatay plana yatay kaydırma geçişiyle geçilir.
- **Diğer sahneler:** dikey kareden 16:9 bant kırpılıp 1920×1080'e büyütülür. Bulanık arka plan kopyası kullanılmaz; görüntü esnetilmez.

Sahneler, robot taşıma arabasını çektiği için şu sırayla kurgulanmıştır: zemin çizgileri ve lazer ışığı,
raf sıraları arasında ilerleme, taşıyıcı robot detayı, depo sahası, yükleme kapıları önünde manevra,
hedefe doğru taşıma. Metinler yalnızca görüntüde görülen şeyleri anlatır; hız, kapasite, verimlilik veya
güvenlik iddiası içermez.

Ses kullanılmadı. Müzik için kullanım hakkı doğrulanmış bir dosya yok; kaynak seslerin kalitesi de
doğrulanmadı.

Logo üretilmedi; kurumsal kimlik dosyası (logo, font, renk) klasörde yoktu. Yerine nötr koyu gri, kırık beyaz
ve floor işaretlerinden alınmış tek bir sarı vurgu rengi kullanıldı.
