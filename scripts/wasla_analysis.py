"""Wasla Electronics - every analysis question, computed from the clean data.

Same definitions in every tool:
  Period      Jan-Nov of each year (2025 vs 2026)
  Net revenue Quantity x UnitPrice x (1 - Discount), completed orders, line not returned
  Product cost Quantity x CostPrice (month of the order) for the same lines
  Profit      Net revenue - product cost - ShippingCost (all orders) - HandlingCost (returns)
  Returns and shipping are dated by the ORDER date.
Writes every result table to ../data_clean/analysis/*.csv and prints a summary.
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data_clean")
OUT = os.path.join(DATA, "analysis")
YEARS = [2025, 2026]


def load():
    O = pd.read_csv(os.path.join(DATA, "Orders_All.csv"), parse_dates=["OrderDate"])
    I = pd.read_csv(os.path.join(DATA, "OrderItems_All.csv"))
    R = pd.read_csv(os.path.join(DATA, "Returns_All.csv"), parse_dates=["ReturnDate"])
    C = pd.read_csv(os.path.join(DATA, "Customers.csv"), parse_dates=["SignUpDate"])
    P = pd.read_csv(os.path.join(DATA, "Products.csv"), parse_dates=["Month"])
    S = pd.read_csv(os.path.join(DATA, "Stores.csv"), parse_dates=["OpenDate"])
    O["Year"] = O.OrderDate.dt.year
    O["Mon"] = O.OrderDate.dt.month
    O["InPeriod"] = O.Mon <= 11
    O["HasCoupon"] = O.CouponCode.notna()
    O["City"] = O.DeliveryCity.fillna(O.StoreName.map(S.set_index("StoreName").City))
    cat = P.drop_duplicates("ProductID").set_index("ProductID")[["ProductName", "Category", "Brand"]]
    I = I.drop(columns=["SourceSystem"]).join(cat, on="ProductID")
    I = I.merge(O[["OrderID", "OrderDate", "Year", "Mon", "InPeriod", "Status", "Channel", "SourceSystem",
                   "StoreName", "City", "Payment", "HasCoupon", "CouponCode", "CustomerID"]], on="OrderID")
    I["Counts"] = (I.Status == "Completed") & (I.IsReturned == 0)
    I["Gross"] = I.Quantity * I.UnitPrice
    R = R.drop(columns=["SourceSystem"]).merge(O[["OrderID", "OrderDate", "Year", "InPeriod", "Channel", "SourceSystem", "StoreName", "City"]],
                on="OrderID")
    R = R.merge(I[["OrderID", "ProductID", "Category", "Quantity", "UnitPrice"]].rename(
        columns={"Quantity": "SoldQty"}), on=["OrderID", "ProductID"], how="left")
    return O, I, R, C, P, S


def pnl(I, O, R, by):
    """Profit and loss table grouped by `by` (list of columns present in all three)."""
    L = I[I.Counts & I.InPeriod]
    g = L.groupby(by).agg(NetRevenue=("LineNet", "sum"), ProductCost=("LineCost", "sum"))
    g["Shipping"] = O[O.InPeriod].groupby(by).ShippingCost.sum()
    g["Handling"] = R[R.InPeriod].groupby(by).HandlingCost.sum()
    g = g.fillna(0)
    g["GrossProfit"] = g.NetRevenue - g.ProductCost
    g["Profit"] = g.GrossProfit - g.Shipping - g.Handling
    g["GrossMargin"] = g.GrossProfit / g.NetRevenue
    g["ProfitMargin"] = g.Profit / g.NetRevenue
    return g


def main():
    os.makedirs(OUT, exist_ok=True)
    O, I, R, C, P, S = load()
    res, T = {}, {}

    # 1. Headline
    h = pnl(I, O, R, ["Year"]).loc[YEARS]
    T["headline"] = h
    T["headline_source"] = pnl(I, O, R, ["Year", "SourceSystem"])
    res["headline"] = h.round(4).to_dict("index")

    # 2. Channel
    ch = pnl(I, O, R, ["Year", "Channel"])
    ch["RevShare"] = ch.NetRevenue / ch.groupby(level=0).NetRevenue.transform("sum")
    T["channel"] = ch

    # 3. Category (gross margin)
    L = I[I.Counts & I.InPeriod]
    cg = L.groupby(["Year", "Category"]).agg(NetRevenue=("LineNet", "sum"), ProductCost=("LineCost", "sum"),
                                             Units=("Quantity", "sum"))
    cg["GrossMargin"] = 1 - cg.ProductCost / cg.NetRevenue
    cg["RevShare"] = cg.NetRevenue / cg.groupby(level=0).NetRevenue.transform("sum")
    T["category"] = cg

    # 3b. Mix vs rate on gross margin, segments = Channel x Category
    seg = L.groupby(["Year", "Channel", "Category"]).agg(Rev=("LineNet", "sum"), Cost=("LineCost", "sum"))
    seg["GM"] = 1 - seg.Cost / seg.Rev
    seg["Share"] = seg.Rev / seg.groupby(level=0).Rev.transform("sum")
    a, b = seg.loc[2025], seg.loc[2026]
    mix = ((b.Share - a.Share) * a.GM).sum()
    rate = (b.Share * (b.GM - a.GM)).sum()
    res["gm_bridge"] = dict(gm2025=float((a.Share * a.GM).sum()), gm2026=float((b.Share * b.GM).sum()),
                            mix_effect=float(mix), rate_effect=float(rate))
    T["gm_rate_by_segment"] = pd.DataFrame({"Share25": a.Share, "Share26": b.Share, "GM25": a.GM, "GM26": b.GM,
                                            "RateEffect": b.Share * (b.GM - a.GM),
                                            "MixEffect": (b.Share - a.Share) * a.GM})

    # 4. Price vs cost (fixed-basket index, Jan 2025 = 1)
    I["Ym"] = I.OrderDate.dt.to_period("M")
    pm = I.groupby(["ProductID", "Ym"]).UnitPrice.median().unstack().T.sort_index()
    pm = pm.ffill().bfill()
    cm = P.assign(Ym=P.Month.dt.to_period("M")).pivot(index="Ym", columns="ProductID", values="CostPrice").sort_index()
    w = I[I.Counts].groupby("ProductID").Quantity.sum()
    catmap = P.drop_duplicates("ProductID").set_index("ProductID").Category
    rows = []
    for name, ids in [("All products", w.index)] + [(c, w.index[catmap[w.index] == c]) for c in catmap.unique()]:
        ww = w[ids]
        price = (pm[ids] * ww).sum(axis=1)
        cost = (cm[ids] * ww).sum(axis=1)
        for ym in pm.index:
            rows.append(dict(Group=name, Month=str(ym), PriceIndex=price[ym] / price.iloc[0],
                             CostIndex=cost[ym] / cost.iloc[0], CostToPrice=cost[ym] / price[ym]))
    idx = pd.DataFrame(rows)
    T["price_cost_index"] = idx
    # actual realised: cost as share of net revenue, by month
    mm = L.groupby([L.OrderDate.dt.to_period("M"), "Category"]).agg(Rev=("LineNet", "sum"), Cost=("LineCost", "sum"),
                                                                   GrossRev=("Gross", "sum"))
    mm["CostShareNet"] = mm.Cost / mm.Rev
    mm["DiscountRate"] = 1 - mm.Rev / mm.GrossRev
    T["cost_share_month_cat"] = mm
    # products whose shelf price changed at all
    chg = I.groupby("ProductID").UnitPrice.nunique()
    res["products_with_price_change"] = int((chg > 1).sum())

    # EGP lost from cost/price drift: 2026 rev x (cost share 2026 - cost share 2025), by category
    cs = cg.ProductCost / cg.NetRevenue
    drift = (cs.loc[2026] - cs.loc[2025]) * cg.NetRevenue.loc[2026]
    T["cost_drift_egp"] = drift.rename("EGP_lost").to_frame()

    # 5. Coupons and installments (order-level P&L)
    ol = L.groupby("OrderID").agg(Rev=("LineNet", "sum"), Cost=("LineCost", "sum"), Gross=("Gross", "sum"))
    OO = O[O.InPeriod].set_index("OrderID")
    OO = OO.join(ol).fillna({"Rev": 0, "Cost": 0, "Gross": 0})
    OO = OO.join(R[R.InPeriod].groupby("OrderID").HandlingCost.sum()).fillna({"HandlingCost": 0})
    OO["Profit"] = OO.Rev - OO.Cost - OO.ShippingCost - OO.HandlingCost
    OO["Discount"] = OO.Gross - OO.Rev

    def grp(df, by):
        g = df.groupby(by).agg(Orders=("Rev", "size"), Rev=("Rev", "sum"), Cost=("Cost", "sum"),
                               Ship=("ShippingCost", "sum"), Handling=("HandlingCost", "sum"),
                               Profit=("Profit", "sum"), DiscountEGP=("Discount", "sum"), GrossSales=("Gross", "sum"))
        g["Margin"] = g.Profit / g.Rev
        g["GrossMargin"] = 1 - g.Cost / g.Rev
        g["DiscountRate"] = g.DiscountEGP / g.GrossSales
        g["OrderShare"] = g.Orders / g.groupby(level=0).Orders.transform("sum")
        return g

    on = OO[OO.SourceSystem == "Online"]
    T["coupon_online"] = grp(on, ["Year", "HasCoupon"])
    T["coupon_code_online"] = grp(on.assign(Code=on.CouponCode.fillna("None")), ["Year", "Code"])
    T["payment_all"] = grp(OO, ["Year", "Payment"])
    T["payment_channel"] = grp(OO, ["Year", "SourceSystem", "Payment"])
    # discount size by payment/coupon on lines
    T["discount_lines"] = L.assign(DiscountBand=pd.cut(L.Discount, [-0.01, 0, 0.07, 0.12, 0.6],
                                                       labels=["0", "1-7%", "8-12%", "13%+"])).groupby(
        ["Year", "Payment", "HasCoupon"]).agg(Lines=("LineNet", "size"), AvgDiscount=("Discount", "mean"))

    # 6. Shipping
    T["ship_city"] = grp(on, ["Year", "City"]).assign(ShipPerOrder=lambda d: d.Ship / d.Orders,
                                                       ShipPctRev=lambda d: d.Ship / d.Rev)
    main_cat = I.sort_values("LineNet", ascending=False).drop_duplicates("OrderID").set_index("OrderID").Category
    on2 = on.join(main_cat.rename("MainCategory"))
    T["ship_category"] = grp(on2, ["Year", "MainCategory"]).assign(ShipPerOrder=lambda d: d.Ship / d.Orders,
                                                                    ShipPctRev=lambda d: d.Ship / d.Rev)
    on2["Area"] = np.where(on2.City.isin(["Cairo", "Giza"]), "Greater Cairo", "Outside Cairo")
    T["ship_area"] = grp(on2, ["Year", "Area"]).assign(ShipPerOrder=lambda d: d.Ship / d.Orders)

    # 7. Returns
    sold = I[(I.Status == "Completed") & I.InPeriod]
    rr = sold.groupby(["Year", "Category"]).agg(Lines=("OrderID", "size"), Returned=("IsReturned", "sum"))
    rr["ReturnRate"] = rr.Returned / rr.Lines
    T["return_category"] = rr
    rc = sold.groupby(["Year", "Channel"]).agg(Lines=("OrderID", "size"), Returned=("IsReturned", "sum"))
    rc["ReturnRate"] = rc.Returned / rc.Lines
    T["return_channel"] = rc
    rt = sold.groupby(["Year"]).agg(Lines=("OrderID", "size"), Returned=("IsReturned", "sum"))
    rt["ReturnRate"] = rt.Returned / rt.Lines
    T["return_total"] = rt
    rp = R[R.InPeriod].groupby(["Year", "Category", "Reason"]).agg(Returns=("HandlingCost", "size"),
                                                                    Handling=("HandlingCost", "sum"))
    rp["PerReturn"] = rp.Handling / rp.Returns
    T["return_reason"] = rp
    rx = R[R.InPeriod].groupby(["Year", "Category"]).agg(Returns=("HandlingCost", "size"),
                                                          Handling=("HandlingCost", "sum"))
    rx["PerReturn"] = rx.Handling / rx.Returns
    T["handling_category"] = rx
    # revenue lost to returns (lines that would have counted)
    T["returned_revenue"] = I[(I.Status == "Completed") & I.InPeriod & (I.IsReturned == 1)].groupby(
        ["Year", "Category"]).LineNet.sum().rename("ReturnedNetRevenue").to_frame()

    # 8. Customers (all channels, all dates up to 30 Nov 2026)
    done = O[O.Status == "Completed"]
    rev_c = I[I.Counts].groupby("CustomerID").LineNet.sum()
    any_c = O.groupby("CustomerID").size()
    f = done.groupby("CustomerID").size()
    last = done.groupby("CustomerID").OrderDate.max()
    today = pd.Timestamp("2026-12-01")
    rfm = pd.DataFrame({"Frequency": f, "LastOrder": last}).join(rev_c.rename("Monetary")).fillna({"Monetary": 0})
    rfm["Recency"] = (today - rfm.LastOrder).dt.days
    res["customers_any_order"] = int(len(any_c))
    res["customers_completed"] = int(len(rfm))
    res["repeat_rate"] = float((f >= 2).sum() / len(any_c))
    res["median_recency"] = float(rfm.Recency.median())
    res["champions"] = int(((rfm.Recency <= 90) & (rfm.Frequency >= 3)).sum())

    def segment(r):
        if r.Recency <= 90 and r.Frequency >= 3:
            return "Champions"
        if r.Recency <= 180 and r.Frequency >= 2:
            return "Loyal"
        if r.Recency <= 120 and r.Frequency == 1:
            return "New"
        if r.Recency <= 365:
            return "At risk"
        return "Lost"

    rfm["Segment"] = rfm.apply(segment, axis=1)
    rfm = rfm.join(C.set_index("CustomerID")[["City", "SignUpSource", "SignUpDate"]])
    inst = O[O.Payment == "Installments"].CustomerID.unique()
    coup = O[O.HasCoupon].CustomerID.unique()
    rfm["UsedInstallments"] = rfm.index.isin(inst)
    rfm["UsedCoupon"] = rfm.index.isin(coup)
    T["rfm"] = rfm
    sg = rfm.groupby("Segment").agg(Customers=("Frequency", "size"), Revenue=("Monetary", "sum"))
    sg["CustShare"] = sg.Customers / sg.Customers.sum()
    sg["RevShare"] = sg.Revenue / sg.Revenue.sum()
    T["segments"] = sg

    def rep(flag):
        base = pd.Series(any_c.index.isin(flag), index=any_c.index)
        out = {}
        for k, ids in [("Yes", any_c.index[base]), ("No", any_c.index[~base])]:
            out[k] = dict(Customers=len(ids), Repeat=float((f.reindex(ids).fillna(0) >= 2).mean()),
                          RevPerCustomer=float(rev_c.reindex(ids).fillna(0).mean()))
        return pd.DataFrame(out).T

    T["repeat_installments"] = rep(inst)
    T["repeat_coupon"] = rep(coup)
    src = C.set_index("CustomerID").SignUpSource.reindex(any_c.index)
    rs = pd.DataFrame({"src": src, "rep": (f.reindex(any_c.index).fillna(0) >= 2),
                       "rev": rev_c.reindex(any_c.index).fillna(0)}).groupby("src").agg(
        Customers=("rep", "size"), RepeatRate=("rep", "mean"), RevPerCustomer=("rev", "mean"))
    T["repeat_signup"] = rs
    # new sign-ups by source per period
    Cn = C[(C.SignUpDate.dt.year.isin(YEARS)) & (C.SignUpDate.dt.month <= 11)]
    T["signups"] = Cn.groupby([Cn.SignUpDate.dt.year, "SignUpSource"]).size().unstack(0)
    # first-order type: customers whose first completed order used a coupon / installments
    first = done.sort_values("OrderDate").drop_duplicates("CustomerID").set_index("CustomerID")
    first["FirstCoupon"] = first.HasCoupon
    ff = pd.DataFrame({"FirstCoupon": first.FirstCoupon, "FirstInst": first.Payment == "Installments",
                       "Repeat": f.reindex(first.index) >= 2, "Rev": rev_c.reindex(first.index).fillna(0),
                       "FirstYear": first.OrderDate.dt.year})
    T["first_order_coupon"] = ff.groupby("FirstCoupon").agg(Customers=("Repeat", "size"), RepeatRate=("Repeat", "mean"),
                                                            RevPerCustomer=("Rev", "mean"))
    T["first_order_inst"] = ff.groupby("FirstInst").agg(Customers=("Repeat", "size"), RepeatRate=("Repeat", "mean"),
                                                        RevPerCustomer=("Rev", "mean"))

    # 9. Stores
    st = pnl(I[I.SourceSystem == "Offline"], O[O.SourceSystem == "Offline"], R[R.SourceSystem == "Offline"],
             ["Year", "StoreName"])
    st = st.join(S.set_index("StoreName")[["City", "OpenDate"]], on="StoreName")
    st["Annualised"] = st.Profit * 12 / 11
    T["stores"] = st
    # store monthly revenue (to see ramp-up of New Cairo)
    T["store_month"] = L[L.SourceSystem == "Offline"].groupby([L.OrderDate.dt.to_period("M"), "StoreName"]).LineNet.sum().unstack()

    # 10. New store inputs: online by city
    oc = pnl(I[I.SourceSystem == "Online"], O[O.SourceSystem == "Online"], R[R.SourceSystem == "Online"],
             ["Year", "City"])
    T["online_city"] = oc
    ret_city = I[(I.Status == "Completed") & I.InPeriod & (I.SourceSystem == "Online")].groupby(["Year", "City"]).IsReturned.mean()
    T["online_city_returns"] = ret_city.rename("ReturnRate").to_frame()
    cust_city = C.groupby("City").size()
    T["customers_city"] = cust_city.rename("Customers").to_frame()

    # monthly trend
    mt = pnl(I.assign(M=I.OrderDate.dt.to_period("M")), O.assign(M=O.OrderDate.dt.to_period("M")),
             R.assign(M=R.OrderDate.dt.to_period("M")), ["M"])
    T["monthly"] = mt

    for k, v in T.items():
        v.to_csv(os.path.join(OUT, f"{k}.csv"))
    with open(os.path.join(OUT, "key_results.json"), "w") as fh:
        json.dump(res, fh, indent=2, default=float)
    return res, T


if __name__ == "__main__":
    pd.set_option("display.width", 220, "display.max_columns", 30, "display.float_format", lambda x: f"{x:,.4f}")
    res, T = main()
    print(json.dumps(res, indent=1, default=float))
    for k in ["headline_source", "channel", "category", "gm_rate_by_segment", "cost_drift_egp", "coupon_online",
              "coupon_code_online", "payment_all", "payment_channel", "discount_lines", "ship_city", "ship_area",
              "ship_category", "return_total", "return_channel", "return_category", "handling_category",
              "segments", "repeat_installments", "repeat_coupon", "repeat_signup", "signups", "first_order_coupon",
              "first_order_inst", "stores", "online_city", "online_city_returns", "customers_city"]:
        print(f"\n===== {k}\n", T[k])
    idx = T["price_cost_index"]
    print(idx[idx.Month.isin(["2025-01", "2025-06", "2025-11", "2026-01", "2026-06", "2026-11"])].to_string())
