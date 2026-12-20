"""
Yedi Gösterge Botu (7 indikatör) - Python sürümü
=================================================

"The 7 Best Indicators for Trading Bots" kurgusunun BIST spot (sadece long) için
kurallaştırılmış hali. Her göstergenin tek bir görevi var:

    01 McGinley Dynamic (14)  TABAN / TREND   : kapanış > MD ve MD yükseliyor -> long serbest
    02 ATR (14)               STOP / BOYUT     : ilk stop = giriş sinyali kapanışı - 1.5 x ATR
    03 ADX (14)               TREND GÜCÜ       : ADX < 25 ise işlem yok
    04 Supertrend (10, 3)     TEYİT / YÖN      : Supertrend yukarı olmalı (taban ile aynı yön)
    05 RSI (14)               TEYİT / MOMENTUM : RSI > 50
    06 Bollinger genişliği    VOLATİLİTE       : bant genişliği artıyorsa işlem (bbw > bbw[1])
    07 Donchian (20)          ÇIKIŞ            : son 20 barın en düşüğü kırılırsa çık

Test kuralları (trend_master_60 ile aynı, karşılaştırma adil olsun diye):
    - Giriş sinyali bar KAPANIŞINDA, alış bir sonraki barın AÇILIŞINDA.
    - Stoplar (ATR ve Donchian) gün içi stop emri gibi çalışır: bar düşüğü seviyeye
      değerse seviyeden, bar seviyenin altında açılırsa (gap) açılıştan satılır.
    - Sermayenin %100'ü, sadece long, komisyon SABİT onbinde 2 (her yön %0.02).

Kullanım:
    python yedi_gosterge.py ../../trend_master_60/data/ideal/THYAO_60.csv
    python yedi_gosterge.py ../../trend_master_60/data/ideal/THYAO_30.csv --resample 2   # 30 -> 60 dk
    python yedi_gosterge.py THYAO_30.csv --start 2019-01-01 --trades

Pine <-> Python sözlüğü (bu dosyada geçenler):
    md[1]                      -> md[i - 1]          (numpy dizisinde bir önceki eleman)
    ta.rma(x, n)               -> rma(x, n)
    ta.lowest(low, 20)         -> pd.Series(low).rolling(20).min()
    ta.stdev(close, 20)        -> pd.Series(close).rolling(20).std(ddof=0)   (Pine nüfus std'si)
    [st, dir] = ta.supertrend(3, 10)  -> supertrend(high, low, close, 10, 3.0)
    strategy.exit(stop=x)      -> backtest7 içindeki gün içi stop kontrolü
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

# trend_master_60 motorunu ortak kullan: veri okuma, ATR, sabit komisyon, sonuç sınıfları
TM_PY = Path(__file__).resolve().parents[2] / "trend_master_60" / "python"
sys.path.insert(0, str(TM_PY))
from trend_master import KOMISYON, Result, Trade, atr_wilder, load_csv, resample_session  # noqa: E402


# ----------------------------------------------------------------------
# 1) AYARLAR
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Ayar:
    """Botun tüm parametreleri. Varsayılanlar = görseldeki 'kitap' değerleri."""
    md_len: int = 14            # 01 McGinley uzunluğu
    md_k: float = 0.6           #    McGinley sabiti (görseldeki formül: 0.6 * 14)
    atr_len: int = 14           # 02 ATR uzunluğu
    atr_stop: float = 1.5       #    ilk stop = kapanış - atr_stop * ATR
    adx_len: int = 14           # 03 ADX uzunluğu
    adx_min: float = 25.0       #    ADX bu değerin altındaysa işlem yok (0 = filtre kapalı)
    st_atr: int = 10            # 04 Supertrend ATR uzunluğu
    st_factor: float = 3.0      #    Supertrend çarpanı
    rsi_len: int = 14           # 05 RSI uzunluğu
    rsi_min: float = 50.0       #    RSI bu değerin üstünde olmalı (0 = filtre kapalı)
    bb_len: int = 20            # 06 Bollinger uzunluğu
    bb_mult: float = 2.0        #    Bollinger çarpanı
    bbw_mod: str = "artan"      #    "artan": bbw > bbw[1]   "kapali": filtre yok
    don_len: int = 20           # 07 Donchian çıkış uzunluğu (son N barın en düşüğü)
    taban_cikis: bool = False   #    ek seçenek: kapanış McGinley altına inerse de çık
    boyut: str = "tam"          #    "tam": özsermayenin %100'ü  "risk": ATR stopa göre %risk
    risk_yuzde: float = 2.0     #    boyut="risk" iken işlem başına riske edilen özsermaye %

    def kisa_ad(self) -> str:
        """Tablolarda kullanılacak kısa ad: sadece varsayılandan farklı olanlar."""
        fark = [f"{k}={v}" for k, v in asdict(self).items() if v != getattr(KITAP, k)]
        return "kitap" if not fark else ",".join(fark)


KITAP = Ayar()   # görseldeki değerler
BBW_TOLERANS = 1e-6   # "genişlik artıyor" = %0,0001'den fazla arttı (eşitlikte float gürültüsü olmasın)


# ----------------------------------------------------------------------
# 2) GÖSTERGELER (TradingView ile aynı formüller)
# ----------------------------------------------------------------------
def rma(x: np.ndarray, n: int) -> np.ndarray:
    """
    Pine ta.rma (Wilder ortalaması): ilk değer n barın basit ortalaması,
    sonrası  rma = (önceki * (n - 1) + x) / n.
    Baştaki NaN'lar atlanır (örn. bar 0'daki ta.change NaN'ı).
    """
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    gecerli = np.flatnonzero(~np.isnan(x))
    if len(gecerli) == 0 or gecerli[0] + n > len(x):
        return out
    f = gecerli[0]
    s = pd.Series(x[f + n - 1:].copy())
    s.iloc[0] = x[f:f + n].mean()                         # tohum: basit ortalama
    # ewm(alpha=1/n, adjust=False) tam olarak Wilder yinelemesidir (hızlı, döngüsüz)
    out[f + n - 1:] = s.ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
    return out


def mcginley(close: np.ndarray, n: int, k: float = 0.6) -> np.ndarray:
    """
    01 McGinley Dynamic. Pine:
        var float md = na
        md := na(md[1]) ? close : md[1] + (close - md[1]) / (k * n * math.pow(close / md[1], 4))
    Fiyat hızlı giderse çabuk, yavaş giderse yavaş takip eden hareketli ortalama.
    """
    md = np.empty(len(close))
    md[0] = close[0]
    c = close.tolist()                                      # liste: döngüde numpy'dan hızlı
    onceki = c[0]
    for i in range(1, len(c)):
        onceki = onceki + (c[i] - onceki) / (k * n * (c[i] / onceki) ** 4)
        md[i] = onceki
    return md


def adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, n: int = 14) -> np.ndarray:
    """
    03 ADX (Pine ta.dmi(n, n) içindeki adx). +DM / -DM ve TR Wilder ortalamasıyla.
    """
    # Fiyat farkları 4 haneye yuvarlanır: kademeli (0,01 TL) fiyatlarda up == down eşitliği sık olur;
    # yuvarlamasız eşitlik float hassasiyetine göre bozulur (İdeal float, Python double). Böylece
    # İdeal C# kodu ile Python aynı kararı verir.
    up = np.round(np.diff(high, prepend=np.nan), 4)         # ta.change(high)
    down = np.round(-np.diff(low, prepend=np.nan), 4)       # -ta.change(low)
    plus_dm = np.where(np.isnan(up), np.nan, np.where((up > down) & (up > 0), up, 0.0))
    minus_dm = np.where(np.isnan(down), np.nan, np.where((down > up) & (down > 0), down, 0.0))
    prev_c = np.r_[np.nan, close[:-1]]
    tr = np.fmax(high - low, np.fmax(np.abs(high - prev_c), np.abs(low - prev_c)))
    tr[0] = np.nan                                          # ta.tr bar 0'da na
    trur = rma(tr, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        plus = pd.Series(100 * rma(plus_dm, n) / trur).ffill().to_numpy()     # fixnan()
        minus = pd.Series(100 * rma(minus_dm, n) / trur).ffill().to_numpy()
        toplam = plus + minus
        dx = np.abs(plus - minus) / np.where(toplam == 0, 1.0, toplam)
    return 100 * rma(dx, n)


def supertrend(high: np.ndarray, low: np.ndarray, close: np.ndarray,
               atr_len: int = 10, factor: float = 3.0) -> tuple[np.ndarray, np.ndarray]:
    """
    04 Supertrend (Pine ta.supertrend(factor, atrPeriod) ile birebir).
    Dönüş: (supertrend çizgisi, yön). Yön -1 = YUKARI trend, +1 = AŞAĞI trend (TradingView kuralı).
    """
    atr = atr_wilder(pd.Series(high), pd.Series(low), pd.Series(close), atr_len).to_numpy()
    hl2 = (high + low) / 2
    ham_ust = (hl2 + factor * atr).tolist()
    ham_alt = (hl2 - factor * atr).tolist()
    c, a = close.tolist(), atr.tolist()
    n = len(c)
    ust, alt = [math.nan] * n, [math.nan] * n
    yon, st = [1] * n, [math.nan] * n
    for i in range(n):
        onceki_alt = 0.0 if i == 0 or math.isnan(alt[i - 1]) else alt[i - 1]   # nz(lowerBand[1])
        onceki_ust = 0.0 if i == 0 or math.isnan(ust[i - 1]) else ust[i - 1]   # nz(upperBand[1])
        onceki_c = c[i - 1] if i > 0 else math.nan
        lb, ub = ham_alt[i], ham_ust[i]
        alt[i] = lb if (lb > onceki_alt or onceki_c < onceki_alt) else onceki_alt
        ust[i] = ub if (ub < onceki_ust or onceki_c > onceki_ust) else onceki_ust
        if i == 0 or math.isnan(a[i - 1]):
            yon[i] = 1
        elif st[i - 1] == onceki_ust:
            yon[i] = -1 if c[i] > ust[i] else 1
        else:
            yon[i] = 1 if c[i] < alt[i] else -1
        st[i] = alt[i] if yon[i] == -1 else ust[i]
    return np.array(st), np.array(yon)


def rsi(close: np.ndarray, n: int = 14) -> np.ndarray:
    """05 RSI (Pine ta.rsi)."""
    ch = np.diff(close, prepend=np.nan)
    u = rma(np.where(np.isnan(ch), np.nan, np.maximum(ch, 0.0)), n)
    d = rma(np.where(np.isnan(ch), np.nan, np.maximum(-ch, 0.0)), n)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(d == 0, 100.0, np.where(u == 0, 0.0, 100 - 100 / (1 + u / d)))


def bb_genislik(close: np.ndarray, n: int = 20, mult: float = 2.0) -> np.ndarray:
    """06 Bollinger bant genişliği = (üst - alt) / orta  (Pine ta.bbw / 100)."""
    out = np.full(len(close), np.nan)
    if len(close) < n:
        return out
    pencere = np.lib.stride_tricks.sliding_window_view(np.asarray(close, dtype=float), n)
    orta = pencere.mean(axis=1)
    sapma = np.sqrt(((pencere - orta[:, None]) ** 2).mean(axis=1))   # iki geçişli, nüfus std'si
    out[n - 1:] = 2 * mult * sapma / orta      # (pandas rolling().std() yuvarlama hatası yapıyor)
    return out


def donchian_alt(low: np.ndarray, n: int = 20) -> np.ndarray:
    """07 Donchian alt bandı = ta.lowest(low, n) (bu bar dahil son n bar)."""
    return pd.Series(low).rolling(n).min().to_numpy()


class Gostergeler:
    """
    Bir hisse-periyot verisi için göstergeleri bir kez hesaplayıp saklar (önbellek).
    Izgara testinde aynı McGinley(14) yüzlerce ayarda tekrar hesaplanmasın diye.
    """

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.o = df["open"].to_numpy(dtype=float)
        self.h = df["high"].to_numpy(dtype=float)
        self.l = df["low"].to_numpy(dtype=float)
        self.c = df["close"].to_numpy(dtype=float)
        self._onbellek: dict = {}

    def _al(self, anahtar, fonksiyon):
        if anahtar not in self._onbellek:
            self._onbellek[anahtar] = fonksiyon()
        return self._onbellek[anahtar]

    def md(self, n, k):
        return self._al(("md", n, k), lambda: mcginley(self.c, n, k))

    def atr(self, n):
        return self._al(("atr", n), lambda: atr_wilder(
            pd.Series(self.h), pd.Series(self.l), pd.Series(self.c), n).to_numpy())

    def adx(self, n):
        return self._al(("adx", n), lambda: adx(self.h, self.l, self.c, n))

    def st_yukari(self, n, f):
        return self._al(("st", n, f), lambda: supertrend(self.h, self.l, self.c, n, f)[1] < 0)

    def rsi(self, n):
        return self._al(("rsi", n), lambda: rsi(self.c, n))

    def bbw(self, n, m):
        return self._al(("bbw", n, m), lambda: bb_genislik(self.c, n, m))

    def don(self, n):
        return self._al(("don", n), lambda: donchian_alt(self.l, n))


# ----------------------------------------------------------------------
# 3) GİRİŞ ŞARTI (her bar kapanışında)
# ----------------------------------------------------------------------
def giris_sarti(g: Gostergeler, a: Ayar) -> np.ndarray:
    """
    Pine karşılığı:
        longOK = close > md and md > md[1] and adx >= 25 and stDir < 0 and rsi > 50 and bbw > bbw[1]
    NaN olan (ısınmamış) göstergelerde karşılaştırma False döner, yani işlem açılmaz.
    """
    c = g.c
    md = g.md(a.md_len, a.md_k)
    ok = (c > md) & (md > np.r_[np.nan, md[:-1]])                      # 01 taban
    if a.adx_min > 0:
        ok &= g.adx(a.adx_len) >= a.adx_min                             # 03 trend gücü
    ok &= g.st_yukari(a.st_atr, a.st_factor)                            # 04 yön teyidi
    if a.rsi_min > 0:
        ok &= g.rsi(a.rsi_len) > a.rsi_min                              # 05 momentum teyidi
    if a.bbw_mod == "artan":
        bbw = g.bbw(a.bb_len, a.bb_mult)
        ok &= bbw > np.r_[np.nan, bbw[:-1]] * (1 + BBW_TOLERANS)       # 06 volatilite filtresi
    elif a.bbw_mod != "kapali":
        raise ValueError(f"bilinmeyen bbw_mod: {a.bbw_mod}")
    ok &= ~np.isnan(g.atr(a.atr_len))                                   # 02 stop hesaplanabilmeli
    return ok


# ----------------------------------------------------------------------
# 4) BACKTEST MOTORU (stop emirli)
# ----------------------------------------------------------------------
@dataclass
class Islem(Trade):
    neden: str | None = None      # çıkış nedeni: "atr_stop", "donchian", "taban"


def backtest7(g: Gostergeler, a: Ayar, bas: int = 0, bit: int | None = None,
              capital: float = 100_000.0, giris: np.ndarray | None = None) -> Result:
    """
    [bas, bit) bar aralığında (göstergeler tüm veride hesaplanmış olarak) test eder.

    Her bar için sıra:
      1) Önceki bar kapanışında verilen AL / SAT emri bu barın açılışında dolar.
      2) Pozisyon varsa gün içi stop: seviye = max(ilk ATR stopu, önceki barın Donchian alt bandı).
         Düşük <= seviye ise min(açılış, seviye) fiyatından satılır.
      3) Bar kapanışında: pozisyon yoksa giriş şartı -> sonraki açılışta AL;
         taban_cikis açıksa ve kapanış McGinley altındaysa -> sonraki açılışta SAT.
      4) Özsermaye (kapanıştan) ve maksimum düşüş.
    """
    if giris is None:
        giris = giris_sarti(g, a)
    bit = len(g.c) if bit is None else bit
    o, h, l, c = (x[bas:bit].tolist() for x in (g.o, g.h, g.l, g.c))
    atr = g.atr(a.atr_len)[bas:bit].tolist()
    don = g.don(a.don_len)[bas:bit].tolist()
    md = g.md(a.md_len, a.md_k)[bas:bit].tolist()
    gir = giris[bas:bit].tolist()
    zaman = g.df["time"].iloc[bas:bit].reset_index(drop=True)
    n = len(c)

    res = Result()
    net = 0.0                         # kapanmış işlemlerden net kâr (komisyon düşülmüş)
    qty = 0
    giris_px = giris_kom = 0.0
    ilk_stop = -math.inf
    bekleyen_al = bekleyen_sat = False
    bekleyen_qty, bekleyen_stop = 0, -math.inf
    tepe = capital
    equity = np.empty(n)
    acik_kz = 0.0

    def kapat(i: int, fiyat: float, neden: str) -> None:
        nonlocal net, qty
        cikis_kom = qty * fiyat * KOMISYON
        kz = qty * (fiyat - giris_px) - giris_kom - cikis_kom
        net += kz
        res.commission_paid += giris_kom + cikis_kom
        t = res.trades[-1]
        t.exit_time, t.exit_price, t.pnl, t.neden = zaman.iloc[i], fiyat, kz, neden
        qty = 0

    for i in range(n):
        # 1) bekleyen emirler açılışta
        if bekleyen_al and qty == 0:
            qty, giris_px, ilk_stop = bekleyen_qty, o[i], bekleyen_stop
            giris_kom = qty * giris_px * KOMISYON
            res.trades.append(Islem(zaman.iloc[i], giris_px, qty))
        elif bekleyen_sat and qty > 0:
            kapat(i, o[i], "taban")
        bekleyen_al = bekleyen_sat = False

        # 2) gün içi stop (ATR ilk stop + Donchian iz süren stop)
        if qty > 0:
            d = don[i - 1] if i > 0 and not math.isnan(don[i - 1]) else -math.inf
            seviye = max(ilk_stop, d)
            if l[i] <= seviye:
                kapat(i, min(o[i], seviye), "donchian" if d >= ilk_stop else "atr_stop")

        # 3) bar kapanışı: yeni emirler
        if qty == 0:
            if gir[i]:
                oz = capital + net
                if a.boyut == "tam":
                    q = math.floor(oz / c[i])
                elif a.boyut == "risk":
                    q = math.floor(min(oz * a.risk_yuzde / 100 / (a.atr_stop * atr[i]), oz / c[i]))
                else:
                    raise ValueError(f"bilinmeyen boyut: {a.boyut}")
                if q > 0:
                    bekleyen_al, bekleyen_qty = True, q
                    bekleyen_stop = c[i] - a.atr_stop * atr[i]
        elif a.taban_cikis and c[i] < md[i]:
            bekleyen_sat = True

        # 4) özsermaye eğrisi
        acik_kz = qty * (c[i] - giris_px) - giris_kom if qty > 0 else 0.0
        equity[i] = capital + net + acik_kz
        tepe = max(tepe, equity[i])
        res.max_drawdown = max(res.max_drawdown, (tepe - equity[i]) / tepe)

    res.net_profit = net
    res.open_pl = acik_kz
    res.equity = pd.Series(equity, index=zaman)
    res.buy_hold = c[-1] / o[0] - 1 if n else 0.0
    return res


def pozisyon7(g: Gostergeler, a: Ayar, giris: np.ndarray | None = None) -> np.ndarray:
    """
    Motor bağımsız POZİSYON serisi (1 = pozisyonda, 0 = nakit), her şey bar KAPANIŞINDA.
    MAORT60 motoru (maort60_egri.sim: işlem karar mumunun kapanışından) gibi
    'pozisyon serisi alıp kendisi işleten' motorlara takmak için:
        P[sembol] = pozisyon7(Gostergeler(f), KITAP)      # f: o hissenin 60 dk barları
    Kurallar backtest7 ile aynı, tek fark stoplar kapanışta kontrol edilir:
        giriş : giris_sarti True ve nakitteyiz          -> bu kapanışta AL (poz = 1)
        çıkış : kapanış <= max(giriş kapanışı - k*ATR, önceki barın Donchian altı) -> SAT
                (taban_cikis açıksa ayrıca kapanış < McGinley)
    Pine karşılığı: var int poz = 0 ... poz := ...  (bar bar durum makinesi)
    """
    if giris is None:
        giris = giris_sarti(g, a)
    c = g.c.tolist()
    atr = g.atr(a.atr_len).tolist()
    don = g.don(a.don_len).tolist()
    md = g.md(a.md_len, a.md_k).tolist()
    gir = giris.tolist()
    poz = np.zeros(len(c), dtype=np.int8)
    icerde, stop = False, -math.inf
    for i in range(len(c)):
        if icerde:
            d = don[i - 1] if i > 0 and not math.isnan(don[i - 1]) else -math.inf
            if c[i] <= max(stop, d) or (a.taban_cikis and c[i] < md[i]):
                icerde = False                                  # bu kapanışta SAT
        elif gir[i]:
            icerde, stop = True, c[i] - a.atr_stop * atr[i]     # bu kapanışta AL
        poz[i] = 1 if icerde else 0
    return poz


def ozet(res: Result, capital: float = 100_000.0) -> dict:
    """Tek testin özet satırı (ideal_test.py ile aynı sütun adları)."""
    kapali = [t.pnl for t in res.trades if t.pnl is not None]
    kazanc = sum(p for p in kapali if p > 0)
    kayip = -sum(p for p in kapali if p <= 0)
    return {
        "getiri_%": 100 * (res.net_profit + res.open_pl) / capital,
        "islem": len(kapali),
        "kazanma_%": 100 * float(np.mean([p > 0 for p in kapali])) if kapali else np.nan,
        "kar_faktoru": kazanc / kayip if kayip else np.nan,
        "max_dusus_%": 100 * res.max_drawdown,
        "al_tut_%": 100 * res.buy_hold,
    }


# ----------------------------------------------------------------------
# 5) KOMUT SATIRI
# ----------------------------------------------------------------------
def main() -> None:
    p = argparse.ArgumentParser(description="Yedi Gösterge Botu - tek hisse backtest")
    p.add_argument("csv", help="İdeal CSV (time,open,high,low,close[,lot,hacim])")
    p.add_argument("--resample", type=int, default=1, help="Barları N'li grupla (30dk x 2 = 60dk)")
    p.add_argument("--start", default="2019-01-01", help="İşlemlerin başladığı tarih")
    p.add_argument("--trades", action="store_true", help="İşlem listesini yazdır")
    a = p.parse_args()

    df = load_csv(a.csv)
    if a.resample > 1:
        df = resample_session(df, a.resample)
    g = Gostergeler(df)                                     # göstergeler tüm veride (ısınma)
    bas = int(np.searchsorted(df["time"].to_numpy(),
                              pd.Timestamp(a.start, tz=df["time"].dt.tz).to_datetime64()))
    res = backtest7(g, KITAP, bas=bas)
    print(f"{len(df) - bas} bar  {df['time'].iloc[bas]} -> {df['time'].iloc[-1]}")
    for k, v in ozet(res).items():
        print(f"  {k:12s}: {v:,.2f}")
    if a.trades:
        for t in res.trades:
            print(t)


if __name__ == "__main__":
    main()
