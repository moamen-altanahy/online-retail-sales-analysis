# Online Retail II: real retail sales analysis (Python + pandas)

**Live dashboard:** https://online-retail-sales-analysis-nine.vercel.app/ (Arabic / English, works on a phone) — served by the API over PostgreSQL, with the same numbers as JSON and CSV.

**Static copy (fallback only):** https://moamen-altanahy.github.io/online-retail-sales-analysis/ reads the published summary file, so it can drift from the database.

**API and database:** https://online-retail-sales-analysis-nine.vercel.app/docs — the same numbers served as JSON and CSV (/api/summary, /api/monthly.csv, /api/countries.csv, /api/rfm.csv), with the analyst notes stored in Postgres.

Real transactions from a UK online gift retailer, **1,067,371 invoice lines, Dec 2009 to Dec 2011**. The question: where does the revenue come from, who are the customers worth keeping, and when do they buy?

| Number | Value |
|---|---|
| Gross revenue (clean data) | £19,656,735.77 |
| Returns (invoices starting with C) | £716,715.97 (3.6%) |
| Sales invoices / registered customers | 39,523 / 5,853 |
| Repeat-customer rate | 72.3% |
| Top 10% of customers' share of spend | 63.9% |
| United Kingdom share of revenue | about 85% |

## What the dashboard does
- **Overview:** filter by country and month range. KPIs, monthly revenue vs returns, top products and countries all recompute.
- **Customers RFM:** every registered customer scored 1-5 on recency, frequency and spend, grouped into 7 segments. Tap a segment to filter the searchable, sortable table. Download it as CSV.
- **Retention:** cohort heatmap, share of each first-purchase month that buys again.
- **Timing:** revenue by weekday and hour.
- **Method:** the cleaning log with real row counts.
- Language and filters are remembered on the device.

## Cleaning (counts are in the dashboard)
1,067,371 raw rows, minus 5,649 non-product lines (postage, bank charges, adjustments), minus 6,154 zero/negative-price rows, minus 34,042 exact duplicates = 1,021,526 clean rows.

## Run it
```bash
pip install -r requirements-pipeline.txt
python fetch_data.py          # downloads the UCI file, writes online_retail_II.csv
python pipeline.py            # writes data/summary.json and docs/data/summary.json
python -m unittest tests.test_pipeline -v   # 12 tests
cd docs && python -m http.server              # open http://localhost:8000
```

## Tests
`tests/test_pipeline.py` checks that monthly and country totals add up to the headline numbers, that RFM segments partition the customers, that cohort sizes equal the customer count, and (when the raw CSV is present) recomputes revenue, orders, customers and row counts with plain `csv`, independent of pandas.

## Data source
UCI Machine Learning Repository, *Online Retail II* (id 502), license CC BY 4.0: https://archive.ics.uci.edu/dataset/502/online+retail+ii

## Screenshots
See `screenshots/` (phone width, 390px).

---

# بالعربي
تحليل مبيعات متجر هدايا بريطاني حقيقي: مليون سطر فاتورة من ديسمبر 2009 لديسمبر 2011. اللوحة الحية فوق بتفلتر بالدولة والشهر، وبتقسم العملاء بطريقة RFM لـ 7 شرائح، وبتورّي الاحتفاظ بالعملاء والإيراد حسب اليوم والساعة. كل رقم بيتحسب في `pipeline.py` وبيتراجع في 12 اختبار، منهم اختبارات بتعيد الحساب من الملف الخام بدون pandas.

## Live API
The live app (FastAPI on Vercel, `requirements.txt`) serves the numbers `pipeline.py` writes, with CSV downloads under `/api/*.csv` and docs at `/docs`.
