-- Demand-weighted customer fill, ending stock, and reorder-point status by SKU.
WITH agg AS (
 SELECT i.product_id,SUM(i.demand) AS demand_units,SUM(i.fulfilled) AS fulfilled_units,
 SUM(i.lost_sales) AS lost_units,SUM(CASE WHEN i.lost_sales>0 THEN 1 ELSE 0 END) AS stockout_days,
 MAX(i.day) AS last_day
 FROM inventory_daily i JOIN products p USING(product_id)
 WHERE i.day BETWEEN :from_date AND :to_date
 AND (:supplier='' OR p.supplier_id=:supplier)
 AND (:product='' OR p.product_id=:product)
 AND (:category='' OR p.category=:category) GROUP BY i.product_id
)
SELECT p.product_id,p.name AS product,p.category,s.name AS supplier,
 a.demand_units,a.fulfilled_units,a.lost_units,a.stockout_days,
 ROUND(100.0*a.fulfilled_units/NULLIF(a.demand_units,0),2) AS customer_fill_pct,
 i.closing_stock AS ending_stock,p.reorder_point,
 CASE WHEN i.closing_stock=0 THEN 'Out of stock'
      WHEN i.closing_stock<p.reorder_point THEN 'Below reorder'
      ELSE 'Healthy' END AS inventory_status
FROM agg a JOIN products p USING(product_id) JOIN suppliers s USING(supplier_id)
JOIN inventory_daily i ON i.product_id=a.product_id AND i.day=a.last_day
ORDER BY lost_units DESC,p.product_id;
