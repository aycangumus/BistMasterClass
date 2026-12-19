# Trend Master 60: BIST 30 Periyot Testi

KAMA (Kaufman Adaptif Ortalama) ve ATR volatilite bantlarına dayanan "Trend Master 60"
stratejisinin BIST 30 hisselerinde **30 / 60 / 90 / 120 / 180 / 240 dakikalık** periyotlarda
2020'den bu yana testi.

> **Önemli (19.12.2026):** Bundan sonra **sadece İdeal verisi** kullanılacak.
> Aşağıdaki Bölüm 1-2'deki sonuçlar TradingView verisiyle elde edildi. Bunlar karar için
> kullanılmayacak; İdeal verisi gelince aşağıdaki Bölüm 0'daki yöntemle yenilenecek.

---

## 0. İdeal verisiyle test

1. **Veriyi İdeal'den aktarın:** İdeal > Sistem Editörü > Yeni Sistem'e
   `ideal/VeriAktar_BIST30.cs` kodunu yapıştırın ve herhangi bir grafiğe bir kez ekleyin.
   30 hissenin 30/60/90/120/180/240 dk verisi `C:\iDeal\Aktarim\` klasörüne
   `THYAO_30.csv` gibi dosyalar olarak yazılır. `_aktarim_log.txt` dosyası her dosyanın
   bar sayısını ve tarih aralığını gösterir. İdeal'in desteklemediği periyotlar
   (örn. 90/180 dk) sorun değil, Python bunları 30 dk veriden üretir.
2. **CSV'leri depoya koyun:** `trend_master_60/data/ideal/` klasörüne.
3. **Testi çalıştırın:**
   ```bash
   python python/ideal_test.py                    # komisyon %0.02, başlangıç 2020-01-01
   python python/ideal_test.py --komisyon 0.05    # başka komisyonla
   ```
   Sonuçlar `results/ideal/` klasörüne yazılır: `periyot_ozet.csv`, `tum_sonuclar.csv`,
   `hisse_bazinda_en_iyi.csv` ve `veri_kaynaklari.csv` (hangi periyot İdeal'den, hangisi 30 dk'dan).

Test kuralları önceki testle aynı: göstergeler 2019 sonundan itibaren ısınır, işlemler
01.01.2020'den itibaren açılır. Sinyal bar kapanışında, işlem bir sonraki bar açılışında.
Sermayenin %100'ü, sadece long, her yönde %0.02 komisyon. Komisyon farklı seviyeleri
(%0.05, %0.1) de tam olarak yeniden test edilir, formülle dönüştürülmez.

---

## 1. Eski sonuç (TradingView verisi, kullanılmayacak)

**Test koşulları:** BIST 30 (Ekim-Aralık 2026 bileşimi), 02.01.2020 - 16.12.2026,
başlangıç 100.000 TL, her işlemde sermayenin %100'ü, **sadece long** (AL sinyalinde girilir,
SAT sinyalinde çıkılır, açığa satış yok). Sinyal bar kapanışında oluşur, emir bir sonraki
barın açılışında gerçekleşir. **Komisyon her yönde %0.02 (onbinde 2).**
Getiriler **TL bazında ve nominaldir** (enflasyondan arındırılmamıştır).

> Testler %0.05 komisyonla koşuldu, sonra %0.02'ye dönüştürüldü. Komisyon sinyalleri
> değiştirmediği için işlemler aynı kalır, değişen tek şey her işlemin maliyetidir.
> Dönüşüm formülü Python motoruyla kontrol edildi, hata %0.1'in altında (bkz. Bölüm 2).

### Periyot karşılaştırması (30 hissenin tamamı, %0.02 komisyon)

| | **30 dk** | **60 dk** | **90 dk** |
|---|---:|---:|---:|
| Eşit ağırlıklı portföy getirisi | **%1.360** | %1.117 | %1.080 |
| Medyan hisse getirisi | **%1.119** | %1.050 | %799 |
| Medyan yıllık getiri | **%44,4** | %43,5 | %37,1 |
| En iyi periyot olduğu hisse sayısı | **14** | 10 | 6 |
| Al-tut'u geçen hisse | **15** / 30 | **15** / 30 | 12 / 30 |
| Medyan al-tut farkı (puan) | **+130** | +12 | -96 |
| Medyan maksimum düşüş* | %37,0 | **%35,7** | %36,2 |
| Medyan kazanma oranı* | %44,4 | %45,2 | **%46,7** |
| Medyan kâr faktörü* | 1,43 | 1,52 | **1,61** |
| Ortalama işlem sayısı (7 yıl) | 252 | 149 | **103** |

\* %0.05 komisyonlu testten; %0.02'de çok az değişir.

Aynı dönemde hisseleri alıp tutmanın medyan getirisi: **%851**.

### Maliyet duyarlılığı (eşit ağırlıklı portföy getirisi)

Komisyona alış-satış makası ve kayma da eklendiğinde yön başına toplam maliyet:

| Yön başına toplam maliyet | 30 dk | 60 dk | 90 dk |
|---|---:|---:|---:|
| %0.02 (sadece sizin komisyonunuz) | **%1.360** | %1.117 | %1.080 |
| %0.05 | **%1.155** | %1.013 | %1.010 |
| %0.1 | %876 | %860 | **%902** |
| %0.2 | %491 | %613 | **%716** |

### Kısmi sonuçlar: 120 ve 180 dk (TradingView'in kendi strateji motoruyla, %0.02'ye dönüştürüldü)

Toplam getiri %, (kapalı işlemler + açık pozisyon) / sermaye:

| Hisse | 30 dk | 60 dk | 90 dk | 120 dk | 180 dk |
|---|---:|---:|---:|---:|---:|
| AEFES | 792 | **1.406** | 460 | 445 | 665 |
| KCHOL | 571 | 692 | 663 | **708** | 684 |
| SASA | 3.681 | **3.770** | 2.108 | 1.220 | 2.250 |
| TCELL | 161 | **203** | 170 | 126 | - |
| TRALT | **1.804** | 1.576 | 1.015 | 390 | - |
| TUPRS | 1.423 | **1.873** | 1.197 | 976 | 1.348 |

120 dk, 6 hissenin 5'inde 30 dk'nın da 60 dk'nın da gerisinde kaldı. 180 dk ise
4 hissenin 4'ünde 60 dk'nın, 3'ünde 30 dk'nın gerisinde. (Bu 6 hisse tesadüfen 60 dk'nın
güçlü olduğu hisseler. 30 hissenin tamamında 30 dk önde.)

### Yorum

1. **Sizin komisyonunuzla (%0.02) en yüksek getiri 30 dk'da.** Eşit ağırlıklı portföyde
   %1.360 (60 dk %1.117, 90 dk %1.080), medyan hisse getirisi %1.119. 30 hissenin 14'ünde
   en iyi periyot 30 dk.
2. **Bu üstünlük işlem maliyetine bağlı.** 30 dk, 60 dk'nın ~1,7 katı işlem yapıyor
   (yılda ~36 işlem). Komisyon, makas ve kayma toplamı yön başına %0.05'e çıkarsa
   30 dk hâlâ önde ama fark daralıyor. %0.1'de üç periyot başa baş, %0.2'de sıralama
   tersine dönüyor. BIST 30 hisselerinde 1 fiyat kademesi fiyatın kabaca %0.04-0.1'i kadar;
   piyasa emriyle işlem yaparsanız gerçek maliyetiniz %0.02'nin üzerinde olacaktır.
3. **60 dk daha az işlemle yakın sonuç veriyor.** Medyan getirisi 30 dk'ya yakın, işlem
   sayısı %40 daha az, düşüşü biraz daha düşük. Emirleri elle giriyorsanız ya da kayma
   yüksekse daha güvenli seçim. 120/180 dk kısmi verilere göre zayıf.
4. **Strateji, al-tut'u hisselerin yarısında geçiyor.** 30 dk'da medyan fark +130 puan,
   ama 30 hissenin 15'inde al-tut daha iyi. Bu sistem getiri artırıcıdan çok, düşüş
   trendlerinde nakde geçip riski azaltan bir trend filtresi olarak düşünülmeli.

---

## 2. Eski yöntem ve doğrulama (TradingView verisi)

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
- Tüm testler %0.05 komisyonla koşuldu. Diğer komisyonlara geçiş
  `(1+R') = (1+R) * ((1-2c')/(1-2c))^işlem_sayısı` formülüyle yapıldı. Komisyon
  sinyalleri değiştirmediği için işlemler aynı kalır. Python motoruyla 20 sentetik
  seride, aynı veriyi doğrudan %0.02 ile test edip karşılaştırdım: hata %0.1'in altında.
  Kazanma oranı, kâr faktörü ve maksimum düşüş %0.05'teki değerlerdir.
- ASTOR 2023'te halka arz olduğu için test dönemi daha kısa.
- 1 saatlik toplu raporda bazı hisselerin maksimum düşüş alanı kesildi. Bu hisseler
  medyan düşüş hesabına alınmadı.

---

## 3. Dosyalar

| Dosya | Açıklama |
|---|---|
| `ideal/TrendMaster60_Sistem.cs` | **İdeal** sistem kodu (C#). AL / F (kapat), isteğe bağlı AL / SAT |
| `ideal/VeriAktar_BIST30.cs` | **İdeal** veri aktarımı: 30 hisse x 6 periyot -> CSV |
| `python/ideal_test.py` | İdeal CSV'leriyle 6 periyot testi ve karşılaştırma |
| `data/ideal/` | İdeal'den aktarılan CSV'ler (siz koyacaksınız) |
| `results/ideal/` | İdeal verisiyle test sonuçları |
| `pine/TrendMaster60_Indicator.pine` | Orijinal gösterge (değiştirilmedi) |
| `pine/TrendMaster60_Strategy.pine` | Test için strateji sürümü (Strategy Tester'da çalışır) |
| `python/trend_master.py` | Python gösterge + backtest motoru (Pine ile satır satır eşleşir) |
| `results/*.csv`, `results/raw/`, `results/bulk/` | Eski TradingView tabanlı sonuçlar (kullanılmayacak) |
| `pine/TrendMaster60_BIST30_TopluTest.pine`, `python/analyze_results.py` | Eski TradingView toplu testi ve analizi |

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
python python/ideal_test.py                                         # 30 hisse x 6 periyot (İdeal verisi)
python python/trend_master.py data/ideal/THYAO_60.csv                # tek hisse, tek periyot
python python/trend_master.py data/ideal/THYAO_30.csv --resample 3 --trades   # 30 dk -> 90 dk, işlem listesi
```

*Bu çalışma yatırım tavsiyesi değildir. Geçmiş performans gelecekteki sonuçları garanti etmez.*
