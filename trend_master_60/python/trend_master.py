"""
Trend Master 60 - Python sürümü (gösterge + backtest motoru)
============================================================

Pine Script'teki "Trend Master 60" göstergesinin Python karşılığı.
Pine bilen biri için satır satır eşleşecek şekilde yazıldı; amaç hem
backtest yapmak hem de Python öğrenmek.

Kullanım (komut satırı):
    python trend_master.py veri.csv                 # tek dosya
    python trend_master.py veri_30dk.csv --resample 3   # 30dk -> 90dk
    python trend_master.py veri_60dk.csv --aort M       # alış şartı: kapanış > m_aort

CSV formatı (İdeal dışa aktarımı):
    time,open,high,low,close[,volume]
    time: "2024-01-02 10:00" gibi tarih ya da unix saniye

Pine <-> Python sözlüğü:
    close[1]            -> close.shift(1)          (pandas)
    math.abs(x)         -> np.abs(x)
    ta.atr(14)          -> atr_wilder(high, low, close, 14)
    var float kama      -> döngü dışında tanımlanan değişken
    ta.crossover(a, b)  -> (a > b) & (a.shift(1) <= b.shift(1))
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# Komisyon SABİT: alışta onbinde 2, satışta onbinde 2 (%0.02 her yön). Başka oran kullanılmaz.
# Pine karşılığı: strategy(..., commission_type=strategy.commission.percent, commission_value=0.02)
KOMISYON = 0.0002


# ----------------------------------------------------------------------
# 1) VERİ OKUMA
# ----------------------------------------------------------------------
def load_csv(path: str) -> pd.DataFrame:
    """
    CSV'yi okur, sütun adlarını küçük harfe çevirir, zamana göre sıralar.
    İdeal / Excel dışa aktarımlarındaki farklılıkları tolere eder:
      - ayırıcı "," veya ";"  (sep=None: pandas kendisi bulur)
      - ondalık "15,08" (Türkçe) veya "15.08"
      - tarih "2020-01-02 10:00" veya "02.01.2020 10:00"
    """
    df = pd.read_csv(path, sep=None, engine="python")
    df.columns = [c.strip().lower() for c in df.columns]
    # Türkçe sütun adları gelirse (İdeal dışa aktarımı) İngilizceye çevir
    tr = {"tarih": "time", "date": "time", "acilis": "open", "açılış": "open", "yuksek": "high",
          "yüksek": "high", "dusuk": "low", "düşük": "low", "kapanis": "close",
          "kapanış": "close", "tutar": "hacim"}
    df = df.rename(columns={k: v for k, v in tr.items() if k in df.columns})
    if "volume" in df.columns and "lot" not in df.columns:  # genel CSV: volume = lot
        df = df.rename(columns={"volume": "lot"})
    # lot  : işlem gören hisse adedi
    # hacim: TL hacim (İdeal'deki "Hacim"). İkisi de varsa AORT = toplam TL / toplam lot.

    for col in ["open", "high", "low", "close", "lot", "hacim"]:
        if col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):   # "15,08" -> 15.08
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", ".", regex=False),
                                    errors="coerce")

    if pd.api.types.is_numeric_dtype(df["time"]):
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    else:
        try:
            df["time"] = pd.to_datetime(df["time"], format="ISO8601")    # 2020-01-02 10:00
        except ValueError:
            df["time"] = pd.to_datetime(df["time"], dayfirst=True)       # 02.01.2020 10:00
    return df.sort_values("time").reset_index(drop=True)


def resample_session(df: pd.DataFrame, factor: int) -> pd.DataFrame:
    """
    Gün içi barları seans başından itibaren 'factor' adet gruplar.
    Örn. 30 dk veriden factor=3 -> 90 dk, factor=4 -> 120 dk.
    (Barlar her gün seansın ilk barından itibaren hizalanır.)
    """
    df = df.copy()
    day = df["time"].dt.date
    df["_grp"] = df.groupby(day).cumcount() // factor
    df["_day"] = day
    kurallar = dict(time=("time", "first"), open=("open", "first"), high=("high", "max"),
                    low=("low", "min"), close=("close", "last"))
    for col in ("lot", "hacim"):                            # hacimler toplanır
        if col in df.columns:
            kurallar[col] = (col, "sum")
    agg = df.groupby(["_day", "_grp"], sort=True).agg(**kurallar)
    return agg.reset_index(drop=True)


# ----------------------------------------------------------------------
# 2) GÖSTERGE
# ----------------------------------------------------------------------
def atr_wilder(high: pd.Series, low: pd.Series, close: pd.Series, length: int) -> pd.Series:
    """TradingView ta.atr ile aynı: Gerçek Aralık'ın Wilder (RMA) ortalaması."""
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    tr.iloc[0] = high.iloc[0] - low.iloc[0]

    t = tr.to_numpy()                                       # numpy dizisi: döngüde hızlı
    atr = np.full(len(t), np.nan)
    if len(t) >= length:
        atr[length - 1] = t[:length].mean()                 # ilk değer: basit ortalama
        for i in range(length, len(t)):                     # sonrası: Wilder yumuşatma
            atr[i] = (atr[i - 1] * (length - 1) + t[i]) / length
    return pd.Series(atr, index=close.index)


def aort(df: pd.DataFrame, donem: str) -> pd.Series:
    """
    Ağırlıklı ortalama fiyat (AORT), her ay ("M") ya da hafta ("W") başında sıfırlanır.
      m_aort = aort(df, "M")   w_aort = aort(df, "W")
    Pine karşılığı:  m_aort = ta.vwap(hlc3, timeframe.change("M"))
                     w_aort = ta.vwap(hlc3, timeframe.change("W"))
    Her bar, o bara kadarki (bar dahil) işlemleri kullanır, ileriye bakmaz.
      - lot ve TL hacim varsa: AORT = toplam TL hacim / toplam lot (BIST'in AORT tanımı)
      - sadece biri varsa:      AORT = toplam(hlc3 x hacim) / toplam(hacim)  (Pine ta.vwap gibi)
    """
    t = df["time"]
    if t.dt.tz is not None:
        t = t.dt.tz_localize(None)
    anahtar = t.dt.to_period(donem)                        # ay ya da hafta (Pzt-Paz)
    hlc3 = (df["high"] + df["low"] + df["close"]) / 3

    lot = df["lot"] if "lot" in df.columns else None
    tl = df["hacim"] if "hacim" in df.columns else None
    if lot is not None and tl is not None and lot.notna().any() and tl.notna().any():
        # TL/lot gerçekten fiyat gibi mi? (barın düşük-yüksek aralığında mı)
        oran = tl / lot.where(lot > 0)
        icinde = (oran >= df["low"] * 0.99) & (oran <= df["high"] * 1.01)
        if icinde[oran.notna()].mean() > 0.9:
            pay, payda = tl, lot
        else:
            pay, payda = hlc3 * lot, lot
    elif lot is not None or tl is not None:
        w = lot if lot is not None else tl
        pay, payda = hlc3 * w, w
    else:
        raise ValueError("AORT için hacim gerekli: CSV'de 'lot' ya da 'hacim' sütunu yok.")

    pay, payda = pay.fillna(0), payda.fillna(0)
    sonuc = pay.groupby(anahtar).cumsum() / payda.groupby(anahtar).cumsum()
    return sonuc.where(np.isfinite(sonuc))                  # hacim 0 ise NaN


def trend_master(df: pd.DataFrame, kama_len: int = 21, atr_len: int = 14, mult: float = 2.0,
                 aort_filtre: str | None = None) -> pd.DataFrame:
    """
    KAMA + ATR bantlarını ve AL/SAT sinyallerini hesaplar (Pine ile birebir).
    aort_filtre: None = filtre yok, "M" = kapanış > m_aort, "W" = kapanış > w_aort.
                 Filtre SADECE alışa uygulanır; satış sinyali değişmez.
    """
    out = df.copy()
    close = out["close"]

    # --- KAMA ---
    mom = (close - close.shift(kama_len)).abs()
    volatility = close.diff().abs().rolling(kama_len).sum()   # Pine'daki for döngüsünün aynısı
    er = (mom / volatility).where((volatility != 0) & volatility.notna(), 0.0)
    fast_alpha = 2.0 / (2.0 + 1.0)
    slow_alpha = 2.0 / (30.0 + 1.0)
    sc = (er * (fast_alpha - slow_alpha) + slow_alpha) ** 2

    kama = np.empty(len(close))
    kama[0] = close.iloc[0]                                    # var float kama = close
    c = close.to_numpy()
    s = sc.to_numpy()
    for i in range(1, len(c)):
        kama[i] = kama[i - 1] + s[i] * (c[i] - kama[i - 1])   # kama := kama + sc*(close-kama)
    out["kama"] = kama

    # --- Volatilite bantları ---
    out["atr"] = atr_wilder(out["high"], out["low"], close, atr_len)
    out["upper"] = out["kama"] + out["atr"] * mult
    out["lower"] = out["kama"] - out["atr"] * mult

    # --- Sinyal mantığı (trendStatus filtresi döngü ister) ---
    cross_up = (close > out["upper"]) & (close.shift(1) <= out["upper"].shift(1))
    cross_dn = (close < out["lower"]) & (close.shift(1) >= out["lower"].shift(1))
    # AORT filtresi (Pine: aortOk = close > m_aort). NaN ise geçmez.
    if aort_filtre:
        out["aort"] = aort(out, aort_filtre)
        ok_arr = (close > out["aort"]).to_numpy()
    else:
        ok_arr = np.ones(len(out), dtype=bool)

    up_arr, dn_arr = cross_up.to_numpy(), cross_dn.to_numpy()
    buy = np.zeros(len(out), dtype=bool)
    sell = np.zeros(len(out), dtype=bool)
    trend_status = 0
    for i in range(len(out)):
        b = up_arr[i] and trend_status != 1 and ok_arr[i]   # sadece alışa ek şart
        s_ = dn_arr[i] and trend_status != -1
        if b:
            trend_status = 1
        elif s_:
            trend_status = -1
        buy[i], sell[i] = b, s_
    out["buy"] = buy
    out["sell"] = sell
    return out


# ----------------------------------------------------------------------
# 3) BACKTEST MOTORU
# ----------------------------------------------------------------------
@dataclass
class Trade:
    entry_time: pd.Timestamp
    entry_price: float
    qty: float
    exit_time: pd.Timestamp | None = None
    exit_price: float | None = None
    pnl: float | None = None


@dataclass
class Result:
    trades: list[Trade] = field(default_factory=list)
    equity: pd.Series | None = None
    net_profit: float = 0.0
    open_pl: float = 0.0
    max_drawdown: float = 0.0
    commission_paid: float = 0.0
    buy_hold: float = 0.0

    def summary(self, capital: float) -> dict:
        closed = [t for t in self.trades if t.pnl is not None]
        wins = [t.pnl for t in closed if t.pnl > 0]
        losses = [-t.pnl for t in closed if t.pnl <= 0]
        r = {
            "islem_sayisi": len(closed),
            "net_kar_%": round(100 * self.net_profit / capital, 2),
            "acik_poz_kar": round(self.open_pl, 2),
            "toplam_getiri_%": round(100 * (self.net_profit + self.open_pl) / capital, 2),
            "al_tut_%": round(100 * self.buy_hold, 2),
            "max_dusus_%": round(100 * self.max_drawdown, 2),
            "kazanma_orani_%": round(100 * len(wins) / len(closed), 2) if closed else 0.0,
            "kar_faktoru": round(sum(wins) / sum(losses), 3) if losses else math.inf,
            "odenen_komisyon": round(self.commission_paid, 2),
        }
        return {k: (float(v) if isinstance(v, np.floating) else v) for k, v in r.items()}


def backtest(df: pd.DataFrame, capital: float = 100_000.0, long_only: bool = True) -> Result:
    """
    TradingView strateji test motorunun sadeleştirilmiş kopyası:
      - Sinyal bar KAPANIŞINDA oluşur, emir bir sonraki barın AÇILIŞINDA dolar.
      - Pozisyon büyüklüğü: özsermayenin %100'ü (lot = taban(özsermaye / kapanış)).
      - Komisyon: giriş ve çıkışta ayrı ayrı, sabit %0.02 (onbinde 2).
      - long_only=True: SAT sinyalinde pozisyon kapatılır, açığa satış yok.
    """
    if not long_only:
        raise NotImplementedError("Bu sürüm BIST spot için sadece long test eder.")

    o, c = df["open"].to_numpy(), df["close"].to_numpy()
    buy, sell = df["buy"].to_numpy(), df["sell"].to_numpy()
    times = df["time"].to_numpy()

    res = Result()
    net = 0.0
    qty = 0.0
    entry_px = entry_comm = 0.0
    pending, pending_qty = 0, 0.0
    peak = capital
    equity = np.empty(len(df))

    for i in range(len(df)):
        # 1) Bir önceki barda verilen emri bu barın açılışında gerçekleştir
        if pending == 1 and qty == 0:
            qty, entry_px = pending_qty, o[i]
            entry_comm = qty * entry_px * KOMISYON
            res.trades.append(Trade(pd.Timestamp(times[i]), entry_px, qty))
        elif pending == -1 and qty > 0:
            exit_comm = qty * o[i] * KOMISYON
            pnl = qty * (o[i] - entry_px) - entry_comm - exit_comm
            net += pnl
            res.commission_paid += entry_comm + exit_comm
            t = res.trades[-1]
            t.exit_time, t.exit_price, t.pnl = pd.Timestamp(times[i]), o[i], pnl
            qty = 0.0
        pending = 0

        # 2) Bar kapanışında sinyal -> bir sonraki bar için emir
        if buy[i] and qty == 0:
            pending, pending_qty = 1, math.floor((capital + net) / c[i])
        elif sell[i] and qty > 0:
            pending = -1

        # 3) Özsermaye eğrisi ve maksimum düşüş
        open_pl = qty * (c[i] - entry_px) - entry_comm if qty > 0 else 0.0
        equity[i] = capital + net + open_pl
        peak = max(peak, equity[i])
        res.max_drawdown = max(res.max_drawdown, (peak - equity[i]) / peak)

    res.net_profit = net
    res.open_pl = open_pl
    res.equity = pd.Series(equity, index=df["time"])
    res.buy_hold = c[-1] / o[0] - 1
    return res


# ----------------------------------------------------------------------
# 4) KOMUT SATIRI
# ----------------------------------------------------------------------
def main() -> None:
    p = argparse.ArgumentParser(description="Trend Master 60 backtest")
    p.add_argument("csv", help="OHLC verisi (time,open,high,low,close)")
    p.add_argument("--resample", type=int, default=1, help="Barları N'li grupla (30dk*3 = 90dk)")
    p.add_argument("--aort", choices=["M", "W"], help="Alış filtresi: M = kapanış > m_aort, W = kapanış > w_aort")
    p.add_argument("--start", default="2020-01-01", help="Başlangıç tarihi")
    p.add_argument("--trades", action="store_true", help="İşlem listesini yazdır")
    a = p.parse_args()

    df = load_csv(a.csv)
    start = pd.Timestamp(a.start, tz=df["time"].dt.tz)
    df = df[df["time"] >= start].reset_index(drop=True)
    if a.resample > 1:
        df = resample_session(df, a.resample)

    sig = trend_master(df, aort_filtre=a.aort)
    res = backtest(sig)
    print(f"{len(df)} bar  {df['time'].iloc[0]} -> {df['time'].iloc[-1]}")
    for k, v in res.summary(100_000).items():
        print(f"  {k:18s}: {v}")
    if a.trades:
        for t in res.trades:
            print(t)


if __name__ == "__main__":
    main()
