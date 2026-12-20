"""
Kod doğrulama testleri (SENTETİK veri ile). Bu dosyanın ürettiği rakamlar SONUÇ DEĞİLDİR;
amaç kodun hatasız çalıştığını ve ileriye bakmadığını (lookahead) kontrol etmek.

    python test_yedi_gosterge.py          # ya da: pytest test_yedi_gosterge.py
"""

from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yedi_gosterge import (KITAP, KOMISYON, Gostergeler, backtest7, giris_sarti,  # noqa: E402
                           mcginley, pozisyon7, rma, rsi, supertrend)


def sentetik_30dk(tohum: int, bas="2018-07-02", bit="2026-12-18") -> pd.DataFrame:
    """BIST seansı gibi 10:00-17:30 arası 16 adet 30 dk bar; rastgele yürüyüş + trend rejimleri."""
    rng = np.random.default_rng(tohum)
    gunler = pd.bdate_range(bas, bit)
    saat = pd.timedelta_range("10:00:00", periods=16, freq="30min")
    zaman = (gunler.values[:, None] + saat.values[None, :]).ravel()
    n = len(zaman)
    rejim = np.repeat(rng.normal(0.0002, 0.0015, n // 400 + 1), 400)[:n]   # trendli dönemler
    r = rejim + rng.normal(0, 0.006, n)
    c = 20 * np.exp(np.cumsum(r))
    o = np.r_[c[0], c[:-1]] * np.exp(rng.normal(0, 0.001, n))
    h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, 0.003, n)))
    l = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 0.003, n)))
    lot = rng.integers(50_000, 500_000, n).astype(float)
    return pd.DataFrame({"time": pd.to_datetime(zaman), "open": o, "high": h, "low": l, "close": c,
                         "lot": lot, "hacim": lot * (h + l + c) / 3})


def test_rma_wilder_ile_ayni():
    x = np.r_[np.nan, np.random.default_rng(1).random(200)]
    beklenen = np.full(len(x), np.nan)
    beklenen[14] = x[1:15].mean()
    for i in range(15, len(x)):
        beklenen[i] = (beklenen[i - 1] * 13 + x[i]) / 14
    assert np.allclose(rma(x, 14), beklenen, equal_nan=True)


def test_gostergeler_makul():
    df = sentetik_30dk(2).iloc[:3000]
    c = df["close"].to_numpy()
    md = mcginley(c, 14)
    assert np.isfinite(md).all() and abs(md[-1] / c[-1] - 1) < 0.2
    rr = rsi(c, 14)
    assert np.nanmin(rr) >= 0 and np.nanmax(rr) <= 100
    _, yon = supertrend(df["high"].to_numpy(), df["low"].to_numpy(), c, 10, 3.0)
    assert set(np.unique(yon)) <= {-1, 1} and (yon == -1).any() and (yon == 1).any()


def test_ileriye_bakmiyor():
    """Gelecek barlar değişince geçmiş sinyaller ve pozisyonlar DEĞİŞMEMELİ."""
    df = sentetik_30dk(3).iloc[:4000].reset_index(drop=True)
    k = 3000
    tam = Gostergeler(df)
    kesik_df = df.iloc[:k].copy()
    kesik_df.loc[k - 1:, ["open", "high", "low", "close"]] *= 1.0   # aynı veri, sadece kısa
    kesik = Gostergeler(kesik_df)
    assert (giris_sarti(tam, KITAP)[:k] == giris_sarti(kesik, KITAP)).all()
    assert (pozisyon7(tam, KITAP)[:k] == pozisyon7(kesik, KITAP)).all()
    # geleceği bozunca da geçmiş aynı kalmalı
    bozuk = df.copy()
    bozuk.loc[k:, ["open", "high", "low", "close"]] *= 3.0
    assert (giris_sarti(Gostergeler(bozuk), KITAP)[:k] == giris_sarti(tam, KITAP)[:k]).all()


def test_backtest_tutarli():
    df = sentetik_30dk(4).iloc[:6000].reset_index(drop=True)
    g = Gostergeler(df)
    r = backtest7(g, KITAP, bas=300)
    assert len(r.equity) == len(df) - 300
    kapali = [t for t in r.trades if t.pnl is not None]
    assert kapali, "hiç işlem yok"
    assert math.isclose(r.net_profit, sum(t.pnl for t in kapali), rel_tol=1e-9)
    for t in kapali:                                   # komisyon onbinde 2, her yön
        brut = t.qty * (t.exit_price - t.entry_price)
        kom = t.qty * (t.entry_price + t.exit_price) * KOMISYON
        assert math.isclose(t.pnl, brut - kom, rel_tol=1e-9, abs_tol=1e-6)
        assert t.neden in {"atr_stop", "donchian", "taban"}
    assert KOMISYON == 0.0002


def test_kiyas_uctan_uca():
    with tempfile.TemporaryDirectory() as d:
        veri, cikti = Path(d) / "veri", Path(d) / "cikti"
        veri.mkdir()
        for i, s in enumerate(["TEST1", "TEST2", "TEST3"]):
            df = sentetik_30dk(10 + i)
            if s == "TEST3":
                df = df[df["time"] >= "2021-03-01"]        # geç başlayan hisse
            df.assign(time=df["time"].dt.strftime("%Y-%m-%d %H:%M")).to_csv(veri / f"{s}_30.csv", index=False)
        p = subprocess.run([sys.executable, str(Path(__file__).with_name("kiyas_test.py")),
                            "--veri", str(veri), "--cikti", str(cikti), "--is-parcacigi", "2"],
                           capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-3000:]
        port = pd.read_csv(cikti / "kiyas_portfoy.csv")
        assert set(port["periyot"]) == {30, 60} and set(port["pencere"]) == {"tam", "IS", "OOS"}
        print(p.stdout[-2500:])


if __name__ == "__main__":
    for ad, f in list(globals().items()):
        if ad.startswith("test_") and callable(f):
            f()
            print(f"OK  {ad}")
