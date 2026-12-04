"""Online Retail II - cleaning + analysis pipeline. Reads the UCI CSV export, writes data/summary.json.
Source: UCI Machine Learning Repository, Online Retail II (id 502), CC BY 4.0.
https://archive.ics.uci.edu/dataset/502/online+retail+ii"""
import json, sys
import pandas as pd, numpy as np

SRC = sys.argv[1] if len(sys.argv) > 1 else "online_retail_II.csv"
NON_PRODUCT = {"POST","D","M","BANK CHARGES","PADS","DOT","CRUK","S","B","AMAZONFEE","ADJUST","ADJUST2","TEST001","TEST002","SAMPLES","GIFT"}

def load(path):
    df = pd.read_csv(path, dtype={"Invoice": str, "StockCode": str})
    df.columns = ["invoice","stock","desc","qty","date","price","cust","country"]
    df["date"] = pd.to_datetime(df["date"])
    return df

def clean(df):
    log = {"raw_rows": int(len(df))}
    df = df.copy()
    df["stock_u"] = df["stock"].str.upper().str.strip()
    nonprod = df["stock_u"].isin(NON_PRODUCT) | df["stock_u"].str.startswith("GIFT_0001")
    log["non_product_rows"] = int(nonprod.sum()); df = df[~nonprod]
    bad_price = df["price"] <= 0
    log["zero_or_negative_price_rows"] = int(bad_price.sum()); df = df[~bad_price]
    df["is_cancel"] = df["invoice"].str.startswith("C")
    dup = df.duplicated(["invoice","stock","qty","date","price","cust"], keep="first")
    log["exact_duplicate_rows"] = int(dup.sum()); df = df[~dup]
    df["value"] = df["qty"] * df["price"]
    df["month"] = df["date"].dt.strftime("%Y-%m")
    log["clean_rows"] = int(len(df))
    return df, log

def analyse(df, log):
    sales = df[~df.is_cancel & (df.qty > 0)]
    rets = df[df.is_cancel]
    out = {"cleaning": log}
    gross = float(sales.value.sum()); ret = float(-rets.value.sum())
    out["kpis"] = {"gross_revenue": round(gross,2), "returns_value": round(ret,2), "net_revenue": round(gross-ret,2),
        "orders": int(sales.invoice.nunique()), "cancel_invoices": int(rets.invoice.nunique()),
        "customers": int(sales.cust.dropna().nunique()), "units": int(sales.qty.sum()),
        "aov": round(gross / sales.invoice.nunique(),2), "products": int(sales.stock_u.nunique()),
        "countries": int(sales.country.nunique()),
        "date_from": str(df.date.min().date()), "date_to": str(df.date.max().date()),
        "guest_revenue_share": round(float(sales[sales.cust.isna()].value.sum())/gross,4)}
    months = sorted(df.month.unique()); out["months"] = months
    def per_month(frame, col):
        return frame.groupby("month")[col].sum().reindex(months, fill_value=0)
    ms = sales.groupby("month").agg(revenue=("value","sum"), orders=("invoice","nunique"), customers=("cust","nunique"), units=("qty","sum")).reindex(months, fill_value=0)
    rm = (-rets.groupby("month").value.sum()).reindex(months, fill_value=0)
    out["monthly"] = [{"m": m, "revenue": round(float(ms.revenue[m]),2), "orders": int(ms.orders[m]), "customers": int(ms.customers[m]), "units": int(ms.units[m]), "returns": round(float(rm[m]),2)} for m in months]
    # per country monthly + totals
    countries = {}
    for c, g in sales.groupby("country"):
        m = g.groupby("month").agg(r=("value","sum"), o=("invoice","nunique"), u=("qty","sum"))
        m = m.reindex(months, fill_value=0)
        rc = rets[rets.country == c]
        rcm = (-rc.groupby("month").value.sum()).reindex(months, fill_value=0)
        top = g.groupby(["stock_u"]).agg(r=("value","sum"), u=("qty","sum")).sort_values("r", ascending=False).head(10)
        names = g.groupby("stock_u").desc.agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "")
        countries[c] = {"rev": round(float(g.value.sum()),2), "orders": int(g.invoice.nunique()), "customers": int(g.cust.nunique()), "units": int(g.qty.sum()),
            "returns": round(float(-rc.value.sum()),2),
            "mr": [round(float(x),2) for x in m.r], "mo": [int(x) for x in m.o], "mret": [round(float(x),2) for x in rcm],
            "top": [{"sku": s, "name": names[s], "rev": round(float(r.r),2), "units": int(r.u)} for s, r in top.iterrows()]}
    out["countries"] = countries
    top = sales.groupby("stock_u").agg(r=("value","sum"), u=("qty","sum"), o=("invoice","nunique")).sort_values("r", ascending=False).head(25)
    names = sales.groupby("stock_u").desc.agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "")
    out["top_products"] = [{"sku": s, "name": names[s], "rev": round(float(r.r),2), "units": int(r.u), "orders": int(r.o)} for s, r in top.iterrows()]
    # weekday x hour
    wh = sales.assign(wd=sales.date.dt.dayofweek, hr=sales.date.dt.hour).groupby(["wd","hr"]).value.sum()
    out["weekday_hour"] = [[round(float(wh.get((d,h),0)),2) for h in range(24)] for d in range(7)]
    # RFM
    k = sales.dropna(subset=["cust"]).copy(); k["cust"] = k.cust.astype(int)
    ref = df.date.max().normalize() + pd.Timedelta(days=1)
    inv = k.groupby(["cust","invoice"]).agg(d=("date","max"), v=("value","sum")).reset_index()
    r = inv.groupby("cust").agg(last=("d","max"), freq=("invoice","nunique"), mon=("v","sum"))
    r["rec"] = (ref - r["last"]).dt.days
    cty = k.groupby("cust").country.agg(lambda s: s.mode().iloc[0])
    r["R"] = pd.qcut(r.rec.rank(method="first", ascending=False), 5, labels=[1,2,3,4,5]).astype(int)
    r["F"] = pd.qcut(r.freq.rank(method="first"), 5, labels=[1,2,3,4,5]).astype(int)
    r["M"] = pd.qcut(r.mon.rank(method="first"), 5, labels=[1,2,3,4,5]).astype(int)
    def seg(x):
        if x.R >= 4 and x.F >= 4: return "Champions"
        if x.R >= 3 and x.F >= 3: return "Loyal"
        if x.R >= 4 and x.F <= 2: return "New / Promising"
        if x.R <= 2 and x.F >= 4: return "Can't lose"
        if x.R <= 2 and x.F >= 3: return "At risk"
        if x.R <= 2: return "Hibernating"
        return "Need attention"
    r["seg"] = r.apply(seg, axis=1)
    out["rfm_ref_date"] = str(ref.date())
    out["rfm_segments"] = {s: {"customers": int(len(g)), "revenue": round(float(g.mon.sum()),2), "avg_recency": round(float(g.rec.mean()),1), "avg_freq": round(float(g.freq.mean()),2)} for s, g in r.groupby("seg")}
    out["rfm"] = [[int(i), int(x.rec), int(x.freq), round(float(x.mon),2), int(x.R), int(x.F), int(x.M), x.seg, cty[i]] for i, x in r.iterrows()]
    # cohorts: first-purchase month vs months since
    k["first"] = k.groupby("cust").month.transform("min")
    ci = {m: i for i, m in enumerate(months)}
    k["age"] = k.month.map(ci) - k["first"].map(ci)
    coh = k.groupby(["first","age"]).cust.nunique().unstack(fill_value=0).reindex(months).fillna(0)
    out["cohort"] = {"cohorts": months, "matrix": [[int(coh.loc[m, a]) if a in coh.columns else 0 for a in range(len(months))] for m in months]}
    # repeat rate
    out["kpis"]["repeat_customer_rate"] = round(float((r.freq >= 2).mean()),4)
    out["kpis"]["top10pct_revenue_share"] = round(float(r.mon.sort_values(ascending=False).head(int(len(r)*0.1)).sum()/r.mon.sum()),4)
    return out

if __name__ == "__main__":
    df, log = clean(load(SRC))
    res = analyse(df, log)
    [json.dump(res, open(p,"w"), separators=(",",":")) for p in ("data/summary.json","docs/data/summary.json")]
    print(json.dumps({"cleaning": log, "kpis": res["kpis"], "segments": res["rfm_segments"]}, indent=1))
