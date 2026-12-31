# The star schema, exported from the database

Written by `scripts/export_star.py`, which reads the same Postgres tables the dashboard reads:

    DATABASE_URL=... python scripts/export_star.py            # writes data/star/
    DATABASE_URL=... python scripts/export_star.py /tmp/star  # somewhere else

| file | grain | keys |
| --- | --- | --- |
| `fact_month.csv` | one month | `date_key` → `dim_date`; revenue, orders, customers, units, returns, and revenue per order |
| `fact_country_month.csv` | one month, one country | `country` → `dim_country`, `date_key` → `dim_date` |
| `fact_customer.csv` | one customer | `segment` → `dim_segment`; the RFM values and their 1-to-5 scores |
| `fact_weekday_hour.csv` | one weekday, one hour | `dow` and `hour` (0 = Monday, 0 = midnight), the shop's trading clock |
| `dim_date.csv` | one month (`YYYY-MM`) | `date_key`, with its year and month number |
| `dim_country.csv` | one country | `country`, with its customer and unit counts |
| `dim_product.csv` | one product | `sku`, `name`, and its revenue rank |
| `dim_segment.csv` | one RFM segment | `segment` |

In Power BI: `fact_country_month[country]` → `dim_country`, `fact_country_month[date_key]` →
`dim_date`, `fact_customer[segment]` → `dim_segment`. Revenue by country and month, the segment mix
and the trading clock are then one pivot, which is what the dashboard does with SQL.

Counts from the published Online Retail II dataset, not a sample: 25 months, 43 countries, 1,075
country-month facts, 5,853 customers over 7 RFM segments, 25 top products.
