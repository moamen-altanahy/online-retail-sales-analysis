import csv, json, os, unittest, collections
ROOT = os.path.dirname(os.path.dirname(__file__))
S = json.load(open(os.path.join(ROOT, "data", "summary.json")))
RAW = os.path.join(ROOT, "online_retail_II.csv")
NON_PRODUCT = {"POST","D","M","BANK CHARGES","PADS","DOT","CRUK","S","B","AMAZONFEE","ADJUST","ADJUST2","TEST001","TEST002","SAMPLES","GIFT"}

class Invariants(unittest.TestCase):
    def test_monthly_sums_to_total(self):
        self.assertAlmostEqual(sum(m["revenue"] for m in S["monthly"]), S["kpis"]["gross_revenue"], delta=1)
        self.assertAlmostEqual(sum(m["returns"] for m in S["monthly"]), S["kpis"]["returns_value"], delta=1)
    def test_countries_sum_to_total(self):
        self.assertAlmostEqual(sum(c["rev"] for c in S["countries"].values()), S["kpis"]["gross_revenue"], delta=1)
        self.assertEqual(sum(c["orders"] for c in S["countries"].values()), S["kpis"]["orders"])
    def test_net_is_gross_minus_returns(self):
        k = S["kpis"]; self.assertAlmostEqual(k["net_revenue"], k["gross_revenue"] - k["returns_value"], delta=0.01)
    def test_segments_partition_customers(self):
        self.assertEqual(sum(s["customers"] for s in S["rfm_segments"].values()), len(S["rfm"]))
        self.assertEqual(len(S["rfm"]), S["kpis"]["customers"])
    def test_rfm_scores_in_range(self):
        for r in S["rfm"]: self.assertTrue(all(1 <= x <= 5 for x in r[4:7]))
    def test_rfm_segment_rules(self):
        for r in S["rfm"]:
            if r[7] == "Champions": self.assertTrue(r[4] >= 4 and r[5] >= 4)
            if r[7] == "Hibernating": self.assertTrue(r[4] <= 2 and r[5] <= 2)
    def test_cohort_first_column_is_cohort_size(self):
        self.assertEqual(sum(row[0] for row in S["cohort"]["matrix"]), S["kpis"]["customers"])
    def test_cleaning_arithmetic(self):
        c = S["cleaning"]
        self.assertEqual(c["raw_rows"] - c["non_product_rows"] - c["zero_or_negative_price_rows"] - c["exact_duplicate_rows"], c["clean_rows"])
    def test_heatmap_total_matches_gross(self):
        self.assertAlmostEqual(sum(sum(r) for r in S["weekday_hour"]), S["kpis"]["gross_revenue"], delta=5)

@unittest.skipUnless(os.path.exists(RAW), "raw CSV not present (run fetch_data.py)")
class RawReconciliation(unittest.TestCase):
    """Recompute headline numbers from the raw file with plain csv, independent of pandas."""
    @classmethod
    def setUpClass(cls):
        seen = set(); gross = ret = 0.0; orders = set(); cancels = set(); cust = set(); raw = 0; clean = 0
        for r in csv.DictReader(open(RAW, newline="")):
            raw += 1
            code = r["StockCode"].upper().strip(); price = float(r["Price"]); qty = int(r["Quantity"])
            if code in NON_PRODUCT or code.startswith("GIFT_0001") or price <= 0: continue
            key = (r["Invoice"], r["StockCode"], r["Quantity"], r["InvoiceDate"], r["Price"], r["Customer ID"])
            if key in seen: continue
            seen.add(key); clean += 1
            v = qty * price
            if r["Invoice"].startswith("C"): ret -= v; cancels.add(r["Invoice"])
            elif qty > 0:
                gross += v; orders.add(r["Invoice"])
                if r["Customer ID"]: cust.add(r["Customer ID"])
        cls.v = dict(raw=raw, clean=clean, gross=gross, ret=ret, orders=len(orders), cancels=len(cancels), cust=len(cust))
    def test_rows(self):
        self.assertEqual(self.v["raw"], S["cleaning"]["raw_rows"]); self.assertEqual(self.v["clean"], S["cleaning"]["clean_rows"])
    def test_revenue(self):
        self.assertAlmostEqual(self.v["gross"], S["kpis"]["gross_revenue"], delta=1); self.assertAlmostEqual(self.v["ret"], S["kpis"]["returns_value"], delta=1)
    def test_orders_customers(self):
        self.assertEqual(self.v["orders"], S["kpis"]["orders"]); self.assertEqual(self.v["cancels"], S["kpis"]["cancel_invoices"]); self.assertEqual(self.v["cust"], S["kpis"]["customers"])

if __name__ == "__main__": unittest.main(verbosity=2)
