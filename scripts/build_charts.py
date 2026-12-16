"""Charts for the deck (05_Presentation/charts) and Power BI page previews (04_PowerBI/preview).
Every number comes from wasla_analysis (same definitions as Excel / SQL / Power BI)."""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import wasla_analysis as W

HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.join(HERE, "..", "05_Presentation", "charts")
PV = os.path.join(HERE, "..", "04_PowerBI", "preview")
os.makedirs(CH, exist_ok=True)
os.makedirs(PV, exist_ok=True)

PRIMARY, ACCENT, INK, TINT, BG = "#0B6B73", "#F2B134", "#12263A", "#E4EEEE", "#FBF6EC"
Y25, Y26, MUTED, GRID = "#9DBFC2", PRIMARY, "#5A6B7B", "#E3DCCD"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 12, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.edgecolor": "#B8B0A0", "axes.facecolor": BG,
    "figure.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": False, "savefig.facecolor": BG, "savefig.dpi": 200,
})


def save(fig, name, folder=CH):
    fig.savefig(os.path.join(folder, name), bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def pct(v, d=1):
    return f"{v * 100:.{d}f}%"


def legend_years(ax, loc="upper right"):
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=Y25, label="Jan–Nov 2025"), Patch(color=Y26, label="Jan–Nov 2026")],
              frameon=False, loc=loc, fontsize=11)


def grouped(ax, cats, v25, v26, fmt=pct, horizontal=False, highlight=None, ylim=None):
    x = np.arange(len(cats))
    w = 0.38
    c26 = [ACCENT if (highlight and c in highlight) else Y26 for c in cats]
    if horizontal:
        ax.barh(x + w / 2, v25, w - 0.03, color=Y25)
        ax.barh(x - w / 2, v26, w - 0.03, color=c26)
        ax.set_yticks(x, cats)
        ax.invert_yaxis()
        m = max(max(v25), max(v26))
        for i in range(len(cats)):
            ax.text(v25[i] + m * 0.01, x[i] + w / 2, fmt(v25[i]), va="center", fontsize=10, color=MUTED)
            ax.text(v26[i] + m * 0.01, x[i] - w / 2, fmt(v26[i]), va="center", fontsize=10.5, fontweight="bold")
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.set_xlim(0, m * 1.18)
    else:
        ax.bar(x - w / 2, v25, w - 0.03, color=Y25)
        ax.bar(x + w / 2, v26, w - 0.03, color=c26)
        ax.set_xticks(x, cats)
        m = max(max(v25), max(v26))
        for i in range(len(cats)):
            ax.text(x[i] - w / 2, v25[i] + m * 0.015, fmt(v25[i]), ha="center", fontsize=10, color=MUTED)
            ax.text(x[i] + w / 2, v26[i] + m * 0.015, fmt(v26[i]), ha="center", fontsize=11, fontweight="bold")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_ylim(0, ylim or m * 1.18)


def main():
    O, I, R, C, P, S = W.load()
    res, T = W.main()
    K = {}
    L = I[I.Counts & I.InPeriod]

    # ---------------------------------------------------------------- 1 margin bridge (pts)
    a, b = L[L.Year == 2025], L[L.Year == 2026]
    cg25, d25 = a.LineCost.sum() / a.Gross.sum(), 1 - a.LineNet.sum() / a.Gross.sum()
    cg26, d26 = b.LineCost.sum() / b.Gross.sum(), 1 - b.LineNet.sum() / b.Gross.sum()
    gm = lambda cg, d: 1 - cg / (1 - d)
    h = T["headline"]
    ship = h.Shipping / h.NetRevenue
    hand = h.Handling / h.NetRevenue
    steps = [("Bigger discounts\n(installments,\ncoupons)", (gm(cg26, d26) - gm(cg26, d25)) * 100),
             ("Cost rose\nfaster than\nshelf price", (gm(cg26, d25) - gm(cg25, d25)) * 100),
             ("Return\nhandling", -(hand[2026] - hand[2025]) * 100),
             ("Shipping", -(ship[2026] - ship[2025]) * 100)]
    start, end = h.ProfitMargin[2025] * 100, h.ProfitMargin[2026] * 100
    K["bridge"] = {"start": start, "end": end, **{s[0].split("\n")[0]: s[1] for s in steps},
                   "disc25": d25, "disc26": d26, "costlist25": cg25, "costlist26": cg26}
    fig, ax = plt.subplots(figsize=(11, 4.6))
    labels = ["Profit margin\n2025"] + [s[0] for s in steps] + ["Profit margin\n2026"]
    ax.bar(0, start, 0.6, color=Y25)
    ax.text(0, start + 0.25, f"{start:.1f}%", ha="center", fontsize=14, fontweight="bold")
    level = start
    for i, (lab, v) in enumerate(steps, 1):
        col = ACCENT if i == 1 else "#C9867A" if False else "#8FA9AC"
        ax.bar(i, v, 0.6, bottom=level, color=ACCENT if i == 1 else "#7FA6AA")
        ax.text(i, level + 0.25, f"{v:+.2f} pts", ha="center", fontsize=13, fontweight="bold")
        if i < len(steps) + 1:
            ax.plot([i - 0.3 - 0.4, i - 0.3], [level, level], color="#B8B0A0", lw=1)
        level += v
    ax.plot([len(steps) + 0.7 - 0.4, len(steps) + 0.7], [level, level], color="#B8B0A0", lw=1)
    ax.bar(len(steps) + 1, end, 0.6, color=Y26)
    ax.text(len(steps) + 1, end + 0.25, f"{end:.1f}%", ha="center", fontsize=14, fontweight="bold")
    ax.set_xticks(range(len(labels)), labels, fontsize=11.5)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(0, 14.2)
    save(fig, "01_margin_bridge.png")

    # ---------------------------------------------------------------- 2 channel
    ch = T["channel"]
    cats = ["Store", "Website", "App"]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    grouped(ax, cats, [ch.loc[(2025, c), "ProfitMargin"] for c in cats], [ch.loc[(2026, c), "ProfitMargin"] for c in cats])
    legend_years(ax)
    for i, c in enumerate(cats):
        ax.text(i, -0.03, f"revenue share\n{pct(ch.loc[(2025, c), 'RevShare'], 0)} → {pct(ch.loc[(2026, c), 'RevShare'], 0)}",
                ha="center", va="center", fontsize=10, color=MUTED)
    ax.spines["bottom"].set_visible(False)
    ax.set_ylim(-0.045, 0.17)
    ax.axhline(0, color="#B8B0A0", lw=1)
    save(fig, "02_channel_margin.png")
    K["channel"] = ch.round(4).reset_index().to_dict("records")

    # ---------------------------------------------------------------- 3 category gross margin
    cg = T["category"]
    cats = list(cg.loc[2026].sort_values("NetRevenue", ascending=False).index)
    short = {"Smartphones and Tablets": "Smartphones", "Laptops and Computers": "Laptops", "TVs and Home Entertainment": "TVs",
             "Audio and Wearables": "Audio", "Smart Home and Security": "Smart Home", "Power and Accessories": "Accessories"}
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    grouped(ax, [short[c] for c in cats], [cg.loc[(2025, c), "GrossMargin"] for c in cats],
            [cg.loc[(2026, c), "GrossMargin"] for c in cats], horizontal=True)
    for i, c in enumerate(cats):
        pass
    legend_years(ax, "lower right")
    save(fig, "03_category_gross_margin.png")

    # ---------------------------------------------------------------- 4 price vs cost index
    idx = T["price_cost_index"]
    al = idx[idx.Group == "All products"].copy()
    fig, ax = plt.subplots(figsize=(11, 4.0))
    xs = np.arange(len(al))
    ax.plot(xs, al.CostIndex, color=ACCENT, lw=2.5)
    ax.plot(xs, al.PriceIndex, color=PRIMARY, lw=2.5)
    ax.text(xs[-1] + 0.3, al.CostIndex.iloc[-1], f"Supplier cost  {al.CostIndex.iloc[-1] - 1:+.1%}", va="center", fontsize=12, fontweight="bold")
    ax.text(xs[-1] + 0.3, al.PriceIndex.iloc[-1] - 0.003, f"Shelf price  {al.PriceIndex.iloc[-1] - 1:+.1%}", va="center", fontsize=12, fontweight="bold", color=PRIMARY)
    ax.set_xticks(xs[::2], [m for m in al.Month][::2], fontsize=9.5, rotation=0)
    ax.set_ylabel("Index, Jan 2025 = 1")
    ax.set_xlim(-0.5, len(al) + 4.5)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.axvspan(-0.5, 11.5, color=TINT, alpha=0.6, lw=0)
    ax.text(5.5, 1.055, "2025: cost and price flat", ha="center", fontsize=11, color=MUTED)
    save(fig, "04_price_vs_cost.png")
    K["index_end"] = {"cost": float(al.CostIndex.iloc[-1]), "price": float(al.PriceIndex.iloc[-1])}

    # ---------------------------------------------------------------- 5 payment margin
    pa = T["payment_all"]
    cats = ["Card", "Cash", "Wallet", "Installments"]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    grouped(ax, cats, [pa.loc[(2025, c), "Margin"] for c in cats], [pa.loc[(2026, c), "Margin"] for c in cats],
            highlight=["Installments"])
    rs = pa.Rev / pa.groupby(level=0).Rev.transform("sum")
    for i, c in enumerate(cats):
        ax.text(i, -0.03, f"revenue share\n{pct(rs.loc[(2025, c)], 0)} → {pct(rs.loc[(2026, c)], 0)}", ha="center", va="center", fontsize=10, color=MUTED)
    ax.spines["bottom"].set_visible(False)
    ax.set_ylim(-0.045, 0.18)
    ax.axhline(0, color="#B8B0A0", lw=1)
    legend_years(ax)
    save(fig, "05_payment_margin.png")
    K["payment"] = {f"{y}_{c}": {"margin": float(pa.loc[(y, c), "Margin"]), "share": float(rs.loc[(y, c)]),
                                 "disc": float(pa.loc[(y, c), "DiscountRate"]), "discEGP": float(pa.loc[(y, c), "DiscountEGP"])}
                    for y in (2025, 2026) for c in cats}

    # ---------------------------------------------------------------- 6 coupon margin (online)
    co = T["coupon_code_online"]
    cats = ["None", "WELCOME10", "EID15"]
    lab = ["No coupon", "WELCOME10", "EID15"]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    v25 = [co.loc[(2025, c), "Margin"] for c in cats]
    v26 = [co.loc[(2026, c), "Margin"] for c in cats]
    x = np.arange(3)
    ax.bar(x - 0.19, v25, 0.35, color=Y25)
    ax.bar(x + 0.19, v26, 0.35, color=[Y26, ACCENT, ACCENT])
    for i in range(3):
        ax.text(x[i] - 0.19, max(v25[i], 0) + 0.003, pct(v25[i]), ha="center", fontsize=10, color=MUTED)
        ax.text(x[i] + 0.19, max(v26[i], 0) + 0.003, pct(v26[i]), ha="center", fontsize=11, fontweight="bold")
    ax.set_xticks(x, lab)
    ax.axhline(0, color="#B8B0A0", lw=1)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.02, 0.14)
    sh = T["coupon_online"]
    ax.text(1.5, 0.125, f"Coupon orders: {pct(sh.loc[(2025, True), 'OrderShare'], 0)} → {pct(sh.loc[(2026, True), 'OrderShare'], 0)} of online orders",
            ha="center", fontsize=10.5, color=MUTED)
    legend_years(ax, "upper left")
    save(fig, "06_coupon_margin.png")
    K["coupon"] = co.round(4).reset_index().to_dict("records")

    # ---------------------------------------------------------------- 7 delivery
    sc = T["ship_city"]
    cats = ["Cairo", "Giza", "Alexandria", "Mansoura", "Assiut"]
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    grouped(ax, cats, [sc.loc[(2025, c), "ShipPerOrder"] for c in cats], [sc.loc[(2026, c), "ShipPerOrder"] for c in cats],
            fmt=lambda v: f"{v:.0f}", highlight=["Mansoura", "Assiut"])
    legend_years(ax, "upper left")
    save(fig, "07_shipping_city.png")
    sca = T["ship_category"]
    cats = list(sca.loc[2026].sort_values("ShipPerOrder").index)
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    grouped(ax, [short[c] for c in cats], [sca.loc[(2025, c), "ShipPerOrder"] for c in cats],
            [sca.loc[(2026, c), "ShipPerOrder"] for c in cats], fmt=lambda v: f"{v:.0f}", horizontal=True, highlight=["TVs"])
    legend_years(ax, "lower right")
    save(fig, "08_shipping_category.png")

    # ---------------------------------------------------------------- 9 returns
    rc = T["return_category"]
    hc = T["handling_category"]
    cats = list(rc.loc[2026].sort_values("ReturnRate", ascending=False).index)
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    grouped(ax, [short[c] for c in cats], [rc.loc[(2025, c), "ReturnRate"] for c in cats],
            [rc.loc[(2026, c), "ReturnRate"] for c in cats], horizontal=True, highlight=["Smartphones", "TVs"])
    legend_years(ax, "lower right")
    save(fig, "09_return_rate.png")
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    cats2 = list(hc.loc[2026].sort_values("Handling", ascending=False).index)
    grouped(ax, [short[c] for c in cats2], [hc.loc[(2025, c), "Handling"] / 1000 for c in cats2],
            [hc.loc[(2026, c), "Handling"] / 1000 for c in cats2], fmt=lambda v: f"{v:,.0f}K", horizontal=True,
            highlight=["Smartphones", "TVs"])
    legend_years(ax, "lower right")
    save(fig, "10_handling_cost.png")

    # ---------------------------------------------------------------- 11 segments & signups
    sg = T["segments"].reindex(["Champions", "Loyal", "New", "At risk", "Lost"])
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    x = np.arange(5)
    ax.bar(x - 0.19, sg.CustShare, 0.35, color=Y25)
    ax.bar(x + 0.19, sg.RevShare, 0.35, color=[ACCENT, Y26, Y26, Y26, Y26])
    for i in range(5):
        ax.text(x[i] - 0.19, sg.CustShare.iloc[i] + 0.008, pct(sg.CustShare.iloc[i], 0), ha="center", fontsize=10, color=MUTED)
        ax.text(x[i] + 0.19, sg.RevShare.iloc[i] + 0.008, pct(sg.RevShare.iloc[i], 0), ha="center", fontsize=11, fontweight="bold")
    ax.set_xticks(x, [f"{s}\n{n:,}" for s, n in zip(sg.index, sg.Customers)])
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=Y25, label="Share of customers"), Patch(color=Y26, label="Share of revenue")], frameon=False, loc="upper left")
    ax.set_ylim(0, 0.48)
    save(fig, "11_segments.png")
    su = T["signups"]
    order = ["Organic", "Installment Offer", "Social Ads", "Coupon", "Store", "Referral"]
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    grouped(ax, order, [su.loc[s, 2025] for s in order], [su.loc[s, 2026] for s in order], fmt=lambda v: f"{v:,.0f}",
            horizontal=True, highlight=["Installment Offer", "Coupon"])
    legend_years(ax, "lower right")
    save(fig, "12_signups.png")

    # ---------------------------------------------------------------- 13 stores vs fixed cost
    st = T["stores"]
    s26 = st.loc[2026].sort_values("Profit", ascending=True)
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    y = np.arange(len(s26))
    a25 = st.loc[2025].reindex(s26.index).Profit * 12 / 11
    a26 = s26.Profit * 12 / 11
    ax.barh(y + 0.19, a25 / 1000, 0.35, color=Y25)
    ax.barh(y - 0.19, a26 / 1000, 0.35, color=Y26)
    for i in range(len(y)):
        ax.text(a26.iloc[i] / 1000 + 8, y[i] - 0.19, f"{a26.iloc[i] / 1000:,.0f}K", va="center", fontsize=10.5, fontweight="bold")
    ax.axvline(900, color=ACCENT, lw=2.5)
    ax.text(915, 3.5, "Fixed cost\nof a store:\nEGP 900K\na year", fontsize=10.5, color=INK, va="center")
    ax.set_yticks(y, s26.index)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_xlim(0, 1120)
    ax.legend(handles=[__import__("matplotlib.patches",fromlist=["Patch"]).Patch(color=Y25,label="2025 (×12/11)"),__import__("matplotlib.patches",fromlist=["Patch"]).Patch(color=Y26,label="2026 (×12/11)")],frameon=False,loc="upper center",bbox_to_anchor=(0.45,0.02),ncol=2)
    save(fig, "13_stores_vs_fixed_cost.png")
    K["stores"] = {"annual26": a26.round(0).to_dict(), "annual25": a25.round(0).to_dict(),
                   "margin26": float(st.loc[2026].Profit.sum() / st.loc[2026].NetRevenue.sum()),
                   "margin25": float(st.loc[2025].Profit.sum() / st.loc[2025].NetRevenue.sum()),
                   "best_margin26": float(st.loc[2026].ProfitMargin.max())}

    # ---------------------------------------------------------------- 14 new store scenarios (same model as Excel New_Store)
    oc = T["online_city"]
    assiut_rev = oc.loc[(2026, "Assiut"), "NetRevenue"] * 12 / 11
    assiut_m = oc.loc[(2026, "Assiut"), "ProfitMargin"]
    cairo = st.loc[2026].loc[["Maadi", "Nasr City", "New Cairo"], "NetRevenue"].mean() * 12 / 11
    m_avg, m_best = K["stores"]["margin26"], K["stores"]["best_margin26"]
    scen = [("Assiut · cautious", assiut_rev, 0.5, 1.0, m_avg), ("Assiut · base", assiut_rev, 1.25, 0.8, m_avg),
            ("Assiut · optimistic", assiut_rev, 2.0, 0.5, m_best), ("4th Cairo · cautious", cairo, 0.7, 0.4, m_avg),
            ("4th Cairo · base", cairo, 0.85, 0.25, m_avg), ("4th Cairo · optimistic", cairo, 1.0, 0.1, m_best)]
    out = []
    for n, base, mult, moved, m in scen:
        rev = base * mult
        new = rev * (1 - moved) * m + (rev * moved * (m - assiut_m) if n.startswith("Assiut") else 0)
        out.append((n, rev, new, new - 900000))
    K["new_store"] = {"assiut_rev": assiut_rev, "assiut_margin": assiut_m, "cairo_avg_rev": cairo,
                      "breakeven_rev": 900000 / m_avg, "scenarios": out}
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    names = [o[0] for o in out][::-1]
    vals = [o[3] / 1000 for o in out][::-1]
    yy = np.arange(len(names))
    ax.barh(yy, vals, 0.55, color=[Y26 if v >= 0 else "#B8B0A0" for v in vals])
    for i, v in enumerate(vals):
        ax.text(v + (12 if v >= 0 else -12), yy[i], f"{v:+,.0f}K", va="center", ha="left" if v >= 0 else "right", fontsize=11, fontweight="bold")
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(yy, names)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(-1000, 350)
    ax.text(-990, len(names) - 0.4, "New profit a year minus EGP 900K fixed cost", fontsize=10.5, color=MUTED)
    save(fig, "14_new_store_scenarios.png")

    # ---------------------------------------------------------------- 15 monthly discount
    dm = T["cost_share_month_cat"].reset_index()
    dm["Y"] = dm.OrderDate.dt.year
    dm["M"] = dm.OrderDate.dt.month
    mm = dm.groupby(["Y", "M"]).agg(Rev=("Rev", "sum"), GrossRev=("GrossRev", "sum")).reset_index()
    mm["Disc"] = 1 - mm.Rev / mm.GrossRev
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for yv, col in [(2025, Y25), (2026, Y26)]:
        d = mm[mm.Y == yv]
        ax.plot(d.M, d.Disc, color=col, lw=2.5, marker="o", ms=5)
        ax.text(11.25, d.Disc.iloc[-1], f"{yv}", va="center", fontsize=11, fontweight="bold", color=col)
    ax.set_xticks(range(1, 12), ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N"])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_ylabel("Discount as % of shelf price")
    save(fig, "15_discount_monthly.png")

    # ---------------------------------------------------------------- Power BI page previews
    mt = T["monthly"].copy()
    mt = mt[[p.month <= 11 for p in mt.index]]
    hd = T["headline"]

    def card(ax, title, value, sub=None):
        ax.set_facecolor("white")
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.text(0.06, 0.72, title, fontsize=10, color=MUTED, transform=ax.transAxes)
        ax.text(0.06, 0.28, value, fontsize=20, fontweight="bold", color=PRIMARY, transform=ax.transAxes)
        if sub:
            ax.text(0.06, 0.08, sub, fontsize=8.5, color=MUTED, transform=ax.transAxes)

    def page(title):
        fig = plt.figure(figsize=(16, 9))
        fig.text(0.02, 0.955, title, fontsize=22, fontweight="bold", color=PRIMARY)
        fig.text(0.02, 0.925, "Jan–Nov 2026 vs Jan–Nov 2025 · EGP · preview of the Power BI page built from the same measures",
                 fontsize=10.5, color=MUTED)
        return fig

    fig = page("Sales up 30.7%, profit flat: where does the money go?")
    cards = [("Net revenue 2026", f"{hd.NetRevenue[2026] / 1e6:,.1f}M"),
             ("Revenue growth vs 2025", f"{hd.NetRevenue[2026] / hd.NetRevenue[2025] - 1:+.1%}"),
             ("Profit 2026", f"{hd.Profit[2026] / 1e6:,.2f}M"),
             ("Profit growth vs 2025", f"{hd.Profit[2026] / hd.Profit[2025] - 1:+.1%}"),
             ("Profit margin 2026", pct(hd.ProfitMargin[2026]), f"2025: {pct(hd.ProfitMargin[2025])}")]
    for i, cdef in enumerate(cards):
        card(fig.add_axes([0.02 + i * 0.196, 0.76, 0.18, 0.13]), *cdef)
    ax = fig.add_axes([0.04, 0.2, 0.44, 0.48])
    lbl = [str(p) for p in mt.index]
    ax.plot(range(len(mt)), mt.NetRevenue / 1e6, color=PRIMARY, lw=2.5, marker="o", ms=4)
    ax.set_xticks(range(0, len(mt), 2), lbl[::2], fontsize=8.5, rotation=45)
    ax.set_title("How did net revenue move month by month? (EGP M)", loc="left", fontsize=12, fontweight="bold")
    ax.grid(axis="y", color=GRID)
    ax = fig.add_axes([0.54, 0.2, 0.44, 0.48])
    ax.plot(range(len(mt)), mt.GrossMargin, color=Y25, lw=2.5, marker="o", ms=4, label="Gross margin")
    ax.plot(range(len(mt)), mt.ProfitMargin, color=PRIMARY, lw=2.5, marker="o", ms=4, label="Profit margin")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_xticks(range(0, len(mt), 2), lbl[::2], fontsize=8.5, rotation=45)
    ax.set_title("Did the margin fall all year, or in some months?", loc="left", fontsize=12, fontweight="bold")
    ax.legend(frameon=False)
    ax.grid(axis="y", color=GRID)
    for i, s in enumerate(["Year", "Channel", "Category", "City"]):
        a2 = fig.add_axes([0.02 + i * 0.245, 0.04, 0.23, 0.06])
        card(a2, "Slicer", s)
    save(fig, "Page1_Overview.png", PV)

    fig = page("Where the margin goes: every channel and category lost margin")
    for (img, pos, t) in [("02_channel_margin.png", [0.02, 0.47, 0.47, 0.42], "Which channel lost the most margin?"),
                          ("03_category_gross_margin.png", [0.51, 0.47, 0.47, 0.42], "Which categories earn, and which lost margin? (gross margin)"),
                          ("05_payment_margin.png", [0.02, 0.02, 0.47, 0.42], "Do installment orders pay back?"),
                          ("07_shipping_city.png", [0.51, 0.02, 0.47, 0.42], "Where is delivery expensive? (EGP per order)")]:
        ax = fig.add_axes(pos)
        ax.imshow(plt.imread(os.path.join(CH, img)))
        ax.axis("off")
        ax.set_title(t, loc="left", fontsize=12, fontweight="bold")
    save(fig, "Page2_Where_the_margin_goes.png", PV)

    fig = page("Customers and stores: who comes back, and does a store pay?")
    on = T["headline_source"]
    cards = [("Online share of revenue 2026", pct(on.loc[(2026, "Online"), "NetRevenue"] / hd.NetRevenue[2026])),
             ("Online orders with a coupon 2026", pct(T["coupon_online"].loc[(2026, True), "OrderShare"])),
             ("Return rate 2026", pct(T["return_total"].ReturnRate[2026])),
             ("Repeat customer rate", pct(res["repeat_rate"]))]
    for i, cdef in enumerate(cards):
        card(fig.add_axes([0.02 + i * 0.245, 0.76, 0.23, 0.13]), *cdef)
    for (img, pos, t) in [("13_stores_vs_fixed_cost.png", [0.02, 0.03, 0.47, 0.68], "How does each store perform? Profit before fixed costs"),
                          ("09_return_rate.png", [0.51, 0.03, 0.47, 0.68], "Which categories come back most?")]:
        ax = fig.add_axes(pos)
        ax.imshow(plt.imread(os.path.join(CH, img)))
        ax.axis("off")
        ax.set_title(t, loc="left", fontsize=12, fontweight="bold")
    save(fig, "Page3_Customers_and_stores.png", PV)

    K["headline"] = {k: {kk: float(vv) for kk, vv in v.items()} for k, v in hd.to_dict("index").items()}
    K["res"] = res
    with open(os.path.join(HERE, "..", "data_clean", "analysis", "deck_numbers.json"), "w") as f:
        json.dump(K, f, indent=1, default=lambda o: float(o) if hasattr(o, "__float__") else str(o))
    print(json.dumps({k: K[k] for k in ["bridge", "index_end", "stores", "new_store"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
