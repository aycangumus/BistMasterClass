# Trend Master 60: BIST 30 Periyot Testi

KAMA (Kaufman Adaptif Ortalama) ve ATR volatilite bantlarına dayanan "Trend Master 60"
stratejisinin BIST 30 hisselerinde **30 / 60 / 90 / 120 / 180 / 240 dakikalık** periyotlarda
2020'den bu yana testi.

> **Kurallar:** Sadece İdeal verisi kullanılır. Komisyon sadece ve sadece **onbinde 2**
> (alışta %0.02, satışta %0.02); başka oran hesaplanmaz. Sonuçlar İdeal verisi geldiğinde
> `results/ideal/` klasörüne yazılacak.

---

## 1. İdeal verisiyle test

1. **Veriyi İdeal'den aktarın:** İdeal > Sistem Editörü > Yeni Sistem'e
   `ideal/VeriAktar_BIST30.cs` kodunu yapıştırın ve herhangi bir grafiğe bir kez ekleyin.
   30 hissenin 30/60/90/120/180/240 dk verisi `C:\iDeal\Aktarim\` klasörüne
   `THYAO_30.csv` gibi dosyalar olarak yazılır. `_aktarim_log.txt` dosyası her dosyanın
   bar sayısını ve tarih aralığını gösterir. İdeal'in desteklemediği periyotlar
   (örn. 90/180 dk) sorun değil, Python bunları 30 dk veriden üretir.
2. **CSV'leri depoya koyun:** `trend_master_60/data/ideal/` klasörüne.
3. **Testi çalıştırın:**
   ```bash
   python python/ideal_test.py                    # komisyon %0.02 / yön, başlangıç 2020-01-01
   ```
   Sonuçlar `results/ideal/` klasörüne yazılır: `periyot_ozet.csv`, `tum_sonuclar.csv`,
   `hisse_bazinda_en_iyi.csv`, `aort_karsilastirma.csv` ve `veri_kaynaklari.csv` (hangi periyot İdeal'den, hangisi 30 dk'dan).

**AORT alış filtresi:** Test her hisse-periyot için üç kez yapılır:
- `yok`: orijinal strateji.
- `m_aort`: AL sinyaline ek olarak kapanış > aylık ağırlıklı ortalama.
- `w_aort`: AL sinyaline ek olarak kapanış > haftalık ağırlıklı ortalama.

Filtre **sadece alışa** uygulanır, satış değişmez. Karşılaştırma `results/ideal/aort_karsilastirma.csv`
dosyasında: her periyotta üç seçeneğin getirisi, düşüşü, işlem sayısı ve filtrenin kaç hissede
getiriyi artırdığı. AORT için CSV'lerde `lot` ve/veya `hacim` sütunu gerekir
(güncel `VeriAktar_BIST30.cs` bunları yazar).

Test kuralları: veri 01.10.2018'den aktarılır (yedi_gosterge kıyası 01.04.2019'dan başlar); göstergeler ısınır, işlemler
01.01.2020'den itibaren açılır. Sinyal bar kapanışında, işlem bir sonraki bar açılışında.
Sermayenin %100'ü, sadece long, komisyon her yönde %0.02 (sabit, kodda değiştirilemez).

---

## 2. Dosyalar

| Dosya | Açıklama |
|---|---|
| `ideal/TrendMaster60_Sistem.cs` | **İdeal** sistem kodu (C#). AL / F (kapat), isteğe bağlı AL / SAT. `AortFiltre`: 0 yok, 1 m_aort, 2 w_aort |
| `ideal/VeriAktar_BIST30.cs` | **İdeal** veri aktarımı: 30 hisse x 6 periyot -> CSV (OHLC + lot + TL hacim) |
| `python/ideal_test.py` | İdeal CSV'leriyle 6 periyot testi ve karşılaştırma |
| `data/ideal/` | İdeal'den aktarılan CSV'ler (siz koyacaksınız) |
| `results/ideal/` | İdeal verisiyle test sonuçları |
| `pine/TrendMaster60_Indicator.pine` | Orijinal gösterge (değiştirilmedi) |
| `pine/TrendMaster60_Strategy.pine` | Test için strateji sürümü (Strategy Tester'da çalışır) |
| `python/trend_master.py` | Python gösterge + backtest motoru (Pine ile satır satır eşleşir) |

### İdeal'de çalıştırma
1. İdeal > Sistem Editörü > Yeni Sistem: `ideal/TrendMaster60_Sistem.cs` içeriğini yapıştırın.
2. Grafikte periyodu seçin (30 / 60 / 90 / 120 / 180 / 240 dk) ve Sistem Test ekranında
   01.01.2020 - bugün aralığını, %0.02 komisyonla test edin.
3. Not: Kod burada İdeal'de derlenemedi (İdeal bir Windows masaüstü uygulaması).
   Mantık, Pine ve Python kodu ile aynı. `Sistem.GrafikFiyatOku`, `Sistem.Liste`,
   `Sistem.Yon` ve `Sistem.Cizgiler` isimleri sürümünüzde farklıysa yalnızca o satırları
   uyarlamanız yeterli.

### Python ile çalıştırma
```bash
pip install pandas numpy
python python/ideal_test.py                                         # 30 hisse x 6 periyot x 3 filtre (İdeal verisi)
python python/trend_master.py data/ideal/THYAO_60.csv                # tek hisse, tek periyot
python python/trend_master.py data/ideal/THYAO_60.csv --aort M       # alış şartı: kapanış > m_aort
python python/trend_master.py data/ideal/THYAO_30.csv --resample 3 --trades   # 30 dk -> 90 dk, işlem listesi
```

*Bu çalışma yatırım tavsiyesi değildir. Geçmiş performans gelecekteki sonuçları garanti etmez.*
