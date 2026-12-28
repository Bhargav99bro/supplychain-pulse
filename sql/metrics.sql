-- SupplyChain Pulse. OTIF = on-time AND full, measured against due dates.
-- Parameters: :from_date, :to_date, :as_of, :supplier, :product, :category
-- No order whose due date exceeds :as_of is in the OTIF denominator.
WITH eligible AS (
 SELECT po.*, p.name AS product, p.category, p.supplier_id, s.name AS supplier
 FROM purchase_orders po JOIN products p USING(product_id) JOIN suppliers s USING(supplier_id)
 WHERE po.due_date BETWEEN :from_date AND :to_date AND po.due_date <= :as_of
 AND (:supplier='' OR p.supplier_id=:supplier)
 AND (:product='' OR p.product_id=:product)
 AND (:category='' OR p.category=:category)
)
SELECT COUNT(*) AS due_orders,
 COALESCE(SUM(CASE WHEN receipt_date <= due_date AND received_qty=ordered_qty THEN 1 ELSE 0 END),0) AS otif_orders,
 ROUND(100.0*SUM(CASE WHEN receipt_date <= due_date AND received_qty=ordered_qty THEN 1 ELSE 0 END)/NULLIF(COUNT(*),0),2) AS otif_pct,
 ROUND(AVG(CASE WHEN receipt_date IS NOT NULL THEN julianday(receipt_date)-julianday(order_date) END),2) AS avg_lead_days,
 COALESCE(SUM(ordered_qty),0) AS ordered_units,
 COALESCE(SUM(received_qty),0) AS received_units,
 ROUND(100.0*SUM(received_qty)/NULLIF(SUM(ordered_qty),0),2) AS supplier_unit_fill_pct,
 COALESCE(SUM(CASE WHEN receipt_date IS NULL THEN 1 ELSE 0 END),0) AS overdue_open_orders
FROM eligible;
