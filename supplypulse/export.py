"""Optional Excel snapshot; all dashboard aggregates come from the same SQL."""
import argparse
from pathlib import Path
from .analytics import connect,dashboard,catalog
from .generate import DB, ROOT

def export_excel(path=ROOT/"docs"/"SupplyChain_Pulse_Analysis.xlsx",db=DB):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.chart import BarChart, Reference, LineChart
        from openpyxl.utils import get_column_letter
    except ImportError: raise SystemExit("Install optional requirements: python -m pip install -r requirements-optional.txt")
    con=connect(db)
    try:
        d=dashboard(con);c=catalog(con)
        wb=Workbook();ws=wb.active;ws.title="KPI Summary"
        k=d["kpi"]
        ws.append(["SUPPLYCHAIN PULSE – FICTIONAL CASE","Value","Definition"])
        rows=[
          ("Data cutoff",c["metadata"]["as_of"],"Seeded synthetic simulation; not company data."),
          ("OTIF",k["otif_pct"]/100 if k["otif_pct"] is not None else None,"On-time full orders / matured due orders"),
          ("Actual lead days",k["avg_lead_days"],"Mean receipt_date − order_date for received orders in due cohort"),
          ("Customer fill",k["customer_fill_pct"]/100 if k["customer_fill_pct"] is not None else None,"Fulfilled demand units / total demanded units"),
          ("Supplier unit fill",k["supplier_unit_fill_pct"]/100 if k["supplier_unit_fill_pct"] is not None else None,"Received units / ordered units for due cohort as of cutoff"),
          ("Lost units",k["lost_units"],"Demand minus immediately fulfilled units"),
          ("Stockout product-days",k["stockout_days"],"Days for individual SKUs with unmet demand"),
          ("At-risk SKUs",k["at_risk_skus"],"Ending stock < reorder point or zero"),
          ("Due orders",k["due_orders"],"Due on or before dataset as-of date"),
          ("OTIF orders",k["otif_orders"],"Numerator of OTIF"),
          ("Total demand",k["demand_units"],"Unit demand"),
          ("Fulfilled demand",k["fulfilled_units"],"Unit demand actually satisfied"),
          ("Product-day observations",k["product_days"],"32 SKUs x 180 days for default simulation"),
        ]
        for row in rows:ws.append(row)
        for i in [3,5,6]:ws.cell(i,2).number_format="0.00%"
        def add_rows(title,records):
            sh=wb.create_sheet(title)
            if records:
                sh.append(list(records[0]))
                for row in records:sh.append(list(row.values()))
            return sh
        suppliers=add_rows("Supplier Scorecard",d["suppliers"])
        products=add_rows("Product Risk",d["products"])
        trend=add_rows("Monthly Trend",d["monthly"])
        checks=add_rows("Quality Checks",c["quality"])
        for title,sql in [
            ("Raw Orders","SELECT * FROM purchase_orders ORDER BY order_id"),
            ("Raw Inventory","SELECT * FROM inventory_daily ORDER BY day,product_id"),
            ("Products","SELECT * FROM products ORDER BY product_id"),
            ("Suppliers","SELECT * FROM suppliers ORDER BY supplier_id"),
            ("Metadata","SELECT * FROM metadata"),
        ]: add_rows(title,[dict(r) for r in con.execute(sql)])
        bar=BarChart();bar.title="Supplier OTIF (%)";bar.x_axis.title="Supplier";bar.y_axis.title="OTIF %";bar.y_axis.scaling.min=0;bar.y_axis.scaling.max=100
        bar.add_data(Reference(suppliers,min_col=6,min_row=1,max_row=suppliers.max_row),titles_from_data=True)
        bar.set_categories(Reference(suppliers,min_col=2,min_row=2,max_row=suppliers.max_row));bar.height=10;bar.width=21
        ws.add_chart(bar,"E2")
        lc=LineChart();lc.title="Monthly customer fill and OTIF (%)";lc.y_axis.title="%";lc.y_axis.scaling.min=0;lc.y_axis.scaling.max=100
        for col in [5,7]:
            lc.add_data(Reference(trend,min_col=col,min_row=1,max_row=trend.max_row),titles_from_data=True)
        lc.set_categories(Reference(trend,min_col=1,min_row=2,max_row=trend.max_row));lc.height=10;lc.width=21
        ws.add_chart(lc,"E22")
        for sh in wb:
            sh.freeze_panes="A2";sh.auto_filter.ref=sh.dimensions
            sh.sheet_view.showGridLines=False
            for cell in sh[1]:
                cell.fill=PatternFill("solid",fgColor="122337");cell.font=Font(color="D3F982",bold=True);cell.alignment=Alignment(wrap_text=True)
            sh.row_dimensions[1].height=30
            for col in sh.iter_cols():
                width=max(len(str(cell.value or "")) for cell in col[:100])
                sh.column_dimensions[get_column_letter(col[0].column)].width=min(68,max(13,width+3))
            for row in sh.iter_rows(min_row=2):
                if row[0].row%2==0:
                    for cell in row:cell.fill=PatternFill("solid",fgColor="EAEFF2")
        ws.column_dimensions["A"].width=38;ws.column_dimensions["B"].width=18;ws.column_dimensions["C"].width=68
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);wb.save(path)
        return path
    finally:con.close()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,default=ROOT/"docs"/"SupplyChain_Pulse_Analysis.xlsx");p.add_argument("--db",type=Path,default=DB);a=p.parse_args();print(export_excel(a.output,a.db))
