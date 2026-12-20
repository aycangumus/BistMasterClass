# BistMasterClass: Claude için kalıcı notlar

Bu dosya, bu depoda çalışan her Claude oturumunun uyması gereken kullanıcı kurallarını içerir.

## Veri kaynağı (kullanıcı talimatı, 19.12.2026)
- **Sadece İdeal (iDeal Data) verisi kullan.** Backtest, analiz ve raporlarda
  **TradingView verisi kullanma**. TradingView MCP araçlarıyla (get_ohlcv, run_pine_backtest,
  run_pine_indicator vb.) veri çekme ya da backtest koşma.
- İdeal verisi kullanıcının Windows bilgisayarındaki İdeal programındadır. Veri, İdeal'den
  CSV olarak dışa aktarılır (`trend_master_60/ideal/VeriAktar_BIST30.cs`), sonra
  `trend_master_60/data/ideal/` klasörüne konur ve Python ile test edilir.
- Eski TradingView tabanlı sonuçlar silindi; yerine yalnızca İdeal sonuçları (`results/ideal/`) kullanılır.

## İşlem maliyeti (kesin kural)
- Komisyon **sadece ve sadece onbinde 2**: alışta %0.02, satışta %0.02. Başka bir alternatif yok.
- Başka komisyon oranıyla test, senaryo, duyarlılık analizi, oran dönüştürme **yapılmaz**.
  Kodda komisyon seçeneği/parametresi sunulmaz (Python'da sabit `KOMISYON = 0.0002`).
- Eski %0.05'lik veriler gereksiz olduğu için 19.12.2026'da silindi; yeniden üretilmez.

## Terimler
- **m_aort**: aylık ağırlıklı ortalama fiyat; ay başında sıfırlanır, o bara kadarki işlemlerle hesaplanır.
- **w_aort**: haftalık ağırlıklı ortalama fiyat; hafta başında (Pazartesi) sıfırlanır.
- AORT = toplam TL hacim / toplam lot (TL hacim yoksa toplam(hlc3 x lot) / toplam lot).
  Pine: `ta.vwap(hlc3, timeframe.change("M"))` / `ta.vwap(hlc3, timeframe.change("W"))`.
  Python: `trend_master.aort(df, "M")` / `aort(df, "W")`.

- **MAORT60** (kullanıcı bazen "MAaort60" yazar): kullanıcının canlı İdeal robotu, BIST30, 60 dk,
  M_AORT tabanlı (XU100, BIST30 üyelik, açılış, günlük −%3 kapıları). Trend Master 60 + m_aort
  filtresiyle AYNI ŞEY DEĞİL. Kodu ve verisi dizüstünde (`Ideal/maort60_egri.py`, iDeal ChartData);
  bu depoda yok. Ölçülmüş sonuç 01.04.2019–18.12.2026: +%3.175, yıllık %57,7, dd −%12,4
  (kaynak: dizüstü oturumu "MaOrt60 ve Bist30Hedge", 20.12.2026). Kıyaslar `yedi_gosterge/` altında.

## Kullanıcı
- Pine Script ile kod yazıyor, Python öğreniyor. Python kodlarını Türkçe açıklamalı
  ve mümkünse Pine karşılıklarıyla yaz.
- İletişim ve raporlar Türkçe.
- Piyasa: BIST (spot, sadece long varsayılan).
