# Trend Master 60: BIST 30 Periyot Testi

KAMA (Kaufman Adaptif Ortalama) ve ATR volatilite bantlarına dayanan "Trend Master 60"
stratejisinin BIST 30 hisselerinde **30 / 60 / 90 / 120 / 180 / 240 dakikalık** periyotlarda
2020'den bu yana testi.

> **Durum (19.12.2026):** 30, 60 ve 90 dk testleri **30 hissenin tamamında** bitti.
> 120 ve 180 dk testleri yalnızca 4-6 hissede yapılabildi, 240 dk testi henüz yapılmadı.
> Sebep: TradingView bağlantısının günlük çağrı kotası doldu. Eksik periyotları sizin
> de çalıştırabilmeniz için adımlar aşağıda: [Eksik periyotları kendiniz çalıştırın](#eksik-periyotları-kendiniz-çalıştırın).

---

## 1. Sonuç

**Test koşulları:** BIST 30 (Ekim-Aralık 2026 bileşimi), 02.01.2020 - 16.12.2026,
başlangıç 100.000 TL, her işlemde sermayenin %100'ü, **sadece long** (AL sinyalinde girilir,
SAT sinyalinde çıkılır, açığa satış yok). Sinyal bar kapanışında oluşur, emir bir sonraki
barın açılışında gerçekleşir. Komisyon her yönde %0.05.
Getiriler **TL bazında ve nominaldir** (enflasyondan arındırılmamıştır).

### Periyot karşılaştırması (30 hissenin tamamı)

| | **30 dk** | **60 dk** | **90 dk** |
|---|---:|---:|---:|
| Eşit ağırlıklı portföy getirisi (%0.05 komisyon) | **%1.155** | %1.013 | %1.010 |
| Medyan hisse getirisi | %940 | **%948** | %746 |
| Medyan yıllık getiri | %41,2 | **%41,6** | %35,9 |
| En iyi periyot olduğu hisse sayısı | 9 | **11** | 10 |
| Al-tut'u geçen hisse | **15** / 30 | 13 / 30 | 12 / 30 |
| Medyan al-tut farkı (puan) | **-0,5** | -66 | -139 |
| Medyan maksimum düşüş | %37,0 | **%35,7** | %36,2 |
| Medyan kazanma oranı | %44,4 | %45,2 | **%46,7** |
| Medyan kâr faktörü | 1,43 | 1,52 | **1,61** |
| Ortalama işlem sayısı (7 yıl) | 252 | 149 | **103** |
| Eşit ağırlık getirisi, komisyon **%0.1** (yaklaşık) | %876 | %860 | **%902** |
| Eşit ağırlık getirisi, komisyon **%0.2** (yaklaşık) | %491 | %613 | **%716** |

Aynı dönemde hisseleri alıp tutmanın medyan getirisi: **%851**.

### Kısmi sonuçlar: 120 ve 180 dk (TradingView'in kendi strateji motoruyla)

Toplam getiri %, (kapalı işlemler + açık pozisyon) / sermaye:

| Hisse | 30 dk | 60 dk | 90 dk | 120 dk | 180 dk |
|---|---:|---:|---:|---:|---:|
| AEFES | 668 | **1.283** | 425 | 423 | 638 |
| KCHOL | 471 | 621 | 616 | **674** | 652 |
| SASA | 3.172 | **3.446** | 1.969 | 1.165 | 2.164 |
| TCELL | 122 | **177** | 154 | 116 | - |
| TRALT | **1.515** | 1.421 | 945 | 367 | - |
| TUPRS | 1.208 | **1.702** | 1.116 | 930 | 1.291 |

120 dk, 6 hissenin 5'inde; 180 dk ise 4 hissenin 3'ünde 60 dk'nın gerisinde kaldı.

### Yorum

1. **En yüksek getiri, düşük komisyonda 30 dk.** Sermaye 30 hisseye eşit bölünseydi
   30 dk %1.155 ile ilk sırada. Ama 60 ve 90 dk'dan farkı küçük ve hisseden hisseye
   değişiyor. Medyan getiride ve "en iyi periyot" sayısında 60 dk önde.
2. **Komisyon yükseldikçe sıralama tersine dönüyor.** 30 dk, 60 dk'nın ~1,7 katı işlem
   yapıyor. Komisyon %0.1 olunca üçü başa baş, %0.2 olunca sıralama 90 > 60 > 30.
   Kayma (slippage) da eklenirse kısa periyotlar daha da geriler.
3. **60 dk en dengeli seçim.** Medyan getirisi 30 dk ile aynı, işlem sayısı %40 daha az,
   düşüşü biraz daha düşük. Kısmi verilere göre 120/180 dk ise 60 dk'nın gerisinde.
4. **Strateji al-tut'u belirgin şekilde geçmiyor.** 30 dk'da hisselerin yarısında al-tut'u
   geçiyor, 60/90 dk'da çoğunlukla geride. Bu sistem getiri artırıcıdan çok,
   düşüş trendlerinde nakde geçip riski azaltan bir trend filtresi olarak düşünülmeli.

---

## 2. Yöntem ve doğrulama

TradingView bağlantısının günlük kotası 180 ayrı backtest'e (30 hisse x 6 periyot)
yetmediği için iki yol birlikte kullanıldı:

1. **Gerçek strateji testleri** (`pine/TrendMaster60_Strategy.pine`): TradingView Deep
   Backtesting ile tek tek koşuldu. Kota bitmeden 30 test tamamlandı; sonuçlar `results/raw/` klasöründe.
2. **Toplu test** (`pine/TrendMaster60_BIST30_TopluTest.pine`): Tek bir Deep Backtesting
   çalıştırmasında `request.security` ile 30 hissenin her birini kendi verisinde simüle
   eder. Sonuçları raporun işlem yorumlarına yazar. Her periyot için 1 çağrı yeterli.

**Doğrulama:** Toplu test, TradingView'in kendi motoruyla çakışan 20 testte karşılaştırıldı
(`results/dogrulama_toplu_vs_tradingview.csv`):
- **İşlem sayısı 20 testin 19'unda birebir aynı.** Tek fark TUPRS 30 dk'da: kesim
  tarihindeki 1 işlemden kaynaklanıyor.
- Net kâr farkı medyan **%1,9**. En büyük fark SASA'da (±%10): fiyatın 1 TL'nin altında
  olduğu dönemlerde lot ve fiyat yuvarlaması farklı çalışıyor.
- Sinyaller birebir aynı, fark yalnızca pozisyon büyüklüğü yuvarlamasından geliyor.
  Bu fark periyotların sıralamasını değiştirecek büyüklükte değil.

### Bilinmesi gereken sınırlar

- **Hayatta kalan yanlılığı:** Bugünkü BIST 30 listesi kullanıldı. 2020'de endekste olup
  sonradan çıkan hisseler test edilmedi.
- Fiyatlar bölünmeye göre düzeltilmiş, **temettüye göre düzeltilmemiş**. Al-tut getirisine
  temettüler dahil değil.
- Kayma (slippage) sıfır kabul edildi.
- Komisyon duyarlılığı tablosundaki %0.1 ve %0.2 değerleri yaklaşık hesaplandı
  (`(1+R) * ((1-2c')/(1-2c))^işlem_sayısı`).
- ASTOR 2023'te halka arz olduğu için test dönemi daha kısa.
- 1 saatlik toplu raporda bazı hisselerin maksimum düşüş alanı kesildi. Bu hisseler
  medyan düşüş hesabına alınmadı.

---

## 3. Dosyalar

| Dosya | Açıklama |
|---|---|
| `ideal/TrendMaster60_Sistem.cs` | **İdeal** sistem kodu (C#). AL / F (kapat), isteğe bağlı AL / SAT |
| `pine/TrendMaster60_Indicator.pine` | Orijinal gösterge (değiştirilmedi) |
| `pine/TrendMaster60_Strategy.pine` | Test için strateji sürümü (Strategy Tester'da çalışır) |
| `pine/TrendMaster60_BIST30_TopluTest.pine` | 30 hisseyi tek çalıştırmada test eden script |
| `python/trend_master.py` | Python gösterge + backtest motoru (Pine ile satır satır eşleşir) |
| `python/analyze_results.py` | Sonuçları periyot bazında özetler |
| `results/periyot_ozet.csv` | Periyot özet tablosu |
| `results/bist30_tum_sonuclar.csv` | 30 hisse x periyot, tüm metrikler |
| `results/hisse_bazinda_en_iyi.csv` | Her hissenin en iyi periyodu |
| `results/raw/*.csv` | TradingView strateji motorunun ham sonuçları |
| `results/bulk/tf_*.txt` | Toplu testin ham çıktısı |

### İdeal'de çalıştırma
1. İdeal > Sistem Editörü > Yeni Sistem: `ideal/TrendMaster60_Sistem.cs` içeriğini yapıştırın.
2. Grafikte periyodu seçin (30 / 60 / 90 / 120 / 180 / 240 dk) ve Sistem Test ekranında
   01.01.2020 - bugün aralığını, %0.05 komisyonla test edin.
3. Not: Kod burada İdeal'de derlenemedi (İdeal bir Windows masaüstü uygulaması).
   Mantık, test edilen Pine kodu ile aynı. `Sistem.GrafikFiyatSec`, `Sistem.Liste`,
   `Sistem.Yon` ve `Sistem.Cizgiler` isimleri sürümünüzde farklıysa yalnızca o satırları
   uyarlamanız yeterli.

### Python ile çalıştırma
```bash
pip install pandas numpy
python python/trend_master.py THYAO_60.csv            # TradingView/İdeal'den dışa aktarılan CSV
python python/trend_master.py THYAO_30.csv --resample 3 --trades   # 30 dk -> 90 dk
python python/analyze_results.py                      # results/ altındaki özetleri yeniden üretir
```

### Eksik periyotları kendiniz çalıştırın
1. TradingView > Pine Editor: `pine/TrendMaster60_BIST30_TopluTest.pine` içeriğini yapıştırıp grafiğe ekleyin
   (grafik sembolü herhangi bir BIST hissesi olabilir, örn. THYAO).
2. Grafik periyodunu **2s / 3s / 4s** yapın.
3. Strateji Test Cihazı'nda **Deep Backtesting**'i açın, 01.01.2020 - 18.12.2026 aralığını seçin.
4. "İşlem Listesi"nde 30 rapor işlemi görünür. Giriş yorumu
   `SEMBOL|net_kar|açık_poz_kar|işlem|kazanan|max_düşüş`, çıkış yorumu ise
   `brüt_kar|brüt_zarar|ilk_fiyat|son_fiyat|başlangıç`. Her satırı `|` ile birleştirip
   `results/bulk/tf_120.txt` gibi bir dosyaya yazın ve `python python/analyze_results.py` çalıştırın.

*Bu çalışma yatırım tavsiyesi değildir. Geçmiş performans gelecekteki sonuçları garanti etmez.*
