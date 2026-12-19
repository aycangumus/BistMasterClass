// =====================================================================
//  TREND MASTER 60 - İdeal Sistem Kodu
//  KAMA (Kaufman Adaptif Ortalama) + ATR Volatilite Bantları
//
//  Kaynak: TradingView Pine "Trend Master 60 - Final Alarmlı"
//  Mantık Pine kodu ile birebir aynıdır:
//    AL  : Kapanış, Üst Bandı (KAMA + ATR*Çarpan) yukarı keserse
//    SAT : Kapanış, Alt Bandı (KAMA - ATR*Çarpan) aşağı keserse
//    Aynı yönde art arda sinyal üretilmez (trendStatus filtresi).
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

// --- SİNYAL MANTIĞI ---
int    TrendDurum = 0;     // 1: AL trendi, -1: SAT trendi
string SonYon     = "";

for (int i = AtrLen; i < Sistem.BarSayisi; i++)
{
    bool UstuKesti  = C[i] > Ust[i] && C[i - 1] <= Ust[i - 1];   // ta.crossover
    bool AltiKesti  = C[i] < Alt[i] && C[i - 1] >= Alt[i - 1];   // ta.crossunder

    bool AlSinyal  = UstuKesti && TrendDurum != 1;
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
