-- Fulfillment is CUSTOMER demand satisfied immediately; distinct from supplier unit fill.
-- Stockout means unmet demand on a product-day. End-of-day below reorder point is a signal, not prediction.
WITH daily AS (
 SELECT i.*,p.reorder_point,p.supplier_id,p.category
 FROM inventory_daily i JOIN products p USING(product_id)
 WHERE day BETWEEN :from_date AND :to_date
 AND (:supplier='' OR p.supplier_id=:supplier)
 AND (:product='' OR p.product_id=:product)
 AND (:category='' OR p.category=:category)
)
SELECT COUNT(*) AS product_days, COALESCE(SUM(demand),0) AS demand_units,
 COALESCE(SUM(fulfilled),0) AS fulfilled_units,
 COALESCE(SUM(lost_sales),0) AS lost_units,
 ROUND(100.0*SUM(fulfilled)/NULLIF(SUM(demand),0),2) AS customer_fill_pct,
 COALESCE(SUM(CASE WHEN lost_sales>0 THEN 1 ELSE 0 END),0) AS stockout_days,
 ROUND(100.0*SUM(CASE WHEN lost_sales>0 THEN 1 ELSE 0 END)/NULLIF(COUNT(*),0),2) AS stockout_pct
FROM daily;
