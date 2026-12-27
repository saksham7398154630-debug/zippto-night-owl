import streamlit as st,pandas as pd
st.set_page_config(layout='wide',page_title='Zippto Night Owl')
d=st.cache_data(pd.read_parquet)('outputs/orders_clean.parquet')
d['band']=pd.cut(d.hour,[-1,3,9,16,23],labels=['00-04','04-10','10-17','17-24']).astype(str)
d['week']=d.week.dt.date.astype(str)
for col,label in [('city','City'),('band','Hour band'),('week','Week'),('arm','Experiment group')]:
    pick=st.sidebar.multiselect(label,sorted(d[col].dropna().unique()))
    if pick: d=d[d[col].isin(pick)]
st.title('Zippto Night Owl')
if d.empty: st.stop()
n=d.groupby('user_id').size()
for c,(k,v) in zip(st.columns(6),[('Orders',f'{len(d):,}'),('GMV',f'₹{d.gmv.sum():,.0f}'),('AOV',f'₹{d.gmv.mean():,.1f}'),('Margin/order',f'₹{d.cm.mean():,.2f}'),('Repeat rate',f'{(n>=2).mean():.1%}'),('On-time',f'{d.ontime.mean():.1%}')]): c.metric(k,v)
by=st.selectbox('Drill down by',['week','city','band','arm','store_id'])
t=d.groupby(by).agg(orders=('order_id','size'),gmv=('gmv','sum'),aov=('gmv','mean'),margin_per_order=('cm','mean'),on_time=('ontime','mean'))
st.bar_chart(t[st.selectbox('Metric',t.columns)]); st.dataframe(t)
x=st.selectbox('Show orders for',t.index); st.dataframe(d[d[by]==x].head(500))
