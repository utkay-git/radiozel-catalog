# RadioZel · Ortak müzik kataloğu

Bu depo yalnızca herkese açık müzik üst verilerini ve dizin güncelleyicisini barındırır. Ses dosyaları, uygulama, özel anahtar veya cihaz kitaplığı içermez. Liste sunucu üzerinde ses aktarmaz. Kaynağın erişilebilirliği ve bölgesel kısıtlamalar değişebilir.

## Yayımlama

`v1/index.json` uygulamadaki özgün 4.567 kayda eklenen ortak dizindir. Bir bölüm APK içinde de yer alır; toplamı hesaplarken iki kere saymayın. Her bölümün adı tam içeriğinin SHA-256 değeridir. Satır sırası: başlık, sanatçı, HTTPS kaynak, eser sayfası, kategori, saniye (0: belirtilmemiş). Eski kayıtları ve eski bölüm dosyalarını koruyun. `inventory.json` tarama konumlarını ve özgün kayıtların tekrar eklenmesini önleyen özetleri tutar. Kaynakların CC0 olarak işaretlediği müzik üst verileri kullanılır: Internet Archive Netlabels, Wikimedia Commons ve başlangıç seçkisinde SoundSafari. Her kaydın kaynak sayfası ayrı verilir.

Günlük GitHub Actions görevi 03:17 UTC için ayarlanmıştır, ayrıca elle çalıştırılabilir. Yeni uygun eser yoksa katalog sürümü değişmez. Python 3.10+ standart kitaplığı ile doğrulama: `python3 -IB publish.py verify`. Güncelleme: `python3 -IB publish.py update`. Yeni sürümü ancak doğrulama başarılı olduğunda yayımlayın. Kataloğu yalnızca GitHub Actions günceller; kişisel telefonlardan veri alınmaz.
