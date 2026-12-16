# Wasla dashboard · DAX measures

All measures live in the `_Measures` table. Every revenue/cost measure counts **January to November only** (`KEEPFILTERS('Date'[MonthNo] <= 11)`), so 2026 is always compared with the same months of 2025.

## Net Revenue

Format: `#,0`

```dax
Net Revenue =
CALCULATE ( SUM ( OrderItems[LineNet] ), OrderItems[IsReturned] = 0, Orders[Status] = "Completed", KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) )
```

## Product Cost

Format: `#,0`

```dax
Product Cost =
CALCULATE ( SUM ( OrderItems[LineCost] ), OrderItems[IsReturned] = 0, Orders[Status] = "Completed", KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) )
```

## Shipping Cost

Format: `#,0`

```dax
Shipping Cost =
CALCULATE ( SUM ( Orders[ShippingCost] ), KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) )
```

## Handling Cost

Format: `#,0`

```dax
Handling Cost =
CALCULATE ( SUM ( Returns[HandlingCost] ), KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) )
```

## Gross Profit

Format: `#,0`

```dax
Gross Profit =
[Net Revenue] - [Product Cost]
```

## Profit

Format: `#,0`

```dax
Profit =
[Net Revenue] - [Product Cost] - [Shipping Cost] - [Handling Cost]
```

## Profit Margin %

Format: `0.0%`

```dax
Profit Margin % =
DIVIDE ( [Profit], [Net Revenue] )
```

## Gross Margin %

Format: `0.0%`

```dax
Gross Margin % =
DIVIDE ( [Net Revenue] - [Product Cost], [Net Revenue] )
```

## Net Revenue SPLY

Format: `#,0`

```dax
Net Revenue SPLY =
CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
```

## Revenue Growth %

Format: `+0.0%;-0.0%`

```dax
Revenue Growth % =
DIVIDE ( [Net Revenue] - [Net Revenue SPLY], [Net Revenue SPLY] )
```

## Online Share %

Format: `0.0%`

```dax
Online Share % =
DIVIDE ( CALCULATE ( [Net Revenue], Orders[SourceSystem] = "Online" ), CALCULATE ( [Net Revenue], REMOVEFILTERS ( Orders[SourceSystem] ), REMOVEFILTERS ( Orders[Channel] ) ) )
```

## Coupon Orders Share %

Format: `0.0%`

```dax
Coupon Orders Share % =
DIVIDE ( CALCULATE ( COUNTROWS ( Orders ), Orders[HasCoupon] = 1, Orders[SourceSystem] = "Online", KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) ), CALCULATE ( COUNTROWS ( Orders ), Orders[SourceSystem] = "Online", KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) ) )
```

## Return Rate %

Format: `0.0%`

```dax
Return Rate % =
DIVIDE ( CALCULATE ( COUNTROWS ( OrderItems ), OrderItems[IsReturned] = 1, Orders[Status] = "Completed", KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) ), CALCULATE ( COUNTROWS ( OrderItems ), Orders[Status] = "Completed", KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) ) )
```

## Orders

Format: `#,0`

```dax
Orders =
CALCULATE ( COUNTROWS ( Orders ), KEEPFILTERS ( 'Date'[MonthNo] <= 11 ) )
```

## Shipping per Order

Format: `#,0.0`

```dax
Shipping per Order =
DIVIDE ( [Shipping Cost], [Orders] )
```

## Store Profit

Format: `#,0`

```dax
Store Profit =
CALCULATE ( [Profit], Orders[SourceSystem] = "Offline" )
```

## Repeat Customer Rate

Format: `0.0%`

```dax
Repeat Customer Rate =
VAR c = ADDCOLUMNS ( VALUES ( Orders[CustomerID] ), "@done", CALCULATE ( COUNTROWS ( Orders ), Orders[Status] = "Completed" ) ) RETURN DIVIDE ( COUNTROWS ( FILTER ( c, [@done] >= 2 ) ), COUNTROWS ( c ) )
```

## Net Revenue 2025

Format: `#,0`

```dax
Net Revenue 2025 =
CALCULATE ( [Net Revenue], 'Date'[Year] = 2025 )
```

## Net Revenue 2026

Format: `#,0`

```dax
Net Revenue 2026 =
CALCULATE ( [Net Revenue], 'Date'[Year] = 2026 )
```

## Profit 2025

Format: `#,0`

```dax
Profit 2025 =
CALCULATE ( [Profit], 'Date'[Year] = 2025 )
```

## Profit 2026

Format: `#,0`

```dax
Profit 2026 =
CALCULATE ( [Profit], 'Date'[Year] = 2026 )
```

## Profit Margin 2025

Format: `0.0%`

```dax
Profit Margin 2025 =
CALCULATE ( [Profit Margin %], 'Date'[Year] = 2025 )
```

## Profit Margin 2026

Format: `0.0%`

```dax
Profit Margin 2026 =
CALCULATE ( [Profit Margin %], 'Date'[Year] = 2026 )
```

## Revenue Growth 2026 vs 2025

Format: `+0.0%;-0.0%`

```dax
Revenue Growth 2026 vs 2025 =
DIVIDE ( [Net Revenue 2026], [Net Revenue 2025] ) - 1
```

## Profit Growth 2026 vs 2025

Format: `+0.0%;-0.0%`

```dax
Profit Growth 2026 vs 2025 =
DIVIDE ( [Profit 2026], [Profit 2025] ) - 1
```

## Online Share 2026

Format: `0.0%`

```dax
Online Share 2026 =
CALCULATE ( [Online Share %], 'Date'[Year] = 2026 )
```

## Coupon Orders Share 2026

Format: `0.0%`

```dax
Coupon Orders Share 2026 =
CALCULATE ( [Coupon Orders Share %], 'Date'[Year] = 2026 )
```

## Return Rate 2026

Format: `0.0%`

```dax
Return Rate 2026 =
CALCULATE ( [Return Rate %], 'Date'[Year] = 2026 )
```
