"""Build the Phase 4 Power BI project (PBIP): semantic model (model.bim) + 3-page report (report.json).

Open Wasla_Dashboard.pbip in Power BI Desktop (Windows). First set the DataFolder parameter
(Transform data > Edit parameters) to the full path of the data_clean folder, then Refresh.
"""
import json
import os
import shutil
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
PBI = os.path.join(HERE, "..", "04_PowerBI")
NAME = "Wasla_Dashboard"
DEFAULT_FOLDER = r"C:\Wasla\Wasla_Deliverables\data_clean"

# ----------------------------------------------------------------------------- semantic model


def csv_partition(table, file, types, extra=""):
    t = ", ".join(f'{{"{c}", {ty}}}' for c, ty in types)
    m = [
        "let",
        f'    Source = Csv.Document(File.Contents(DataFolder & "\\{file}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        '    Blanks = Table.TransformColumns(Promoted, {}, each if _ = "" then null else _),',
        f'    Typed = Table.TransformColumnTypes(Blanks, {{{t}}}, "en-US"){"," if extra else ""}',
    ]
    if extra:
        m += [extra]
    m += ["in", "    Result" if extra else "    Typed"]
    return [{"name": table, "mode": "import", "source": {"type": "m", "expression": m}}]


TYPE_MAP = {"type text": "string", "Int64.Type": "int64", "type number": "double", "type date": "dateTime"}


def cols(types, extra_cols=()):
    out = []
    for c, ty in list(types) + list(extra_cols):
        d = {"name": c, "dataType": TYPE_MAP[ty], "sourceColumn": c, "summarizeBy": "none"}
        if ty == "type date":
            d["formatString"] = "yyyy-mm-dd"
        if c in ("LineNet", "LineCost", "ShippingCost", "HandlingCost", "Quantity", "CostPrice", "UnitPrice"):
            d["summarizeBy"] = "sum"
        out.append(d)
    return out


orders_types = [("OrderID", "type text"), ("CustomerID", "type text"), ("OrderDate", "type date"), ("Channel", "type text"),
                ("StoreName", "type text"), ("DeliveryCity", "type text"), ("Payment", "type text"),
                ("CouponCode", "type text"), ("Status", "type text"), ("ShippingCost", "Int64.Type"),
                ("SourceSystem", "type text")]
orders_extra = """    WithStore = Table.NestedJoin(Typed, {"StoreName"}, Stores, {"StoreName"}, "S", JoinKind.LeftOuter),
    StoreCity = Table.ExpandTableColumn(WithStore, "S", {"City"}, {"StoreCity"}),
    City = Table.AddColumn(StoreCity, "City", each if [DeliveryCity] <> null then [DeliveryCity] else [StoreCity], type text),
    Coupon = Table.AddColumn(City, "HasCoupon", each if [CouponCode] = null then 0 else 1, Int64.Type),
    Result = Table.RemoveColumns(Coupon, {"StoreCity"})"""
items_types = [("OrderID", "type text"), ("ProductID", "type text"), ("Quantity", "Int64.Type"), ("UnitPrice", "Int64.Type"),
               ("Discount", "type number"), ("SourceSystem", "type text"), ("ProductKey", "type text"),
               ("LineNet", "type number"), ("LineCost", "type number"), ("IsReturned", "Int64.Type")]
returns_types = [("OrderID", "type text"), ("ProductID", "type text"), ("Quantity", "Int64.Type"), ("ReturnDate", "type date"),
                 ("Reason", "type text"), ("HandlingCost", "Int64.Type"), ("SourceSystem", "type text")]
cust_types = [("CustomerID", "type text"), ("Name", "type text"), ("City", "type text"), ("SignUpDate", "type date"),
              ("SignUpSource", "type text")]
prod_types = [("ProductID", "type text"), ("ProductName", "type text"), ("Category", "type text"), ("Brand", "type text"),
              ("Month", "type date"), ("CostPrice", "Int64.Type"), ("ProductKey", "type text")]
store_types = [("StoreName", "type text"), ("City", "type text"), ("OpenDate", "type date")]

date_m = [
    "let",
    "    Dates = List.Dates(#date(2025, 1, 1), Duration.Days(#date(2026, 12, 31) - #date(2025, 1, 1)) + 1, #duration(1, 0, 0, 0)),",
    '    T = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),',
    '    Typed = Table.TransformColumnTypes(T, {{"Date", type date}}),',
    '    Year = Table.AddColumn(Typed, "Year", each Date.Year([Date]), Int64.Type),',
    '    MonthNo = Table.AddColumn(Year, "MonthNo", each Date.Month([Date]), Int64.Type),',
    '    Month = Table.AddColumn(MonthNo, "Month", each Date.ToText([Date], "yyyy-MM"), type text),',
    '    MonthName = Table.AddColumn(Month, "MonthName", each Date.ToText([Date], "MMM"), type text),',
    '    Quarter = Table.AddColumn(MonthName, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text)',
    "in",
    "    Quarter",
]

JN = "KEEPFILTERS ( 'Date'[MonthNo] <= 11 )"
measures = [
    ("Net Revenue", f"CALCULATE ( SUM ( OrderItems[LineNet] ), OrderItems[IsReturned] = 0, Orders[Status] = \"Completed\", {JN} )", "#,0"),
    ("Product Cost", f"CALCULATE ( SUM ( OrderItems[LineCost] ), OrderItems[IsReturned] = 0, Orders[Status] = \"Completed\", {JN} )", "#,0"),
    ("Shipping Cost", f"CALCULATE ( SUM ( Orders[ShippingCost] ), {JN} )", "#,0"),
    ("Handling Cost", f"CALCULATE ( SUM ( Returns[HandlingCost] ), {JN} )", "#,0"),
    ("Gross Profit", "[Net Revenue] - [Product Cost]", "#,0"),
    ("Profit", "[Net Revenue] - [Product Cost] - [Shipping Cost] - [Handling Cost]", "#,0"),
    ("Profit Margin %", "DIVIDE ( [Profit], [Net Revenue] )", "0.0%"),
    ("Gross Margin %", "DIVIDE ( [Net Revenue] - [Product Cost], [Net Revenue] )", "0.0%"),
    ("Net Revenue SPLY", "CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )", "#,0"),
    ("Revenue Growth %", "DIVIDE ( [Net Revenue] - [Net Revenue SPLY], [Net Revenue SPLY] )", "+0.0%;-0.0%"),
    ("Online Share %", "DIVIDE ( CALCULATE ( [Net Revenue], Orders[SourceSystem] = \"Online\" ), CALCULATE ( [Net Revenue], REMOVEFILTERS ( Orders[SourceSystem] ), REMOVEFILTERS ( Orders[Channel] ) ) )", "0.0%"),
    ("Coupon Orders Share %", f"DIVIDE ( CALCULATE ( COUNTROWS ( Orders ), Orders[HasCoupon] = 1, Orders[SourceSystem] = \"Online\", {JN} ), CALCULATE ( COUNTROWS ( Orders ), Orders[SourceSystem] = \"Online\", {JN} ) )", "0.0%"),
    ("Return Rate %", f"DIVIDE ( CALCULATE ( COUNTROWS ( OrderItems ), OrderItems[IsReturned] = 1, Orders[Status] = \"Completed\", {JN} ), CALCULATE ( COUNTROWS ( OrderItems ), Orders[Status] = \"Completed\", {JN} ) )", "0.0%"),
    ("Orders", f"CALCULATE ( COUNTROWS ( Orders ), {JN} )", "#,0"),
    ("Shipping per Order", "DIVIDE ( [Shipping Cost], [Orders] )", "#,0.0"),
    ("Store Profit", "CALCULATE ( [Profit], Orders[SourceSystem] = \"Offline\" )", "#,0"),
    ("Repeat Customer Rate", "VAR c = ADDCOLUMNS ( VALUES ( Orders[CustomerID] ), \"@done\", CALCULATE ( COUNTROWS ( Orders ), Orders[Status] = \"Completed\" ) ) RETURN DIVIDE ( COUNTROWS ( FILTER ( c, [@done] >= 2 ) ), COUNTROWS ( c ) )", "0.0%"),
    ("Net Revenue 2025", "CALCULATE ( [Net Revenue], 'Date'[Year] = 2025 )", "#,0"),
    ("Net Revenue 2026", "CALCULATE ( [Net Revenue], 'Date'[Year] = 2026 )", "#,0"),
    ("Profit 2025", "CALCULATE ( [Profit], 'Date'[Year] = 2025 )", "#,0"),
    ("Profit 2026", "CALCULATE ( [Profit], 'Date'[Year] = 2026 )", "#,0"),
    ("Profit Margin 2025", "CALCULATE ( [Profit Margin %], 'Date'[Year] = 2025 )", "0.0%"),
    ("Profit Margin 2026", "CALCULATE ( [Profit Margin %], 'Date'[Year] = 2026 )", "0.0%"),
    ("Revenue Growth 2026 vs 2025", "DIVIDE ( [Net Revenue 2026], [Net Revenue 2025] ) - 1", "+0.0%;-0.0%"),
    ("Profit Growth 2026 vs 2025", "DIVIDE ( [Profit 2026], [Profit 2025] ) - 1", "+0.0%;-0.0%"),
    ("Online Share 2026", "CALCULATE ( [Online Share %], 'Date'[Year] = 2026 )", "0.0%"),
    ("Coupon Orders Share 2026", "CALCULATE ( [Coupon Orders Share %], 'Date'[Year] = 2026 )", "0.0%"),
    ("Return Rate 2026", "CALCULATE ( [Return Rate %], 'Date'[Year] = 2026 )", "0.0%"),
]

model = {
    "compatibilityLevel": 1567,
    "model": {
        "culture": "en-US",
        "defaultPowerBIDataSourceVersion": "powerBI_V3",
        "sourceQueryCulture": "en-US",
        "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
        "expressions": [{
            "name": "DataFolder", "kind": "m",
            "expression": [f'"{DEFAULT_FOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'],
        }],
        "tables": [
            {"name": "Orders", "columns": cols(orders_types, [("City", "type text"), ("HasCoupon", "Int64.Type")]),
             "partitions": csv_partition("Orders", "Orders_All.csv", orders_types, orders_extra)},
            {"name": "OrderItems", "columns": cols(items_types), "partitions": csv_partition("OrderItems", "OrderItems_All.csv", items_types)},
            {"name": "Returns", "columns": cols(returns_types), "partitions": csv_partition("Returns", "Returns_All.csv", returns_types)},
            {"name": "Customers", "columns": cols(cust_types), "partitions": csv_partition("Customers", "Customers.csv", cust_types)},
            {"name": "Products", "columns": cols(prod_types), "partitions": csv_partition("Products", "Products.csv", prod_types)},
            {"name": "Stores", "columns": cols(store_types), "partitions": csv_partition("Stores", "Stores.csv", store_types)},
            {"name": "Date", "dataCategory": "Time",
             "columns": [{"name": "Date", "dataType": "dateTime", "sourceColumn": "Date", "isKey": True, "formatString": "yyyy-mm-dd", "summarizeBy": "none"},
                         {"name": "Year", "dataType": "int64", "sourceColumn": "Year", "summarizeBy": "none"},
                         {"name": "MonthNo", "dataType": "int64", "sourceColumn": "MonthNo", "summarizeBy": "none"},
                         {"name": "Month", "dataType": "string", "sourceColumn": "Month", "summarizeBy": "none"},
                         {"name": "MonthName", "dataType": "string", "sourceColumn": "MonthName", "summarizeBy": "none", "sortByColumn": "MonthNo"},
                         {"name": "Quarter", "dataType": "string", "sourceColumn": "Quarter", "summarizeBy": "none"}],
             "partitions": [{"name": "Date", "mode": "import", "source": {"type": "m", "expression": date_m}}]},
            {"name": "_Measures",
             "columns": [{"name": "Value", "dataType": "int64", "sourceColumn": "Value", "isHidden": True, "summarizeBy": "none"}],
             "partitions": [{"name": "_Measures", "mode": "import", "source": {"type": "m", "expression": [
                 "let", '    Source = #table(type table [Value = Int64.Type], {{1}})', "in", "    Source"]}}],
             "measures": [{"name": n, "expression": e, "formatString": f} for n, e, f in measures]},
        ],
        "relationships": [
            {"name": "Customers_Orders", "fromTable": "Orders", "fromColumn": "CustomerID", "toTable": "Customers", "toColumn": "CustomerID"},
            {"name": "Stores_Orders", "fromTable": "Orders", "fromColumn": "StoreName", "toTable": "Stores", "toColumn": "StoreName"},
            {"name": "Orders_OrderItems", "fromTable": "OrderItems", "fromColumn": "OrderID", "toTable": "Orders", "toColumn": "OrderID"},
            {"name": "Orders_Returns", "fromTable": "Returns", "fromColumn": "OrderID", "toTable": "Orders", "toColumn": "OrderID"},
            {"name": "Products_OrderItems", "fromTable": "OrderItems", "fromColumn": "ProductKey", "toTable": "Products", "toColumn": "ProductKey"},
            {"name": "Date_Orders", "fromTable": "Orders", "fromColumn": "OrderDate", "toTable": "Date", "toColumn": "Date"},
        ],
        "annotations": [{"name": "PBI_QueryOrder", "value": json.dumps(["DataFolder", "Stores", "Orders", "OrderItems", "Returns", "Customers", "Products", "Date", "_Measures"])}],
    },
}

# ----------------------------------------------------------------------------- report

ALIAS = {"Orders": "o", "OrderItems": "i", "Returns": "r", "Customers": "c", "Products": "p", "Stores": "s", "Date": "d", "_Measures": "m"}


def field(entity, prop, measure=False):
    a = ALIAS[entity]
    key = "Measure" if measure else "Column"
    return {key: {"Expression": {"SourceRef": {"Source": a}}, "Property": prop}, "Name": f"{entity}.{prop}"}


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def visual(vtype, x, y, w, h, roles, title=None, objects=None, z=0):
    """roles: {role: [(entity, prop, is_measure), ...]}"""
    ents, select, proj = [], [], {}
    for role, fields in roles.items():
        proj[role] = []
        for (e, p, m) in fields:
            if e not in ents:
                ents.append(e)
            f = field(e, p, m)
            if f["Name"] not in [s["Name"] for s in select]:
                select.append(f)
            proj[role].append({"queryRef": f["Name"], **({"active": True} if role == "Category" else {})})
    sv = {"visualType": vtype, "projections": proj,
          "prototypeQuery": {"Version": 2, "From": [{"Name": ALIAS[e], "Entity": e, "Type": 0} for e in ents], "Select": select},
          "drillFilterOtherVisuals": True}
    vc = {}
    if title:
        vc["title"] = [{"properties": {"show": lit("true"), "text": lit("'" + title.replace("'", "''") + "'"),
                                       "fontColor": {"solid": {"color": lit("'#12263A'")}}, "fontSize": lit("12D")}}]
    vc["background"] = [{"properties": {"show": lit("true"), "color": {"solid": {"color": lit("'#FFFFFF'")}}, "transparency": lit("0D")}}]
    sv["vcObjects"] = vc
    if objects:
        sv["objects"] = objects
    name = uuid.uuid4().hex[:20]
    cfg = {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h}}], "singleVisual": sv}
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def textbox(text, x, y, w, h, size=20, color="#0B6B73", bold=True, z=0):
    sv = {"visualType": "textbox", "drillFilterOtherVisuals": True,
          "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": text, "textStyle": {
              "fontWeight": "bold" if bold else "normal", "fontSize": f"{size}pt", "color": color}}]}]}}]}}
    name = uuid.uuid4().hex[:20]
    cfg = {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h}}], "singleVisual": sv}
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def card(measure, x, y, w=236, h=110, title=None):
    return visual("card", x, y, w, h, {"Values": [("_Measures", measure, True)]}, title=title or measure)


def slicer(entity, prop, x, y, w, h, title):
    return visual("slicer", x, y, w, h, {"Values": [(entity, prop, False)]}, title=title,
                  objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}]})


def bars(vtype, cat, meas, x, y, w, h, title, series=("Date", "Year")):
    roles = {"Category": [(cat[0], cat[1], False)], "Y": [("_Measures", meas, True)]}
    if series:
        roles["Series"] = [(series[0], series[1], False)]
    return visual(vtype, x, y, w, h, roles, title=title)


def section(name, ordinal, visuals):
    return {"name": "ReportSection" + uuid.uuid4().hex[:20], "displayName": name, "ordinal": ordinal,
            "visualContainers": [dict(v, z=i * 1000) | {"config": v["config"]} for i, v in enumerate(visuals)],
            "filters": "[]", "config": "{}", "displayOption": 1, "width": 1280, "height": 720}


p1 = [
    textbox("Sales up 30.7%, profit flat: where does the money go?", 20, 8, 1000, 44, 20),
    textbox("Jan–Nov 2026 vs Jan–Nov 2025 · EGP · all measures count January to November only", 20, 50, 900, 26, 10, "#5A6B7B", False),
    card("Net Revenue 2026", 20, 86, title="Net revenue 2026"),
    card("Revenue Growth 2026 vs 2025", 268, 86, title="Revenue growth vs 2025"),
    card("Profit 2026", 516, 86, title="Profit 2026"),
    card("Profit Growth 2026 vs 2025", 764, 86, title="Profit growth vs 2025"),
    card("Profit Margin 2026", 1012, 86, w=248, title="Profit margin 2026 (2025: 12.4%)"),
    visual("lineChart", 20, 210, 610, 330, {"Category": [("Date", "Month", False)], "Y": [("_Measures", "Net Revenue", True)]},
           title="How did net revenue move month by month?"),
    visual("lineChart", 650, 210, 610, 330, {"Category": [("Date", "Month", False)], "Y": [("_Measures", "Profit Margin %", True), ("_Measures", "Gross Margin %", True)]},
           title="Did the margin fall all year, or in some months?"),
    slicer("Date", "Year", 20, 560, 300, 70, "Year"),
    slicer("Orders", "Channel", 333, 560, 300, 70, "Channel"),
    slicer("Products", "Category", 646, 560, 300, 70, "Category"),
    slicer("Orders", "City", 960, 560, 300, 70, "City"),
    textbox("Profit = net revenue − product cost − shipping − return handling. Category slicer: use gross margin (shipping sits on the order).", 20, 650, 1240, 40, 9, "#5A6B7B", False),
]
p2 = [
    textbox("Where the margin goes: every channel and category lost margin", 20, 8, 1100, 44, 20),
    bars("clusteredColumnChart", ("Orders", "Channel"), "Profit Margin %", 20, 70, 610, 300, "Which channel lost the most margin?"),
    bars("clusteredBarChart", ("Products", "Category"), "Gross Margin %", 650, 70, 610, 300, "Which categories earn, and which lost margin? (gross margin)"),
    bars("clusteredColumnChart", ("Orders", "Payment"), "Profit Margin %", 20, 390, 410, 300, "Do installment orders pay back?"),
    bars("clusteredColumnChart", ("Orders", "City"), "Profit Margin %", 445, 390, 410, 300, "Which cities lose margin?"),
    bars("clusteredColumnChart", ("Orders", "City"), "Shipping per Order", 870, 390, 390, 300, "Where is delivery expensive? (EGP per order)"),
]
p3 = [
    textbox("Customers and stores: who comes back, and does a store pay?", 20, 8, 1100, 44, 20),
    card("Online Share 2026", 20, 70, title="Online share of revenue 2026"),
    card("Coupon Orders Share 2026", 268, 70, title="Online orders with a coupon 2026"),
    card("Return Rate 2026", 516, 70, title="Return rate 2026"),
    card("Repeat Customer Rate", 764, 70, w=496, title="Repeat customer rate (2+ completed orders)"),
    bars("clusteredBarChart", ("Stores", "StoreName"), "Store Profit", 20, 200, 610, 300, "How does each store perform? Profit before fixed costs (EGP 900K a year)"),
    bars("clusteredBarChart", ("Products", "Category"), "Return Rate %", 650, 200, 610, 300, "Which categories come back most?"),
    bars("clusteredBarChart", ("Customers", "SignUpSource"), "Repeat Customer Rate", 20, 515, 610, 190, "Which sign-up sources bring customers who come back?", series=None),
    slicer("Date", "Year", 650, 515, 300, 70, "Year"),
    slicer("Orders", "Channel", 960, 515, 300, 70, "Channel"),
]

report = {
    "config": json.dumps({"version": "5.43", "activeSectionIndex": 0, "defaultDrillFilterOtherVisuals": True,
                          "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": 1}}),
    "layoutOptimization": 0,
    "resourcePackages": [],
    "sections": [section("Overview", 0, p1), section("Where the margin goes", 1, p2), section("Customers and stores", 2, p3)],
}

theme = {
    "name": "Wasla",
    "dataColors": ["#0B6B73", "#F2B134", "#12263A", "#7FB3B8", "#C97B2B", "#5A6B7B", "#A7C4C6", "#E4C27A"],
    "background": "#FFFFFF", "foreground": "#12263A", "tableAccent": "#0B6B73",
    "textClasses": {"title": {"fontFace": "Segoe UI Semibold", "color": "#12263A"},
                    "callout": {"fontFace": "Segoe UI Semibold", "color": "#0B6B73"}},
    "visualStyles": {"page": {"*": {"background": [{"color": {"solid": {"color": "#FBF6EC"}}, "transparency": 0}]}}},
}


def main():
    if os.path.exists(os.path.join(PBI, f"{NAME}.Report")):
        shutil.rmtree(os.path.join(PBI, f"{NAME}.Report"))
    if os.path.exists(os.path.join(PBI, f"{NAME}.SemanticModel")):
        shutil.rmtree(os.path.join(PBI, f"{NAME}.SemanticModel"))
    os.makedirs(os.path.join(PBI, f"{NAME}.Report"))
    os.makedirs(os.path.join(PBI, f"{NAME}.SemanticModel"))
    w = lambda p, d: open(os.path.join(PBI, p), "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False))
    w(f"{NAME}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                       "settings": {"enableAutoRecovery": True}})
    w(f"{NAME}.Report/definition.pbir", {"version": "1.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}, "byConnection": None}})
    w(f"{NAME}.Report/report.json", report)
    w(f"{NAME}.SemanticModel/definition.pbism", {"version": "1.0", "settings": {}})
    w(f"{NAME}.SemanticModel/model.bim", model)
    w("Wasla_Theme.json", theme)
    open(os.path.join(PBI, ".gitignore"), "w").write("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")

    # DAX reference
    lines = ["# Wasla dashboard · DAX measures", "",
             "All measures live in the `_Measures` table. Every revenue/cost measure counts **January to November only** "
             "(`KEEPFILTERS('Date'[MonthNo] <= 11)`), so 2026 is always compared with the same months of 2025.", ""]
    for n, e, f in measures:
        lines += [f"## {n}", "", f"Format: `{f}`", "", "```dax", f"{n} =", e, "```", ""]
    open(os.path.join(PBI, "DAX_Measures.md"), "w").write("\n".join(lines))
    print("Power BI project written to", os.path.abspath(PBI))


if __name__ == "__main__":
    main()
