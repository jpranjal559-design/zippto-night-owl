# Experiment readout. Unit = assigned customer (ITT), night window since launch.
exec(open('q.py').read())
import numpy as np,pandas as pd
from scipy import stats
u=db.execute("""WITH x AS (SELECT customer_id,
 count(*) FILTER(post AND night) n, count(*) FILTER(post AND NOT night) day_n,
 count(*) FILTER(NOT post) pre_n, avg(gmv) FILTER(NOT post) pre_aov,
 coalesce(sum(gmv) FILTER(post AND night),0) gmv, coalesce(sum(net_rev-rider_cost-pack) FILTER(post AND night),0) vcm,
 coalesce(sum(net_rev-rider_cost-pack-store_cost) FILTER(post AND night),0) fcm,
 coalesce(sum(net_rev-rider_cost-pack-store_cost-refund) FILTER(post),0) tcm,
 count(*) FILTER(post AND night AND ts<TIMESTAMP '2026-10-26') early,
 count(*) FILTER(post AND night AND ts>=TIMESTAMP '2026-10-26') late FROM o GROUP BY 1)
SELECT a.experiment_group g, c.city, c.signup_date, x.* EXCLUDE(customer_id), a.customer_id
FROM assign a JOIN customers c USING(customer_id) LEFT JOIN x USING(customer_id)""").df()
for k in ['n','day_n','pre_n','gmv','vcm','fcm','tcm','early','late']: u[k]=u[k].fillna(0)
u['conv']=(u.n>0)*1.0;u['buy']=u.conv
T=u[u.g=='free_delivery'];C=u[u.g=='control']
def mean(col):
    a,b=T[col].dropna(),C[col].dropna();d=a.mean()-b.mean();se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    return (b.mean(),a.mean(),d,d-1.96*se,d+1.96*se,2*stats.norm.sf(abs(d/se)))
def ratio(num,den):  # per-order metric, delta method clustered by customer
    r=[]
    for g in (C,T):
        x,y=g[num],g[den];m=x.sum()/y.sum();r.append((m,(x-m*y).var()/len(g)/y.mean()**2))
    d=r[1][0]-r[0][0];se=np.sqrt(r[0][1]+r[1][1])
    return (r[0][0],r[1][0],d,d-1.96*se,d+1.96*se,2*stats.norm.sf(abs(d/se)))
effects={'Conversion (any night order), %':tuple(v*100 if i<5 else v for i,v in enumerate(mean('conv'))),
 'Night orders per assigned user':mean('n'),'Night orders per converted user*':None,
 'Night AOV, Rs*':ratio('gmv','n'),'Night CM per night order, variable, Rs':ratio('vcm','n'),
 'Night CM per night order, incl. store, Rs':ratio('fcm','n'),
 'Night variable CM per assigned user, Rs':mean('vcm'),'Night CM per assigned user incl. store, Rs':mean('fcm'),
 'Total CM per user, day+night, after refunds, Rs':mean('tcm'),'Day orders per assigned user':mean('day_n')}
effects['Night orders per converted user*']=ratio('n','buy')
srm=stats.chisquare([len(C),len(T)]).pvalue
bal={'Pre-launch orders/user':mean('pre_n'),'Pre-launch AOV, Rs':mean('pre_aov')}
city_p=stats.chi2_contingency(pd.crosstab(u.g,u.city))[1]
u['sd']=pd.to_datetime(u.signup_date).map(pd.Timestamp.toordinal);T=u[u.g=='free_delivery'];C=u[u.g=='control']
sign_p=mean('sd')[5]
u['chg']=u.late-u.early;T=u[u.g=='free_delivery'];C=u[u.g=='control'];novel=mean('chg')
w=db.execute("""SELECT grp g, date_diff('day',DATE '2026-09-28',ts::DATE)//7+1 wk, customer_id, count(*) n FROM o WHERE post AND night GROUP BY ALL""").df()
weekly=[]
for k in range(1,9):
    s=w[w.wk==k].set_index('customer_id').n
    u['w']=u.customer_id.map(s).fillna(0);T=u[u.g=='free_delivery'];C=u[u.g=='control'];m=mean('w')
    weekly.append((k,m[0],m[1],100*m[2]/m[0],100*m[3]/m[0],100*m[4]/m[0]))
