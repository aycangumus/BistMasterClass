"""
Yedi Gösterge Botu  vs  MAORT60  —  BIST 30, 30 / 60 dk, 01.04.2019'dan bugüne
==============================================================================

Soru: 7 indikatörlü bot (McGinley, ATR, ADX, Supertrend, RSI, BB genişliği, Donchian)
BIST 30'da 30 dk ya da 60 dk'da MAORT60 kadar ya da daha fazla toplam getiri verir mi?

REFERANS (MAORT60): kullanıcının canlı İdeal robotu (BIST30, 60 dk, M_AORT; XU100, BIST30 üyelik,
açılış ve günlük −%3 kapıları). Rakamlar dizüstündeki İdeal motorundan (maort60_egri.py) ölçüldü,
01.04.2019–18.12.2026: toplam +%3.175, yıllık %57,7, en büyük düşüş −%12,4. Bu depoda MAORT60'ın
kodu yok, o yüzden referans SABİT rakamlarla karşılaştırılır (aşağıda MAORT60_YILLIK).

Veri SADECE İdeal (CLAUDE.md): trend_master_60/data/ideal/SEMBOL_30.csv, SEMBOL_60.csv ...
Komisyon SABİT onbinde 2 / yön. Sadece long. Faiz = 0 (boştaki para getiri almaz).

İki ölçü:
  1) PORTFÖY (asıl ölçü, MAORT60 ile aynı biçim): hisse sayısı kadar eşit dilim, her gün başında
     eşitlenir; günlük getiri = hisselerin (pozisyondaysa) günlük getirilerinin ortalaması,
     nakitteki dilim 0 kazanır. Bileşik toplam, yıllık, en büyük düşüş, yıl yıl.
  2) Hisse başına bağımsız 100.000 TL (eski ideal_test.py ölçüsü), ortalama ve medyan.

Pencereler: tam = baslangic -> son, IS = baslangic -> bolme (ayar SEÇİMİ), OOS = bolme -> son.
Izgarada en iyi ayar IS'de seçilir, OOS'ta MAORT60'ın aynı yıllarıyla karşılaştırılır
(tam dönemde seçmek geçmişe uydurma olur).

Çalıştırma:
    python kiyas_test.py                 # kitap ayarı (görseldeki değerler), 30 ve 60 dk
    python kiyas_test.py --izgara        # + 108 ayarlık ızgara ve IS/OOS seçimi
"""

from __future__ import annotations

import argparse
import itertools
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]            # yedi_gosterge/
TM = ROOT.parent / "trend_master_60"
sys.path.insert(0, str(TM / "python"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ideal_test import periyot_verisi                  # noqa: E402  (dosya yoksa 30 dk'dan üretir)
from yedi_gosterge import KITAP, Ayar, Gostergeler, backtest7, ozet  # noqa: E402

PERIYOTLAR = [30, 60]
CAPITAL = 100_000.0
ISINMA_BAR = 200          # verisi geç başlayan hissede en az bu kadar bar ısınma

# MAORT60, İdeal motoru (maort60_egri.py), dizüstü oturumu 20.12.2026. Yıl yıl % (2026: 18.12'ye kadar,
# "2024'ten +%99" ile 36,2 ve 14,2'den türetildi). Bileşik: +%3.175.
MAORT60_YILLIK = {2019: 23.4, 2020: 67.7, 2021: 67.9, 2022: 194.2, 2023: 61.3, 2024: 36.2,
                  2025: 14.2, 2026: 27.9}
MAORT60_TOPLAM, MAORT60_DUSUS, MAORT60_BAS, MAORT60_SON = 3175.1, -12.4, "2019-04-01", "2026-12-18"


def maort60_pencere(bas_yil: int, son_yil: int) -> float:
    """MAORT60'ın [bas_yil, son_yil] yıllarının bileşik getirisi (%)."""
    return 100 * (np.prod([1 + MAORT60_YILLIK[y] / 100 for y in range(bas_yil, son_yil + 1)]) - 1)


def izgara() -> list[Ayar]:
    """Denenecek ayarlar: görseldeki kurgunun makul varyasyonları (3 x 3 x 2 x 3 x 2 = 108)."""
    return [replace(KITAP, md_len=m, adx_min=x, bbw_mod=b, don_len=d, atr_stop=s)
            for m, x, b, d, s in itertools.product(
                [14, 21, 34],            # 01 McGinley uzunluğu
                [0, 20, 25],             # 03 ADX eşiği (0 = kapalı)
                ["artan", "kapali"],     # 06 BB genişliği filtresi
                [20, 40, 60],            # 07 Donchian çıkış uzunluğu
                [1.5, 3.0])]             # 02 ATR stop çarpanı


def tarih_indeksi(df: pd.DataFrame, tarih: str) -> int:
    """Verilen tarihten önceki bar sayısı = o tarihin ilk barının indeksi."""
    zaman = df["time"].dt.tz_localize(None) if df["time"].dt.tz is not None else df["time"]
    return int((zaman < pd.Timestamp(tarih)).sum())


def pencereler(df: pd.DataFrame, baslangic: str, bolme: str) -> dict[str, tuple[int, int]]:
    """tam / IS / OOS pencerelerinin [bas, bit) bar indeksleri (ısınma payı korunur)."""
    bas = max(tarih_indeksi(df, baslangic), ISINMA_BAR)
    orta = max(tarih_indeksi(df, bolme), bas)
    p = {"tam": (bas, len(df)), "IS": (bas, orta), "OOS": (orta, len(df))}
    return {k: v for k, v in p.items() if v[1] - v[0] >= 50}


def gunluk_getiri(equity: pd.Series, capital: float) -> pd.Series:
    """Bar bar özsermayeden günlük getiri (gün sonu / önceki gün sonu - 1)."""
    idx = equity.index.tz_localize(None) if equity.index.tz is not None else equity.index
    gun = pd.Series(equity.to_numpy(), index=idx).groupby(idx.normalize()).last()
    r = gun.pct_change()
    r.iloc[0] = gun.iloc[0] / capital - 1
    return r.astype("float32")


def hisse_isle(is_: tuple) -> tuple[list[dict], dict]:
    """Tek hisse: iki periyot x ayarlar x pencereler. Paralel çalışır."""
    klasor, sembol, baslangic, bolme, ayarlar = is_
    satirlar, gunluk = [], {}
    for p in PERIYOTLAR:
        df, kaynak = periyot_verisi(Path(klasor), sembol, p)
        if df is None or len(df) < ISINMA_BAR + 100:
            continue
        g = Gostergeler(df)                                   # göstergeler tüm veride (ısınma)
        for pencere, (bas, bit) in pencereler(df, baslangic, bolme).items():
            for ayar in ayarlar:
                r = backtest7(g, ayar, bas=bas, bit=bit, capital=CAPITAL)
                satirlar.append({"sembol": sembol, "periyot": p, "ayar": ayar.kisa_ad(),
                                 "pencere": pencere, "kaynak": kaynak,
                                 "ilk_bar": df["time"].iloc[bas], "son_bar": df["time"].iloc[bit - 1],
                                 **ozet(r, CAPITAL)})
                if pencere == "tam":                          # portföy ölçüsü tam pencereden
                    gunluk[(p, ayar.kisa_ad())] = gunluk_getiri(r.equity, CAPITAL)
    print(f"  {sembol} tamam", flush=True)
    return satirlar, gunluk


# ----------------------------------------------------------------------
# Portföy (MAORT60 ile aynı biçim: eşit dilim, günlük eşitleme, nakit 0)
# ----------------------------------------------------------------------
def portfoy_getirisi(gunluk: dict, semboller: list[str]) -> dict[tuple, pd.Series]:
    """(periyot, ayar) -> portföy günlük getirisi. Verisi olmayan / nakitteki dilim 0 kazanır."""
    anahtarlar = {k for g in gunluk.values() for k in g}
    out = {}
    for k in anahtarlar:
        tablo = pd.DataFrame({s: gunluk[s][k] for s in semboller if k in gunluk[s]})
        out[k] = tablo.fillna(0.0).sum(axis=1) / len(semboller)
    return out


def portfoy_ozet(r: pd.Series, bas: str, son: str | None = None) -> dict:
    r = r[(r.index >= pd.Timestamp(bas)) & ((r.index < pd.Timestamp(son)) if son else True)]
    if r.empty:
        return {}
    eq = (1 + r.astype(float)).cumprod()
    yil = (r.index[-1] - r.index[0]).days / 365.25
    yy = (1 + r.astype(float)).groupby(r.index.year).prod().sub(1).mul(100).round(1)
    return {"toplam_%": round(100 * (eq.iloc[-1] - 1), 1),
            "yillik_%": round(100 * (eq.iloc[-1] ** (1 / yil) - 1), 1) if yil > 0 else np.nan,
            "max_dusus_%": round(100 * (eq / eq.cummax() - 1).min(), 1),
            "ilk_gun": r.index[0].date(), "son_gun": r.index[-1].date(), "yil_yil": dict(yy)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Yedi Gösterge Botu vs MAORT60 (İdeal verisi)")
    ap.add_argument("--veri", default=str(TM / "data" / "ideal"), help="İdeal CSV klasörü")
    ap.add_argument("--cikti", default=str(ROOT / "results" / "ideal"), help="Sonuç klasörü")
    ap.add_argument("--baslangic", default=MAORT60_BAS)
    ap.add_argument("--bolme", default="2023-01-01", help="IS / OOS ayrım tarihi")
    ap.add_argument("--izgara", action="store_true", help="108 ayarlık ızgarayı da çalıştır")
    ap.add_argument("--is-parcacigi", type=int, default=None, help="Paralel işlem sayısı")
    a = ap.parse_args()

    klasor, cikti = Path(a.veri), Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    semboller = sorted({f.stem.rsplit("_", 1)[0] for f in klasor.glob("*_*.csv")})
    if not semboller:
        raise SystemExit(f"{klasor} içinde SEMBOL_PERIYOT.csv yok. Önce İdeal'den aktarın "
                         f"(trend_master_60/ideal/VeriAktar_BIST30.cs).")

    ayarlar = [KITAP] + ([x for x in izgara() if x != KITAP] if a.izgara else [])
    print(f"{len(semboller)} hisse x {len(PERIYOTLAR)} periyot x {len(ayarlar)} ayar, "
          f"pencereler tam / IS / OOS")
    isler = [(str(klasor), s, a.baslangic, a.bolme, ayarlar) for s in semboller]
    with ProcessPoolExecutor(max_workers=a.is_parcacigi) as ex:
        sonuclar = list(ex.map(hisse_isle, isler))
    sonuc = pd.DataFrame([r for rs, _ in sonuclar for r in rs])
    gunluk = {s: g for s, (_, g) in zip(semboller, sonuclar)}
    sonuc.round(3).to_csv(cikti / "kiyas_hisse_sonuclari.csv", index=False)

    # --- 1) Portföy ölçüsü ---
    pg = portfoy_getirisi(gunluk, semboller)
    bolme_yil = pd.Timestamp(a.bolme).year
    pencere_tarih = {"tam": (a.baslangic, None), "IS": (a.baslangic, a.bolme), "OOS": (a.bolme, None)}
    ref = {"tam": MAORT60_TOPLAM,
           "IS": maort60_pencere(pd.Timestamp(a.baslangic).year, bolme_yil - 1),
           "OOS": maort60_pencere(bolme_yil, max(MAORT60_YILLIK))}
    satir = []
    for (p, ayar), r in pg.items():
        for pen, (b, s) in pencere_tarih.items():
            o = portfoy_ozet(r, b, s)
            if o:
                satir.append({"periyot": p, "ayar": ayar, "pencere": pen, **o,
                              "MAORT60_%": round(ref[pen], 1),
                              "maort60_ulasti": o["toplam_%"] >= ref[pen]})
    port = pd.DataFrame(satir).sort_values(["pencere", "periyot", "toplam_%"], ascending=[True, True, False])
    port.to_csv(cikti / "kiyas_portfoy.csv", index=False)
    pd.DataFrame({f"Bot7-{p} {ayar}": r for (p, ayar), r in pg.items()}).to_csv(
        cikti / "kiyas_portfoy_gunluk.csv")

    # --- 2) Hisse başına bağımsız (eski ölçü) ---
    g = sonuc.groupby(["pencere", "periyot", "ayar"])
    hisse_t = pd.DataFrame({"ortalama_getiri_%": g["getiri_%"].mean(), "medyan_getiri_%": g["getiri_%"].median(),
                            "medyan_max_dusus_%": g["max_dusus_%"].median(),
                            "medyan_kazanma_%": g["kazanma_%"].median(),
                            "medyan_kar_faktoru": g["kar_faktoru"].median(),
                            "ortalama_islem": g["islem"].mean(), "al_tut_ortalama_%": g["al_tut_%"].mean(),
                            "hisse": g["sembol"].count()}).round(2)
    hisse_t.to_csv(cikti / "kiyas_hisse_ozeti.csv")

    # --- Karar ---
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.max_colwidth", 120)
    ilk, son = sonuc["ilk_bar"].min(), sonuc["son_bar"].max()
    print(f"\n=== VERİ: {len(semboller)} hisse, {ilk:%Y-%m-%d} -> {son:%Y-%m-%d}; komisyon %0,02/yön; "
          f"sadece long; faiz 0 ===")
    gec = sonuc[sonuc["pencere"] == "tam"].groupby("sembol")["ilk_bar"].min()
    gec = gec.dt.tz_localize(None) if gec.dt.tz is not None else gec
    gec = gec[gec > pd.Timestamp(a.baslangic) + pd.Timedelta(days=31)]
    if len(gec):
        print("Not: verisi geç başlayan hisseler:", ", ".join(f"{s} ({t:%Y-%m})" for s, t in gec.items()))
    print(f"\nREFERANS MAORT60 (İdeal motoru): tam +%{MAORT60_TOPLAM:,.1f} (dd {MAORT60_DUSUS}), "
          f"IS +%{ref['IS']:,.1f}, OOS +%{ref['OOS']:,.1f}")

    kitap = port[port["ayar"] == "kitap"]
    print("\n=== 1) KİTAP AYARI (görseldeki değerler), PORTFÖY ===")
    print(kitap.drop(columns=["ayar"]).to_string(index=False))
    if a.izgara:
        print("\n=== 2) IZGARA: IS'de seçilen ayar, OOS'ta dürüst test ===")
        for p in PERIYOTLAR:
            is_t = port[(port["pencere"] == "IS") & (port["periyot"] == p)]
            if is_t.empty:
                continue
            en_iyi = is_t.iloc[0]["ayar"]                    # IS'de en yüksek toplam getiri
            sec = port[(port["periyot"] == p) & (port["ayar"] == en_iyi)]
            print(f"\n-- {p} dk, IS'de seçilen: {en_iyi}")
            print(sec.drop(columns=["ayar"]).to_string(index=False))
            tam = port[(port["pencere"] == "tam") & (port["periyot"] == p)]
            print(f"   {p} dk: {len(tam)} ayarın {int(tam['maort60_ulasti'].sum())} tanesi tam dönemde "
                  f"MAORT60'a ulaştı (tam dönem seçimi geçmişe uydurmadır, sadece bilgi). "
                  f"En iyisi +%{tam['toplam_%'].max():,.1f} ({tam.iloc[0]['ayar']})")
    print("\n=== 3) Hisse başına bağımsız 100.000 TL (eski ölçü), tam pencere ===")
    print(hisse_t.loc["tam"].loc[lambda t: t.index.get_level_values("ayar") == "kitap"].to_string())
    print(f"\nDosyalar: {cikti}")


if __name__ == "__main__":
    main()
