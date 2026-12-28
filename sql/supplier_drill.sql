-- Supplier scorecard: include suppliers even with no due order in the selected period.
WITH filtered AS (
 SELECT po.*,p.supplier_id FROM purchase_orders po JOIN products p USING(product_id)
 WHERE po.due_date BETWEEN :from_date AND :to_date AND po.due_date<=:as_of
 AND (:supplier='' OR p.supplier_id=:supplier)
 AND (:product='' OR p.product_id=:product)
 AND (:category='' OR p.category=:category)
), agg AS (
 SELECT supplier_id,COUNT(*) AS due_orders,
 SUM(CASE WHEN receipt_date<=due_date AND received_qty=ordered_qty THEN 1 ELSE 0 END) AS otif_orders,
 ROUND(100.0*SUM(CASE WHEN receipt_date<=due_date AND received_qty=ordered_qty THEN 1 ELSE 0 END)/COUNT(*),2) AS otif_pct,
 ROUND(AVG(CASE WHEN receipt_date IS NOT NULL THEN julianday(receipt_date)-julianday(order_date) END),2) AS avg_lead_days,
 ROUND(100.0*SUM(received_qty)/NULLIF(SUM(ordered_qty),0),2) AS supplier_unit_fill_pct,
 SUM(CASE WHEN receipt_date IS NULL THEN 1 ELSE 0 END) AS overdue
 FROM filtered GROUP BY supplier_id
)
SELECT s.supplier_id,s.name AS supplier,s.planned_lead_days,agg.due_orders,agg.otif_orders,agg.otif_pct,agg.avg_lead_days,agg.supplier_unit_fill_pct,agg.overdue
FROM suppliers s JOIN agg USING(supplier_id) ORDER BY agg.otif_pct, s.name;
