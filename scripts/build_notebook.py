"""Write the Phase 3 notebook (customer analysis) and execute it top to bottom."""
import os

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

HERE = os.path.dirname(os.path.abspath(__file__))
NB = os.path.join(HERE, "..", "03_Python", "Wasla_Phase3_Customers.ipynb")

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = [
    md("""# Wasla Electronics · Phase 3 · Who comes back, and who is worth the most?

**Question.** Marketing says coupons and installment offers brought many new customers and that the discounts are worth it. Before we judge that, we need to know who our customers are: how many come back, how recently they bought, and which groups carry the revenue.

**Data.** The clean combined dataset from Phase 1 (online + 8 branches), exported to `../data_clean`. Same definitions as every other tool: a line counts in revenue only if its order is Completed and the line was not returned.

**Today** = 1 December 2026 (the data ends on 30 November 2026)."""),
    code("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

pd.set_option("display.float_format", lambda x: f"{x:,.2f}")
PRIMARY, ACCENT, INK, TINT, BG = "#0B6B73", "#F2B134", "#12263A", "#E4EEEE", "#FBF6EC"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "axes.edgecolor": "#9AAAB0",
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})

DATA = "../data_clean/"
orders = pd.read_csv(DATA + "Orders_All.csv", parse_dates=["OrderDate"])
lines = pd.read_csv(DATA + "OrderItems_All.csv")
customers = pd.read_csv(DATA + "Customers.csv", parse_dates=["SignUpDate"])
print(f"orders {len(orders):,} · lines {len(lines):,} · customers {len(customers):,}")"""),
    md("Check before we start: the clean data must match the Phase 1 gate (27,917 orders, 43,980 lines) and the same net revenue."),
    code("""lines = lines.merge(orders[["OrderID", "CustomerID", "OrderDate", "Status", "Payment", "CouponCode"]], on="OrderID")
lines["Counts"] = (lines.Status == "Completed") & (lines.IsReturned == 0)
period = lines.OrderDate.dt.month <= 11
check = lines[lines.Counts & period].groupby(lines.OrderDate.dt.year).LineNet.sum()
print(check.map("{:,.0f}".format))
assert len(orders) == 27917 and len(lines) == 43980
assert abs(check[2025] - 61_940_641) < 1 and abs(check[2026] - 80_967_257) < 1"""),
    md("Net revenue matches Phase 1 to the pound, so the notebook stands on the same numbers as the workbook, the SQL and the dashboard."),

    md("## 1. How many customers buy, and how many come back?\n\nRepeat customer rate = customers with at least 2 completed orders ÷ customers with at least 1 order of any status."),
    code("""any_order = orders.groupby("CustomerID").size()
completed = orders[orders.Status == "Completed"].groupby("CustomerID").size()
repeat_rate = (completed >= 2).sum() / len(any_order)
print(f"Customers with at least one order (any status): {len(any_order):,}")
print(f"Customers with at least one completed order:   {len(completed):,}")
print(f"Customers with 2+ completed orders:            {(completed >= 2).sum():,}")
print(f"Repeat customer rate:                          {repeat_rate:.1%}")"""),
    md("""**What it means.** About 1 customer in 4 comes back for a second completed order. 74% buy once and do not return. For electronics this is normal (people do not buy a TV every month), but it means most growth must come from new customers, which is exactly what coupons and installment offers are paying for."""),

    md("## 2. RFM: recency, frequency, monetary\n\nRecency = days from the last completed order to 1 Dec 2026 · Frequency = completed orders · Monetary = net revenue (returned lines excluded)."),
    code("""today = pd.Timestamp("2026-12-01")
done = orders[orders.Status == "Completed"]
rfm = pd.DataFrame({
    "Recency": (today - done.groupby("CustomerID").OrderDate.max()).dt.days,
    "Frequency": done.groupby("CustomerID").size(),
})
rfm["Monetary"] = lines[lines.Counts].groupby("CustomerID").LineNet.sum().reindex(rfm.index).fillna(0)
champions = rfm[(rfm.Recency <= 90) & (rfm.Frequency >= 3)]
print(f"Median recency: {rfm.Recency.median():.0f} days")
print(f"Champions (last order within 90 days, 3+ completed orders): {len(champions):,}")
rfm.describe().T[["mean", "25%", "50%", "75%", "max"]]"""),
    md("""**What it means.** The median customer last bought about 9½ months ago. Only 649 customers are Champions: they bought recently and at least three times. They are the core to protect with service, not with discounts."""),

    md("""## 3. Customer segments

Our own rules, applied in this order:

| Segment | Rule |
|---|---|
| Champions | last order ≤ 90 days and 3+ completed orders |
| Loyal | last order ≤ 180 days and 2+ completed orders |
| New | 1 completed order, within the last 120 days |
| At risk | last order within 365 days (and not above) |
| Lost | no completed order in the last 365 days |"""),
    code("""def segment(r):
    if r.Recency <= 90 and r.Frequency >= 3: return "Champions"
    if r.Recency <= 180 and r.Frequency >= 2: return "Loyal"
    if r.Recency <= 120 and r.Frequency == 1: return "New"
    if r.Recency <= 365: return "At risk"
    return "Lost"

rfm["Segment"] = rfm.apply(segment, axis=1)
order = ["Champions", "Loyal", "New", "At risk", "Lost"]
seg = rfm.groupby("Segment").agg(Customers=("Frequency", "size"), Revenue=("Monetary", "sum")).reindex(order)
seg["Customer share"] = seg.Customers / seg.Customers.sum()
seg["Revenue share"] = seg.Revenue / seg.Revenue.sum()
seg["Revenue per customer"] = seg.Revenue / seg.Customers
seg"""),
    code("""fig, ax = plt.subplots(figsize=(8, 3.6))
x = np.arange(len(order))
ax.bar(x - 0.2, seg["Customer share"], 0.4, color="#A7C4C6", label="Share of customers")
ax.bar(x + 0.2, seg["Revenue share"], 0.4, color=PRIMARY, label="Share of revenue")
ax.set_xticks(x, order)
ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
ax.set_title("Champions are 3% of customers but 9% of revenue", loc="left", color=INK, fontweight="bold")
ax.legend(frameon=False)
plt.tight_layout(); plt.show()"""),
    md("""**What it means.** Champions and Loyal customers together are 12% of customers and 23% of revenue: they spend about twice the average. Lost and At-risk customers are 71% of customers. A win-back message to the At-risk group (bought in the last year, not recently) is cheaper than buying new customers with coupons."""),

    md("## 4. Do installment customers come back?\n\nTwo ways to compare, because one of them is biased."),
    code("""inst_ids = orders[orders.Payment == "Installments"].CustomerID.unique()
def repeat_table(flag_ids, label):
    is_flag = any_order.index.isin(flag_ids)
    rep = completed.reindex(any_order.index).fillna(0) >= 2
    rev = lines[lines.Counts].groupby("CustomerID").LineNet.sum().reindex(any_order.index).fillna(0)
    return pd.DataFrame({label: np.where(is_flag, "Yes", "No"), "repeat": rep, "rev": rev}).groupby(label).agg(
        Customers=("repeat", "size"), RepeatRate=("repeat", "mean"), RevenuePerCustomer=("rev", "mean"))

print("A) Ever paid with installments")
display(repeat_table(inst_ids, "UsedInstallments"))

first = done.sort_values("OrderDate").drop_duplicates("CustomerID").set_index("CustomerID")
first_inst = first[first.Payment == "Installments"].index
print("B) FIRST completed order paid with installments (fairer comparison)")
display(repeat_table(first_inst, "FirstOrderInstallments"))"""),
    md("""**What it means.** Table A looks like a huge win (46% vs 22% repeat), but it is biased: a customer with more orders simply has more chances to have used installments once. Table B fixes this by looking only at how the customer *started*. Customers whose first order was on installments repeat at 30% vs 26% and spend about 2.4× more, because installments are used for expensive items. So installment customers are valuable and do come back a little more. The problem is not the customer, it is the **margin on the order**: installment orders earned only a 4.5% profit margin in 2026 (SQL Extra A), because they carry a 6–7% discount."""),

    md("## 5. Repeat rate by sign-up source, and how many new customers each source brought"),
    code("""src = customers.set_index("CustomerID").SignUpSource.reindex(any_order.index)
rep = completed.reindex(any_order.index).fillna(0) >= 2
by_src = pd.DataFrame({"SignUpSource": src, "repeat": rep}).groupby("SignUpSource").agg(
    Customers=("repeat", "size"), RepeatRate=("repeat", "mean")).sort_values("RepeatRate", ascending=False)
new = customers[(customers.SignUpDate.dt.month <= 11) & customers.SignUpDate.dt.year.isin([2025, 2026])]
signups = new.groupby([new.SignUpSource, new.SignUpDate.dt.year]).size().unstack()
signups["Growth"] = signups[2026] / signups[2025] - 1
display(by_src)
display(signups.sort_values(2026, ascending=False))"""),
    code("""fig, ax = plt.subplots(figsize=(8, 3.4))
s = signups.sort_values(2026)
ax.barh(s.index, s[2025], color="#A7C4C6", label="Jan–Nov 2025")
ax.barh(s.index, s[2026] - s[2025], left=s[2025], color=[ACCENT if i == "Installment Offer" else PRIMARY for i in s.index],
        label="Added in 2026")
ax.set_title("Installment Offer sign-ups tripled (551 → 1,676)", loc="left", color=INK, fontweight="bold")
ax.legend(frameon=False, loc="lower right")
plt.tight_layout(); plt.show()"""),
    md("""**What it means.** Marketing is right that the offers bring customers: Installment Offer sign-ups tripled and Coupon sign-ups almost doubled, while Organic grew 6%. Customers from Coupon and Installment Offer also repeat a little more (29% vs 25–26% for Organic and Store). So the first half of Marketing's claim is **true**.

What the data does not support is "the discounts are worth it": coupon orders online earned a 2.6% margin in 2026 and the EID15 code lost money (SQL Query 3). **Verdict on Marketing: partly true.** The offers bring and keep customers, but at a discount that leaves almost no profit on the order."""),

    md("## 6. Summary for the presentation"),
    code("""summary = pd.Series({
    "Customers with any order": f"{len(any_order):,}",
    "Customers with a completed order": f"{len(completed):,}",
    "Repeat customer rate": f"{repeat_rate:.1%}",
    "Median recency (days)": f"{rfm.Recency.median():.0f}",
    "Champions": f"{len(champions):,}",
    "Repeat rate, first order on installments": f"{repeat_table(first_inst, 'x').loc['Yes', 'RepeatRate']:.1%}",
    "Repeat rate, first order not on installments": f"{repeat_table(first_inst, 'x').loc['No', 'RepeatRate']:.1%}",
})
summary.to_frame("Value")"""),
    md("""**So what for Q1 2027.** Keep the installment option (it brings high-value customers who come back) but stop paying for it twice: no extra 6–7% discount on top of installments for phones and laptops, and no coupon stacked on installments. Spend part of the saving on a win-back campaign for the 5,640 At-risk customers."""),
]

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
os.makedirs(os.path.dirname(NB), exist_ok=True)
ep = ExecutePreprocessor(timeout=600, kernel_name="python3")
ep.preprocess(nb, {"metadata": {"path": os.path.dirname(NB)}})
nbf.write(nb, NB)
print("executed and saved", NB)
