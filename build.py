# Builds answers.md, economics_by_city_hour.csv and dashboard.html
exec(open('q.py').read())
import numpy as np,pandas as pd,gzip,base64,json
S=''
def md(d): return '\n'.join(['| '+' | '.join(map(str,d.columns))+' |','|'+'---|'*len(d.columns)]+['| '+' | '.join(f'{v:,}' if isinstance(v,(int,np.integer)) else str(v) for v in r)+' |' for r in d.itertuples(index=False,name=None)])
out=['# Answer table','Cleaned tables are built by `01_clean.sql`; run it first. Refunds are credited to the original order. CM excludes refunds (cost-sheet definition).']
for i,(n,q) in enumerate(Q,1): out+=[f'## {i}. {n}',md(db.execute(q).df()),'```sql\n'+q.strip()+';\n```']
E1="""SELECT city, CASE WHEN hour(ts)<2 THEN '00-02' WHEN hour(ts)<4 THEN '02-04' WHEN hour(ts)<6 THEN '04-06' WHEN hour(ts)<12 THEN '06-12'
 WHEN hour(ts)<18 THEN '12-18' WHEN hour(ts)<22 THEN '18-22' ELSE '22-24' END AS hour_band, count(*) orders,
 round(avg(gmv),2) gmv, round(avg(discount),2) discount, round(avg(net_rev),2) net_revenue, round(avg(rider_cost),2) rider,
 round(avg(pack),2) packaging, round(avg(store_cost),2) night_store, round(avg(net_rev-rider_cost-pack-store_cost),2) cm,
 round(avg(net_rev-rider_cost-pack-store_cost-refund),2) cm_after_refunds FROM o WHERE post GROUP BY ALL ORDER BY ALL"""
db.execute(E1).df().to_csv(S+'economics_by_city_hour.csv',index=False)
open(S+'answers.md','w').write('\n\n'.join(out+['## Unit economics query (M2)','```sql\n'+E1+';\n```']))
d=db.execute("""SELECT order_id,customer_id,store_id,hour(ts) h,date_diff('day',DATE '2026-08-03',ts::DATE) d,
 (grp='free_delivery')::INT + 2*(delivered_minutes<=promised_minutes)::INT f, gmv, net_rev-rider_cost-pack-store_cost cm, refund FROM o ORDER BY ts""").df()
st=db.execute("SELECT store_id,city FROM stores ORDER BY store_id").df()
cols=[d.order_id.str[1:].astype('<u4'),pd.factorize(d.customer_id)[0].astype('<u2'),d.store_id.map({s:i for i,s in enumerate(st.store_id)}).astype('u1'),
 d.h.astype('u1'),d.d.astype('u1'),d.f.astype('u1'),d.gmv.astype('<f4'),d.cm.astype('<f4'),d.refund.astype('<f4')]
b=base64.b64encode(gzip.compress(b''.join(np.asarray(c).tobytes() for c in cols),9)).decode()
h=open(S+'template.html').read().replace('__N__',str(len(d))).replace('__ST__',json.dumps(st.values.tolist())).replace('__B__',b)
open(S+'dashboard.html','w').write(h)
# independent pandas re-check of headline numbers (no SQL views)
x=pd.read_csv('orders.csv');x['u']=x.created_at.str.endswith('Z')
x['t']=pd.to_datetime(x.created_at.str.replace('T',' ').str.rstrip('Z'))+pd.to_timedelta(x.u*330,'m')
k=x.drop_duplicates(['order_id','status']);v=k[~k.is_test&(k.status=='DELIVERED')]
n=v[(v.t>='2026-09-28')&(v.t.dt.hour<4)]
cm=(.22*(n.gmv-n.discount)+n.delivery_fee-58-7).sum()-2300*16*56
print('check',len(v),len(x)-len(k),x.u.sum(),len(n),round(cm/len(n),2),len(d),len(h)/1e6)
