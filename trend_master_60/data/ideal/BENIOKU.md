# İdeal verisi

Bu klasöre İdeal'den aktarılan CSV dosyalarını koyun (`ideal/VeriAktar_BIST30.cs` ile üretilir).

- Dosya adı: `SEMBOL_PERIYOT.csv`, örn. `THYAO_30.csv`, `THYAO_60.csv`
- En az 30 dk dosyaları gerekli; 60/90/120/180/240 dk dosyası yoksa Python 30 dk veriden üretir.
- Biçim esnek: `,` veya `;` ayraç, nokta veya virgül ondalık, `yyyy-MM-dd HH:mm` veya `dd.MM.yyyy HH:mm` tarih.
- Ayrıca `_aktarim_log.txt` dosyasını da koyarsanız aktarım kontrol edilebilir.

Sonra: `python python/ideal_test.py`
