-- Run from the folder holding the CSVs (DuckDB). Builds clean tables.
CREATE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE TABLE stores AS SELECT * FROM 'stores.csv';
CREATE TABLE assign AS SELECT * FROM 'experiment_assignment.csv';
CREATE TABLE customers AS SELECT * FROM 'customers.csv';
CREATE TABLE rider AS SELECT * FROM 'cost_rider_by_hour.csv';
CREATE TABLE norm AS SELECT * EXCLUDE (city),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
FROM raw;
-- one row per (order_id,status); copies were verified identical after city and time normalisation
CREATE TABLE dedup AS SELECT * FROM norm QUALIFY row_number() OVER
  (PARTITION BY order_id,status ORDER BY source_system)=1;
CREATE TABLE valid AS SELECT * FROM dedup WHERE NOT is_test;
-- refunds (order_id suffixed -R, stamped 6h later) are attached to the ORIGINAL order
CREATE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') AS order_id, sum(-gmv) AS refund
  FROM valid WHERE status='REFUNDED' GROUP BY 1;
CREATE TABLE o AS
SELECT v.order_id, v.customer_id, v.store_id, v.city, v.ts, v.gmv, v.discount, v.delivery_fee, v.promo_code,
  v.promised_minutes, v.delivered_minutes, coalesce(f.refund,0) AS refund, a.experiment_group AS grp,
  hour(v.ts)<4 AS night, v.ts>=TIMESTAMP '2026-09-28' AS post,
  0.22*(v.gmv-v.discount)+v.delivery_fee AS net_rev, r.rider_cost_per_order AS rider_cost, 7.0 AS pack,
  CASE WHEN hour(v.ts)<4 AND v.ts>=TIMESTAMP '2026-09-28'
       THEN 2300.0/count(*) OVER (PARTITION BY v.store_id, CAST(v.ts AS DATE), hour(v.ts)<4) ELSE 0 END AS store_cost
FROM valid v JOIN rider r ON r.hour=hour(v.ts) LEFT JOIN refunds f USING(order_id)
LEFT JOIN assign a USING(customer_id) WHERE v.status='DELIVERED';
-- every night-enabled store x every night since launch, including empty ones
CREATE TABLE store_nights AS SELECT s.store_id, s.city, d.d::DATE AS d
FROM stores s, range(DATE '2026-09-28', (SELECT max(ts)::DATE+1 FROM o), INTERVAL 1 DAY) d(d)
WHERE s.night_enabled;
