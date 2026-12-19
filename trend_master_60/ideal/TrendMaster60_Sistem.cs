// =====================================================================
//  TREND MASTER 60 - İdeal Sistem Kodu
//  KAMA (Kaufman Adaptif Ortalama) + ATR Volatilite Bantları
//
//  Kaynak: TradingView Pine "Trend Master 60 - Final Alarmlı"
//  Mantık Pine kodu ile birebir aynıdır:
//    AL  : Kapanış, Üst Bandı (KAMA + ATR*Çarpan) yukarı keserse
//    SAT : Kapanış, Alt Bandı (KAMA - ATR*Çarpan) aşağı keserse
//    Aynı yönde art arda sinyal üretilmez (trendStatus filtresi).
//    AORT filtresi (isteğe bağlı, SADECE alışa ek şart; satış değişmez):
//      AortFiltre = 1 -> AL için ayrıca Kapanış > m_aort (aylık ağırlıklı ortalama)
//      AortFiltre = 2 -> AL için ayrıca Kapanış > w_aort (haftalık ağırlıklı ortalama)
//      AORT ay/hafta başında sıfırlanır, o bara kadarki işlemleri kullanır.
//
//  Kullanım:
//    1) İdeal > Sistem Editörü > Yeni Sistem, bu kodu yapıştırın.
//    2) Grafik periyodunu seçin (30 / 60 / 90 / 120 / 180 / 240 dk).
//    3) Sistem Test ekranında tarih aralığı 01.01.2020 - bugün,
//       komisyon %0.02 (onbinde 2, her yön) ile test edin.
//
//  NOT: SadeceLong = true iken SAT sinyalinde pozisyon kapatılır ("F"),
//       açığa satış yapılmaz (BIST spot piyasa için gerçekçi olan budur).
//       Hazır fonksiyon isimleri sürümden sürüme değişebildiği için
//       KAMA ve ATR burada elle (döngü ile) hesaplanmıştır.
// =====================================================================

// --- Gelişmiş Ayarlar ---
int   KamaLen    = 21;     // Hassasiyet
int   AtrLen     = 14;     // Volatilite Periyodu
float Mult       = 2.0f;   // Dinamik Bant Çarpanı
bool  SadeceLong = true;   // true: AL / F (kapat)   false: AL / SAT (ters işlem)
int   AortFiltre = 0;      // 0: filtre yok   1: Kapanış > m_aort   2: Kapanış > w_aort

// --- Fiyat Serileri ---
var V = Sistem.GrafikVerileri;               // grafikteki barlar (VeriAktar_BIST30.cs ile aynı yöntem)
var C = Sistem.GrafikFiyatOku(V, "Kapanis");
var H = Sistem.GrafikFiyatOku(V, "Yuksek");
var L = Sistem.GrafikFiyatOku(V, "Dusuk");

var Kama = Sistem.Liste(0);
var Atr  = Sistem.Liste(0);
var Ust  = Sistem.Liste(0);
var Alt  = Sistem.Liste(0);

float FastAlpha = 2.0f / (2.0f + 1.0f);    // 2 periyotluk hızlı sabit
float SlowAlpha = 2.0f / (30.0f + 1.0f);   // 30 periyotluk yavaş sabit

// --- KAMA Hesaplaması ---
Kama[0] = C[0];
for (int i = 1; i < Sistem.BarSayisi; i++)
{
    float Er = 0;
    if (i >= KamaLen)
    {
        float Mom = Math.Abs(C[i] - C[i - KamaLen]);
        float Volatilite = 0;
        for (int k = 0; k < KamaLen; k++)
            Volatilite += Math.Abs(C[i - k] - C[i - k - 1]);
        Er = (Volatilite != 0) ? Mom / Volatilite : 0;
    }
    float Sc = (float)Math.Pow(Er * (FastAlpha - SlowAlpha) + SlowAlpha, 2);
    Kama[i] = Kama[i - 1] + Sc * (C[i] - Kama[i - 1]);
}

// --- ATR (Wilder / RMA, TradingView ta.atr ile aynı) ---
float TrToplam = 0;
for (int i = 0; i < Sistem.BarSayisi; i++)
{
    float Tr = H[i] - L[i];
    if (i > 0)
        Tr = Math.Max(Tr, Math.Max(Math.Abs(H[i] - C[i - 1]), Math.Abs(L[i] - C[i - 1])));

    if (i < AtrLen - 1)
    {
        TrToplam += Tr;              // henüz yeterli bar yok
        Atr[i] = 0;
    }
    else if (i == AtrLen - 1)
    {
        TrToplam += Tr;
        Atr[i] = TrToplam / AtrLen;  // ilk değer: basit ortalama
    }
    else
    {
        Atr[i] = (Atr[i - 1] * (AtrLen - 1) + Tr) / AtrLen;
    }
}

// --- Volatilite Bantları ---
for (int i = 0; i < Sistem.BarSayisi; i++)
{
    Ust[i] = Kama[i] + Atr[i] * Mult;
    Alt[i] = Kama[i] - Atr[i] * Mult;
}

// --- AORT (ağırlıklı ortalama): m_aort aylık, w_aort haftalık ---
// AORT = dönem başından bu bara kadar toplam(tipik fiyat x lot) / toplam(lot)
// Pine karşılığı: ta.vwap(hlc3, timeframe.change("M")) / ta.vwap(hlc3, timeframe.change("W"))
// (Python testi TL hacim de varsa tam BIST tanımını, toplam TL / toplam lot, kullanır; fark çok küçük.)
var Aort = Sistem.Liste(0);
if (AortFiltre > 0)
{
    var Lot = Sistem.GrafikFiyatOku(V, "Lot");   // sürümünüzde yoksa "Hacim" yazın
    double Pay = 0, Payda = 0;                   // double: büyük toplamlar için
    for (int i = 0; i < Sistem.BarSayisi; i++)
    {
        DateTime T = V[i].Date;
        bool YeniDonem = (i == 0);
        if (i > 0)
        {
            DateTime T0 = V[i - 1].Date;
            if (AortFiltre == 1)                 // ay değişti mi?
                YeniDonem = T.Month != T0.Month || T.Year != T0.Year;
            else                                 // hafta değişti mi? (Pazartesi başlangıç)
                YeniDonem = T.Date.AddDays(-(((int)T.DayOfWeek + 6) % 7)) !=
                            T0.Date.AddDays(-(((int)T0.DayOfWeek + 6) % 7));
        }
        if (YeniDonem) { Pay = 0; Payda = 0; }
        double Tipik = (H[i] + L[i] + C[i]) / 3.0;
        Pay   += Tipik * Lot[i];
        Payda += Lot[i];
        Aort[i] = Payda > 0 ? (float)(Pay / Payda) : C[i];
    }
}

// --- SİNYAL MANTIĞI ---
int    TrendDurum = 0;     // 1: AL trendi, -1: SAT trendi
string SonYon     = "";

for (int i = AtrLen; i < Sistem.BarSayisi; i++)
{
    bool UstuKesti  = C[i] > Ust[i] && C[i - 1] <= Ust[i - 1];   // ta.crossover
    bool AltiKesti  = C[i] < Alt[i] && C[i - 1] >= Alt[i - 1];   // ta.crossunder

    bool AortOk    = AortFiltre == 0 || C[i] > Aort[i];               // sadece alış için
    bool AlSinyal  = UstuKesti && TrendDurum != 1 && AortOk;
    bool SatSinyal = AltiKesti && TrendDurum != -1;

    string Sinyal = "";
    if (AlSinyal)
    {
        TrendDurum = 1;
        Sinyal = "A";
    }
    else if (SatSinyal)
    {
        TrendDurum = -1;
        Sinyal = SadeceLong ? "F" : "S";
    }

    if (Sinyal != "" && Sinyal != SonYon)
    {
        Sistem.Yon[i] = Sinyal;
        SonYon = Sinyal;
    }
}

// --- GÖRSELLEŞTİRME ---
Sistem.Cizgiler[0].Deger    = Kama;
Sistem.Cizgiler[0].Aciklama = "Trend Çizgisi (KAMA)";
Sistem.Cizgiler[1].Deger    = Ust;
Sistem.Cizgiler[1].Aciklama = "Üst Sınır";
Sistem.Cizgiler[2].Deger    = Alt;
Sistem.Cizgiler[2].Aciklama = "Alt Sınır";
if (AortFiltre > 0)
{
    Sistem.Cizgiler[3].Deger    = Aort;
    Sistem.Cizgiler[3].Aciklama = AortFiltre == 1 ? "m_aort (aylık)" : "w_aort (haftalık)";
}
