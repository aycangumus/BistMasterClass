// =====================================================================
//  BIST 30 VERİ AKTARIMI: İdeal -> CSV
//
//  Ne yapar? BIST 30 hisselerinin 30/60/90/120/180/240 dakikalık bar
//  verisini İdeal'den okur ve her hisse-periyot için bir CSV dosyası yazar:
//      C:\iDeal\Aktarim\THYAO_30.csv, THYAO_60.csv, ...
//  CSV formatı (Python'daki trend_master.py doğrudan okur):
//      time,open,high,low,close,lot,hacim
//      2020-01-02 10:00,15.08,15.12,15.01,15.10,1250000,18850000
//  lot = işlem gören hisse adedi, hacim = TL hacim. m_aort / w_aort (aylık /
//  haftalık ağırlıklı ortalama) hesabı için gerekir: AORT = toplam TL / toplam lot.
//
//  Kullanım:
//    1) İdeal > Sistem Editörü > Yeni Sistem: bu kodu yapıştırın.
//    2) Herhangi bir grafiğe (örn. THYAO, 30 dk) sistemi bir kez ekleyin.
//       Sistem hesaplanırken dosyalar yazılır (30 hisse x 6 periyot, biraz sürebilir).
//    3) C:\iDeal\Aktarim\_aktarim_log.txt dosyasına bakın: her hisse-periyot
//       için bar sayısı ve ilk/son tarih yazar. "VERI YOK" ya da "HATA" olan
//       periyotlar (örn. İdeal 90/180 dk desteklemiyorsa) sorun değildir:
//       Python bunları 30 dk veriden üretir. En azından *_30.csv dosyaları gerekli.
//    4) Klasördeki CSV'leri depoda trend_master_60/data/ideal/ altına koyun.
//    5) Sistemi grafikten kaldırın (her hesaplamada dosyaları yeniden yazar).
//
//  NOT: Bu kod burada İdeal'de derlenemedi. Sembol öneki (IMKBH'), periyot
//  kodları ve Sistem.GrafikVerileriniOku / Sistem.GrafikFiyatOku isimleri
//  sürümünüzde farklıysa ilgili satırları uyarlayın. Hata mesajları log'a yazılır.
//  "Lot" ya da "Hacim" alanı okunamazsa o sütun boş yazılır, log'da "YOK" görünür.
//  İkisinden biri yeterli; ikisi de varsa AORT tam olarak (TL / lot) hesaplanır.
// =====================================================================

string Klasor = "C:\\iDeal\\Aktarim\\";
DateTime IlkTarih = new DateTime(2018, 10, 1);   // 01.04.2019 başlangıcı için ~6 ay ısınma payı (yedi_gosterge kıyası)

string[] Semboller = { "AEFES", "AKBNK", "ASELS", "ASTOR", "BIMAS", "EKGYO", "ENKAI", "EREGL",
                       "FROTO", "GARAN", "GUBRF", "ISCTR", "KCHOL", "KRDMD", "MGROS", "PETKM",
                       "PGSUS", "SAHOL", "SASA", "SISE", "TAVHL", "TCELL", "THYAO", "TOASO",
                       "TRALT", "TRMET", "TTKOM", "TUPRS", "VAKBN", "YKBNK" };
string[] Periyotlar = { "30", "60", "90", "120", "180", "240" };

var Inv = System.Globalization.CultureInfo.InvariantCulture;   // ondalık ayırıcı nokta olsun
System.IO.Directory.CreateDirectory(Klasor);
var Log = new System.Text.StringBuilder();
Log.AppendLine("sembol;periyot;durum;bar_sayisi;ilk_bar;son_bar;lot;hacim");

foreach (string Sembol in Semboller)
{
    foreach (string Periyot in Periyotlar)
    {
        try
        {
            var V = Sistem.GrafikVerileriniOku("IMKBH'" + Sembol, Periyot);
            if (V == null || V.Count == 0)
            {
                Log.AppendLine(Sembol + ";" + Periyot + ";VERI YOK;0;;");
                continue;
            }
            var O = Sistem.GrafikFiyatOku(V, "Acilis");
            var H = Sistem.GrafikFiyatOku(V, "Yuksek");
            var L = Sistem.GrafikFiyatOku(V, "Dusuk");
            var C = Sistem.GrafikFiyatOku(V, "Kapanis");
            List<float> Lot = null, Hac = null;                 // okunamazsa boş kalır
            try { Lot = Sistem.GrafikFiyatOku(V, "Lot"); } catch { }
            try { Hac = Sistem.GrafikFiyatOku(V, "Hacim"); } catch { }

            var Sb = new System.Text.StringBuilder();
            Sb.AppendLine("time,open,high,low,close,lot,hacim");
            int Yazilan = 0;
            DateTime Ilk = DateTime.MinValue;
            for (int i = 0; i < V.Count; i++)
            {
                if (V[i].Date < IlkTarih) continue;
                if (Yazilan == 0) Ilk = V[i].Date;
                Sb.AppendLine(V[i].Date.ToString("yyyy-MM-dd HH:mm", Inv) + "," +
                              O[i].ToString(Inv) + "," + H[i].ToString(Inv) + "," +
                              L[i].ToString(Inv) + "," + C[i].ToString(Inv) + "," +
                              (Lot != null ? Lot[i].ToString(Inv) : "") + "," +
                              (Hac != null ? Hac[i].ToString(Inv) : ""));
                Yazilan++;
            }
            System.IO.File.WriteAllText(Klasor + Sembol + "_" + Periyot + ".csv", Sb.ToString());
            Log.AppendLine(Sembol + ";" + Periyot + ";OK;" + Yazilan + ";" +
                           Ilk.ToString("yyyy-MM-dd HH:mm", Inv) + ";" +
                           V[V.Count - 1].Date.ToString("yyyy-MM-dd HH:mm", Inv) + ";" +
                           (Lot != null ? "OK" : "YOK") + ";" + (Hac != null ? "OK" : "YOK"));
        }
        catch (Exception Ex)
        {
            Log.AppendLine(Sembol + ";" + Periyot + ";HATA;0;;" + Ex.Message);
        }
    }
}
System.IO.File.WriteAllText(Klasor + "_aktarim_log.txt", Log.ToString());
