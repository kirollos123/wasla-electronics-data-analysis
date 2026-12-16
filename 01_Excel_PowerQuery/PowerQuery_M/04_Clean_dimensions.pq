// Customers_Clean
let
    NoTest  = Table.SelectRows(DB_Customers, each not Text.StartsWith([CustomerID], "C9") and Text.Upper(Text.Trim([Name])) <> "TEST"),
    City    = Table.TransformColumns(NoTest, {{"City", each Text.Proper(Text.Trim(_)), type text}}),
    CityFix = Table.ReplaceValue(City, "Alex", "Alexandria", Replacer.ReplaceValue, {"City"}),   // ReplaceValue = whole cell, so "Alexandria" is not touched
    Source  = Table.TransformColumns(CityFix, {{"SignUpSource", each if _ = null or Text.Trim(_) = "" then "Unknown" else Text.Trim(_), type text}})
in  Source

// Products_Clean
let
    Cat     = Table.TransformColumns(DB_Products, {{"Category", each Text.Combine(List.Select(Text.Split(Text.Replace(Text.Trim(_), "&", "and"), " "), each _ <> ""), " "), type text}}),
    Brand   = Table.ReplaceValue(Table.TransformColumns(Cat, {{"Brand", Text.Trim, type text}}), "Aple", "Apple", Replacer.ReplaceValue, {"Brand"}),
    Brand2  = Table.ReplaceValue(Brand, "Samsong", "Samsung", Replacer.ReplaceValue, {"Brand"}),
    Brand3  = Table.ReplaceValue(Brand2, "Xiomi", "Xiaomi", Replacer.ReplaceValue, {"Brand"}),
    Key     = Table.AddColumn(Brand3, "ProductKey", each [ProductID] & "|" & Date.ToText([Month], "yyyy-MM"), type text)
in  Key

// Stores_Clean
let Source = DB_Stores in Source
