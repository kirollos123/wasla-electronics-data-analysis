"""Build the Phase 1 workbook: clean data + one-page summary + analysis sheets (live formulas)."""
import glob
import os

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins

import wasla_analysis as W

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "01_Excel_PowerQuery", "Wasla_Phase1_Workbook.xlsx")

PRIMARY, ACCENT, INK, TINT, BG = "0B6B73", "F2B134", "12263A", "E4EEEE", "FBF6EC"
F = "Arial"
H_FILL = PatternFill("solid", fgColor=PRIMARY)
T_FILL = PatternFill("solid", fgColor=TINT)
A_FILL = PatternFill("solid", fgColor=ACCENT)
IN_FILL = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="C9D6D6")
BOX = Border(top=thin, bottom=thin, left=thin, right=thin)
EGP = '#,##0;(#,##0);"-"'
PCT = '0.0%;(0.0%);"-"'
PCT2 = '0.00%;(0.00%);"-"'


def font(**k):
    k.setdefault("name", F)
    k.setdefault("color", INK)
    return Font(**k)


def header(ws, row, values, col=1):
    for j, v in enumerate(values):
        c = ws.cell(row, col + j, v)
        c.font = font(bold=True, color="FFFFFF")
        c.fill = H_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BOX


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = font(bold=True, size=16, color=PRIMARY)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = font(size=10, color="5A6B7B", italic=True)
    ws.sheet_view.showGridLines = False


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def write_df(ws, df, start_row=1):
    header(ws, start_row, list(df.columns))
    for r in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and pd.isna(v)) else v for v in r])
    ws.freeze_panes = ws.cell(start_row + 1, 1)
    ws.auto_filter.ref = f"A{start_row}:{get_column_letter(df.shape[1])}{start_row + len(df)}"
    for i, c in enumerate(df.columns, 1):
        ws.column_dimensions[get_column_letter(i)].width = max(10, min(28, len(c) + 4))


def main():
    O, I, R, C, P, S = W.load()
    res, T = W.main()

    # ------------------------------------------------------------------ data frames as loaded by Power Query
    lines = I[["OrderID", "ProductID", "Quantity", "UnitPrice", "Discount", "ProductKey", "LineNet", "LineCost",
               "IsReturned", "SourceSystem", "Channel", "Status", "OrderDate", "Year", "Mon", "Category", "Payment",
               "HasCoupon", "City", "StoreName"]].rename(columns={"Mon": "MonthNo"}).copy()
    lines["HasCoupon"] = lines.HasCoupon.astype(int)
    lines["OrderDate"] = lines.OrderDate.dt.date
    orders = O[["OrderID", "CustomerID", "OrderDate", "Channel", "StoreName", "DeliveryCity", "Payment", "CouponCode",
                "Status", "ShippingCost", "SourceSystem", "Year", "Mon", "HasCoupon"]].rename(columns={"Mon": "MonthNo"}).copy()
    orders["HasCoupon"] = orders.HasCoupon.astype(int)
    orders["OrderDate"] = orders.OrderDate.dt.date
    rets = R[["OrderID", "ProductID", "Quantity", "ReturnDate", "Reason", "HandlingCost", "SourceSystem", "Channel",
              "Category", "StoreName", "City", "OrderDate"]].copy()
    rets["OrderYear"] = rets.OrderDate.dt.year
    rets["OrderMonthNo"] = rets.OrderDate.dt.month
    rets["ReturnDate"] = rets.ReturnDate.dt.date
    rets = rets.drop(columns=["OrderDate"])
    cust = C.copy()
    cust["SignUpDate"] = cust.SignUpDate.dt.date
    prod = P.copy()
    prod["Month"] = prod.Month.dt.date
    stores = S.copy()
    stores["OpenDate"] = stores.OpenDate.dt.date

    nL, nO, nR = len(lines) + 1, len(orders) + 1, len(rets) + 1

    def rng(sheet, df, colname, n):
        j = list(df.columns).index(colname) + 1
        L = get_column_letter(j)
        return f"{sheet}!${L}$2:${L}${n}"

    Lr = lambda c: rng("Lines", lines, c, nL)
    Or = lambda c: rng("Orders", orders, c, nO)
    Rr = lambda c: rng("Returns", rets, c, nR)

    wb = Workbook()

    # ------------------------------------------------------------------ Cover
    ws = wb.active
    ws.title = "Cover"
    ws.sheet_view.showGridLines = False
    for r in range(1, 40):
        for c in range(1, 12):
            ws.cell(r, c).fill = PatternFill("solid", fgColor=BG)
    ws["B4"] = "wasla"
    ws["B4"].font = Font(name="Poppins", bold=True, size=40, color=PRIMARY)
    ws["B6"] = "Wherever you shop, we're connected."
    ws["B6"].font = font(size=13, italic=True)
    ws["B9"] = "Phase 1 · Excel and Power Query"
    ws["B9"].font = font(bold=True, size=20, color=INK)
    ws["B11"] = "Sales are up 30.7%, profit is flat. This workbook builds the one clean dataset every later number depends on."
    ws["B11"].font = font(size=11)
    items = [("Summary", "One-page summary: headline numbers 2025 vs 2026, Online vs Offline, gate check"),
             ("Channel / Category / Payment_Coupons", "Where the margin goes (live SUMIFS formulas on the clean data)"),
             ("Delivery / Returns / Stores", "Operations and retail numbers"),
             ("Price_vs_Cost", "Supplier cost vs selling price, month by month"),
             ("New_Store", "New store decision model: change the yellow inputs"),
             ("Cleaning_Log / Assumptions", "Every cleaning step and every assumption"),
             ("PowerQuery_M", "The M code of every Power Query query"),
             ("Lines / Orders / Returns / Customers / Products / Stores", "Clean tables as loaded by Power Query")]
    ws["B14"] = "Contents"
    ws["B14"].font = font(bold=True, size=12, color=PRIMARY)
    for k, (a, b) in enumerate(items):
        ws.cell(15 + k, 2, a).font = font(bold=True)
        ws.cell(15 + k, 5, b).font = font()
    ws["B25"] = "Period: January to November, 2026 compared with 2025. Amounts in EGP."
    ws["B25"].font = font(size=10, color="5A6B7B")
    widths(ws, [3, 22, 10, 10, 60])

    # ------------------------------------------------------------------ Summary
    ws = wb.create_sheet("Summary")
    title(ws, "One-page summary · Jan–Nov 2026 vs Jan–Nov 2025",
          "All numbers are live formulas on the clean tables (Lines, Orders, Returns). EGP.")
    header(ws, 4, ["Measure", "2025 Online", "2025 Offline", "2025 Total", "2026 Online", "2026 Offline",
                   "2026 Total", "Change (EGP)", "Change %", "Gate value", "Gate check"])
    rows = ["Net revenue", "Product cost", "Gross profit", "Shipping cost", "Return handling cost", "Profit",
            "Gross margin", "Profit margin"]
    gate = {"Net revenue": (61940641, 80967257), "Profit": (7670270, 7681013)}
    cols = [(2025, "Online"), (2025, "Offline"), (2025, None), (2026, "Online"), (2026, "Offline"), (2026, None)]
    for i, name in enumerate(rows):
        r = 5 + i
        ws.cell(r, 1, name).font = font(bold=name in ("Profit", "Profit margin"))
        for j, (y, src) in enumerate(cols):
            c = 2 + j
            src_l = f',{Lr("SourceSystem")},"{src}"' if src else ""
            src_o = f',{Or("SourceSystem")},"{src}"' if src else ""
            src_r = f',{Rr("SourceSystem")},"{src}"' if src else ""
            base_l = f'{Lr("Year")},{y},{Lr("MonthNo")},"<=11",{Lr("Status")},"Completed",{Lr("IsReturned")},0{src_l}'
            L = get_column_letter(c)
            if name == "Net revenue":
                f = f"=SUMIFS({Lr('LineNet')},{base_l})"
            elif name == "Product cost":
                f = f"=SUMIFS({Lr('LineCost')},{base_l})"
            elif name == "Gross profit":
                f = f"={L}5-{L}6"
            elif name == "Shipping cost":
                f = f'=SUMIFS({Or("ShippingCost")},{Or("Year")},{y},{Or("MonthNo")},"<=11"{src_o})'
            elif name == "Return handling cost":
                f = f'=SUMIFS({Rr("HandlingCost")},{Rr("OrderYear")},{y},{Rr("OrderMonthNo")},"<=11"{src_r})'
            elif name == "Profit":
                f = f"={L}7-{L}8-{L}9"
            elif name == "Gross margin":
                f = f"=IF({L}5=0,0,{L}7/{L}5)"
            else:
                f = f"=IF({L}5=0,0,{L}10/{L}5)"
            cell = ws.cell(r, c, f)
            cell.number_format = PCT if "margin" in name else EGP
        if "margin" in name:
            ws.cell(r, 8, f"=(G{r}-D{r})*100").number_format = '+0.0" pts";-0.0" pts"'
        else:
            ws.cell(r, 8, f"=G{r}-D{r}").number_format = EGP
            ws.cell(r, 9, f"=IF(D{r}=0,0,G{r}/D{r}-1)").number_format = '+0.0%;-0.0%'
        if name in gate:
            g25, g26 = gate[name]
            ws.cell(r, 10, f"{g25:,} / {g26:,}").font = font(color="0000FF")
            ws.cell(r, 11, f'=IF(AND(ABS(D{r}-{g25})<1,ABS(G{r}-{g26})<1),"OK","CHECK")').font = font(bold=True)
        for c in range(1, 12):
            ws.cell(r, c).border = BOX
            if name in ("Profit", "Profit margin"):
                ws.cell(r, c).fill = T_FILL
    ws["J14"] = "Gate values: Project Description, Phase 1 gate (page 8)."
    ws["J14"].font = font(size=9, italic=True, color="5A6B7B")

    header(ws, 16, ["Row count check", "Actual", "Gate", "Check"])
    checks = [("Orders after cleaning", f"=COUNTA({Or('OrderID')})", 27917),
              ("Order lines after cleaning", f"=COUNTA({Lr('OrderID')})", 43980),
              ("Returned lines", f"=COUNTA({Rr('OrderID')})", 3161)]
    for k, (a, f, g) in enumerate(checks):
        r = 17 + k
        ws.cell(r, 1, a)
        ws.cell(r, 2, f).number_format = "#,##0"
        ws.cell(r, 3, g).font = font(color="0000FF")
        ws.cell(r, 3).number_format = "#,##0"
        ws.cell(r, 4, f'=IF(B{r}=C{r},"OK","CHECK")').font = font(bold=True)
        for c in range(1, 5):
            ws.cell(r, c).border = BOX

    ws["A22"] = "What the numbers say"
    ws["A22"].font = font(bold=True, size=12, color=PRIMARY)
    gm = res["gm_bridge"]
    notes = [
        "1. Revenue grew 30.7% but 96% of the extra EGP 19.0M went to product cost; profit grew 0.1%.",
        "2. The 2.9-pt margin drop: discounts 1.35 pts, cost rising faster than shelf price 0.93 pts, return handling 0.40 pts, shipping 0.21 pts.",
        "3. Online grew from 41% to 51% of revenue; its profit margin fell from 10.5% to 7.6% (stores 13.7% to 11.4%).",
        f"4. Sales mix explains almost nothing ({gm['mix_effect'] * 100:+.2f} pts): the margin fell inside every channel and category.",
        "5. Installment orders went from 25% to 41% of revenue at a 4.5% profit margin; coupon orders online earn 2.6%.",
    ]
    for k, t in enumerate(notes):
        ws.cell(23 + k, 1, t).font = font()
    widths(ws, [26, 14, 14, 14, 14, 14, 14, 15, 10, 24, 11])
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # ------------------------------------------------------------------ helper to build grouped P&L sheets
    def pnl_sheet(name, ttl, sub, dim, values, line_col, order_col=None, ret_col=None, extra_filter_l="",
                  extra_filter_o="", extra_filter_r="", with_ship=True):
        ws = wb.create_sheet(name)
        title(ws, ttl, sub)
        hdr = [dim]
        for y in (2025, 2026):
            hdr += [f"{y} Net revenue", f"{y} Gross margin", f"{y} Profit", f"{y} Profit margin", f"{y} Revenue share"]
        hdr += ["Margin change (pts)"]
        header(ws, 4, hdr)
        n = len(values)
        for i, v in enumerate(values):
            r = 5 + i
            ws.cell(r, 1, v).font = font(bold=True)
            for k, y in enumerate((2025, 2026)):
                c0 = 2 + k * 5
                base = (f'{Lr("Year")},{y},{Lr("MonthNo")},"<=11",{Lr("Status")},"Completed",{Lr("IsReturned")},0,'
                        f'{Lr(line_col)},$A{r}{extra_filter_l}')
                rev = f"SUMIFS({Lr('LineNet')},{base})"
                cost = f"SUMIFS({Lr('LineCost')},{base})"
                ship = (f'SUMIFS({Or("ShippingCost")},{Or("Year")},{y},{Or("MonthNo")},"<=11",{Or(order_col)},$A{r}{extra_filter_o})'
                        if (with_ship and order_col) else "0")
                hand = (f'SUMIFS({Rr("HandlingCost")},{Rr("OrderYear")},{y},{Rr("OrderMonthNo")},"<=11",{Rr(ret_col)},$A{r}{extra_filter_r})'
                        if ret_col else "0")
                L0 = get_column_letter(c0)
                ws.cell(r, c0, f"={rev}").number_format = EGP
                ws.cell(r, c0 + 1, f"=IF({L0}{r}=0,0,1-{cost}/{L0}{r})").number_format = PCT
                ws.cell(r, c0 + 2, f"={L0}{r}-{cost}-{ship}-{hand}").number_format = EGP
                ws.cell(r, c0 + 3, f"=IF({L0}{r}=0,0,{get_column_letter(c0 + 2)}{r}/{L0}{r})").number_format = PCT
                ws.cell(r, c0 + 4, f"=IF(SUM({L0}$5:{L0}${4 + n})=0,0,{L0}{r}/SUM({L0}$5:{L0}${4 + n}))").number_format = PCT
            ws.cell(r, 12, f"=(I{r}-E{r})*100").number_format = '+0.0;-0.0'
            for c in range(1, 13):
                ws.cell(r, c).border = BOX
        widths(ws, [30] + [14] * 11)
        ws.freeze_panes = "B5"
        return ws, n

    ws, n = pnl_sheet("Channel", "Where does the margin differ by channel?",
                      "Profit includes shipping and return handling of that channel.", "Channel",
                      ["Website", "App", "Store"], "Channel", "Channel", "Channel")
    ch = BarChart()
    ch.type = "col"
    ch.title = "Profit margin by channel, 2025 vs 2026"
    ch.add_data(Reference(ws, min_col=5, min_row=4, max_row=4 + n), titles_from_data=True)
    ch.add_data(Reference(ws, min_col=10, min_row=4, max_row=4 + n), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=5, max_row=4 + n))
    ch.y_axis.numFmt = "0%"
    for s, col in zip(ch.series, ["A7C4C6", PRIMARY]):
        s.graphicalProperties.solidFill = col
        s.graphicalProperties.line.solidFill = col
    ch.roundedCorners = False
    ch.legend.overlay = False
    ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.height, ch.width = 8, 16
    ws.add_chart(ch, "A10")

    cats = sorted(P.Category.unique())
    ws, n = pnl_sheet("Category", "Which categories earn and which do not?",
                      "Gross margin = before shipping and handling (use it to compare categories). Profit here includes the category's return handling but not shipping (shipping sits on the order).",
                      "Category", cats, "Category", None, "Category", with_ship=False)

    ws, n = pnl_sheet("Payment_Coupons", "Do installment offers pay back? (all channels)",
                      "Rows = payment method. Profit here = after shipping, before return handling (returns are not keyed by payment). Coupons for online orders are in the second table.", "Payment",
                      ["Card", "Cash", "Wallet", "Installments"], "Payment", "Payment", None)
    r0 = 12
    ws.cell(r0, 1, "Online orders: coupon vs no coupon").font = font(bold=True, size=12, color=PRIMARY)
    header(ws, r0 + 1, ["HasCoupon (1 = yes)", "2025 Orders", "2025 Order share", "2025 Net revenue", "2025 Profit",
                        "2025 Profit margin", "2026 Orders", "2026 Order share", "2026 Net revenue", "2026 Profit",
                        "2026 Profit margin"])
    for i, v in enumerate([1, 0]):
        r = r0 + 2 + i
        ws.cell(r, 1, v)
        for k, y in enumerate((2025, 2026)):
            c0 = 2 + k * 5
            base_o = f'{Or("Year")},{y},{Or("MonthNo")},"<=11",{Or("SourceSystem")},"Online",{Or("HasCoupon")},$A{r}'
            base_l = (f'{Lr("Year")},{y},{Lr("MonthNo")},"<=11",{Lr("Status")},"Completed",{Lr("IsReturned")},0,'
                      f'{Lr("SourceSystem")},"Online",{Lr("HasCoupon")},$A{r}')
            ws.cell(r, c0, f"=COUNTIFS({base_o})").number_format = "#,##0"
            ws.cell(r, c0 + 1, f"={get_column_letter(c0)}{r}/SUM({get_column_letter(c0)}${r0 + 2}:{get_column_letter(c0)}${r0 + 3})").number_format = PCT
            ws.cell(r, c0 + 2, f"=SUMIFS({Lr('LineNet')},{base_l})").number_format = EGP
            # handling for coupon orders needs an order-level join -> taken from the clean Lines via the Returns sheet is not keyed
            # by coupon, so profit here = revenue - cost - shipping (handling shown in the note below)
            ws.cell(r, c0 + 3, f"={get_column_letter(c0 + 2)}{r}-SUMIFS({Lr('LineCost')},{base_l})-SUMIFS({Or('ShippingCost')},{base_o})").number_format = EGP
            ws.cell(r, c0 + 4, f"=IF({get_column_letter(c0 + 2)}{r}=0,0,{get_column_letter(c0 + 3)}{r}/{get_column_letter(c0 + 2)}{r})").number_format = PCT
        for c in range(1, 12):
            ws.cell(r, c).border = BOX
    ws.cell(r0 + 5, 1, "Profit in this table is before return handling (returns are not keyed by coupon). With handling, the SQL query 3 / Python give: coupon orders 5.8% (2025) and 2.6% (2026), non-coupon 12.0% and 10.1%.").font = font(size=9, italic=True, color="5A6B7B")

    # ------------------------------------------------------------------ Delivery (online)
    ws = wb.create_sheet("Delivery")
    title(ws, "What does delivery cost? (online orders)", "Average shipping cost per online order, all online orders in Jan–Nov.")
    header(ws, 4, ["Delivery city", "2025 Orders", "2025 Shipping", "2025 Per order", "2026 Orders", "2026 Shipping",
                   "2026 Per order", "Per order change"])
    for i, v in enumerate(["Cairo", "Giza", "Alexandria", "Mansoura", "Assiut"]):
        r = 5 + i
        ws.cell(r, 1, v).font = font(bold=True)
        for k, y in enumerate((2025, 2026)):
            c0 = 2 + k * 3
            base = f'{Or("Year")},{y},{Or("MonthNo")},"<=11",{Or("SourceSystem")},"Online",{Or("DeliveryCity")},$A{r}'
            ws.cell(r, c0, f"=COUNTIFS({base})").number_format = "#,##0"
            ws.cell(r, c0 + 1, f"=SUMIFS({Or('ShippingCost')},{base})").number_format = EGP
            ws.cell(r, c0 + 2, f"=IF({get_column_letter(c0)}{r}=0,0,{get_column_letter(c0 + 1)}{r}/{get_column_letter(c0)}{r})").number_format = "#,##0.0"
        ws.cell(r, 8, f"=IF(D{r}=0,0,G{r}/D{r}-1)").number_format = '+0.0%;-0.0%'
        for c in range(1, 9):
            ws.cell(r, c).border = BOX
    sc = T["ship_category"].reset_index()
    ws["A12"] = "Shipping per online order by the order's main category (highest-value line) - from Python/SQL"
    ws["A12"].font = font(bold=True, size=12, color=PRIMARY)
    header(ws, 13, ["Main category", "2025 Per order", "2026 Per order", "2026 Shipping % of revenue"])
    piv = sc.pivot(index="MainCategory", columns="Year", values="ShipPerOrder")
    pct = sc[sc.Year == 2026].set_index("MainCategory").ShipPctRev
    for i, (k, row) in enumerate(piv.iterrows()):
        r = 14 + i
        ws.cell(r, 1, k)
        ws.cell(r, 2, round(row[2025], 1)).number_format = "#,##0.0"
        ws.cell(r, 3, round(row[2026], 1)).number_format = "#,##0.0"
        ws.cell(r, 4, round(pct[k], 4)).number_format = PCT2
        for c in range(1, 5):
            ws.cell(r, c).border = BOX
    widths(ws, [30, 14, 14, 14, 14, 14, 14, 16])

    # ------------------------------------------------------------------ Returns
    ws = wb.create_sheet("Returns_Analysis")
    title(ws, "How many lines come back, and why?", "Return rate = returned lines ÷ lines of completed orders, Jan–Nov.")
    header(ws, 4, ["Category", "2025 Lines", "2025 Returned", "2025 Return rate", "2026 Lines", "2026 Returned",
                   "2026 Return rate", "2025 Handling", "2026 Handling", "2026 Handling per return"])
    for i, v in enumerate(cats):
        r = 5 + i
        ws.cell(r, 1, v).font = font(bold=True)
        for k, y in enumerate((2025, 2026)):
            c0 = 2 + k * 3
            base = f'{Lr("Year")},{y},{Lr("MonthNo")},"<=11",{Lr("Status")},"Completed",{Lr("Category")},$A{r}'
            ws.cell(r, c0, f"=COUNTIFS({base})").number_format = "#,##0"
            ws.cell(r, c0 + 1, f"=COUNTIFS({base},{Lr('IsReturned')},1)").number_format = "#,##0"
            ws.cell(r, c0 + 2, f"=IF({get_column_letter(c0)}{r}=0,0,{get_column_letter(c0 + 1)}{r}/{get_column_letter(c0)}{r})").number_format = PCT
            ws.cell(r, 8 + k, f'=SUMIFS({Rr("HandlingCost")},{Rr("OrderYear")},{y},{Rr("OrderMonthNo")},"<=11",{Rr("Category")},$A{r})').number_format = EGP
        ws.cell(r, 10, f'=IF(F{r}=0,0,I{r}/F{r})').number_format = "#,##0"
        for c in range(1, 11):
            ws.cell(r, c).border = BOX
    r = 5 + len(cats)
    ws.cell(r, 1, "Total").font = font(bold=True)
    for c in range(2, 10):
        L = get_column_letter(c)
        if c in (4, 7):
            ws.cell(r, c, f"=IF({get_column_letter(c - 2)}{r}=0,0,{get_column_letter(c - 1)}{r}/{get_column_letter(c - 2)}{r})").number_format = PCT
        else:
            ws.cell(r, c, f"=SUM({L}5:{L}{r - 1})").number_format = EGP if c >= 8 else "#,##0"
        ws.cell(r, c).fill = T_FILL
    ws.cell(r, 10, f"=IF(F{r}=0,0,I{r}/F{r})").number_format = "#,##0"
    rr = T["return_reason"].reset_index()
    rr = rr[rr.Year == 2026]
    ws["A15"] = "2026 returns by reason (count and handling cost)"
    ws["A15"].font = font(bold=True, size=12, color=PRIMARY)
    header(ws, 16, ["Reason", "Returns", "Handling (EGP)", "Per return"])
    for i, reason in enumerate(["Changed mind", "Wrong model", "Defective", "Damaged"]):
        r = 17 + i
        ws.cell(r, 1, reason)
        ws.cell(r, 2, f'=COUNTIFS({Rr("OrderYear")},2026,{Rr("OrderMonthNo")},"<=11",{Rr("Reason")},A{r})').number_format = "#,##0"
        ws.cell(r, 3, f'=SUMIFS({Rr("HandlingCost")},{Rr("OrderYear")},2026,{Rr("OrderMonthNo")},"<=11",{Rr("Reason")},A{r})').number_format = EGP
        ws.cell(r, 4, f"=IF(B{r}=0,0,C{r}/B{r})").number_format = "#,##0"
        for c in range(1, 5):
            ws.cell(r, c).border = BOX
    widths(ws, [30] + [14] * 9)

    # ------------------------------------------------------------------ Stores
    ws, n = pnl_sheet("Stores", "How does each store perform? (before store fixed costs)",
                      "Store profit = net revenue - product cost - return handling. Fixed costs (rent, salaries) not included.",
                      "Store", sorted(S.StoreName), "StoreName", None, "StoreName", with_ship=False)
    ws.cell(4, 13, "2026 profit, 12 months (×12/11)")
    ws.cell(4, 13).font = font(bold=True, color="FFFFFF")
    ws.cell(4, 13).fill = H_FILL
    ws.cell(4, 13).alignment = Alignment(wrap_text=True, horizontal="center")
    ws.cell(4, 14, "Covers EGP 900K fixed cost?")
    ws.cell(4, 14).font = font(bold=True, color="FFFFFF")
    ws.cell(4, 14).fill = H_FILL
    ws.cell(4, 14).alignment = Alignment(wrap_text=True, horizontal="center")
    for i in range(n):
        r = 5 + i
        ws.cell(r, 13, f"=I{r}*12/11").number_format = EGP
        ws.cell(r, 14, f"=IF(M{r}>=New_Store!$C$6,\"Yes\",\"No\")")
        ws.cell(r, 13).border = BOX
        ws.cell(r, 14).border = BOX
    r = 5 + n
    ws.cell(r, 1, "Average store").font = font(bold=True)
    for c in (7, 9, 12, 13):
        L = get_column_letter(c)
        ws.cell(r, c, f"=AVERAGE({L}5:{L}{r - 1})").number_format = EGP
        ws.cell(r, c).fill = T_FILL
    ws.cell(r, 10, f"=SUM(I5:I{r - 1})/SUM(G5:G{r - 1})").number_format = PCT
    ws.cell(r, 10).fill = T_FILL
    ws.column_dimensions["M"].width = 18
    ws.column_dimensions["N"].width = 16

    # ------------------------------------------------------------------ Price vs Cost
    ws = wb.create_sheet("Price_vs_Cost")
    title(ws, "Did selling prices follow supplier cost?",
          "Fixed-basket index, Jan 2025 = 1: each product weighted by its total units sold, shelf price (before discount) vs supplier cost.")
    idx = T["price_cost_index"]
    groups = ["All products", "Smartphones and Tablets", "Laptops and Computers", "TVs and Home Entertainment"]
    hdr = ["Month"]
    for g in groups:
        hdr += [f"{g} · Price index", f"{g} · Cost index", f"{g} · Cost ÷ price"]
    header(ws, 4, hdr)
    months = sorted(idx.Month.unique())
    for i, m in enumerate(months):
        r = 5 + i
        ws.cell(r, 1, m)
        for k, g in enumerate(groups):
            row = idx[(idx.Group == g) & (idx.Month == m)].iloc[0]
            ws.cell(r, 2 + 3 * k, round(row.PriceIndex, 4)).number_format = "0.000"
            ws.cell(r, 3 + 3 * k, round(row.CostIndex, 4)).number_format = "0.000"
            ws.cell(r, 4 + 3 * k, round(row.CostToPrice, 4)).number_format = PCT
    last = 4 + len(months)
    lc = LineChart()
    lc.title = "All products: cost index vs price index (Jan 2025 = 1)"
    lc.add_data(Reference(ws, min_col=2, max_col=3, min_row=4, max_row=last), titles_from_data=True)
    lc.set_categories(Reference(ws, min_col=1, min_row=5, max_row=last))
    lc.series[0].graphicalProperties.line.solidFill = PRIMARY
    lc.series[1].graphicalProperties.line.solidFill = ACCENT
    lc.y_axis.scaling.min = 0.98
    lc.roundedCorners = False
    lc.legend.overlay = False
    lc.title.overlay = False
    lc.x_axis.delete = False
    lc.y_axis.delete = False
    lc.height, lc.width = 8, 18
    ws.add_chart(lc, f"B{last + 3}")
    ws.cell(last + 1, 1, "Source: Python / SQL query 6 on the clean data (product-month median shelf price, Products.CostPrice). Values, not formulas.").font = font(size=9, italic=True, color="5A6B7B")
    widths(ws, [10] + [13] * 12)

    # ------------------------------------------------------------------ New store model
    ws = wb.create_sheet("New_Store")
    title(ws, "Is a new store a good decision? (Assiut, 4th Cairo store, or none)",
          "Yellow cells are inputs: change them and every scenario updates. EGP per year. Only NEW profit counts: sales moved from online or from another store are not new.")
    header(ws, 4, ["#", "Input", "Value", "Source"])
    ws.cell(5, 2, "Inputs").font = font(bold=True, color=PRIMARY)
    lr_assiut = (f'{Lr("Year")},2026,{Lr("MonthNo")},"<=11",{Lr("Status")},"Completed",{Lr("IsReturned")},0,'
                 f'{Lr("City")},"Assiut",{Lr("SourceSystem")},"Online"')
    or_assiut = f'{Or("Year")},2026,{Or("MonthNo")},"<=11",{Or("DeliveryCity")},"Assiut"'
    rr_assiut = f'{Rr("OrderYear")},2026,{Rr("OrderMonthNo")},"<=11",{Rr("City")},"Assiut",{Rr("SourceSystem")},"Online"'
    inputs = [
        ("Fixed cost of one store per year", 900000, "Finance reference figure (Project Description §10)", EGP),          # C6
        ("Store profit margin before fixed costs, 2026", "=Stores!J13", "Average of the 8 stores (Stores sheet)", PCT),  # C7
        ("Best store margin, 2026", "=MAX(Stores!J5:J12)", "Stores sheet", PCT),                                           # C8
        ("Assiut online revenue, 12 months (Jan–Nov 2026 × 12/11)", f"=SUMIFS({Lr('LineNet')},{lr_assiut})*12/11", "Lines sheet", EGP),  # C9
        ("Assiut online profit margin, 2026 (after shipping and handling)",
         f"=(SUMIFS({Lr('LineNet')},{lr_assiut})-SUMIFS({Lr('LineCost')},{lr_assiut})-SUMIFS({Or('ShippingCost')},{or_assiut})-SUMIFS({Rr('HandlingCost')},{rr_assiut}))/SUMIFS({Lr('LineNet')},{lr_assiut})",
         "Lines, Orders, Returns sheets", PCT),                                                                              # C10
        ("Average Cairo store revenue, 12 months", "=AVERAGE(Stores!G7,Stores!G9,Stores!G10)*12/11", "Maadi, Nasr City, New Cairo (Stores sheet)", EGP),  # C11
    ]
    for i, (a, v, s, fmt) in enumerate(inputs):
        r = 6 + i
        ws.cell(r, 1, i + 1)
        ws.cell(r, 2, a)
        c = ws.cell(r, 3, v)
        c.number_format = fmt
        if not str(v).startswith("="):
            c.fill = IN_FILL
            c.font = font(color="0000FF")
        ws.cell(r, 4, s).font = font(size=9, color="5A6B7B")
        for cc in range(1, 5):
            ws.cell(r, cc).border = BOX
    ws["B13"] = "Break-even store revenue a year = fixed cost ÷ store margin"
    ws["B13"].font = font(bold=True)
    ws["C13"] = "=C6/C7"
    ws["C13"].number_format = EGP
    ws["B14"] = "Break-even as a multiple of ALL Assiut online sales today"
    ws["C14"] = "=C13/C9"
    ws["C14"].number_format = '0.00"x"'

    header(ws, 16, ["Option / scenario", "Store sales (× base)", "Share moved / cannibalised", "Yearly store revenue",
                    "Store margin", "New profit a year", "Fixed cost", "Result a year", "Covers fixed cost?", "Assumption"])
    scen = [
        ("Assiut · cautious", 0.5, 1.0, "C9", "C7", "Store takes half of today's Assiut online sales; no new demand"),
        ("Assiut · base", 1.25, 0.8, "C9", "C7", "All Assiut online moves to the store, plus 25% new walk-in demand"),
        ("Assiut · optimistic", 2.0, 0.5, "C9", "C8", "Store doubles Assiut sales (100% new demand) at the best store margin"),
        ("4th Cairo store · cautious", 0.7, 0.4, "C11", "C7", "70% of an average Cairo store; 40% taken from the other 3 Cairo stores"),
        ("4th Cairo store · base", 0.85, 0.25, "C11", "C7", "85% of an average Cairo store; 25% cannibalised"),
        ("4th Cairo store · optimistic", 1.0, 0.1, "C11", "C8", "As good as an average Cairo store at the best margin; 10% cannibalised"),
        ("No new store", 0, 0, "C9", "C7", "Keep 8 stores; spend the money and management time on margin"),
    ]
    for i, (name, mult, moved, base, mcell, txt) in enumerate(scen):
        r = 17 + i
        ws.cell(r, 1, name).font = font(bold=True)
        for col, v, fmt in [(2, mult, '0.00"x"'), (3, moved, "0%")]:
            c = ws.cell(r, col, v)
            c.fill = IN_FILL
            c.font = font(color="0000FF")
            c.number_format = fmt
        ws.cell(r, 4, f"=${base[0]}${base[1:]}*B{r}").number_format = EGP
        ws.cell(r, 5, f"=${mcell[0]}${mcell[1:]}").number_format = PCT
        # new sales earn the full store margin; sales moved from ONLINE earn only the margin gap; sales moved from another store earn nothing new
        ws.cell(r, 6, f'=D{r}*(1-C{r})*E{r}+IF(LEFT(A{r},6)="Assiut",D{r}*C{r}*(E{r}-$C$10),0)').number_format = EGP
        ws.cell(r, 7, f"=IF(B{r}=0,0,-$C$6)").number_format = EGP
        ws.cell(r, 8, f"=F{r}+G{r}").number_format = EGP
        ws.cell(r, 9, f'=IF(B{r}=0,"-",IF(H{r}>=0,"Yes","No"))').font = font(bold=True)
        ws.cell(r, 10, txt).font = font(size=9, color="5A6B7B")
        for c in range(1, 11):
            ws.cell(r, c).border = BOX
    ws["A25"] = "Decision rule: Yes if the cautious case covers the fixed cost · Later if only base/optimistic do · No if the base case does not."
    ws["A25"].font = font(bold=True, color=PRIMARY)
    ws["A26"] = '=IF(OR(H19>=0,H22>=0),"Base case covers the fixed cost: consider it",IF(OR(H18>=0,H21>=0),"Base case does not cover fixed cost: answer = NO new store in Q2 2027 (only the optimistic case pays)","No scenario covers the fixed cost: answer = NO new store"))'
    ws["A26"].font = font(bold=True, color=INK)
    ws["A27"] = "Fixed cost check on today's stores: see Stores sheet column N (which stores earn EGP 900K a year before fixed costs)."
    ws["A27"].font = font(size=9, italic=True)
    widths(ws, [30, 52, 16, 18, 12, 16, 13, 15, 14, 62])

    # ------------------------------------------------------------------ Logs
    ws = wb.create_sheet("Cleaning_Log")
    title(ws, "Cleaning log", "Every step, in order, with row counts. Same steps in Power Query (PowerQuery_M) and Python (scripts/wasla_clean.py).")
    log = pd.read_csv(os.path.join(ROOT, "data_clean", "Cleaning_Log.csv"))
    header(ws, 4, list(log.columns))
    for i, row in enumerate(log.itertuples(index=False)):
        for j, v in enumerate(row):
            c = ws.cell(5 + i, 1 + j, v)
            c.border = BOX
            c.alignment = Alignment(wrap_text=True, vertical="top")
    widths(ws, [6, 12, 24, 48, 56, 14, 12])

    ws = wb.create_sheet("Assumptions")
    title(ws, "Assumptions log")
    header(ws, 4, ["#", "Assumption", "Why", "Effect if wrong"])
    A = [
        ("Shipping cost counts for all orders, cancelled included", "Package README: ShippingCost (all orders)", "Profit slightly higher"),
        ("Return handling and shipping are dated by the ORDER date", "Matches the Phase 1 gate exactly", "Small shift between months"),
        ("Discount text such as '6% promo' means 0.06", "Data Dictionary §5", "None expected"),
        ("Duplicates = identical OrderID, ProductID, Quantity, UnitPrice, Discount after the append", "Data Dictionary §5; gives 43,980 lines", "Line count differs from the gate"),
        ("A returned line stops counting in full (whole line comes back)", "Data Dictionary, Returns.Quantity", "Revenue slightly lower"),
        ("Coupon / installment orders compared on profit after shipping and handling", "Same profit definition everywhere", "-"),
        ("Shipping per category uses the order's highest-value line as its main category", "Shipping sits on the order, not the line", "TV share of shipping could be over/under stated"),
        ("Price index uses the median shelf price of each product-month, carried forward in months without sales; weights = total units sold", "Removes product-mix effects", "Index slightly different"),
        ("New store: 2026 store margin and Jan–Nov × 12/11 to annualise", "Most recent full-year view", "See New_Store sensitivity"),
        ("Store fixed cost EGP 900,000 a year", "Finance reference figure", "Change the yellow cell in New_Store"),
    ]
    for i, (a, b, c) in enumerate(A):
        for j, v in enumerate([f"A{i + 1}", a, b, c]):
            cell = ws.cell(5 + i, 1 + j, v)
            cell.border = BOX
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    widths(ws, [6, 70, 48, 34])

    ws = wb.create_sheet("PowerQuery_M")
    title(ws, "Power Query M code", "Paste each query into Power Query (Home > Advanced Editor). Files are also in the PowerQuery_M folder.")
    r = 4
    for f in sorted(glob.glob(os.path.join(ROOT, "01_Excel_PowerQuery", "PowerQuery_M", "*.pq"))):
        ws.cell(r, 1, os.path.basename(f)).font = font(bold=True, color=PRIMARY, size=12)
        r += 1
        for line in open(f, encoding="utf-8").read().splitlines():
            ws.cell(r, 1, line).font = Font(name="Consolas", size=10, color=INK)
            r += 1
        r += 1
    ws.column_dimensions["A"].width = 160

    # ------------------------------------------------------------------ data sheets
    for name, df in [("Lines", lines), ("Orders", orders), ("Returns", rets), ("Customers", cust),
                     ("Products", prod), ("Stores_Table", stores)]:
        ws = wb.create_sheet(name)
        write_df(ws, df)
        for c in ws[1]:
            c.font = font(bold=True, color="FFFFFF")
        if name == "Lines":
            for col, fmt in [("Discount", "0.00"), ("LineNet", "#,##0.00"), ("LineCost", "#,##0")]:
                j = list(df.columns).index(col) + 1
                for row in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                    row[0].number_format = fmt

    for ws in wb.worksheets:
        ws.sheet_properties.tabColor = PRIMARY if ws.title in ("Summary", "New_Store") else (
            ACCENT if ws.title in ("Cleaning_Log", "Assumptions", "PowerQuery_M") else "A7C4C6")
    wb.calculation.fullCalcOnLoad = True
    wb.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
