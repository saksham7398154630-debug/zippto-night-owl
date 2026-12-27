
-- 1. Check current database
SELECT current_database();

-- 2. List all tables
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;

-- 3. Check orders count
SELECT COUNT(*) AS total_orders
FROM orders;

-- 4. Check customers count
SELECT COUNT(*) AS total_customers
FROM customers;

-- 5. Check orders sample
SELECT *
FROM orders
LIMIT 10;

-- 6. Check order statuses
SELECT status, COUNT(*) AS total_orders
FROM orders
GROUP BY status
ORDER BY total_orders DESC;
