-- Calendar periods, weighted by units/count of orders, not average of percentages.
WITH inv AS (
 SELECT substr(day,1,7) AS month,SUM(demand) AS demand_units,SUM(fulfilled) AS fulfilled_units,SUM(lost_sales) AS lost_units,
 ROUND(100.0*SUM(fulfilled)/NULLIF(SUM(demand),0),2) AS customer_fill_pct
 FROM inventory_daily i JOIN products p USING(product_id)
 WHERE day BETWEEN :from_date AND :to_date AND (:supplier='' OR p.supplier_id=:supplier)
 AND (:product='' OR p.product_id=:product) AND (:category='' OR p.category=:category)
 GROUP BY month
), po AS (
 SELECT substr(due_date,1,7) AS month,COUNT(*) AS due_orders,
 ROUND(100.0*SUM(CASE WHEN receipt_date<=due_date AND received_qty=ordered_qty THEN 1 ELSE 0 END)/COUNT(*),2) AS otif_pct
 FROM purchase_orders JOIN products p USING(product_id)
 WHERE due_date BETWEEN :from_date AND :to_date AND due_date<=:as_of
 AND (:supplier='' OR p.supplier_id=:supplier) AND (:product='' OR p.product_id=:product)
 AND (:category='' OR p.category=:category) GROUP BY month
)
SELECT inv.*,po.due_orders,po.otif_pct FROM inv LEFT JOIN po USING(month) ORDER BY inv.month;
