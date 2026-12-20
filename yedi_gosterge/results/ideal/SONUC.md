# Yedi Gösterge Botu vs MAORT60: İdeal sonucu

**Cevap: ulaşmıyor.** 216 ayarın (108 ayar × 30/60 dk) hiçbiri tam dönemde MAORT60'ın +%3.175'ine
ulaşmadı. En yakın aday 30 dk'da 2019–2022'de seçilen ayar. 2023 sonrasında MAORT60 ile başa baş
gidiyor (+%215'e +%220), ama en büyük düşüşü daha derin (−%19,9'a −%12,4).

## Nasıl ölçüldü

- **Yer:** Dizüstündeki "MaOrt60 ve Bist30Hedge" oturumu, 20.12.2026.
- **Kod:** Bu depodaki `yedi_gosterge` kodu (commit 6fdd21d) değiştirilmeden kullanıldı.
- **Motor:** MAORT60'ın kendi motoru (`maort60_egri.sim` / `portfoy`), değiştirilmeden.
- **İşlem fiyatı:** Karar ve işlem mum kapanışında. Açılış ya da kapanış seansı mumunda karar
  verilirse işlem sonraki mumun açılışından.
- **Maliyet ve faiz:** Komisyon onbinde 2 / yön, faiz 0.
- **Portföy:** O günkü BIST30 üyelerine eşit pay.
  - Giriş yalnız hisse BIST30 üyesiyken yapılır; üyelik bitince çıkılır. Eklenen tek kural bu.
  - Üyelik kapısı kapalıyken pozisyonlar `pozisyon7` ile her senette birebir aynı.
- **Veri:** iDeal ChartData 5 dk'dan 30 ve 60 dk mumlar üretildi. Göstergeler 01.10.2018'den ısındı.
- **Dönem:** 01.04.2019–18.12.2026.
- **Senetler:** Dönem boyunca BIST30'a giren 50 senedin 48'i. SODA ve TRKCM'nin verisi yok;
  MAORT60'ta da yok.
- **Seçim kuralı:** Izgarada ayar yalnız 2019–2022'de (IS) seçildi, 2023 ve sonrası (OOS)
  dürüst test olarak kullanıldı.

## Sonuç

| Sistem | Toplam | Yıllık | En büyük düşüş | IS 2019–22 | OOS 2023–26 | İşlem | Kazanma | PF |
|---|---|---|---|---|---|---|---|---|
| **MAORT60** | **+%3.175** | %57,7 | −%12,4 | +%922 | +%220 | 5.835 | | 2,47 |
| Bot7 kitap, 30 dk | +%1.036 | %37,3 | −%7,1 | +%335 | +%161 | 11.503 | %33,5 | 1,7 |
| Bot7 kitap, 60 dk | +%963 | %36,2 | −%10,2 | +%379 | +%122 | 6.327 | %35,5 | 2,0 |
| Bot7 IS-seçilen, 30 dk | +%2.844 | %55,5 | −%19,9 | +%833 | +%215 | | | |
| Bot7 IS-seçilen, 60 dk | +%2.330 | %51,7 | −%17,9 | +%810 | +%167 | | | |

- **Kitap ayarı:** Görseldeki değerler. McGinley 14, ATR stop 1,5, ADX ≥ 25, Supertrend 10/3,
  RSI > 50, BB genişliği artıyor, Donchian 20.
- **IS-seçilen ayar:** 30 ve 60 dk'da aynı çıktı. McGinley 21, ATR stop 3, ADX filtresi kapalı,
  BB filtresi kapalı, Donchian 60. Yani görseldeki iki filtre (ADX ve BB) kapatılınca ve çıkış
  gevşetilince getiri artıyor.
- 30 dk IS-seçilen ayarın OOS yıllık getirisi %33,9, OOS en büyük düşüşü −%14,2. MAORT60'ın OOS
  yıllık getirisi %34,5. Bu ayar OOS'ta 108 ayar içinde 40. sırada.

Yıl yıl (%):

| | 2019* | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026** |
|---|---|---|---|---|---|---|---|---|
| MAORT60 | 23,4 | 67,7 | 67,9 | 194,2 | 61,3 | 36,2 | 14,2 | 27,9 |
| Bot7 kitap 30 dk | 15,5 | 45,0 | 27,9 | 103,3 | 37,5 | 29,8 | 29,6 | 12,8 |
| Bot7 kitap 60 dk | 21,8 | 40,2 | 33,9 | 109,4 | 29,9 | 24,9 | 20,5 | 13,5 |
| Bot7 IS-seçilen 30 dk | 32,0 | 56,8 | 48,0 | 204,7 | 41,4 | 42,6 | 29,4 | 20,9 |
| Bot7 IS-seçilen 60 dk | 34,1 | 63,6 | 38,3 | 200,0 | 33,5 | 38,1 | 22,6 | 18,2 |

\* 01.04.2019'dan. \** 18.12.2026'ya kadar. Yıl yıl rakamlar bileşik olarak toplamları tutuyor
(bulut oturumunda kontrol edildi; farklar yalnız yuvarlamadan).

## Izgaranın tamamı (108 ayar × 2 periyot)

MAORT60'ı geçen ayar sayısı:

| Dönem | 30 dk | 60 dk |
|---|---|---|
| Tam dönem | 0 | 0 |
| IS (2019–22) | 0 | 0 |
| OOS (2023–26) | 30 | 0 |

- Tam dönemin en iyisi 30 dk'da +%2.925, 60 dk'da +%2.330. Bu yalnız bilgi içindir; tam dönemde
  seçim geçmişe uydurma olur.
- Medyan ayar 30 dk'da tam dönem +%2.254, OOS +%203; 60 dk'da tam dönem +%1.882, OOS +%157.

## Yorum

- **30 dk, 60 dk'dan iyi:** Her ölçüde böyle.
- **2023 sonrası (OOS) neden başa baş:** MAORT60'ın 2025'i zayıf (%14,2). Bot7 bu yılda daha iyi.
- **Fark nereden geliyor:** Asıl fark 2019–2022 boğa döneminde. MAORT60 2021'de %67,9 yaptı,
  Bot7 IS-seçilen ayar %48,0.
- **Dikkat:** 2023 sonrasında 30 ayarın MAORT60'ı geçmesi tek başına yeterli kanıt değil. O 30
  ayarı önceden seçmenin yolu yok; IS'de seçilen ayar OOS'ta 40. sırada.
- **Sonuç:** Bot7, MAORT60'ın yerine geçmiyor. Daha düşük düşüşlü (kitap ayarı) ya da benzer
  getirili ama daha oynak (IS-seçilen) bir alternatif.

## Dosyalar (dizüstü, bu depoda değil)

- `Ideal/arastirma/yedi_gosterge/yedi_maort.py` (dizüstü deposu, commit 421b74f)
- `Ideal/arastirma/yedi_gosterge/sonuc/yedi_maort_portfoy.csv` (216 satır),
  `yedi_maort_gunluk.csv`, `yedi_maort_ozet.json`

*Yatırım tavsiyesi değildir.*
