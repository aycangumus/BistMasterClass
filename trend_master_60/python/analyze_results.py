"""
Toplu test sonuçlarını periyot bazında karşılaştırır.

Girdi : results/bulk/tf_<dakika>.txt  (TradingView toplu test raporundaki
        işlem yorumları; her satır bir hisse)
        Satır formatı (alanlar boş olabilir):
        SEMBOL|net_kar|acik_poz_kar|islem|kazanan|max_dusus|brut_kar|brut_zarar|ilk_fiyat|son_fiyat|baslangic_yyyymm
Çıktı : results/bist30_tum_sonuclar.csv   (30 hisse x 6 periyot)
        results/periyot_ozet.csv           (periyot başına özet)
        results/hisse_bazinda_en_iyi.csv   (her hisse için en iyi periyot)

Çalıştırma:  python analyze_results.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BULK = ROOT / "results" / "bulk"
OUT = ROOT / "results"
CAPITAL = 100_000.0
END = pd.Timestamp("2026-12-17", tz="UTC")       # test bitişi (cutoff)
COLS = ["symbol", "net_profit", "open_pl", "trades", "wins", "max_dd", "gross_profit", "gross_loss",
        "first_px", "last_px", "start_yyyymm"]


def load_bulk() -> pd.DataFrame:
    frames = []
    for f in sorted(BULK.glob("tf_*.txt")):
        tf = int(f.stem.split("_")[1])
        rows = [line.strip().split("|") for line in f.read_text().splitlines() if line.strip()]
        df = pd.DataFrame(rows, columns=COLS)
        df["tf_min"] = tf
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["symbol"] = df["symbol"].str.replace("BIST:", "", regex=False)
    num = [c for c in COLS if c != "symbol"]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    # Al-tut ve başlangıç tarihi periyottan bağımsızdır: eksikse aynı hissenin
    # başka bir periyot satırından tamamla (1 saatlik raporda bu alanlar kesildi).
    for c in ["first_px", "last_px", "start_yyyymm"]:
        df[c] = df[c].fillna(df.groupby("symbol")[c].transform("first"))
    return df


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["start"] = pd.to_datetime(df["start_yyyymm"].astype(int).astype(str) + "01", format="%Y%m%d", utc=True)
    years = (END - df["start"]).dt.days / 365.25
    df["toplam_getiri_%"] = 100 * (df["net_profit"] + df["open_pl"]) / CAPITAL
    df["yillik_getiri_%"] = 100 * ((1 + df["toplam_getiri_%"] / 100) ** (1 / years) - 1)
    df["al_tut_%"] = 100 * (df["last_px"] / df["first_px"] - 1)
    df["al_tut_farki_%"] = df["toplam_getiri_%"] - df["al_tut_%"]
    df["max_dusus_%"] = 100 * df["max_dd"]
    df["kazanma_%"] = 100 * df["wins"] / df["trades"].replace(0, np.nan)
    df["kar_faktoru"] = df["gross_profit"] / df["gross_loss"].replace(0, np.nan)
    # Komisyon duyarlılığı (yaklaşık): %100 sermaye ile her al-sat turu özsermayeden
    # ~2*komisyon götürür. %0.05 ile bulunan sonucu başka bir komisyona taşı:
    #   (1+R') ≈ (1+R) * ((1 - 2c') / (1 - 2*0.0005)) ** islem_sayisi
    for c in (0.001, 0.002):
        k = ((1 - 2 * c) / (1 - 2 * 0.0005)) ** df["trades"]
        df[f"getiri_kom_{c*100:.1f}_%"] = 100 * ((1 + df["toplam_getiri_%"] / 100) * k - 1)
    return df


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    # Her hisse için en iyi periyot (toplam getiriye göre)
    best = df.loc[df.groupby("symbol")["toplam_getiri_%"].idxmax(), ["symbol", "tf_min"]]
    best_count = best["tf_min"].value_counts()

    # Her hisse içinde periyotların sırası (1 = en iyi)
    df = df.assign(sira=df.groupby("symbol")["toplam_getiri_%"].rank(ascending=False))

    g = df.groupby("tf_min")
    ozet = pd.DataFrame({
        # Eşit ağırlıklı portföy: sermaye 30 hisseye eşit bölünse = ortalama getiri
        "esit_agirlik_portfoy_%": g["toplam_getiri_%"].mean(),
        "medyan_getiri_%": g["toplam_getiri_%"].median(),
        "medyan_yillik_%": g["yillik_getiri_%"].median(),
        "kom_%0.1_esit_agirlik_%": g["getiri_kom_0.1_%"].mean(),
        "kom_%0.2_esit_agirlik_%": g["getiri_kom_0.2_%"].mean(),
        "medyan_al_tut_%": g["al_tut_%"].median(),
        "medyan_al_tut_farki_%": g["al_tut_farki_%"].median(),
        "al_tutu_gecen_hisse": g.apply(lambda x: int((x["al_tut_farki_%"] > 0).sum()), include_groups=False),
        "en_iyi_oldugu_hisse": best_count,
        "ortalama_sira": g["sira"].mean(),
        "medyan_max_dusus_%": g["max_dusus_%"].median(),
        "medyan_kazanma_%": g["kazanma_%"].median(),
        "medyan_kar_faktoru": g["kar_faktoru"].median(),
        "ortalama_islem": g["trades"].mean(),
        "hisse_sayisi": g["symbol"].count(),
    }).fillna({"en_iyi_oldugu_hisse": 0})
    ozet["en_iyi_oldugu_hisse"] = ozet["en_iyi_oldugu_hisse"].astype(int)
    return ozet.round(2), best


def raw_subset() -> pd.DataFrame:
    """
    results/raw/*.csv: TradingView'in kendi strateji motoruyla (tek tek) koşulan
    gerçek backtest'ler. Kota bittiği için sadece birkaç hissede 120/180 dk var.
    Toplam getiri % = (kapalı işlem net kârı + açık pozisyon kârı) / sermaye.
    """
    frames = [pd.read_csv(f) for f in sorted((OUT / "raw").glob("*.csv"))]
    raw = pd.concat(frames, ignore_index=True)
    raw["toplam_getiri_%"] = 100 * (raw["net_profit"] + raw["open_pl"].fillna(0)) / CAPITAL
    return raw.pivot(index="symbol", columns="tf_min", values="toplam_getiri_%").round(0)


def validation(bulk: pd.DataFrame) -> pd.DataFrame:
    """Toplu test motoru ile TradingView'in kendi strateji motorunu karşılaştırır."""
    frames = [pd.read_csv(f) for f in sorted((OUT / "raw").glob("*.csv"))]
    raw = pd.concat(frames, ignore_index=True)[["symbol", "tf_min", "total_trades", "net_profit"]]
    m = raw.merge(bulk[["symbol", "tf_min", "trades", "net_profit"]], on=["symbol", "tf_min"],
                  suffixes=("_tv", "_toplu"))
    m["islem_farki"] = m["trades"] - m["total_trades"]
    m["net_kar_farki_%"] = (100 * (m["net_profit_toplu"] / m["net_profit_tv"] - 1)).round(1)
    return m.sort_values(["symbol", "tf_min"])


def main() -> None:
    df = enrich(load_bulk())
    ozet, best = summarize(df)

    cols = ["symbol", "tf_min", "start", "trades", "toplam_getiri_%", "yillik_getiri_%", "al_tut_%",
            "al_tut_farki_%", "max_dusus_%", "kazanma_%", "kar_faktoru", "net_profit", "open_pl"]
    df["start"] = df["start"].dt.strftime("%Y-%m")
    df[cols].sort_values(["symbol", "tf_min"]).round(2).to_csv(OUT / "bist30_tum_sonuclar.csv", index=False)
    ozet.to_csv(OUT / "periyot_ozet.csv")

    pivot = df.pivot(index="symbol", columns="tf_min", values="toplam_getiri_%").round(0)
    pivot["en_iyi_periyot"] = pivot.idxmax(axis=1)
    pivot.to_csv(OUT / "hisse_bazinda_en_iyi.csv")

    pd.set_option("display.width", 200)
    print("=== PERİYOT ÖZETİ (2020-01 -> 2026-12, sadece long, %0.05 komisyon) ===")
    print(ozet.T.to_string())
    print("\n=== HİSSE x PERİYOT TOPLAM GETİRİ % ===")
    print(pivot.to_string())

    val = validation(df)
    val.to_csv(OUT / "dogrulama_toplu_vs_tradingview.csv", index=False)
    print("\n=== DOĞRULAMA: toplu test motoru vs TradingView strateji motoru ===")
    print(val.to_string(index=False))
    print(f"İşlem sayısı birebir aynı: {(val['islem_farki'] == 0).sum()}/{len(val)}  |  "
          f"net kâr farkı medyan: {val['net_kar_farki_%'].abs().median()}%")

    sub = raw_subset()
    sub.to_csv(OUT / "tradingview_gercek_altkume.csv")
    print("\n=== TRADINGVIEW GERÇEK STRATEJİ SONUÇLARI (alt küme) TOPLAM GETİRİ % ===")
    print(sub.to_string())


if __name__ == "__main__":
    main()
