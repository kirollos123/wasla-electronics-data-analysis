// Six queries, each "Connection only". Name each query as in the comment.
// DB_Orders
let
    Source = Sql.Database(ServerName, DatabaseName),
    Data   = Source{[Schema="dbo", Item="Orders"]}[Data],
    Typed  = Table.TransformColumnTypes(Data, {{"OrderID", type text}, {"CustomerID", type text}, {"OrderDate", type date},
              {"Channel", type text}, {"StoreName", type text}, {"DeliveryCity", type text}, {"Payment", type text},
              {"CouponCode", type text}, {"Status", type text}, {"ShippingCost", Int64.Type}})
in  Typed

// DB_OrderItems
let
    Source = Sql.Database(ServerName, DatabaseName),
    Data   = Source{[Schema="dbo", Item="OrderItems"]}[Data],
    Typed  = Table.TransformColumnTypes(Data, {{"OrderID", type text}, {"ProductID", type text}, {"Quantity", Int64.Type},
              {"UnitPrice", Int64.Type}, {"Discount", type number}})
in  Typed

// DB_Returns
let
    Source = Sql.Database(ServerName, DatabaseName),
    Data   = Source{[Schema="dbo", Item="Returns"]}[Data],
    Typed  = Table.TransformColumnTypes(Data, {{"OrderID", type text}, {"ProductID", type text}, {"Quantity", Int64.Type},
              {"ReturnDate", type date}, {"Reason", type text}, {"HandlingCost", Int64.Type}})
in  Typed

// DB_Customers
let
    Source = Sql.Database(ServerName, DatabaseName),
    Data   = Source{[Schema="dbo", Item="Customers"]}[Data],
    Typed  = Table.TransformColumnTypes(Data, {{"CustomerID", type text}, {"Name", type text}, {"City", type text},
              {"SignUpDate", type date}, {"SignUpSource", type text}})
in  Typed

// DB_Products
let
    Source = Sql.Database(ServerName, DatabaseName),
    Data   = Source{[Schema="dbo", Item="Products"]}[Data],
    Typed  = Table.TransformColumnTypes(Data, {{"ProductID", type text}, {"ProductName", type text}, {"Category", type text},
              {"Brand", type text}, {"Month", type date}, {"CostPrice", Int64.Type}})
in  Typed

// DB_Stores
let
    Source = Sql.Database(ServerName, DatabaseName),
    Data   = Source{[Schema="dbo", Item="Stores"]}[Data],
    Typed  = Table.TransformColumnTypes(Data, {{"StoreName", type text}, {"City", type text}, {"OpenDate", type date}})
in  Typed
