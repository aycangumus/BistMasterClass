"""
Toplu test sonuçlarını periyot bazında karşılaştırır.

Girdi : results/bulk/tf_<dakika>.txt  (TradingView toplu test raporundaki
        işlem yorumları; her satır bir hisse)
        Satır formatı (alanlar boş olabilir):
        SEMBOL|net_kar|acik_poz_kar|islem|kazanan|max_dusus|brut_kar|brut_zarar|ilk_fiyat|son_fiyat|baslangic_yyyymm
Çıktı : results/bist30_tum_sonuclar.csv   (30 hisse x 6 periyot)
        results/periyot_ozet.csv           (periyot başına özet)
        results/hisse_bazinda_en_iyi.csv   (her hisse için en iyi periyot)

        Dosyanın ilk satırı "# komisyon=0.02" ise o dosyadaki testin komisyonu
        budur (yüzde, her yön); yoksa %0.05 kabul edilir.

Komisyon dönüşümü: Komisyon sinyalleri değiştirmez, aynı işlemler yapılır;
sadece her al-sat turu özsermayeden ~2*komisyon götürür. Bu yüzden bir
komisyonla bulunan sonuç başka bir komisyona şöyle taşınır:
    (1+R_yeni) = (1+R_test) * ((1 - 2*k_yeni) / (1 - 2*k_test)) ** islem_sayisi
Python motoruyla 20 sentetik seride kontrol edildi: hata < %0.1.

Çalıştırma:  python analyze_results.py                 # sizin komisyonunuz: %0.02
             python analyze_results.py --komisyon 0.05
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BULK = ROOT / "results" / "bulk"
OUT = ROOT / "results"
CAPITAL = 100_000.0
END = pd.Timestamp("2026-12-17", tz="UTC")       # test bitişi (cutoff)
TEST_KOM_VARSAYILAN = 0.05                        # yüzde, her yön
COLS = ["symbol", "net_profit", "open_pl", "trades", "wins", "max_dd", "gross_profit", "gross_loss",
        "first_px", "last_px", "start_yyyymm"]


def load_bulk() -> pd.DataFrame:
    frames = []
    for f in sorted(BULK.glob("tf_*.txt")):
        tf = int(f.stem.split("_")[1])
        lines = [line.strip() for line in f.read_text().splitlines() if line.strip()]
        kom = TEST_KOM_VARSAYILAN
        if lines and lines[0].startswith("#"):
            kom = float(lines.pop(0).split("=")[1])
        df = pd.DataFrame([line.split("|") for line in lines], columns=COLS)
        df["tf_min"] = tf
        df["test_kom"] = kom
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


def komisyon_donustur(getiri_pct, islem, test_kom, hedef_kom):
    """Getiriyi (yüzde) test komisyonundan hedef komisyona taşır. Komisyonlar yüzde cinsinden."""
    k = ((1 - 2 * hedef_kom / 100) / (1 - 2 * test_kom / 100)) ** islem
    return 100 * ((1 + getiri_pct / 100) * k - 1)


def enrich(df: pd.DataFrame, hedef_kom: float) -> pd.DataFrame:
    df = df.copy()
    df["start"] = pd.to_datetime(df["start_yyyymm"].astype(int).astype(str) + "01", format="%Y%m%d", utc=True)
    years = (END - df["start"]).dt.days / 365.25
    test_getiri = 100 * (df["net_profit"] + df["open_pl"]) / CAPITAL
    df["toplam_getiri_%"] = komisyon_donustur(test_getiri, df["trades"], df["test_kom"], hedef_kom)
    df["yillik_getiri_%"] = 100 * ((1 + df["toplam_getiri_%"] / 100) ** (1 / years) - 1)
    df["al_tut_%"] = 100 * (df["last_px"] / df["first_px"] - 1)
    df["al_tut_farki_%"] = df["toplam_getiri_%"] - df["al_tut_%"]
    df["max_dusus_%"] = 100 * df["max_dd"]
    df["kazanma_%"] = 100 * df["wins"] / df["trades"].replace(0, np.nan)
    df["kar_faktoru"] = df["gross_profit"] / df["gross_loss"].replace(0, np.nan)
    # Komisyon duyarlılığı: aynı işlemler farklı komisyonlarla
    for c in (0.05, 0.1, 0.2):
        df[f"getiri_kom_{c}_%"] = komisyon_donustur(test_getiri, df["trades"], df["test_kom"], c)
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
        "kom_%0.05_esit_agirlik_%": g["getiri_kom_0.05_%"].mean(),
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


def raw_subset(hedef_kom: float) -> pd.DataFrame:
    """
    results/raw/*.csv: TradingView'in kendi strateji motoruyla (tek tek, %0.05
    komisyonla) koşulan gerçek backtest'ler. Kota bittiği için sadece birkaç
    hissede 120/180 dk var. Getiri hedef komisyona dönüştürülür.
    """
    frames = [pd.read_csv(f) for f in sorted((OUT / "raw").glob("*.csv"))]
    raw = pd.concat(frames, ignore_index=True)
    test_getiri = 100 * (raw["net_profit"] + raw["open_pl"].fillna(0)) / CAPITAL
    raw["toplam_getiri_%"] = komisyon_donustur(test_getiri, raw["total_trades"], 0.05, hedef_kom)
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--komisyon", type=float, default=0.02, help="Her yön komisyon %% (varsayılan 0.02)")
    hedef = ap.parse_args().komisyon

    df = enrich(load_bulk(), hedef)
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
    print(f"=== PERİYOT ÖZETİ (2020-01 -> 2026-12, sadece long, komisyon %{hedef} / yön) ===")
    print(ozet.T.to_string())
    print("\n=== HİSSE x PERİYOT TOPLAM GETİRİ % ===")
    print(pivot.to_string())

    val = validation(df)
    val.to_csv(OUT / "dogrulama_toplu_vs_tradingview.csv", index=False)
    print("\n=== DOĞRULAMA: toplu test motoru vs TradingView strateji motoru ===")
    print(val.to_string(index=False))
    print(f"İşlem sayısı birebir aynı: {(val['islem_farki'] == 0).sum()}/{len(val)}  |  "
          f"net kâr farkı medyan: {val['net_kar_farki_%'].abs().median()}%")

    sub = raw_subset(hedef)
    sub.to_csv(OUT / "tradingview_gercek_altkume.csv")
    print("\n=== TRADINGVIEW GERÇEK STRATEJİ SONUÇLARI (alt küme) TOPLAM GETİRİ % ===")
    print(sub.to_string())


if __name__ == "__main__":
    main()
