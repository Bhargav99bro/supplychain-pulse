-- Each check returns an error count; all must equal zero.
SELECT 'inventory_balance' AS check_name,COUNT(*) AS errors FROM inventory_daily WHERE opening_stock+receipts-fulfilled<>closing_stock
UNION ALL SELECT 'demand_balance',COUNT(*) FROM inventory_daily WHERE demand<>fulfilled+lost_sales
UNION ALL SELECT 'negative_inventory',COUNT(*) FROM inventory_daily WHERE closing_stock<0 OR opening_stock<0
UNION ALL SELECT 'purchase_order_quantities',COUNT(*) FROM purchase_orders WHERE received_qty>ordered_qty OR received_qty<0
UNION ALL SELECT 'inventory_day_continuity',COUNT(*) FROM inventory_daily a JOIN inventory_daily b ON b.product_id=a.product_id AND b.day=date(a.day,'+1 day') WHERE a.closing_stock<>b.opening_stock
UNION ALL SELECT 'receipt_reconciliation',COUNT(*) FROM inventory_daily i WHERE i.receipts<>COALESCE((SELECT SUM(po.received_qty) FROM purchase_orders po WHERE po.product_id=i.product_id AND po.receipt_date=i.day),0);
