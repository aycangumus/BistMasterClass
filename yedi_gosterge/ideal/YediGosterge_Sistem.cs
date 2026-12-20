// =====================================================================
//  YEDİ GÖSTERGE BOTU (7 indikatör) - İdeal Sistem Kodu
//  BIST spot, sadece long. Python karşılığı: yedi_gosterge/python/yedi_gosterge.py -> pozisyon7()
//
//    01 McGinley Dynamic (14)  TABAN       : Kapanış > MD ve MD yükseliyor
//    02 ATR (14)               STOP        : ilk stop = giriş kapanışı - 1.5 x ATR
//    03 ADX (14)               TREND GÜCÜ  : ADX < 25 ise işlem yok
//    04 Supertrend (10, 3)     YÖN TEYİDİ  : Supertrend yukarı
//    05 RSI (14)               MOMENTUM    : RSI > 50
//    06 Bollinger genişliği    VOLATİLİTE  : genişlik bir önceki bardan büyük
//    07 Donchian (20)          ÇIKIŞ       : kapanış önceki barın 20 bar en düşüğünün altına inerse
//
//  Her şey BAR KAPANIŞINDA: AL ve F (kapat) sinyali kapanışta verilir. Bu, MAORT60 motorunun
//  (maort60_egri.sim: işlem karar mumunun kapanışından) çalışma biçimiyle aynıdır.
//  Stoplar da kapanışla kontrol edilir: Kapanış <= max(ATR ilk stop, önceki bar Donchian altı) -> F.
//
//  Kullanım:
//    1) İdeal > Sistem Editörü > Yeni Sistem: bu kodu yapıştırın.
//    2) Grafikte periyodu seçin (30 dk veya 60 dk).
//    3) Sistem Test: 01.04.2019 - bugün, komisyon %0.02 (onbinde 2, her yön).
//
//  NOT: Bu kod burada İdeal'de derlenemedi (İdeal Windows masaüstü uygulaması). Mantık Python
//  pozisyon7() ile aynıdır. Sistem.GrafikFiyatOku / Sistem.Liste / Sistem.Yon / Sistem.Cizgiler
//  isimleri sürümünüzde farklıysa yalnızca o satırları uyarlayın. Göstergeler, sürüm farkı
//  olmasın diye hazır fonksiyon yerine elle (TradingView formülleriyle) hesaplanır.
// =====================================================================

// --- Ayarlar (görseldeki 'kitap' değerleri) ---
int    MdLen      = 14;     // 01 McGinley uzunluğu
double MdK        = 0.6;    //    McGinley sabiti
int    AtrLen     = 14;     // 02 ATR uzunluğu
double AtrStop    = 1.5;    //    ilk stop = kapanış - AtrStop * ATR
int    AdxLen     = 14;     // 03 ADX uzunluğu
double AdxMin     = 25;     //    0 = filtre kapalı
int    StAtrLen   = 10;     // 04 Supertrend ATR uzunluğu
double StFaktor   = 3.0;    //    Supertrend çarpanı
int    RsiLen     = 14;     // 05 RSI uzunluğu
double RsiMin     = 50;     //    0 = filtre kapalı
int    BbLen      = 20;     // 06 Bollinger uzunluğu
double BbMult     = 2.0;
bool   BbwFiltre  = true;   //    false = filtre kapalı
int    DonLen     = 20;     // 07 Donchian çıkış uzunluğu
bool   TabanCikis = false;  //    true: kapanış McGinley altına inerse de çık

// --- Fiyat serileri ---
var V = Sistem.GrafikVerileri;
var C = Sistem.GrafikFiyatOku(V, "Kapanis");
var H = Sistem.GrafikFiyatOku(V, "Yuksek");
var L = Sistem.GrafikFiyatOku(V, "Dusuk");
int N = Sistem.BarSayisi;

double[] md   = new double[N];
double[] atr  = new double[N];
double[] atrS = new double[N];   // Supertrend için ATR
double[] adx  = new double[N];
double[] rsi  = new double[N];
double[] bbw  = new double[N];
double[] don  = new double[N];
int[]    stYon = new int[N];     // -1 yukarı, +1 aşağı (TradingView kuralı)
for (int i = 0; i < N; i++) { atr[i] = double.NaN; atrS[i] = double.NaN; adx[i] = double.NaN;
                              rsi[i] = double.NaN; bbw[i] = double.NaN; don[i] = double.NaN; }

// --- 01 McGinley Dynamic ---
md[0] = C[0];
for (int i = 1; i < N; i++)
    md[i] = md[i - 1] + (C[i] - md[i - 1]) / (MdK * MdLen * Math.Pow(C[i] / md[i - 1], 4));

// --- Gerçek aralık (TR) ---
double[] tr = new double[N];
tr[0] = H[0] - L[0];
for (int i = 1; i < N; i++)
    tr[i] = Math.Max(H[i] - L[i], Math.Max(Math.Abs(H[i] - C[i - 1]), Math.Abs(L[i] - C[i - 1])));

// --- 02 ATR (Wilder / RMA, ta.atr) ve Supertrend ATR'si ---
for (int k = 0; k < 2; k++)
{
    int n = k == 0 ? AtrLen : StAtrLen;
    double[] hedef = k == 0 ? atr : atrS;
    if (N < n) continue;
    double t = 0; for (int i = 0; i < n; i++) t += tr[i];
    hedef[n - 1] = t / n;
    for (int i = n; i < N; i++) hedef[i] = (hedef[i - 1] * (n - 1) + tr[i]) / n;
}

// --- 03 ADX (ta.dmi) ---
if (N > 2 * AdxLen + 1)
{
    int n = AdxLen;
    double trS = 0, pS = 0, mS = 0;
    double[] dx = new double[N];
    for (int i = 1; i < N; i++)
    {
        // 4 haneye yuvarla: kademeli fiyatlarda up == dn eşitliği float hassasiyetiyle bozulmasın
        double up = Math.Round((double)H[i] - H[i - 1], 4), dn = Math.Round((double)L[i - 1] - L[i], 4);
        double pdm = (up > dn && up > 0) ? up : 0;
        double mdm = (dn > up && dn > 0) ? dn : 0;
        if (i <= n) { trS += tr[i]; pS += pdm; mS += mdm;              // ilk n bar: toplam
                      if (i == n) { trS /= n; pS /= n; mS /= n; } }      // tohum: ortalama
        else { trS = (trS * (n - 1) + tr[i]) / n; pS = (pS * (n - 1) + pdm) / n; mS = (mS * (n - 1) + mdm) / n; }
        if (i >= n)
        {
            double pdi = trS > 0 ? 100 * pS / trS : 0, mdi = trS > 0 ? 100 * mS / trS : 0;
            double top = pdi + mdi;
            dx[i] = Math.Abs(pdi - mdi) / (top == 0 ? 1 : top);
        }
    }
    double s = 0;
    for (int i = n; i < 2 * n; i++) s += dx[i];
    adx[2 * n - 1] = 100 * s / n;
    for (int i = 2 * n; i < N; i++) adx[i] = (adx[i - 1] * (n - 1) + 100 * dx[i]) / n;
}

// --- 04 Supertrend (ta.supertrend) ---
double[] ust = new double[N], alt = new double[N], st = new double[N];
for (int i = 0; i < N; i++)
{
    double hl2 = (H[i] + L[i]) / 2.0;
    double ub = hl2 + StFaktor * atrS[i], lb = hl2 - StFaktor * atrS[i];
    double oAlt = (i == 0 || double.IsNaN(alt[i - 1])) ? 0 : alt[i - 1];
    double oUst = (i == 0 || double.IsNaN(ust[i - 1])) ? 0 : ust[i - 1];
    double oC = i > 0 ? C[i - 1] : double.NaN;
    alt[i] = (lb > oAlt || oC < oAlt) ? lb : oAlt;
    ust[i] = (ub < oUst || oC > oUst) ? ub : oUst;
    if (i == 0 || double.IsNaN(atrS[i - 1])) stYon[i] = 1;
    else if (st[i - 1] == oUst) stYon[i] = C[i] > ust[i] ? -1 : 1;
    else stYon[i] = C[i] < alt[i] ? 1 : -1;
    st[i] = stYon[i] == -1 ? alt[i] : ust[i];
}

// --- 05 RSI (ta.rsi) ---
if (N > RsiLen)
{
    double u = 0, d = 0;
    for (int i = 1; i <= RsiLen; i++) { double ch = C[i] - C[i - 1]; u += Math.Max(ch, 0); d += Math.Max(-ch, 0); }
    u /= RsiLen; d /= RsiLen;
    rsi[RsiLen] = d == 0 ? 100 : (u == 0 ? 0 : 100 - 100 / (1 + u / d));
    for (int i = RsiLen + 1; i < N; i++)
    {
        double ch = C[i] - C[i - 1];
        u = (u * (RsiLen - 1) + Math.Max(ch, 0)) / RsiLen;
        d = (d * (RsiLen - 1) + Math.Max(-ch, 0)) / RsiLen;
        rsi[i] = d == 0 ? 100 : (u == 0 ? 0 : 100 - 100 / (1 + u / d));
    }
}

// --- 06 Bollinger genişliği ve 07 Donchian alt bandı ---
for (int i = 0; i < N; i++)
{
    if (i >= BbLen - 1)
    {
        double ort = 0; for (int k = 0; k < BbLen; k++) ort += C[i - k]; ort /= BbLen;
        double v = 0; for (int k = 0; k < BbLen; k++) v += (C[i - k] - ort) * (C[i - k] - ort);
        bbw[i] = 2 * BbMult * Math.Sqrt(v / BbLen) / ort;           // nüfus std'si (ta.stdev)
    }
    if (i >= DonLen - 1)
    {
        double m = L[i]; for (int k = 1; k < DonLen; k++) m = Math.Min(m, L[i - k]);
        don[i] = m;
    }
}

// --- SİNYAL: bar kapanışında durum makinesi ---
bool   Icerde = false;
double IlkStop = double.NegativeInfinity;
var Stop = Sistem.Liste(0);
for (int i = 1; i < N; i++)
{
    string Sinyal = "";
    Stop[i] = C[i];                                  // pozisyon yokken çizgi fiyatla çakışsın
    if (Icerde)
    {
        double D = double.IsNaN(don[i - 1]) ? double.NegativeInfinity : don[i - 1];
        double Seviye = Math.Max(IlkStop, D);
        Stop[i] = (float)Seviye;
        if (C[i] <= Seviye || (TabanCikis && C[i] < md[i]))
        {
            Icerde = false;
            Sinyal = "F";
        }
    }
    else
    {
        bool Ok = C[i] > md[i] && md[i] > md[i - 1]                              // 01
               && (AdxMin <= 0 || adx[i] >= AdxMin)                              // 03 (NaN -> false)
               && stYon[i] < 0                                                   // 04
               && (RsiMin <= 0 || rsi[i] > RsiMin)                               // 05
               && (!BbwFiltre || bbw[i] > bbw[i - 1] * (1 + 1e-6))               // 06 (eşitlikte gürültü yok)
               && !double.IsNaN(atr[i]);                                         // 02
        if (Ok)
        {
            Icerde = true;
            IlkStop = C[i] - AtrStop * atr[i];
            Sinyal = "A";
        }
    }
    if (Sinyal != "") Sistem.Yon[i] = Sinyal;
}

// --- GÖRSELLEŞTİRME ---
var MdL = Sistem.Liste(0);
var StL = Sistem.Liste(0);
var DonL = Sistem.Liste(0);
for (int i = 0; i < N; i++)
{
    MdL[i] = (float)md[i];
    StL[i] = double.IsNaN(st[i]) ? C[i] : (float)st[i];
    DonL[i] = double.IsNaN(don[i]) ? L[i] : (float)don[i];
}
Sistem.Cizgiler[0].Deger = MdL;   Sistem.Cizgiler[0].Aciklama = "01 McGinley Dynamic";
Sistem.Cizgiler[1].Deger = StL;   Sistem.Cizgiler[1].Aciklama = "04 Supertrend";
Sistem.Cizgiler[2].Deger = DonL;  Sistem.Cizgiler[2].Aciklama = "07 Donchian alt";
Sistem.Cizgiler[3].Deger = Stop;  Sistem.Cizgiler[3].Aciklama = "Aktif stop";
