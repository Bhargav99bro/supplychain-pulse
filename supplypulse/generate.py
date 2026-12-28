"""A deterministic day-by-day inventory simulation; all entities are fictional."""
import argparse, random, sqlite3, math
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "supplychain.db"
START, DAYS, SEED = date(2026,1,1), 180, 240519
SUPPLIERS = [
 ("S01","Aster Components",4,.94,.98), ("S02","Pioneer Packaging",5,.89,.96),
 ("S03","Summit Industrial",6,.74,.89), ("S04","Bluewater Plastics",3,.96,.99),
 ("S05","Northline Textiles",7,.83,.94), ("S06","Vertex Hardware",5,.79,.90),
 ("S07","Terra Logistics",4,.92,.97), ("S08","Meridian Electronics",8,.68,.84),
]
CATEGORIES = ["Components","Packaging","Hardware","Consumables"]
NAMES = ["Bolt Kit","Carton Set","Cable Harness","Foam Pack","Bearing Set","Seal Ring","Bracket","Panel","Fastener Set","Label Roll","Protection Film","Spacer","Cable Tie","Filter","Sensor","Washer Set","Case","Tape","Clamp","Connector","Mount","Gasket","Adapter","Fuse","Valve","Sleeve","Switch","Cover","Terminal","Insert","Cable Sleeve","Tube"]
SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE suppliers(supplier_id TEXT PRIMARY KEY,name TEXT NOT NULL,planned_lead_days INTEGER NOT NULL CHECK(planned_lead_days>0));
CREATE TABLE products(product_id TEXT PRIMARY KEY,name TEXT NOT NULL,category TEXT NOT NULL,supplier_id TEXT NOT NULL REFERENCES suppliers,reorder_point INTEGER NOT NULL,target_stock INTEGER NOT NULL,unit_cost REAL NOT NULL);
CREATE TABLE purchase_orders(order_id INTEGER PRIMARY KEY,product_id TEXT NOT NULL REFERENCES products,order_date TEXT NOT NULL,due_date TEXT NOT NULL,receipt_date TEXT,ordered_qty INTEGER NOT NULL CHECK(ordered_qty>0),received_qty INTEGER NOT NULL CHECK(received_qty>=0 AND received_qty<=ordered_qty),CHECK(receipt_date IS NULL OR receipt_date>=order_date),CHECK(receipt_date IS NOT NULL OR received_qty=0));
CREATE TABLE inventory_daily(day TEXT NOT NULL,product_id TEXT NOT NULL REFERENCES products,opening_stock INTEGER NOT NULL,receipts INTEGER NOT NULL,demand INTEGER NOT NULL,fulfilled INTEGER NOT NULL,lost_sales INTEGER NOT NULL,closing_stock INTEGER NOT NULL,PRIMARY KEY(day,product_id),CHECK(fulfilled>=0 AND fulfilled<=demand),CHECK(lost_sales=demand-fulfilled),CHECK(closing_stock=opening_stock+receipts-fulfilled AND closing_stock>=0));
CREATE INDEX ix_po_due ON purchase_orders(due_date,product_id);
CREATE INDEX ix_inventory_day ON inventory_daily(day,product_id);
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
'''
def generate(path=DB,seed=SEED,days=DAYS,start=START):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): raise FileExistsError(f"{path} exists; choose --replace or new path.")
    rng=random.Random(seed)
    con=sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO suppliers VALUES(?,?,?)",[(s,n,l) for s,n,l,_,_ in SUPPLIERS])
    product_cfg=[]
    for i,name in enumerate(NAMES):
        sid,_,lead,_,_=SUPPLIERS[i%len(SUPPLIERS)]
        daily=8+(i*7)%29
        reorder=max(15,round(daily*(lead+2.4)))
        target=reorder+daily*5
        pid=f"P{i+1:03}"
        unit=round(1.5+rng.random()*38,2)
        product_cfg.append((pid,name,CATEGORIES[(i//2+i//8)%len(CATEGORIES)],sid,reorder,target,unit,daily))
    con.executemany("INSERT INTO products VALUES(?,?,?,?,?,?,?)",[x[:7] for x in product_cfg])
    inventory={x[0]:x[5] for x in product_cfg}
    pending={x[0]:[] for x in product_cfg}
    order_id=0; orders=[]; snapshots=[]
    last=start+timedelta(days=days-1)
    for offset in range(days):
        day=start+timedelta(days=offset)
        for i,(pid,name,cat,sid,rop,target,cost,daily) in enumerate(product_cfg):
            open_stock=inventory[pid]
            arriving=[o for o in pending[pid] if o[4] ==day]
            receipts=sum(o[6] for o in arriving)
            pending[pid]=[o for o in pending[pid] if o[4]>day]
            # Demand swings by weekday, a common seasonal promo and seeded random noise.
            weekday=0.65 if day.weekday()>=5 else 1.10
            surge=1.60 if 52<=offset<=65 and i%3==0 else (1.30 if 118<=offset<=132 else 1.0)
            demand=max(0,round(daily*weekday*surge+rng.gauss(0,daily*.23)))
            fulfilled=min(open_stock+receipts,demand); closing=open_stock+receipts-fulfilled
            snapshots.append((day.isoformat(),pid,open_stock,receipts,demand,fulfilled,demand-fulfilled,closing))
            inventory[pid]=closing
            on_order=sum(o[5] for o in pending[pid])
            if closing+on_order<=rop:
                order_id+=1
                qty=target-closing-on_order
                _,_,lead,on_time,fill=SUPPLIERS[i%len(SUPPLIERS)]
                due=day+timedelta(days=lead)
                delayed=rng.random()>on_time
                receipt=due+timedelta(days=rng.randint(1,6) if delayed else -rng.randint(0,min(2,lead-1)))
                full=rng.random()<fill
                received=qty if full else max(1,round(qty*rng.uniform(.55,.91)))
                pending[pid].append((order_id,pid,day,due,receipt,qty,received))
                orders.append((order_id,pid,day.isoformat(),due.isoformat(),receipt.isoformat() if receipt<=last else None,qty,received if receipt<=last else 0))
    con.executemany("INSERT INTO purchase_orders VALUES(?,?,?,?,?,?,?)",orders)
    con.executemany("INSERT INTO inventory_daily VALUES(?,?,?,?,?,?,?,?)",snapshots)
    con.executemany("INSERT INTO metadata VALUES(?,?)",[("dataset","SIMULATED / fictional supply chain"),("start",start.isoformat()),("as_of",last.isoformat()),("seed",str(seed)),("days",str(days))])
    con.commit(); con.close()
    return {"suppliers":len(SUPPLIERS),"products":len(product_cfg),"orders":len(orders),"product_days":len(snapshots),"as_of":last.isoformat(),"seed":seed}

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,default=DB);p.add_argument("--seed",type=int,default=SEED);p.add_argument("--days",type=int,default=DAYS);p.add_argument("--replace",action="store_true");a=p.parse_args()
    if not 7<=a.days<=730: p.error("--days must be 7–730")
    if a.replace and a.output.exists(): a.output.unlink()
    print(generate(a.output,a.seed,a.days))
if __name__=="__main__": main()
