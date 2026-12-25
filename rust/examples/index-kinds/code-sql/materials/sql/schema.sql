CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER, ordered_at TEXT, status TEXT);  -- status: paid, cancelled, refunded
CREATE TABLE items(order_id INTEGER, sku TEXT, qty INTEGER, price_cents INTEGER);
CREATE TABLE refunds(order_id INTEGER, amount_cents INTEGER);  -- 一张订单可能有几笔部分退款
