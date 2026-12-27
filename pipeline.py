import json,glob,sys,duckdb,pandas as pd,numpy as np
from scipy import stats
C=json.load(open('config.json'))
for k in ['gross_margin_pct','packaging_per_order','night_store_cost_per_store_night']:
    if C[k] is None: sys.exit(f'Set {k} in config.json from data/raw/cost_sheet.json')
def load(pat,need):
    f=glob.glob(f'data/raw/**/{pat}',recursive=True)
    if not f: sys.exit(f'No file matches {pat}')
    d=pd.concat([pd.read_csv(x,dtype=str) for x in f],ignore_index=True)
    low={c.lower().strip():c for c in d.columns}
    ren={low[a]:k for k,v in C['columns'].items() for a in [next((a for a in v if a in low),None)] if a}
    d=d.rename(columns=ren)
    miss=[c for c in need if c not in d]
    if miss: sys.exit(f'{pat}: map {miss} in config.json. Columns found: {list(d.columns)}')
    return d
o=load(C['files']['orders'],['order_id','user_id','store_id','ts','promised','status','gmv'])
a=load(C['files']['assign'],['user_id','group'])
s=load(C['files']['stores'],['store_id','city'])
dq=[]
def log(issue,n,fix,before): dq.append(dict(issue=issue,rows=int(n),fix=fix,before=before,after=len(o)))
raw=len(o)
# timezones: an explicit marker means UTC; unmarked stamps are read as IST
def to_ist(t,tz):
    t=t.fillna('').str.strip()
    utc=t.str.contains(r'(?:Z|UTC|\+00:?00)$',regex=True)|tz.fillna('').str.upper().eq('UTC')
    x=pd.to_datetime(t.str.replace(r'\s*(?:Z|UTC|IST|[+-]\d\d:?\d\d)$','',regex=True),format='mixed',errors='coerce')
    return x+pd.to_timedelta(np.where(utc,330,0),unit='m'),utc
tz=o['tz'] if 'tz' in o else pd.Series('',index=o.index)
o['ts'],utc=to_ist(o.ts,tz)
log('UTC timestamps',utc.sum(),'+5:30 to IST',raw); n_utc=int(utc.sum())
log('Unparseable timestamps',o.ts.isna().sum(),'dropped',len(o)); o=o[o.ts.notna()].copy(); dq[-1]['after']=len(o)
if 'delivered_ts' in o:
    d,_=to_ist(o.delivered_ts,tz.loc[o.index]); o['mins']=(d-o.ts).dt.total_seconds()/60
else: o['mins']=pd.to_numeric(o.minutes,errors='coerce')
for c in ['gmv','discount','fee','promised']:
    o[c]=pd.to_numeric(o[c],errors='coerce') if c in o else 0.0
o[['discount','fee']]=o[['discount','fee']].fillna(0)
def city(x):
    k=str(x).strip().lower(); return C['city_aliases'].get(k,k.title())
bad=(s.city!=s.city.map(city)).sum(); s['city']=s.city.map(city)
dq.append(dict(issue='City spellings (stores file)',rows=int(bad),fix='trim, case, alias map',before=len(s),after=len(s)))
neg=o.gmv<0
ref,o=o[neg].copy(),o[~neg].copy()
log('Refunds as negative rows',len(ref),'moved to refunds table, joined by order_id',len(o)+len(ref))
b=len(o); o=o.drop_duplicates('order_id'); n_dup=b-len(o); log('Duplicate orders',n_dup,'keep one per order_id',b)
b = len(ref)

# Remove duplicate refund IDs and retain one refund per refund order ID
ref = ref.drop_duplicates('order_id')

# Match refund ID O123-R to original order ID O123
ref['parent_order_id'] = ref['order_id'].str.replace(r'-R$', '', regex=True)

dq.append(dict(
    issue='Duplicate refund rows',
    rows=b-len(ref),
    fix='drop duplicate refund IDs and link using parent order ID',
    before=b,
    after=len(ref)
))
test=o.order_id.str.contains('test',case=False,na=False)|o.user_id.str.contains('test',case=False,na=False)
if 'test' in o: test|=o.test.fillna('').str.lower().isin(['1','true','yes'])
b=len(o); o=o[~test]; log('Test orders',test.sum(),'dropped',b)
ok=o.status.str.strip().str.lower().isin(C['delivered_values'])
b=len(o); o=o[ok]; log('Not delivered (statuses: see README)',(~ok).sum(),'dropped',b)
o=o.drop(columns=['city'],errors='ignore').merge(s[['store_id','city']].drop_duplicates('store_id'),on='store_id',how='left')
o = o.merge(
    ref.groupby('parent_order_id')['gmv'].sum().abs().rename('refund'),
    left_on='order_id',
    right_index=True,
    how='left'
).fillna({'refund': 0})
o['hour']=o.ts.dt.hour; o['night']=o.hour<4
o['since']=o.ts>='2026-09-28'
o['week']=o.ts.dt.to_period('W').dt.start_time
o['ontime']=np.where(o.mins.notna(),(o.mins<=o.promised).astype(float),np.nan)
r=pd.read_csv(glob.glob('data/raw/**/cost_rider_by_hour.csv',recursive=True)[0])
hc=next(c for c in r if 'hour' in c.lower()); cc=next(c for c in r if c!=hc and ('cost' in c.lower() or 'rider' in c.lower()))
o['rider']=o.hour.map(dict(zip(r[hc].astype(str).str.extract(r'(\d+)')[0].astype(int),r[cc])))
assert o.rider.notna().all(),'rider cost missing for some hours'
# net revenue: confirm this definition against the cost sheet
# Revenue after discounts and refunds
o['net_rev'] = (
    (o.gmv - o.discount - o.refund) * C['gross_margin_pct']
    + o.fee
)

# Variable contribution margin
o['var_cm'] = (
    o.net_rev
    - o.rider
    - C['packaging_per_order']
)
# Only night-enabled stores incur fixed cost.
# Charge each eligible store for every calendar night since launch.
nights = pd.DataFrame({
    'date': pd.date_range('2026-09-28', o.ts.max().normalize())
})

enabled = s[
    s['night_enabled'].astype(str).str.strip().str.lower().isin(['true', '1', 'yes'])
].copy()

sn = (
    enabled[['store_id', 'city']]
    .drop_duplicates('store_id')
    .merge(nights, how='cross')
)

sn['week'] = sn.date.dt.to_period('W').dt.start_time

cost = (
    sn.groupby(['city', 'week'])
    .size()
    * C['night_store_cost_per_store_night']
)
# Allocate all enabled-store fixed costs across each city's night orders.
m = o.night & o.since

o['store_cost'] = 0.0

night_orders_by_city = o.loc[m].groupby('city').size()
total_cost_by_city = cost.groupby('city').sum()

city_cost_per_order = (
    total_cost_by_city / night_orders_by_city
)

o.loc[m, 'store_cost'] = (
    o.loc[m, 'city'].map(city_cost_per_order)
)

# Include zero-order store-night costs in the allocation.
assert abs(
    o.loc[m, 'store_cost'].sum() - cost.sum()
) < 1, 'Store cost allocation mismatch'

# Final contribution margin
o['cm'] = o['var_cm'] - o['store_cost']
a['arm']=np.where(a.group.str.lower().str.strip().isin(C['treatment_values']),'free','control')
dup_a=a.user_id.duplicated().sum(); a=a.drop_duplicates('user_id')
o=o.merge(a[['user_id','arm']],on='user_id',how='left').fillna({'arm':'not assigned'})
db=duckdb.connect(); db.register('orders',o); db.register('assign',a)
out=['# Answers\n']
for q in open('sql/questions.sql').read().split('-- ')[1:]:
    name,sql=q.split('\n',1)
    if name.startswith('Q10'): res=f'{n_dup}'; sql='-- pipeline.py: non-refund rows minus unique order_id'
    elif name.startswith('Q11'): res=f'{n_utc}'; sql='-- pipeline.py: rows with Z / UTC / +00:00 marker or tz=UTC'
    else: res=db.execute(sql).df().to_markdown(index=False,floatfmt='.2f')
    out.append(f'## {name}\n\n{res}\n\n```sql\n{sql.strip()}\n```\n')
open('outputs/answers.md','w').write('\n'.join(out))
pd.DataFrame(dq).to_csv('outputs/data_quality.csv',index=False)
db.execute("select night,city,case when hour<4 then '00-04' when hour<10 then '04-10' when hour<17 then '10-17' else '17-24' end band,count(*) orders,avg(gmv) aov,avg(net_rev) net_rev,avg(rider) rider,avg(store_cost) store,avg(cm) cm_per_order from orders where since group by all order by all").df().to_csv('outputs/unit_economics.csv',index=False)
o[['order_id','user_id','city','store_id','ts','week','hour','night','since','arm','gmv','refund','net_rev','rider','store_cost','cm','ontime']].to_parquet('outputs/orders_clean.parquet')
# experiment: all assigned users are the denominator
p=o[o.since]
u=a[['user_id','arm']].merge(p.groupby('user_id').agg(orders=('order_id','size'),night_orders=('night','sum'),gmv=('gmv','sum'),margin=('var_cm','sum')),on='user_id',how='left').fillna(0)
u['converted']=(u.orders>0).astype(float); u['night_converted']=(u.night_orders>0).astype(float)
pre=o[~o.since].groupby('user_id').agg(pre_orders=('order_id','size'),pre_gmv=('gmv','sum'))
u=u.merge(pre,on='user_id',how='left').fillna(0)
def diff(x,y):
    d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    return dict(free=x.mean(),control=y.mean(),diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,p=stats.ttest_ind(x,y,equal_var=False).pvalue,lift_pct=100*d/y.mean() if y.mean() else np.nan)
T,K=u[u.arm=='free'],u[u.arm=='control']
rows=[dict(metric=c,**diff(T[c],K[c])) for c in ['pre_orders','pre_gmv','converted','night_converted','orders','night_orders','margin']]
buy=u[u.orders>0]; rows.append(dict(metric='aov_per_buyer',**diff(*[buy[buy.arm==g].gmv/buy[buy.arm==g].orders for g in ['free','control']])))
ex=pd.DataFrame(rows)
wk=[dict(week=w,**diff(*[u[u.arm==g].user_id.map(x[x.arm==g].groupby('user_id').size()).fillna(0) for g in ['free','control']])) for w,x in p[p.night].groupby('week')]
srm=stats.chisquare([len(T),len(K)]).pvalue
open('outputs/experiment.md','w').write(f'# Experiment\n\nUsers: free {len(T)}, control {len(K)}. Sample-ratio p={srm:.4f}. Duplicate assignments dropped: {dup_a}.\n\npre_* rows check randomisation. margin is per assigned user, before fixed store cost.\n\n{ex.to_markdown(index=False,floatfmt=".4f")}\n\n## Night orders per assigned user by week (novelty)\n\n{pd.DataFrame(wk).to_markdown(index=False,floatfmt=".4f")}\n')
cm=o[m].cm.mean(); mg=ex.set_index('metric').loc['margin']
verdict='KEEP nights' if cm>0 else 'CONTINUE only as a time-boxed test' if mg.ci_low>0 else 'STOP or restructure night delivery'
open('docs/cfo_memo.md','w').write(f'''# Memo to CFO: night delivery
**Draft decision (rule-based, review it):** {verdict}

**Evidence**
1. Night contribution margin per order since launch: INR {cm:.2f} (day: INR {o[o.since&~o.night].cm.mean():.2f}).
2. Free delivery changed margin per assigned user by INR {mg['diff']:.2f} (95% CI {mg.ci_low:.2f} to {mg.ci_high:.2f}).
3. City detail: see outputs/unit_economics.csv. TODO: name the worst city and its cause.

**Risks**
- 8 weeks may be too short to show a lasting habit; check the weekly lift.
- The experiment tests the fee waiver, not whether night delivery should exist.
- Margin depends on the net revenue definition and store cost allocation.
''')
print('Done. See outputs/ and docs/')
