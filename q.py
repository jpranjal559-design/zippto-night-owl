import duckdb,os
db=duckdb.connect();db.execute(open('01_clean.sql').read())
NIGHT_CM="""WITH c AS (SELECT city,count(*) n FROM store_nights GROUP BY city),
v AS (SELECT city,count(*) orders,sum(net_rev-rider_cost-pack) var_cm FROM o WHERE post AND night GROUP BY city)"""
Q=[
("Delivered orders after cleaning","SELECT count(*) AS delivered_orders FROM o"),
("Net GMV by city since launch, ranked","SELECT city, round(sum(gmv-refund),2) AS net_gmv_inr FROM o WHERE post GROUP BY city ORDER BY 2 DESC"),
("Night share of orders since launch","SELECT round(100*avg(night::INT),2) AS night_pct FROM o WHERE post"),
("AOV (GMV), night vs day","SELECT CASE WHEN night THEN 'night' ELSE 'day' END band, round(avg(gmv),2) aov_inr FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC"),
("On-time %, night vs day","SELECT CASE WHEN night THEN 'night' ELSE 'day' END band, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) on_time_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC"),
("Contribution margin per order, night vs day","""SELECT 'night' band, round((sum(net_rev-rider_cost-pack) - 2300*(SELECT count(*) FROM store_nights))/count(*),2) cm_per_order_inr FROM o WHERE post AND night
UNION ALL SELECT 'day', round(avg(net_rev-rider_cost-pack),2) FROM o WHERE post AND NOT night"""),
("City with most negative CM per night order",NIGHT_CM+" SELECT city, round((var_cm-2300*n)/orders,2) cm_per_night_order_inr FROM v JOIN c USING(city) ORDER BY 2"),
("Night repeat rate","SELECT round(100*avg((n>=2)::INT),2) repeat_pct, count(*) night_customers FROM (SELECT customer_id,count(*) n FROM o WHERE post AND night GROUP BY 1)"),
("Refund rate, night vs day","SELECT CASE WHEN night THEN 'night' ELSE 'day' END band, round(100*sum(refund)/sum(gmv),3) refund_pct FROM o WHERE post GROUP BY 1 ORDER BY 1 DESC"),
("Duplicate rows removed","SELECT (SELECT count(*) FROM norm)-(SELECT count(*) FROM dedup) AS duplicate_rows"),
("Raw rows stamped in UTC","SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z'"),
("Night orders per assigned user, and lift","""WITH t AS (SELECT a.experiment_group g, count(DISTINCT a.customer_id) users, count(o.order_id) orders
FROM assign a LEFT JOIN o ON o.customer_id=a.customer_id AND o.night AND o.post GROUP BY 1),
r AS (SELECT g,users,orders,orders*1.0/users per_user FROM t)
SELECT g, users, orders, round(per_user,4) night_orders_per_user,
 round(100*(per_user/(SELECT per_user FROM r WHERE g='control')-1),2) lift_pct FROM r ORDER BY g""")]
