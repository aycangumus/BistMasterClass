# BistMasterClass: Claude için kalıcı notlar

Bu dosya, bu depoda çalışan her Claude oturumunun uyması gereken kullanıcı kurallarını içerir.

## Veri kaynağı (kullanıcı talimatı, 19.12.2026)
- **Sadece İdeal (iDeal Data) verisi kullan.** Backtest, analiz ve raporlarda
  **TradingView verisi kullanma**. TradingView MCP araçlarıyla (get_ohlcv, run_pine_backtest,
  run_pine_indicator vb.) veri çekme ya da backtest koşma.
- İdeal verisi kullanıcının Windows bilgisayarındaki İdeal programındadır. Veri, İdeal'den
  CSV olarak dışa aktarılır (`trend_master_60/ideal/VeriAktar_BIST30.cs`), sonra
  `trend_master_60/data/ideal/` klasörüne konur ve Python ile test edilir.
- Eski TradingView tabanlı sonuçlar (`trend_master_60/results/raw`, `results/bulk`) karar
  için kullanılmaz.

## İşlem maliyeti
- Komisyon: alışta %0.02, satışta %0.02 (onbinde 2, her yön). **Testler sadece bu oranla
  yapılır.** Kullanıcı istemedikçe başka komisyon senaryosu / duyarlılık testi koşma.

## Kullanıcı
- Pine Script ile kod yazıyor, Python öğreniyor. Python kodlarını Türkçe açıklamalı
  ve mümkünse Pine karşılıklarıyla yaz.
- İletişim ve raporlar Türkçe.
- Piyasa: BIST (spot, sadece long varsayılan).
