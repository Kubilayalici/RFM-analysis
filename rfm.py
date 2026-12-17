##############################
# RFM ile Müşteri Segmentasyonu
##############################
# 1. İş Problemi
# 2. Veriyi Anlama
# 3. Veri Hazırlama
# 4. RFM Metriklerinin Hesaplanması
# 5. RFM Skorlarının Hesaplanması
# 6. RFM Segmentlerinin Oluşturulması ve Analiz Edilmesi
# 7. Tüm Sürecin Fonksiyonlaştırılması

# 1. İş Problemi
# Bir e-ticaret şirketi müşterilerini segmentlere ayırıp bu segmentlere göre
# pazarlama stratejileri belirlemek istiyor.
#
# Veri seti: Online Retail II (UCI). İngiltere merkezli, hediyelik eşya satan
# bir online mağazanın 01/12/2009 - 09/12/2011 arasındaki satışları.
# Kullanılan sayfa: "Year 2009-2010"
#
# Değişkenler
# Invoice     : Fatura numarası. C ile başlıyorsa iptal edilen işlem.
# StockCode   : Ürün kodu
# Description : Ürün ismi
# Quantity    : Ürün adedi
# InvoiceDate : Fatura tarihi
# Price       : Ürün birim fiyatı (Sterlin)
# Customer ID : Eşsiz müşteri numarası
# Country     : Ülke

import argparse
import datetime as dt

import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)
pd.set_option("display.float_format", lambda x: "%.3f" % x)


SEG_MAP = {
    r"[1-2][1-2]": "hibernating",
    r"[1-2][3-4]": "at_risk",
    r"[1-2]5": "cant_loose",
    r"3[1-2]": "about_to_sleep",
    r"33": "need_attention",
    r"[3-4][4-5]": "loyal_customers",
    r"41": "promising",
    r"51": "new_customers",
    r"[4-5][2-3]": "potential_loyalists",
    r"5[4-5]": "champions",
}


def load_data(path, sheet_name="Year 2009-2010"):
    if str(path).endswith(".csv"):
        return pd.read_csv(path)
    return pd.read_excel(path, sheet_name=sheet_name)


#############################
# 3. Veri Hazırlama
#############################

def prepare_data(dataframe):
    df = dataframe.dropna(subset=["Customer ID"]).copy()
    # İade/iptal faturaları çıkarıyoruz
    df = df[~df["Invoice"].astype(str).str.contains("C", na=False)]
    df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["TotalPrice"] = df["Quantity"] * df["Price"]
    return df


#################################################
# 4. RFM Metriklerinin Hesaplanması
#################################################
# Recency  : Müşterinin son alışverişinden analiz gününe kadar geçen gün
# Frequency: Müşterinin toplam alışveriş (fatura) sayısı
# Monetary : Müşterinin bıraktığı toplam tutar

def calculate_rfm_metrics(df, analysis_date=None):
    # Analiz tarihi verilmezse son fatura tarihinden 2 gün sonrası alınır
    if analysis_date is None:
        analysis_date = df["InvoiceDate"].max() + dt.timedelta(days=2)

    rfm = df.groupby("Customer ID").agg({
        "InvoiceDate": lambda date: (analysis_date - date.max()).days,
        "Invoice": lambda num: num.nunique(),
        "TotalPrice": lambda total: total.sum(),
    })
    rfm.columns = ["recency", "frequency", "monetary"]
    rfm = rfm[rfm["monetary"] > 0]
    return rfm


######################################
# 5. RFM Skorlarının Hesaplanması
######################################

def calculate_rfm_scores(rfm):
    rfm = rfm.copy()
    # Recency küçüldükçe müşteri daha "sıcak", bu yüzden etiketler ters
    rfm["recency_score"] = pd.qcut(rfm["recency"], 5, labels=[5, 4, 3, 2, 1])
    # Frequency'de çok fazla tekrar eden değer olduğu için rank ile bölüyoruz
    rfm["frequency_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
    rfm["monetary_score"] = pd.qcut(rfm["monetary"], 5, labels=[1, 2, 3, 4, 5])

    # Segmentler R ve F skoruna göre belirleniyor (M skoru raporda bilgi olarak duruyor)
    rfm["RFM_SCORE"] = rfm["recency_score"].astype(str) + rfm["frequency_score"].astype(str)
    return rfm


#####################################
# 6. RFM Segmentlerinin Oluşturulması
#####################################

def assign_segments(rfm):
    rfm = rfm.copy()
    rfm["segment"] = rfm["RFM_SCORE"].replace(SEG_MAP, regex=True)
    return rfm


def segment_summary(rfm):
    summary = rfm.groupby("segment").agg(
        customers=("recency", "count"),
        recency_mean=("recency", "mean"),
        frequency_mean=("frequency", "mean"),
        monetary_mean=("monetary", "mean"),
    )
    summary["customer_share_%"] = summary["customers"] / summary["customers"].sum() * 100
    return summary.sort_values("customers", ascending=False)


################################
# 7. Tüm Sürecin Fonksiyonlaştırılması
################################

def create_rfm(dataframe, analysis_date=None, csv=False):
    df = prepare_data(dataframe)
    rfm = calculate_rfm_metrics(df, analysis_date)
    rfm = calculate_rfm_scores(rfm)
    rfm = assign_segments(rfm)
    rfm.index = rfm.index.astype(int)

    if csv:
        rfm.to_csv("rfm.csv")
    return rfm


def main():
    parser = argparse.ArgumentParser(description="Online Retail II verisi ile RFM segmentasyonu")
    parser.add_argument("--data", required=True, help="online_retail_II.xlsx (veya aynı kolonlara sahip csv) yolu")
    parser.add_argument("--sheet", default="Year 2009-2010", help="Excel sayfa adı")
    parser.add_argument("--date", default=None, help="Analiz tarihi (YYYY-MM-DD). Boş bırakılırsa son tarih + 2 gün")
    parser.add_argument("--segment", default="need_attention",
                        help="Müşteri listesi ayrıca csv'ye yazılacak segment")
    args = parser.parse_args()

    df_ = load_data(args.data, args.sheet)
    analysis_date = pd.to_datetime(args.date) if args.date else None

    rfm = create_rfm(df_, analysis_date=analysis_date, csv=True)
    print(segment_summary(rfm))

    # Pazarlama ekibine gönderilecek müşteri listesi
    ids = pd.DataFrame({"customer_id": rfm[rfm["segment"] == args.segment].index})
    ids.to_csv(f"{args.segment}_customers.csv", index=False)
    print(f"\n{args.segment}: {len(ids)} müşteri -> {args.segment}_customers.csv")


if __name__ == "__main__":
    main()
