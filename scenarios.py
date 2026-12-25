# Weekly night CM by city if everyone paid Rs25 (control behaviour, weeks 13-16, scaled to all users)
exec(open('q.py').read())
print(db.execute("""WITH t AS (SELECT c.city, a.experiment_group g, count(DISTINCT a.customer_id) u, count(o.order_id)/4.0 n,
 avg(o.net_rev-o.rider_cost-o.pack) v, avg(o.net_rev-o.rider_cost-o.pack-o.refund) vr
 FROM assign a JOIN customers c USING(customer_id) LEFT JOIN o ON o.customer_id=a.customer_id AND o.night AND o.ts>=TIMESTAMP '2026-10-26' GROUP BY 1,2),
 s AS (SELECT *, n*(SELECT count(*) FROM customers x WHERE x.city=t.city)/u AS orders FROM t WHERE g='control')
 SELECT city, round(orders) wk_orders, round(orders/28,1) per_store_night, round(2300/v,1) breakeven, round(2300/vr,1) breakeven_refunds,
 round(orders*v-64400) cm_4st, round(orders*v-48300) cm_3st, round(orders*v-32200) cm_2st,
 round(orders*vr-64400) r_4st, round(orders*vr-48300) r_3st, round(orders*vr-32200) r_2st FROM s ORDER BY 1""").df().to_string(index=False))
print(db.execute("""SELECT round(sum(net_rev-rider_cost-pack)/4-2300*16*7) actual_wk, round(sum(net_rev-rider_cost-pack-refund)/4-2300*16*7) actual_wk_ref
 FROM o WHERE night AND ts>=TIMESTAMP '2026-10-26'""").df().to_string(index=False))
