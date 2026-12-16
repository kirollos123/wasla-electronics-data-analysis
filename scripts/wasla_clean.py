"""Wasla Electronics - Phase 1 cleaning pipeline (pandas mirror of the Power Query steps).

Reads the ORIGINAL package files (never modifies them), appends online + offline,
cleans every known problem from the Data Dictionary, adds the calculated columns,
and writes clean CSVs to ../data_clean. Every step is logged with row counts.

Run:  python wasla_clean.py
"""
import glob
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PKG = os.path.join(ROOT, "Wasla_Final_Project_Package", "4_Data", "Wasla_Data_Team00")
CSV = os.path.join(PKG, "1_Database_Online", "CSV_copy_for_Python")
XL = os.path.join(PKG, "2_Excel_Branches_Offline")
OUT = os.path.join(HERE, "..", "data_clean")

LOG = []


def log(table, step, problem, fix, before, after):
    LOG.append(dict(Step=len(LOG) + 1, Table=table, Action=step, Problem=problem, Fix=fix,
                    RowsBefore=before, RowsAfter=after))


def clean_text(s):
    return s.astype("string").str.strip()


def title_case(s):
    return clean_text(s).str.title()


def parse_discount(v):
    """0.1 -> 0.10 ; '10%' -> 0.10 ; '6% promo' -> 0.06 ; blank -> 0."""
    s = str(v).strip()
    if s in ("", "nan", "None", "<NA>"):
        return 0.0
    m = re.search(r"\d+(\.\d+)?", s)
    if not m:
        return 0.0
    x = float(m.group())
    return round(x / 100 if ("%" in s or x > 1) else x, 4)


def load():
    on = {t: pd.read_csv(os.path.join(CSV, f"{t}.csv"), dtype=str, keep_default_na=False)
          for t in ["Orders", "OrderItems", "Returns", "Customers", "Products", "Stores"]}
    files = sorted(glob.glob(os.path.join(XL, "*.xlsx")))
    off = {}
    for t in ["Orders", "OrderItems", "Returns"]:
        parts = []
        for f in files:
            df = pd.read_excel(f, sheet_name=t, dtype=str, keep_default_na=False)
            df["SourceFile"] = os.path.basename(f)
            parts.append(df)
        off[t] = pd.concat(parts, ignore_index=True)
    return on, off


def run():
    on, off = load()

    # ---- 1. Types + SourceSystem + append --------------------------------------------
    for t in ["Orders", "OrderItems", "Returns"]:
        on[t]["SourceFile"] = "WaslaDB"
    O = pd.concat([on["Orders"].assign(SourceSystem="Online"),
                   off["Orders"].assign(SourceSystem="Offline")], ignore_index=True)
    I = pd.concat([on["OrderItems"].assign(SourceSystem="Online"),
                   off["OrderItems"].assign(SourceSystem="Offline")], ignore_index=True)
    R = pd.concat([on["Returns"].assign(SourceSystem="Online"),
                   off["Returns"].assign(SourceSystem="Offline")], ignore_index=True)
    log("Orders", "Append", "Online (13,478) and Offline (14,484) stored separately",
        "Add SourceSystem, then append", f"{len(on['Orders'])}+{len(off['Orders'])}", len(O))
    log("OrderItems", "Append", "Two sources", "Add SourceSystem, then append",
        f"{len(on['OrderItems'])}+{len(off['OrderItems'])}", len(I))
    log("Returns", "Append", "Two sources", "Add SourceSystem, then append",
        f"{len(on['Returns'])}+{len(off['Returns'])}", len(R))

    O["OrderDate"] = pd.to_datetime(O["OrderDate"].str[:10])
    O["ShippingCost"] = pd.to_numeric(O["ShippingCost"]).astype(int)
    for c in ["Quantity", "UnitPrice"]:
        I[c] = pd.to_numeric(I[c]).astype(int)
    R["Quantity"] = pd.to_numeric(R["Quantity"]).astype(int)
    R["HandlingCost"] = pd.to_numeric(R["HandlingCost"]).astype(int)
    R["ReturnDate"] = pd.to_datetime(R["ReturnDate"].str[:10])
    log("All", "Set data types", "CSV and Excel give dates and numbers as text",
        "Date, whole number and decimal types set on every column", len(O), len(O))

    # ---- 2. Discount text -> decimal ---------------------------------------------------
    n_text = I["Discount"].astype(str).str.contains("%").sum()
    I["Discount"] = I["Discount"].map(parse_discount).astype(float)
    log("OrderItems", "Fix Discount", f"{n_text} values typed as text ('10%', '6% promo')",
        "Remove % and extra text, divide by 100, type decimal", len(I), len(I))

    # ---- 3. Text cleaning ----------------------------------------------------------------
    n = (O["Status"] != O["Status"].str.strip().str.title()).sum()
    O["Status"] = title_case(O["Status"]).replace({"Canceled": "Cancelled"})
    log("Orders", "Clean Status", f"{n} rows in wrong case / trailing space, plus 'Canceled'",
        "Trim, Capitalize Each Word, Canceled -> Cancelled", len(O), len(O))

    O["DeliveryCity"] = title_case(O["DeliveryCity"]).replace({"Alex": "Alexandria", "": pd.NA})
    log("Orders", "Clean DeliveryCity", "Mixed case, spaces, 'Alex'",
        "Trim, Capitalize Each Word, Alex -> Alexandria; blank for store orders", len(O), len(O))

    n = (O["Payment"].str.strip() == "Installment").sum()
    O["Payment"] = clean_text(O["Payment"]).replace({"Installment": "Installments"})
    log("Orders", "Clean Payment", f"{n} rows say 'Installment'", "Installment -> Installments", len(O), len(O))

    O["CouponCode"] = clean_text(O["CouponCode"]).replace({"": pd.NA})
    O["StoreName"] = clean_text(O["StoreName"]).replace({"": pd.NA})
    O["Channel"] = clean_text(O["Channel"])

    R["Reason"] = clean_text(R["Reason"]).str.capitalize()
    log("Returns", "Clean Reason", "Same reason in different case / spaces",
        "Trim, Sentence case", len(R), len(R))

    # ---- 4. Duplicates (after append) ---------------------------------------------------
    b = len(I)
    I = I.drop_duplicates(subset=["OrderID", "ProductID", "Quantity", "UnitPrice", "Discount"])
    log("OrderItems", "Remove duplicates", f"{b - len(I)} lines appear twice",
        "Remove Duplicates on all columns, after the append", b, len(I))

    # ---- 5. Test orders / customers ------------------------------------------------------
    b = len(O)
    test_orders = O["OrderID"].str.contains("-T", regex=False)
    O = O[~test_orders].copy()
    log("Orders", "Remove TEST orders", f"{test_orders.sum()} orders contain '-T'", "Filter out", b, len(O))
    b = len(I)
    I = I[I["OrderID"].isin(O["OrderID"])].copy()
    log("OrderItems", "Remove TEST lines", f"{b - len(I)} lines belong to TEST orders",
        "Keep only lines whose OrderID is in clean Orders", b, len(I))
    b = len(R)
    R = R[R["OrderID"].isin(O["OrderID"])].copy()
    log("Returns", "Check returns", "Returns that point to a TEST order", "Keep matched rows", b, len(R))

    C = on["Customers"].copy()
    b = len(C)
    C = C[~(C["CustomerID"].str.startswith("C9") | (C["Name"].str.strip().str.upper() == "TEST"))].copy()
    log("Customers", "Remove TEST customers", f"{b - len(C)} test accounts (C9..., Name TEST)",
        "Filter out", b, len(C))
    C["City"] = title_case(C["City"]).replace({"Alex": "Alexandria"})
    n = (clean_text(C["SignUpSource"]) == "").sum()
    C["SignUpSource"] = clean_text(C["SignUpSource"]).replace({"": "Unknown"})
    C["SignUpDate"] = pd.to_datetime(C["SignUpDate"])
    log("Customers", "Clean City + SignUpSource", f"City spelling; {n} empty SignUpSource",
        "Trim, Capitalize, Alex -> Alexandria; empty -> Unknown", len(C), len(C))

    P = on["Products"].copy()
    P["Category"] = clean_text(P["Category"]).str.replace("&", "and", regex=False).str.replace(r"\s+", " ", regex=True)
    P["Brand"] = clean_text(P["Brand"]).replace({"Aple": "Apple", "Samsong": "Samsung", "Xiomi": "Xiaomi"})
    P["Month"] = pd.to_datetime(P["Month"])
    P["CostPrice"] = pd.to_numeric(P["CostPrice"]).astype(int)
    P["ProductKey"] = P["ProductID"] + "|" + P["Month"].dt.strftime("%Y-%m")
    log("Products", "Clean Category + Brand", "Spaces, '&' for 'and'; Aple/Samsong/Xiomi",
        "Trim, & -> and; fix brand typos; add ProductKey", len(P), len(P))

    S = on["Stores"].copy()
    S["OpenDate"] = pd.to_datetime(S["OpenDate"])

    # ---- 6. Calculated columns -----------------------------------------------------------
    I = I.merge(O[["OrderID", "OrderDate"]], on="OrderID", how="left")
    I["ProductKey"] = I["ProductID"] + "|" + I["OrderDate"].dt.strftime("%Y-%m")
    I = I.merge(P[["ProductKey", "CostPrice"]], on="ProductKey", how="left")
    assert I["CostPrice"].notna().all(), "every line must find its monthly cost"
    I["LineNet"] = (I["Quantity"] * I["UnitPrice"] * (1 - I["Discount"])).round(2)
    I["LineCost"] = I["Quantity"] * I["CostPrice"]
    keys = set(zip(R["OrderID"], R["ProductID"]))
    I["IsReturned"] = [int((a, b) in keys) for a, b in zip(I["OrderID"], I["ProductID"])]
    I = I.drop(columns=["OrderDate", "CostPrice"])
    log("OrderItems", "Add columns", "Need line revenue, cost and return flag",
        "ProductKey, LineNet, LineCost (join on ProductKey), IsReturned (merge on OrderID+ProductID)",
        len(I), len(I))

    # ---- 7. Gate check -------------------------------------------------------------------
    assert (len(O), len(I), len(R)) == (27917, 43980, 3161), (len(O), len(I), len(R))

    os.makedirs(OUT, exist_ok=True)
    O.drop(columns=["SourceFile"]).to_csv(os.path.join(OUT, "Orders_All.csv"), index=False, date_format="%Y-%m-%d")
    I.drop(columns=["SourceFile"]).to_csv(os.path.join(OUT, "OrderItems_All.csv"), index=False)
    R.drop(columns=["SourceFile"]).to_csv(os.path.join(OUT, "Returns_All.csv"), index=False, date_format="%Y-%m-%d")
    C.to_csv(os.path.join(OUT, "Customers.csv"), index=False, date_format="%Y-%m-%d")
    P.to_csv(os.path.join(OUT, "Products.csv"), index=False, date_format="%Y-%m-%d")
    S.to_csv(os.path.join(OUT, "Stores.csv"), index=False, date_format="%Y-%m-%d")
    pd.DataFrame(LOG).to_csv(os.path.join(OUT, "Cleaning_Log.csv"), index=False)
    return O, I, R, C, P, S


if __name__ == "__main__":
    O, I, R, C, P, S = run()
    print(pd.DataFrame(LOG).to_string(index=False))
    for name, s in [("Status", O.Status), ("DeliveryCity", O.DeliveryCity), ("Payment", O.Payment),
                    ("Reason", R.Reason), ("Category", P.Category), ("Brand", P.Brand),
                    ("City", C.City), ("SignUpSource", C.SignUpSource), ("Coupon", O.CouponCode)]:
        print(name, s.value_counts(dropna=False).to_dict())
