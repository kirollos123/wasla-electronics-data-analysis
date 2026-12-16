/* =====================================================================================
   Wasla Electronics · Phase 2 · SQL analysis of the ONLINE business (Website + App)
   Database : WaslaDB (built by WaslaDB_FULL_Script.sql)          Engine: SQL Server 2017+
   Period   : January to November, 2026 compared with 2025
   Contents : 3 views (clean orders/sales, monthly margin, customer summary)
              6 required queries + 2 extra (installments, Assiut for the new store)

   Same definitions as Phase 1:
     Net revenue  = Quantity x UnitPrice x (1 - Discount), lines of Completed orders NOT in Returns
     Product cost = Quantity x CostPrice of the ORDER month (join on ProductID + month)
     Profit       = Net revenue - product cost - ShippingCost (all orders) - HandlingCost (Returns)
     Shipping and handling are summed at ORDER level and dated by the order date.
   Cleaning done inside the views (the raw tables are never changed):
     Status case/spaces + 'Canceled'; city case/spaces + 'Alex'; 'Installment' -> 'Installments';
     empty coupon -> NULL; TEST orders ('-T') removed; duplicate OrderItems lines removed;
     Category spaces + '&' -> 'and'.
   ===================================================================================== */

USE WaslaDB;
GO

/* -------------------------------------------------------------------------------------
   VIEW 1a · vw_CleanOrders : one clean row per online order (TEST orders removed)
   ------------------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_CleanOrders AS
SELECT
    o.OrderID,
    o.CustomerID,
    o.OrderDate,
    YEAR(o.OrderDate)  AS OrderYear,
    MONTH(o.OrderDate) AS OrderMonth,
    TRIM(o.Channel)    AS Channel,
    CASE UPPER(TRIM(o.DeliveryCity))
        WHEN 'ALEX'       THEN 'Alexandria'
        WHEN 'ALEXANDRIA' THEN 'Alexandria'
        WHEN 'CAIRO'      THEN 'Cairo'
        WHEN 'GIZA'       THEN 'Giza'
        WHEN 'MANSOURA'   THEN 'Mansoura'
        WHEN 'ASSIUT'     THEN 'Assiut'
        ELSE NULLIF(TRIM(o.DeliveryCity), '')
    END AS DeliveryCity,
    CASE WHEN TRIM(o.Payment) IN ('Installment', 'Installments') THEN 'Installments'
         ELSE TRIM(o.Payment) END AS Payment,
    NULLIF(TRIM(o.CouponCode), '') AS CouponCode,
    CASE WHEN NULLIF(TRIM(o.CouponCode), '') IS NULL THEN 0 ELSE 1 END AS HasCoupon,
    CASE WHEN UPPER(TRIM(o.Status)) = 'COMPLETED' THEN 'Completed'
         WHEN UPPER(TRIM(o.Status)) IN ('CANCELLED', 'CANCELED') THEN 'Cancelled'
    END AS Status,
    o.ShippingCost
FROM dbo.Orders AS o
WHERE o.OrderID NOT LIKE '%-T%';
GO

/* -------------------------------------------------------------------------------------
   VIEW 1b · vw_CleanSales : one clean row per order line, with cost, LineNet, IsReturned.
   This is the base of every query below: cleaning is written once.
   ------------------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_CleanSales AS
WITH Lines AS (                                   -- removes the duplicated lines
    SELECT DISTINCT OrderID, ProductID, Quantity, UnitPrice, Discount
    FROM dbo.OrderItems
)
SELECT
    l.OrderID,
    l.ProductID,
    CONCAT(l.ProductID, '|', CONVERT(char(7), o.OrderDate, 126)) AS ProductKey,
    o.CustomerID,
    o.OrderDate,
    o.OrderYear,
    o.OrderMonth,
    o.Channel,
    o.DeliveryCity,
    o.Payment,
    o.HasCoupon,
    o.Status,
    REPLACE(TRIM(p.Category), '&', 'and') AS Category,
    l.Quantity,
    l.UnitPrice,
    l.Discount,
    p.CostPrice,
    CAST(l.Quantity * l.UnitPrice AS bigint)                       AS LineGross,
    CAST(l.Quantity * l.UnitPrice * (1 - l.Discount) AS decimal(18, 2)) AS LineNet,
    CAST(l.Quantity AS bigint) * p.CostPrice                       AS LineCost,
    CASE WHEN EXISTS (SELECT 1 FROM dbo.Returns AS r
                      WHERE r.OrderID = l.OrderID AND r.ProductID = l.ProductID)
         THEN 1 ELSE 0 END                                         AS IsReturned,
    CASE WHEN o.Status = 'Completed'
          AND NOT EXISTS (SELECT 1 FROM dbo.Returns AS r
                          WHERE r.OrderID = l.OrderID AND r.ProductID = l.ProductID)
         THEN 1 ELSE 0 END                                         AS CountsInRevenue
FROM Lines AS l
JOIN dbo.vw_CleanOrders AS o ON o.OrderID = l.OrderID                 -- drops TEST lines
JOIN dbo.Products AS p                                                -- ProductKey join: product + order month
  ON p.ProductID = l.ProductID
 AND p.[Month]   = DATEFROMPARTS(YEAR(o.OrderDate), MONTH(o.OrderDate), 1);
GO

/* -------------------------------------------------------------------------------------
   VIEW 2 · vw_MonthlyMargin : online P&L by month (shipping and handling at order level)
   ------------------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_MonthlyMargin AS
WITH Rev AS (
    SELECT OrderYear, OrderMonth,
           SUM(LineNet)  AS NetRevenue,
           SUM(LineCost) AS ProductCost,
           SUM(LineGross) AS GrossSales
    FROM dbo.vw_CleanSales
    WHERE CountsInRevenue = 1
    GROUP BY OrderYear, OrderMonth
), Ship AS (
    SELECT OrderYear, OrderMonth, SUM(CAST(ShippingCost AS bigint)) AS Shipping
    FROM dbo.vw_CleanOrders
    GROUP BY OrderYear, OrderMonth
), Hand AS (
    SELECT o.OrderYear, o.OrderMonth, SUM(CAST(r.HandlingCost AS bigint)) AS Handling
    FROM dbo.Returns AS r
    JOIN dbo.vw_CleanOrders AS o ON o.OrderID = r.OrderID
    GROUP BY o.OrderYear, o.OrderMonth
)
SELECT
    r.OrderYear, r.OrderMonth,
    DATEFROMPARTS(r.OrderYear, r.OrderMonth, 1) AS MonthStart,
    r.GrossSales, r.NetRevenue, r.ProductCost,
    ISNULL(s.Shipping, 0) AS Shipping,
    ISNULL(h.Handling, 0) AS Handling,
    r.NetRevenue - r.ProductCost - ISNULL(s.Shipping, 0) - ISNULL(h.Handling, 0) AS Profit,
    1 - r.NetRevenue / NULLIF(r.GrossSales, 0) AS DiscountRate,
    (r.NetRevenue - r.ProductCost) / NULLIF(r.NetRevenue, 0) AS GrossMargin,
    (r.NetRevenue - r.ProductCost - ISNULL(s.Shipping, 0) - ISNULL(h.Handling, 0)) / NULLIF(r.NetRevenue, 0) AS ProfitMargin
FROM Rev AS r
LEFT JOIN Ship AS s ON s.OrderYear = r.OrderYear AND s.OrderMonth = r.OrderMonth
LEFT JOIN Hand AS h ON h.OrderYear = r.OrderYear AND h.OrderMonth = r.OrderMonth;
GO

/* -------------------------------------------------------------------------------------
   VIEW 3 · vw_CustomerSummary : one row per online customer (TEST customers removed)
   ------------------------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vw_CustomerSummary AS
WITH Ord AS (
    SELECT CustomerID,
           COUNT(*) AS AllOrders,
           SUM(CASE WHEN Status = 'Completed' THEN 1 ELSE 0 END) AS CompletedOrders,
           MIN(CASE WHEN Status = 'Completed' THEN OrderDate END) AS FirstCompletedOrder,
           MAX(CASE WHEN Status = 'Completed' THEN OrderDate END) AS LastCompletedOrder,
           MAX(CASE WHEN Payment = 'Installments' THEN 1 ELSE 0 END) AS UsedInstallments,
           MAX(HasCoupon) AS UsedCoupon
    FROM dbo.vw_CleanOrders
    GROUP BY CustomerID
), Rev AS (
    SELECT CustomerID, SUM(LineNet) AS NetRevenue
    FROM dbo.vw_CleanSales
    WHERE CountsInRevenue = 1
    GROUP BY CustomerID
)
SELECT
    c.CustomerID,
    CASE UPPER(TRIM(c.City)) WHEN 'ALEX' THEN 'Alexandria' ELSE UPPER(LEFT(TRIM(c.City), 1)) + LOWER(SUBSTRING(TRIM(c.City), 2, 50)) END AS City,
    c.SignUpDate,
    ISNULL(NULLIF(TRIM(c.SignUpSource), ''), 'Unknown') AS SignUpSource,
    o.AllOrders, o.CompletedOrders, o.FirstCompletedOrder, o.LastCompletedOrder,
    o.UsedInstallments, o.UsedCoupon,
    ISNULL(r.NetRevenue, 0) AS NetRevenue,
    CASE WHEN o.CompletedOrders >= 2 THEN 1 ELSE 0 END AS IsRepeat,
    DATEDIFF(day, o.LastCompletedOrder, '2026-12-01') AS RecencyDays
FROM dbo.Customers AS c
JOIN Ord AS o ON o.CustomerID = c.CustomerID
LEFT JOIN Rev AS r ON r.CustomerID = c.CustomerID
WHERE c.CustomerID NOT LIKE 'C9%' AND UPPER(TRIM(c.Name)) <> 'TEST';
GO


/* =====================================================================================
   QUERY 1 · Online net revenue, profit and profit margin, Jan-Nov, 2025 and 2026
   Answers: how did the online business do? (expected online margin 10.5% -> 7.6%)
   ===================================================================================== */
SELECT
    OrderYear,
    SUM(NetRevenue)  AS NetRevenue,
    SUM(ProductCost) AS ProductCost,
    SUM(Shipping)    AS Shipping,
    SUM(Handling)    AS Handling,
    SUM(Profit)      AS Profit,
    CAST(SUM(Profit) / SUM(NetRevenue) AS decimal(6, 4)) AS ProfitMargin
FROM dbo.vw_MonthlyMargin
WHERE OrderMonth <= 11
GROUP BY OrderYear
ORDER BY OrderYear;


/* =====================================================================================
   QUERY 2 · Gross margin by category in 2026 (before shipping and handling), with 2025
   Answers: which categories earn and which do not?
   ===================================================================================== */
SELECT
    Category,
    SUM(CASE WHEN OrderYear = 2026 THEN LineNet ELSE 0 END) AS NetRevenue2026,
    CAST(SUM(CASE WHEN OrderYear = 2026 THEN LineNet ELSE 0 END)
         / SUM(SUM(CASE WHEN OrderYear = 2026 THEN LineNet ELSE 0 END)) OVER () AS decimal(6, 4)) AS RevenueShare2026,
    CAST(1 - SUM(CASE WHEN OrderYear = 2026 THEN LineCost ELSE 0 END)
           / NULLIF(SUM(CASE WHEN OrderYear = 2026 THEN LineNet ELSE 0 END), 0) AS decimal(6, 4)) AS GrossMargin2026,
    CAST(1 - SUM(CASE WHEN OrderYear = 2025 THEN LineCost ELSE 0 END)
           / NULLIF(SUM(CASE WHEN OrderYear = 2025 THEN LineNet ELSE 0 END), 0) AS decimal(6, 4)) AS GrossMargin2025
FROM dbo.vw_CleanSales
WHERE CountsInRevenue = 1 AND OrderMonth <= 11
GROUP BY Category
ORDER BY NetRevenue2026 DESC;


/* =====================================================================================
   QUERY 3 · Share of online orders with a coupon, and profit margin of coupon vs
             non-coupon orders, both years (profit after shipping and return handling)
   Answers: Marketing - do coupons pay back?
   ===================================================================================== */
WITH OrderPnL AS (
    SELECT
        o.OrderID, o.OrderYear, o.HasCoupon, o.ShippingCost,
        ISNULL(s.NetRevenue, 0)  AS NetRevenue,
        ISNULL(s.ProductCost, 0) AS ProductCost,
        ISNULL(s.GrossSales, 0)  AS GrossSales,
        ISNULL(h.Handling, 0)    AS Handling
    FROM dbo.vw_CleanOrders AS o
    LEFT JOIN (SELECT OrderID, SUM(LineNet) AS NetRevenue, SUM(LineCost) AS ProductCost, SUM(LineGross) AS GrossSales
               FROM dbo.vw_CleanSales WHERE CountsInRevenue = 1 GROUP BY OrderID) AS s ON s.OrderID = o.OrderID
    LEFT JOIN (SELECT OrderID, SUM(HandlingCost) AS Handling FROM dbo.Returns GROUP BY OrderID) AS h ON h.OrderID = o.OrderID
    WHERE o.OrderMonth <= 11
)
SELECT
    OrderYear,
    CASE HasCoupon WHEN 1 THEN 'Coupon' ELSE 'No coupon' END AS OrderType,
    COUNT(*) AS Orders,
    CAST(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY OrderYear) AS decimal(6, 4)) AS OrderShare,
    SUM(NetRevenue) AS NetRevenue,
    SUM(GrossSales - NetRevenue) AS DiscountGiven,
    SUM(NetRevenue - ProductCost - ShippingCost - Handling) AS Profit,
    CAST(SUM(NetRevenue - ProductCost - ShippingCost - Handling) / NULLIF(SUM(NetRevenue), 0) AS decimal(6, 4)) AS ProfitMargin
FROM OrderPnL
GROUP BY OrderYear, HasCoupon
ORDER BY OrderYear, HasCoupon DESC;


/* =====================================================================================
   QUERY 4 · Average shipping cost per online order by delivery city, both years
   Answers: Operations - is delivery expensive outside Cairo?
   ===================================================================================== */
SELECT
    DeliveryCity,
    SUM(CASE WHEN OrderYear = 2025 THEN 1 ELSE 0 END) AS Orders2025,
    CAST(AVG(CASE WHEN OrderYear = 2025 THEN ShippingCost * 1.0 END) AS decimal(8, 1)) AS ShipPerOrder2025,
    SUM(CASE WHEN OrderYear = 2026 THEN 1 ELSE 0 END) AS Orders2026,
    CAST(AVG(CASE WHEN OrderYear = 2026 THEN ShippingCost * 1.0 END) AS decimal(8, 1)) AS ShipPerOrder2026
FROM dbo.vw_CleanOrders
WHERE OrderMonth <= 11
GROUP BY DeliveryCity
ORDER BY ShipPerOrder2026 DESC;


/* =====================================================================================
   QUERY 5 · Return rate by category, both years (returned lines / lines of completed orders)
   Answers: Operations - which categories come back?
   ===================================================================================== */
SELECT
    Category,
    CAST(SUM(CASE WHEN OrderYear = 2025 THEN IsReturned END) * 1.0
         / NULLIF(SUM(CASE WHEN OrderYear = 2025 THEN 1 END), 0) AS decimal(6, 4)) AS ReturnRate2025,
    CAST(SUM(CASE WHEN OrderYear = 2026 THEN IsReturned END) * 1.0
         / NULLIF(SUM(CASE WHEN OrderYear = 2026 THEN 1 END), 0) AS decimal(6, 4)) AS ReturnRate2026,
    SUM(CASE WHEN OrderYear = 2026 THEN IsReturned ELSE 0 END) AS ReturnedLines2026
FROM dbo.vw_CleanSales
WHERE Status = 'Completed' AND OrderMonth <= 11
GROUP BY Category
ORDER BY ReturnRate2026 DESC;


/* =====================================================================================
   QUERY 6 (our choice) · Did selling prices follow supplier cost? Month by month.
   Average shelf price per unit and average cost per unit as an index (Jan 2025 = 1),
   cost as a share of shelf price, and the discount rate, for all products and the two
   biggest categories. Answers: Buying - "the dollar rose, we kept prices low".
   Why this one: 80% of the margin drop is in gross margin, and this query splits it into
   cost vs price (the Buying claim) and discounts (the Marketing claim).
   ===================================================================================== */
WITH Monthly AS (
    SELECT 'All products' AS Grp, DATEFROMPARTS(OrderYear, OrderMonth, 1) AS MonthStart,
           SUM(LineGross) * 1.0 / SUM(Quantity) AS AvgPricePerUnit,
           SUM(LineCost)  * 1.0 / SUM(Quantity) AS AvgCostPerUnit,
           SUM(LineCost)  * 1.0 / SUM(LineGross) AS CostShareOfPrice,
           1 - SUM(LineNet) / SUM(LineGross)   AS DiscountRate
    FROM dbo.vw_CleanSales WHERE CountsInRevenue = 1
    GROUP BY OrderYear, OrderMonth
    UNION ALL
    SELECT Category, DATEFROMPARTS(OrderYear, OrderMonth, 1),
           SUM(LineGross) * 1.0 / SUM(Quantity), SUM(LineCost) * 1.0 / SUM(Quantity),
           SUM(LineCost) * 1.0 / SUM(LineGross), 1 - SUM(LineNet) / SUM(LineGross)
    FROM dbo.vw_CleanSales
    WHERE CountsInRevenue = 1 AND Category IN ('Smartphones and Tablets', 'Laptops and Computers')
    GROUP BY Category, OrderYear, OrderMonth
)
SELECT
    Grp, MonthStart,
    CAST(AvgPricePerUnit / FIRST_VALUE(AvgPricePerUnit) OVER (PARTITION BY Grp ORDER BY MonthStart) AS decimal(6, 3)) AS PriceIndex,
    CAST(AvgCostPerUnit  / FIRST_VALUE(AvgCostPerUnit)  OVER (PARTITION BY Grp ORDER BY MonthStart) AS decimal(6, 3)) AS CostIndex,
    CAST(CostShareOfPrice AS decimal(6, 4)) AS CostShareOfPrice,
    CAST(DiscountRate AS decimal(6, 4))     AS DiscountRate
FROM Monthly
ORDER BY Grp, MonthStart;
/* Note: the per-unit averages move with the product mix of each month. The mix-free
   version (fixed basket of products) is in the Python script and gives, for all channels,
   cost +6.0% vs shelf price +4.5% between Jan 2025 and Nov 2026, flat through 2025. */


/* =====================================================================================
   EXTRA A · Installments vs other payments: order share and profit margin, both years
   Answers: Marketing - does the installment offer pay back?
   ===================================================================================== */
WITH OrderPnL AS (
    SELECT o.OrderYear, o.Payment, o.ShippingCost,
           ISNULL(s.NetRevenue, 0) AS NetRevenue, ISNULL(s.ProductCost, 0) AS ProductCost,
           ISNULL(h.Handling, 0) AS Handling
    FROM dbo.vw_CleanOrders AS o
    LEFT JOIN (SELECT OrderID, SUM(LineNet) AS NetRevenue, SUM(LineCost) AS ProductCost
               FROM dbo.vw_CleanSales WHERE CountsInRevenue = 1 GROUP BY OrderID) AS s ON s.OrderID = o.OrderID
    LEFT JOIN (SELECT OrderID, SUM(HandlingCost) AS Handling FROM dbo.Returns GROUP BY OrderID) AS h ON h.OrderID = o.OrderID
    WHERE o.OrderMonth <= 11
)
SELECT OrderYear, Payment,
       COUNT(*) AS Orders,
       CAST(SUM(NetRevenue) / SUM(SUM(NetRevenue)) OVER (PARTITION BY OrderYear) AS decimal(6, 4)) AS RevenueShare,
       CAST(SUM(NetRevenue - ProductCost - ShippingCost - Handling) / NULLIF(SUM(NetRevenue), 0) AS decimal(6, 4)) AS ProfitMargin
FROM OrderPnL
GROUP BY OrderYear, Payment
ORDER BY OrderYear, ProfitMargin;


/* =====================================================================================
   EXTRA B · Online business by delivery city (input for the new store decision)
   Answers: Retail - how big and how profitable is Assiut online today?
   ===================================================================================== */
WITH Rev AS (
    SELECT OrderYear, DeliveryCity, SUM(LineNet) AS NetRevenue, SUM(LineCost) AS ProductCost
    FROM dbo.vw_CleanSales WHERE CountsInRevenue = 1 AND OrderMonth <= 11
    GROUP BY OrderYear, DeliveryCity
), Ship AS (
    SELECT OrderYear, DeliveryCity, COUNT(*) AS Orders, SUM(ShippingCost) AS Shipping
    FROM dbo.vw_CleanOrders WHERE OrderMonth <= 11 GROUP BY OrderYear, DeliveryCity
), Hand AS (
    SELECT o.OrderYear, o.DeliveryCity, SUM(r.HandlingCost) AS Handling
    FROM dbo.Returns AS r JOIN dbo.vw_CleanOrders AS o ON o.OrderID = r.OrderID
    WHERE o.OrderMonth <= 11 GROUP BY o.OrderYear, o.DeliveryCity
)
SELECT r.OrderYear, r.DeliveryCity, s.Orders, r.NetRevenue,
       r.NetRevenue - r.ProductCost - s.Shipping - ISNULL(h.Handling, 0) AS Profit,
       CAST((r.NetRevenue - r.ProductCost - s.Shipping - ISNULL(h.Handling, 0)) / r.NetRevenue AS decimal(6, 4)) AS ProfitMargin
FROM Rev AS r
JOIN Ship AS s ON s.OrderYear = r.OrderYear AND s.DeliveryCity = r.DeliveryCity
LEFT JOIN Hand AS h ON h.OrderYear = r.OrderYear AND h.DeliveryCity = r.DeliveryCity
ORDER BY r.DeliveryCity, r.OrderYear;
