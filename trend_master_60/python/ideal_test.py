"""
Trend Master 60: İdeal verisiyle BIST 30 periyot testi
======================================================

İdeal'den dışa aktarılan CSV'lerle (ideal/VeriAktar_BIST30.cs) stratejiyi
30 / 60 / 90 / 120 / 180 / 240 dakikada test eder ve periyotları karşılaştırır.
Veri kaynağı SADECE İdeal'dir.

Klasör yapısı (varsayılan: trend_master_60/data/ideal/):
    THYAO_30.csv, THYAO_60.csv, THYAO_120.csv, ...
    - Bir periyodun dosyası yoksa 30 dk dosyasından üretilir (örn. 90 = 3 x 30 dk).
    - En azından her hissenin *_30.csv dosyası olmalı.

AORT alış filtresi (sadece alışa ek şart, satış değişmez):
    - yok    : orijinal strateji
    - m_aort : AL sinyali + kapanış > aylık ağırlıklı ortalama (ay başında sıfırlanır)
    - w_aort : AL sinyali + kapanış > haftalık ağırlıklı ortalama (hafta başında sıfırlanır)
    AORT için CSV'de 'lot' ve/veya 'hacim' sütunu gerekir (VeriAktar_BIST30.cs yazar).

Test kuralları:
    - Göstergeler tüm veride hesaplanır (2019 sonu ısınma payı), işlemler
      --baslangic tarihinden itibaren açılır.
    - Sinyal bar kapanışında, işlem bir sonraki barın açılışında.
    - Sermayenin %100'ü, sadece long, komisyon her yön %0.02.

Çalıştırma:
    python ideal_test.py
    python ideal_test.py --veri ../data/ideal --baslangic 2020-01-01
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from trend_master import backtest, load_csv, resample_session, trend_master

ROOT = Path(__file__).resolve().parent.parent
PERIYOTLAR = [30, 60, 90, 120, 180, 240]
FILTRELER = {"yok": None, "m_aort": "M", "w_aort": "W"}   # ad -> trend_master(aort_filtre=...)
CAPITAL = 100_000.0


# ----------------------------------------------------------------------
# Veri hazırlama
# ----------------------------------------------------------------------
def periyot_verisi(klasor: Path, sembol: str, periyot: int) -> tuple[pd.DataFrame | None, str]:
    """Önce İdeal'in kendi periyot dosyasını, yoksa 30 dk'dan üretilmişini döndürür."""
    dosya = klasor / f"{sembol}_{periyot}.csv"
    if dosya.exists():
        return load_csv(dosya), "İdeal"
    taban = klasor / f"{sembol}_30.csv"
    if taban.exists() and periyot % 30 == 0:
        return resample_session(load_csv(taban), periyot // 30), "30dk'dan"
    return None, "yok"


# ----------------------------------------------------------------------
# Tek hisse x tek periyot testi
# ----------------------------------------------------------------------
def test_et(df: pd.DataFrame, baslangic: pd.Timestamp, aort_filtre: str | None) -> dict:
    sig = trend_master(df, aort_filtre=aort_filtre)         # göstergeler tüm veride
    sig = sig[sig["time"] >= baslangic].reset_index(drop=True)   # işlemler başlangıçtan
    r = backtest(sig, capital=CAPITAL)   # komisyon sabit %0.02 / yön
    kapali = [t.pnl for t in r.trades if t.pnl is not None]
    kazanc = sum(p for p in kapali if p > 0)
    kayip = -sum(p for p in kapali if p <= 0)
    return {
        "bar": len(sig), "ilk_bar": sig["time"].iloc[0], "son_bar": sig["time"].iloc[-1],
        "getiri_%": 100 * (r.net_profit + r.open_pl) / CAPITAL,
        "islem": len(kapali),
        "kazanma_%": 100 * np.mean([p > 0 for p in kapali]) if kapali else np.nan,
        "kar_faktoru": kazanc / kayip if kayip else np.nan,
        "max_dusus_%": 100 * r.max_drawdown,
        "al_tut_%": 100 * r.buy_hold,
    }


# ----------------------------------------------------------------------
# Özet
# ----------------------------------------------------------------------
def ozetle(df: pd.DataFrame) -> pd.DataFrame:
    g_col = "getiri_%"
    df = df.copy()
    yil = (df["son_bar"] - df["ilk_bar"]).dt.days / 365.25
    df["yillik_%"] = 100 * ((1 + df[g_col] / 100) ** (1 / yil) - 1)
    df["al_tut_farki"] = df[g_col] - df["al_tut_%"]
    en_iyi = (df.loc[df.groupby(["filtre", "sembol"])[g_col].idxmax()]
              .groupby(["filtre", "periyot"]).size())      # her filtrede, periyot kaç hissede en iyi

    g = df.groupby(["filtre", "periyot"])
    ozet = pd.DataFrame({"esit_agirlik_portfoy_%": g[g_col].mean()})
    ozet["medyan_getiri_%"] = g[g_col].median()
    ozet["medyan_yillik_%"] = g["yillik_%"].median()
    ozet["en_iyi_oldugu_hisse"] = en_iyi
    ozet["al_tutu_gecen_hisse"] = g["al_tut_farki"].apply(lambda x: int((x > 0).sum()))
    ozet["medyan_al_tut_%"] = g["al_tut_%"].median()
    ozet["medyan_al_tut_farki"] = g["al_tut_farki"].median()
    ozet["medyan_max_dusus_%"] = g["max_dusus_%"].median()
    ozet["medyan_kazanma_%"] = g["kazanma_%"].median()
    ozet["medyan_kar_faktoru"] = g["kar_faktoru"].median()
    ozet["ortalama_islem"] = g["islem"].mean()
    ozet["hisse_sayisi"] = g["sembol"].count()
    ozet["en_iyi_oldugu_hisse"] = ozet["en_iyi_oldugu_hisse"].fillna(0).astype(int)
    return ozet.round(2)


def aort_karsilastir(df: pd.DataFrame) -> pd.DataFrame:
    """Her periyotta: filtresiz / m_aort / w_aort getirisi ve filtrenin kaç hissede getiriyi artırdığı."""
    getiri = df.pivot_table(index=["periyot", "sembol"], columns="filtre", values="getiri_%")
    dusus = df.pivot_table(index=["periyot", "sembol"], columns="filtre", values="max_dusus_%")
    islem = df.pivot_table(index=["periyot", "sembol"], columns="filtre", values="islem")
    g = getiri.groupby(level="periyot")
    tablo = {}
    for f in [f for f in FILTRELER if f in getiri.columns]:
        tablo[f"{f}_esit_agirlik_%"] = g[f].mean()
        tablo[f"{f}_medyan_%"] = g[f].median()
        tablo[f"{f}_medyan_max_dusus_%"] = dusus[f].groupby(level="periyot").median()
        tablo[f"{f}_ort_islem"] = islem[f].groupby(level="periyot").mean()
        if f != "yok" and "yok" in getiri.columns:
            fark = (getiri[f] - getiri["yok"]).groupby(level="periyot")
            tablo[f"{f}_getiriyi_artirdigi_hisse"] = fark.apply(lambda x: int((x > 0).sum()))
            tablo[f"{f}_medyan_fark_puan"] = fark.median()
    tablo["hisse_sayisi"] = g["yok"].count() if "yok" in getiri.columns else g.size()
    return pd.DataFrame(tablo).round(2)


def main() -> None:
    ap = argparse.ArgumentParser(description="Trend Master 60 - İdeal verisiyle periyot testi")
    ap.add_argument("--veri", default=str(ROOT / "data" / "ideal"), help="İdeal CSV klasörü")
    ap.add_argument("--cikti", default=str(ROOT / "results" / "ideal"), help="Sonuç klasörü")
    ap.add_argument("--baslangic", default="2020-01-01")
    a = ap.parse_args()

    klasor, cikti = Path(a.veri), Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    semboller = sorted({f.stem.rsplit("_", 1)[0] for f in klasor.glob("*_*.csv")})
    if not semboller:
        raise SystemExit(f"{klasor} içinde SEMBOL_PERIYOT.csv dosyası yok. Önce İdeal'den aktarın.")

    satirlar, kaynaklar = [], []
    for sembol in semboller:
        for p in PERIYOTLAR:
            df, kaynak = periyot_verisi(klasor, sembol, p)
            kaynaklar.append({"sembol": sembol, "periyot": p, "kaynak": kaynak,
                              "bar": 0 if df is None else len(df)})
            if df is None or len(df) < 100:
                continue
            bas = pd.Timestamp(a.baslangic, tz=df["time"].dt.tz)
            hacim_var = any(c in df.columns and df[c].notna().any() for c in ("lot", "hacim"))
            for ad, kod in FILTRELER.items():
                if kod and not hacim_var:                   # AORT için hacim şart
                    continue
                satirlar.append({"sembol": sembol, "periyot": p, "filtre": ad, "kaynak": kaynak,
                                 **test_et(df, bas, kod)})
        print(f"  {sembol} tamam")

    sonuc = pd.DataFrame(satirlar)
    if set(sonuc["filtre"]) == {"yok"}:
        print("UYARI: CSV'lerde hacim (lot/hacim) yok, AORT filtreleri test edilemedi. "
              "VeriAktar_BIST30.cs'in güncel sürümüyle yeniden aktarın.")
    ozet = ozetle(sonuc)
    karsilastirma = aort_karsilastir(sonuc)
    pivot = sonuc.pivot(index="sembol", columns=["filtre", "periyot"], values="getiri_%").round(0)
    pivot["en_iyi"] = pivot.idxmax(axis=1).map(lambda x: f"{x[0]}/{x[1]}")

    sonuc.assign(ilk_bar=sonuc["ilk_bar"].dt.strftime("%Y-%m-%d %H:%M"),
                 son_bar=sonuc["son_bar"].dt.strftime("%Y-%m-%d %H:%M")).round(2).to_csv(
        cikti / "tum_sonuclar.csv", index=False)
    ozet.to_csv(cikti / "periyot_ozet.csv")
    karsilastirma.to_csv(cikti / "aort_karsilastirma.csv")
    pivot.to_csv(cikti / "hisse_bazinda_en_iyi.csv")
    pd.DataFrame(kaynaklar).to_csv(cikti / "veri_kaynaklari.csv", index=False)

    pd.set_option("display.width", 200)
    print(f"\n=== VERİ: {len(semboller)} hisse, {sonuc['ilk_bar'].min():%Y-%m-%d} -> {sonuc['son_bar'].max():%Y-%m-%d} ===")
    print(pd.DataFrame(kaynaklar).pivot(index="sembol", columns="periyot", values="kaynak")
          .apply(pd.Series.value_counts).fillna(0).astype(int).to_string())
    print(f"\n=== AORT ALIŞ FİLTRESİ KARŞILAŞTIRMASI (sadece long, komisyon %0.02 / yön) ===")
    print(karsilastirma.T.to_string())
    print(f"\n=== FİLTRE x PERİYOT ÖZETİ ===")
    print(ozet.T.to_string())
    print("\n=== HİSSE x (FİLTRE/PERİYOT) TOPLAM GETİRİ % ===")
    print(pivot.to_string())


if __name__ == "__main__":
    main()
