from datetime import date
from pathlib import Path
import tempfile, unittest, threading, json, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from supplypulse.generate import generate
from supplypulse.analytics import connect,dashboard,catalog,filters
from supplypulse.server import Handler

class AnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.db=Path(cls.temp.name)/"demo.db";cls.stats=generate(cls.db);cls.con=connect(cls.db);cls.d=dashboard(cls.con)
    @classmethod
    def tearDownClass(cls):cls.con.close();cls.temp.cleanup()
    def test_expected_counts(self):
        self.assertEqual(self.stats["product_days"],32*180);self.assertEqual(self.stats["orders"],1019);self.assertEqual(self.stats["suppliers"],8)
    def test_financial_and_daily_balances(self):
        self.assertEqual(len(catalog(self.con)["quality"]),6)
        self.assertTrue(all(x["errors"]==0 for x in catalog(self.con)["quality"]))
    def test_fk_integrity(self):
        self.assertEqual(list(self.con.execute("PRAGMA foreign_key_check")),[])
    def test_demand_balance(self):
        k=self.d["kpi"];self.assertEqual(k["demand_units"],k["fulfilled_units"]+k["lost_units"]);self.assertAlmostEqual(k["customer_fill_pct"],100*k["fulfilled_units"]/k["demand_units"],places=2)
    def test_otif_independent_python(self):
        asof=catalog(self.con)["metadata"]["as_of"]
        orders=list(self.con.execute("SELECT * FROM purchase_orders"))
        due=[r for r in orders if r["due_date"]<=asof]
        otif=[r for r in due if r["receipt_date"] is not None and r["receipt_date"]<=r["due_date"] and r["received_qty"]==r["ordered_qty"]]
        self.assertEqual(len(due),self.d["kpi"]["due_orders"]);self.assertEqual(len(otif),self.d["kpi"]["otif_orders"]);self.assertAlmostEqual(100*len(otif)/len(due),self.d["kpi"]["otif_pct"],places=2)
    def test_future_orders_excluded(self):
        self.assertLess(self.d["kpi"]["due_orders"],self.stats["orders"])
    def test_product_drill_reconciles(self):
        for key in ["demand_units","fulfilled_units","lost_units","stockout_days"]: self.assertEqual(sum(r[key] for r in self.d["products"]),self.d["kpi"][key])
    def test_supplier_reconciles(self):
        for key in ["due_orders","otif_orders"]:self.assertEqual(sum(r[key] for r in self.d["suppliers"]),self.d["kpi"][key])
    def test_months_reconcile(self):
        for key in ["demand_units","fulfilled_units","lost_units"]:self.assertEqual(sum(r[key] for r in self.d["monthly"]),self.d["kpi"][key])
    def test_drill_supplier(self):
        d=dashboard(self.con,{"supplier":"S08"});self.assertEqual(len(d["products"]),4);self.assertEqual(d["suppliers"][0]["supplier_id"],"S08")
        self.assertEqual(d["kpi"]["otif_pct"],self.d["suppliers"][0]["otif_pct"])
    def test_date_window(self):
        d=dashboard(self.con,{"from_date":"2026-02-01","to_date":"2026-02-28"});self.assertEqual(d["kpi"]["product_days"],28*32);self.assertEqual(len(d["monthly"]),1)
    def test_product_filter(self):
        d=dashboard(self.con,{"product":"P001"});self.assertEqual(d["kpi"]["active_skus"],1);self.assertEqual(d["products"][0]["product_id"],"P001")
    def test_category_filter_nonempty(self):
        d=dashboard(self.con,{"category":"Packaging"});self.assertEqual(d["kpi"]["active_skus"],8);self.assertTrue(all(x["category"]=="Packaging" for x in d["products"]))
    def test_empty_cross_filter(self):
        d=dashboard(self.con,{"supplier":"S01","product":"P002"});self.assertIsNone(d["kpi"]["otif_pct"]);self.assertIsNone(d["kpi"]["customer_fill_pct"]);self.assertEqual(d["products"],[])
    def test_invalid_filter_values(self):
        for p in [{"supplier":"invalid"},{"category":"foo"},{"product":"P999"},{"from_date":"bad"},{"from_date":"2026-06-29","to_date":"2026-01-01"},{"to_date":"2026-07-01"}]:
            with self.subTest(p=p),self.assertRaises(ValueError): dashboard(self.con,p)
    def test_repeatability(self):
        other=Path(self.temp.name)/"repeat.db";generate(other)
        with connect(other) as c:
            self.assertEqual(dashboard(c),self.d)
    def test_no_future_receipts(self):
        asof=catalog(self.con)["metadata"]["as_of"]
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM purchase_orders WHERE receipt_date>?",(asof,)).fetchone()[0],0)
    def test_snapshot_risk_matches(self):
        risk=sum(x["ending_stock"]<x["reorder_point"] or x["ending_stock"]==0 for x in self.d["products"]);self.assertEqual(risk,self.d["kpi"]["at_risk_skus"])

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.db=Path(cls.temp.name)/"http.db";generate(cls.db,days=30);Handler.db=cls.db
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler);cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.worker.start();cls.base=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.worker.join();cls.server.server_close();cls.temp.cleanup()
    def get(self,path):
        with urllib.request.urlopen(self.base+path,timeout=10) as r:return r.status,r.read()
    def test_main_served(self):self.assertIn(b"SupplyChain Pulse",self.get("/")[1])
    def test_static_assets(self):
        self.assertIn(b"drawTrend",self.get("/app.js")[1]);self.assertIn(b"--accent",self.get("/app.css")[1])
    def test_catalog_api(self):
        data=json.loads(self.get("/api/catalog")[1]);self.assertEqual(len(data["suppliers"]),8);self.assertEqual(data["metadata"]["as_of"],"2026-01-30")
    def test_dashboard_api(self):self.assertEqual(json.loads(self.get("/api/dashboard?supplier=S01")[1])["kpi"]["active_skus"],4)
    def test_invalid_api_filter(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.get("/api/dashboard?product=bad")
        self.assertEqual(e.exception.code,400)
    def test_404(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.get("/README.md")
        self.assertEqual(e.exception.code,404)
if __name__=="__main__":unittest.main()
