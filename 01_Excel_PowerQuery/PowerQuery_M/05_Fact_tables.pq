// Orders_All  (expected after cleaning: 27,917 rows)
let
    On       = Table.AddColumn(DB_Orders, "SourceSystem", each "Online", type text),
    Off      = Table.AddColumn(Branch_Orders, "SourceSystem", each "Offline", type text),
    Appended = Table.Combine({On, Off}),
    Status   = Table.TransformColumns(Appended, {{"Status", each Text.Proper(Text.Trim(_)), type text}}),
    StatusFix= Table.ReplaceValue(Status, "Canceled", "Cancelled", Replacer.ReplaceValue, {"Status"}),
    City     = Table.TransformColumns(StatusFix, {{"DeliveryCity", each if _ = null or Text.Trim(_) = "" then null else Text.Proper(Text.Trim(_)), type nullable text}}),
    CityFix  = Table.ReplaceValue(City, "Alex", "Alexandria", Replacer.ReplaceValue, {"DeliveryCity"}),
    Pay      = Table.TransformColumns(CityFix, {{"Payment", Text.Trim, type text}}),
    PayFix   = Table.ReplaceValue(Pay, "Installment", "Installments", Replacer.ReplaceValue, {"Payment"}),
    Coupon   = Table.TransformColumns(PayFix, {{"CouponCode", each if _ = null or Text.Trim(_) = "" then null else Text.Trim(_), type nullable text}}),
    NoTest   = Table.SelectRows(Coupon, each not Text.Contains([OrderID], "-T")),
    Year     = Table.AddColumn(NoTest, "Year", each Date.Year([OrderDate]), Int64.Type),
    Month    = Table.AddColumn(Year, "MonthNo", each Date.Month([OrderDate]), Int64.Type)
in  Month

// Returns_All  (expected: 3,161 rows)
let
    On       = Table.AddColumn(DB_Returns, "SourceSystem", each "Online", type text),
    Off      = Table.AddColumn(Branch_Returns, "SourceSystem", each "Offline", type text),
    Appended = Table.Combine({On, Off}),
    Reason   = Table.TransformColumns(Appended, {{"Reason", each let t = Text.Trim(_) in Text.Upper(Text.Start(t, 1)) & Text.Lower(Text.Middle(t, 1)), type text}}),
    Matched  = Table.SelectRows(Reason, each not Text.Contains([OrderID], "-T"))
in  Matched

// OrderItems_All  (expected: 44,931 appended -> 44,050 after duplicates -> 43,980 after TEST lines)
let
    On       = Table.AddColumn(DB_OrderItems, "SourceSystem", each "Online", type text),
    Off      = Table.AddColumn(Branch_OrderItems, "SourceSystem", each "Offline", type text),
    Appended = Table.Combine({On, Off}),
    Dedup    = Table.Distinct(Appended, {"OrderID", "ProductID", "Quantity", "UnitPrice", "Discount"}),
    // keep only lines whose order survived cleaning (drops the TEST orders' lines)
    JoinOrd  = Table.NestedJoin(Dedup, {"OrderID"}, Orders_All, {"OrderID"}, "O", JoinKind.Inner),
    OrdDate  = Table.ExpandTableColumn(JoinOrd, "O", {"OrderDate"}, {"OrderDate"}),
    Key      = Table.AddColumn(OrdDate, "ProductKey", each [ProductID] & "|" & Date.ToText([OrderDate], "yyyy-MM"), type text),
    JoinProd = Table.NestedJoin(Key, {"ProductKey"}, Products_Clean, {"ProductKey"}, "P", JoinKind.LeftOuter),
    Cost     = Table.ExpandTableColumn(JoinProd, "P", {"CostPrice"}, {"CostPrice"}),
    LineNet  = Table.AddColumn(Cost, "LineNet", each [Quantity] * [UnitPrice] * (1 - [Discount]), type number),
    LineCost = Table.AddColumn(LineNet, "LineCost", each [Quantity] * [CostPrice], type number),
    JoinRet  = Table.NestedJoin(LineCost, {"OrderID", "ProductID"}, Returns_All, {"OrderID", "ProductID"}, "R", JoinKind.LeftOuter),
    IsRet    = Table.AddColumn(JoinRet, "IsReturned", each if Table.RowCount([R]) > 0 then 1 else 0, Int64.Type),
    Clean    = Table.RemoveColumns(IsRet, {"R", "OrderDate", "CostPrice"})
in  Clean
