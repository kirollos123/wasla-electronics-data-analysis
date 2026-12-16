// Branch_Files (connection only): the 8 workbooks in BranchFolder
let
    Source  = Folder.Files(BranchFolder),
    Xlsx    = Table.SelectRows(Source, each [Extension] = ".xlsx" and not Text.StartsWith([Name], "~$")),
    Books   = Table.AddColumn(Xlsx, "Workbook", each Excel.Workbook([Content], true)),
    Keep    = Table.SelectColumns(Books, {"Name", "Workbook"})
in  Keep

// Branch_Orders (connection only)
let
    Sheets  = Table.AddColumn(Branch_Files, "Data", each [Workbook]{[Item="Orders", Kind="Sheet"]}[Data]),
    Combined= Table.Combine(Sheets[Data]),
    Typed   = Table.TransformColumnTypes(Combined, {{"OrderID", type text}, {"CustomerID", type text}, {"OrderDate", type date},
              {"Channel", type text}, {"StoreName", type text}, {"DeliveryCity", type text}, {"Payment", type text},
              {"CouponCode", type text}, {"Status", type text}, {"ShippingCost", Int64.Type}}, "en-US")
in  Typed

// Branch_OrderItems (connection only) - Discount arrives as text in some rows ("10%", "6% promo")
let
    Sheets  = Table.AddColumn(Branch_Files, "Data", each [Workbook]{[Item="OrderItems", Kind="Sheet"]}[Data]),
    Combined= Table.Combine(Sheets[Data]),
    Disc    = Table.TransformColumns(Combined, {{"Discount", fnParseDiscount, type number}}),
    Typed   = Table.TransformColumnTypes(Disc, {{"OrderID", type text}, {"ProductID", type text}, {"Quantity", Int64.Type},
              {"UnitPrice", Int64.Type}}, "en-US")
in  Typed

// Branch_Returns (connection only)
let
    Sheets  = Table.AddColumn(Branch_Files, "Data", each [Workbook]{[Item="Returns", Kind="Sheet"]}[Data]),
    Combined= Table.Combine(Sheets[Data]),
    Typed   = Table.TransformColumnTypes(Combined, {{"OrderID", type text}, {"ProductID", type text}, {"Quantity", Int64.Type},
              {"ReturnDate", type date}, {"Reason", type text}, {"HandlingCost", Int64.Type}}, "en-US")
in  Typed
