# Yedi Gösterge Botu (7 indikatör) vs MAORT60

"The 7 Best Indicators for Trading Bots" görselindeki kurgunun BIST 30 için kurallaştırılmış hali:
**1 taban, 2 teyit, 1 volatilite filtresi, 1 çıkış, ATR ile stop**. Soru: BIST 30'da 30 dk ve 60 dk'da,
01.04.2019'dan bugüne, **MAORT60 kadar ya da daha fazla** toplam getiri verir mi?

> **Sonuç (İdeal, MAORT60'ın kendi motoru, 01.04.2019–18.12.2026):** MAORT60'a **ulaşmıyor**.
> 216 ayarın hiçbiri +%3.175'i geçmedi.
>
> | Sistem | Toplam | En büyük düşüş |
> |---|---|---|
> | Kitap ayarı, 30 dk | +%1.036 | −%7,1 |
> | Kitap ayarı, 60 dk | +%963 | −%10,2 |
> | 2019–22'de seçilen ayar, 30 dk | +%2.844 | −%19,9 |
>
> Seçilen ayar 2023 sonrasında MAORT60 ile başa baş: +%215'e karşı +%220.
> Ayrıntı: [results/ideal/SONUC.md](results/ideal/SONUC.md).

## Kurallar

| # | Gösterge | Görev | Kural (bar kapanışında) |
|---|---|---|---|
| 01 | McGinley Dynamic (14, k=0,6) | Taban / trend | Kapanış > MD **ve** MD yükseliyor, yoksa long yasak |
| 02 | ATR (14) | Stop | İlk stop = giriş sinyali kapanışı − 1,5 × ATR |
| 03 | ADX (14) | Trend gücü | ADX < 25 ise işlem yok |
| 04 | Supertrend (10, 3) | Yön teyidi | Supertrend yukarı olmalı |
| 05 | RSI (14) | Momentum teyidi | RSI > 50 |
| 06 | Bollinger genişliği (20, 2) | Volatilite filtresi | Genişlik bir önceki bardan büyük (artıyor) |
| 07 | Donchian (20) | Çıkış | Son 20 barın en düşüğü kırılırsa çık (iz süren stop) |

- Hepsi aynı anda doğruysa ve pozisyon yoksa **AL**. Çıkış: stop seviyesi = max(ATR ilk stopu, Donchian altı).
- Sadece long (BIST spot). Komisyon **sabit onbinde 2** (her yön %0,02). Faiz = 0.
- Görseldeki "ATR ile boyut" seçenek olarak var (`boyut="risk"`), ama MAORT60 ile aynı koşulda
  karşılaştırmak için varsayılan sermayenin tamamı (`boyut="tam"`).

## Referans: MAORT60

Kullanıcının canlı İdeal robotu: BIST30, 60 dk, M_AORT; XU100, BIST30 üyeliği, açılış ve günlük −%3 kapıları.
İdeal motorunda (`maort60_egri.py`) ölçülmüş rakamlar (dizüstü oturumu "MaOrt60 ve Bist30Hedge", 20.12.2026):

| Dönem | Toplam | Yıllık | En büyük düşüş |
|---|---|---|---|
| 01.04.2019–18.12.2026 | **+%3.175** | %57,7 | −%12,4 |

Yıl yıl: 2019 %23,4 · 2020 %67,7 · 2021 %67,9 · 2022 %194,2 · 2023 %61,3 · 2024 %36,2 · 2025 %14,2 · 2026 ~%27,9.
MAORT60'ın kodu bu depoda yok; karşılaştırma bu sabit rakamlarla yapılır (`kiyas_test.py` içinde `MAORT60_YILLIK`).

## Nasıl ölçülür

**Asıl ölçü, portföy:** MAORT60 ile aynı biçimde hesaplanır. Hisse sayısı kadar eşit dilim açılır ve
her gün başında eşitlenir. Nakitteki dilim 0 kazanır. Sonuç bileşik toplam, yıllık getiri, en büyük
düşüş ve yıl yıl getiri olarak verilir.

**Geçmişe uydurmaya karşı:** 108 ayarlık ızgarada ayar 2019–2022'de (IS) seçilir. Seçilen ayar
2023–2026'da (OOS) MAORT60'ın aynı yıllarıyla karşılaştırılır. Referans değerler IS için +%922,
OOS için +%221'dir. Tam dönemde en iyi ayarı seçmek iyimser sonuç verir; o yüzden yalnız bilgi
olarak gösterilir.

**Hisse başına bağımsız ölçü:** Her hisse ayrı 100.000 TL ile test edilir. Bu, eski
`ideal_test.py` ölçüsüdür ve yan bilgi olarak verilir.

## Çalıştırma

1. İdeal'den 30 dk ve 60 dk veriyi aktarın: `trend_master_60/ideal/VeriAktar_BIST30.cs`. Aktarım artık
   01.10.2018'den başlıyor, böylece 01.04.2019 öncesinde ısınma payı kalıyor. CSV'leri
   `trend_master_60/data/ideal/` klasörüne koyun.
2. Testi çalıştırın:
   ```bash
   pip install pandas numpy
   cd yedi_gosterge/python
   python kiyas_test.py            # kitap ayarı, 30 ve 60 dk (birkaç saniye)
   python kiyas_test.py --izgara   # + 108 ayar, IS/OOS seçimi (~1-2 dk)
   python yedi_gosterge.py ../../trend_master_60/data/ideal/THYAO_60.csv --trades   # tek hisse
   ```
   Sonuçlar `yedi_gosterge/results/ideal/` klasörüne yazılır: `kiyas_portfoy.csv` (karar tablosu),
   `kiyas_portfoy_gunluk.csv`, `kiyas_hisse_sonuclari.csv`, `kiyas_hisse_ozeti.csv`.
3. **MAORT60 motoruyla birebir kıyas (dizüstünde):** `pozisyon7(Gostergeler(df), KITAP)` her bar için
   0/1 pozisyon serisi verir. Kararlar bar kapanışındadır, yani `maort60_egri.pozisyon` ile aynı biçimdedir.
   `df`'te `time, open, high, low, close` sütunları olmalıdır. Seri `M.sim` / `M.portfoy`'a verilirse
   bot MAORT60 ile aynı motorda, aynı BIST30 üyelik geçmişiyle ve aynı maliyetle ölçülür.

## Dosyalar

| Dosya | Açıklama |
|---|---|
| `python/yedi_gosterge.py` | Göstergeler (TradingView formülleri), giriş şartı, `backtest7` (sonraki açılışta giriş, gün içi stop emri), `pozisyon7` (kapanış bazlı, motor bağımsız) |
| `python/kiyas_test.py` | MAORT60 kıyası: 30/60 dk, kitap ayarı + ızgara, portföy ve hisse ölçüsü, IS/OOS |
| `python/test_yedi_gosterge.py` | Kod doğrulama (**sentetik veri**, rakamları sonuç değildir): ileriye bakmama, komisyon, uçtan uca |
| `pine/YediGosterge_Strategy.pine` | TradingView strateji sürümü (`backtest7` ile aynı kurallar; derlendi) |
| `ideal/YediGosterge_Sistem.cs` | İdeal sistem kodu (`pozisyon7` ile aynı kurallar) |

## Doğrulama (yapıldı)

- **İleriye bakmama:** gelecekteki barlar değiştirildiğinde geçmiş sinyaller aynı kaldı. Saf rastgele
  yürüyüşte, pozisyondayken sonraki barın ortalama getirisi 0,02 baz puan çıktı, yani ≈ 0.
- **İdeal C# kodu = Python:** C# kodu Mono ile, sahte bir `Sistem` nesnesi üzerinde değiştirilmeden
  çalıştırıldı. 2 × 15.000 barda AL/F sinyalleri Python `pozisyon7` ile **birebir aynı** çıktı
  (0 farklı bar).
  - Bu sırada iki tutarsızlık bulundu ve giderildi. Kademeli fiyatlarda ADX'in `up == down`
    eşitliği float hassasiyetine göre bozuluyordu; farklar 4 haneye yuvarlanarak çözüldü.
    pandas'ın kayan standart sapması da yuvarlama hatası yapıyordu; iki geçişli hesapla değiştirildi.
- **Pine:** TradingView derleyicisinde hatasız. Kurala uygun olarak TradingView verisiyle test edilmedi.
- **Göstergeler:** RMA (Wilder), ATR, RSI, Supertrend, Donchian ve ADX, TradingView formülleriyle
  birebir aynı. ADX'te Python ile döngülü referans arasındaki fark 1e-13.

## Bilinen sınırlar

- **Hayatta kalma yanlılığı:** Bu depodaki evren bugünkü BIST 30 listesi. MAORT60 ise geçmiş üyeliği
  kullanıyor (uye kapısı). Bu fark botun lehine çalışır. Kesin kıyas için 3. adımdaki gibi MAORT60
  motoruyla ölçülmeli.
- **İşlem fiyatı farkı:** `backtest7` girişi sonraki barın açılışından yapar, daha muhafazakârdır.
  MAORT60 karar mumunun kapanışından işlem yapar; `pozisyon7` bu biçimdedir.

*Bu çalışma yatırım tavsiyesi değildir.*
