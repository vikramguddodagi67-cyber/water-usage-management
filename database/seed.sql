-- Optional sample seed data for demonstration after schema initialization.
-- Note: Replace placeholder password hashes or use the app's registration / CLI seed command
-- (`flask seed-demo`) which generates proper cryptographic hashes at runtime.

USE water_usage_db;

-- Example query to inspect system-wide usage by user:
-- SELECT u.id, u.full_name, u.email, u.monthly_limit_liters,
--        COALESCE(SUM(r.consumption_liters), 0) AS total_liters
-- FROM users u
-- LEFT JOIN meter_readings r ON r.user_id = u.id
-- GROUP BY u.id, u.full_name, u.email, u.monthly_limit_liters;
