# DemandFlow business knowledge

## Regions
The region column contains exactly these values: 'North America', 'China', 'Europe', 'Asia Pacific'.
Common abbreviations: NA, N. America, US and USA mean 'North America'. APAC and Asia-Pacific mean 'Asia Pacific'. EU means 'Europe'.
Always filter with the exact value, for example region = 'North America'.

## Products
The product column contains exactly these values: 'Model S', 'Model 3', 'Model X', 'Model Y', 'Cybertruck'.

## Product segments
Premium models means Model S and Model X: product IN ('Model S', 'Model X').
Mass-market models means Model 3 and Model Y: product IN ('Model 3', 'Model Y').
Trucks means Cybertruck: product = 'Cybertruck'.

## Last month, last quarter, previous period
Last month, previous month, last quarter and previous quarter mean the whole previous calendar period.
Use the exact date range given in the Calendar section. Do not calculate dates yourself.

## Quarter-end period
The quarter-end period (also called the quarter-end push) is only the last 14 days of each calendar quarter, when deliveries rise.
It is not the same as last quarter. Use it only when the question says quarter-end.
Filter it with: dateDiff('day', sale_date, addMonths(toStartOfQuarter(sale_date), 3)) <= 14

## Units and records
Each row is one sales batch, not one vehicle.
Units sold, sales volume, demand and deliveries all mean sum(units_sold).
Sales records or batches means count().

## Grouping by time
Per year means GROUP BY toYear(sale_date). Per month means GROUP BY toStartOfMonth(sale_date). Per quarter means GROUP BY toStartOfQuarter(sale_date).