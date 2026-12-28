"""SQL-backed filtered computations; no hard-coded dashboard outcomes."""
import sqlite3
from datetime import date
from pathlib import Path
from .generate import ROOT, DB

def connect(path=DB):
    con=sqlite3.connect(path); con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def query(con,filename,params=None):
    return [dict(r) for r in con.execute((ROOT/"sql"/filename).read_text(encoding="utf-8"),params or {})]

def metadata(con):
    return dict(con.execute("SELECT key,value FROM metadata"))

def filters(con,raw=None):
    raw=raw or {}; meta=metadata(con)
    start=raw.get("from_date") or meta["start"]; end=raw.get("to_date") or meta["as_of"]
    try: a,b=date.fromisoformat(start),date.fromisoformat(end)
    except ValueError: raise ValueError("Dates must be YYYY-MM-DD.")
    if start!=a.isoformat() or end!=b.isoformat(): raise ValueError("Dates must be YYYY-MM-DD.")
    if start>end or start<meta["start"] or end>meta["as_of"]: raise ValueError(f"Choose an ordered interval within {meta['start']}–{meta['as_of']}.")
    out={"from_date":start,"to_date":end,"as_of":meta["as_of"]}
    for key,table,field in [('supplier','suppliers','supplier_id'),('product','products','product_id'),('category','products','category')]:
        val=raw.get(key) or ""
        if val and not con.execute(f"SELECT 1 FROM {table} WHERE {field}=? LIMIT 1",(val,)).fetchone(): raise ValueError(f"Unknown {key}.")
        out[key]=val
    return out

def dashboard(con,raw=None):
    p=filters(con,raw)
    kpi=query(con,"metrics.sql",p)[0]
    inv=query(con,"inventory.sql",p)[0]
    products=query(con,"product_drill.sql",p)
    suppliers=query(con,"supplier_drill.sql",p)
    risk=sum(r["inventory_status"]!="Healthy" for r in products)
    return {"filters":p,"kpi":{**kpi,**inv,"at_risk_skus":risk,"active_skus":len(products)},"suppliers":suppliers,"products":products,"monthly":query(con,"monthly_trend.sql",p)}

def catalog(con):
    return {"metadata":metadata(con),"suppliers":[dict(r) for r in con.execute("SELECT supplier_id,name FROM suppliers ORDER BY name")],
    "products":[dict(r) for r in con.execute("SELECT product_id,name,category,supplier_id FROM products ORDER BY name")],
    "categories":[r[0] for r in con.execute("SELECT DISTINCT category FROM products ORDER BY category")],
    "quality":query(con,"data_quality.sql")}
