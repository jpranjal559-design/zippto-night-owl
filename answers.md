# Answer table

Cleaned tables are built by `01_clean.sql`; run it first. Refunds are credited to the original order. CM excludes refunds (cost-sheet definition).

## 1. Delivered orders after cleaning

| delivered_orders |
|---|
| 316,981 |

```sql
SELECT count(*) AS delivered_orders FROM o;
```

## 2. Net GMV by city since launch, ranked

| city | net_gmv_inr |
|---|---|
| Bengaluru | 32123771.74 |
| Mumbai | 29164027.49 |
| Gurugram | 17017372.66 |
| Hyderabad | 16815852.52 |

```sql
SELECT city, round(sum(gmv-refund),2) AS net_gmv_inr FROM o WHERE post GROUP BY city ORDER BY 2 DESC;
```

## 3. Night share of orders since launch

| night_pct |
|---|
| 16.89 |

```sql
SELECT round(100*avg(night::INT),2) AS night_pct FROM o WHERE post;
```

## 4. AOV (GMV), night vs day

| band | aov_inr |
|---|---|
| night | 475.08 |
| day | 575.3 |

```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END band, round(avg(gmv),2) aov_inr FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## 5. On-time %, night vs day

| band | on_time_pct |
|---|---|
| night | 80.31 |
| day | 66.58 |

```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END band, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) on_time_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## 6. Contribution margin per order, night vs day

| band | cm_per_order_inr |
|---|---|
| night | -21.52 |
| day | 97.17 |

```sql
SELECT 'night' band, round((sum(net_rev-rider_cost-pack) - 2300*(SELECT count(*) FROM store_nights))/count(*),2) cm_per_order_inr FROM o WHERE post AND night
UNION ALL SELECT 'day', round(avg(net_rev-rider_cost-pack),2) FROM o WHERE post AND NOT night;
```

## 7. City with most negative CM per night order

| city | cm_per_night_order_inr |
|---|---|
| Hyderabad | -52.14 |
| Gurugram | -50.65 |
| Mumbai | -9.41 |
| Bengaluru | -1.77 |

```sql
WITH c AS (SELECT city,count(*) n FROM store_nights GROUP BY city),
v AS (SELECT city,count(*) orders,sum(net_rev-rider_cost-pack) var_cm FROM o WHERE post AND night GROUP BY city) SELECT city, round((var_cm-2300*n)/orders,2) cm_per_night_order_inr FROM v JOIN c USING(city) ORDER BY 2;
```

## 8. Night repeat rate

| repeat_pct | night_customers |
|---|---|
| 85.72 | 8,968 |

```sql
SELECT round(100*avg((n>=2)::INT),2) repeat_pct, count(*) night_customers FROM (SELECT customer_id,count(*) n FROM o WHERE post AND night GROUP BY 1);
```

## 9. Refund rate, night vs day

| band | refund_pct |
|---|---|
| night | 2.719 |
| day | 1.81 |

```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END band, round(100*sum(refund)/sum(gmv),3) refund_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

## 10. Duplicate rows removed

| duplicate_rows |
|---|
| 3,702 |

```sql
SELECT (SELECT count(*) FROM norm)-(SELECT count(*) FROM dedup) AS duplicate_rows;
```

## 11. Raw rows stamped in UTC

| utc_rows |
|---|
| 102,224 |

```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```

## 12. Night orders per assigned user, and lift

| g | users | orders | night_orders_per_user | lift_pct |
|---|---|---|---|---|
| control | 20,902 | 13,589 | 0.6501 | 0.0 |
| free_delivery | 21,098 | 15,754 | 0.7467 | 14.85 |

```sql
WITH t AS (SELECT a.experiment_group g, count(DISTINCT a.customer_id) users, count(o.order_id) orders
FROM assign a LEFT JOIN o ON o.customer_id=a.customer_id AND o.night AND o.post GROUP BY 1),
r AS (SELECT g,users,orders,orders*1.0/users per_user FROM t)
SELECT g, users, orders, round(per_user,4) night_orders_per_user,
 round(100*(per_user/(SELECT per_user FROM r WHERE g='control')-1),2) lift_pct FROM r ORDER BY g;
```

## Unit economics query (M2)

```sql
SELECT city, CASE WHEN hour(ts)<2 THEN '00-02' WHEN hour(ts)<4 THEN '02-04' WHEN hour(ts)<6 THEN '04-06' WHEN hour(ts)<12 THEN '06-12'
 WHEN hour(ts)<18 THEN '12-18' WHEN hour(ts)<22 THEN '18-22' ELSE '22-24' END AS hour_band, count(*) orders,
 round(avg(gmv),2) gmv, round(avg(discount),2) discount, round(avg(net_rev),2) net_revenue, round(avg(rider_cost),2) rider,
 round(avg(pack),2) packaging, round(avg(store_cost),2) night_store, round(avg(net_rev-rider_cost-pack-store_cost),2) cm,
 round(avg(net_rev-rider_cost-pack-store_cost-refund),2) cm_after_refunds FROM o WHERE post GROUP BY ALL ORDER BY ALL;
```