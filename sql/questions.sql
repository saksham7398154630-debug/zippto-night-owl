-- Q1 Delivered orders, all weeks
select count(*) orders from orders
-- Q2 Net GMV by city since launch
select city,sum(gmv-refund) net_gmv from orders where since group by city order by 2 desc
-- Q3 Night share %
select 100.0*avg(night::int) night_pct from orders where since
-- Q4 AOV night vs day
select night,avg(gmv) aov from orders where since group by night
-- Q5 On-time % night vs day
select night,100*avg(ontime) ontime_pct from orders where since group by night
-- Q6 Contribution margin per order
select night,sum(cm)/count(*) cm_per_order from orders where since group by night
-- Q7 Most negative city per night order
select city,avg(cm) cm from orders where since and night group by city order by cm limit 1
-- Q8 Night repeat rate %
select 100.0*avg((n>=2)::int) repeat_pct from (select user_id,count(*) n from orders where since and night group by user_id)
-- Q9 Refund rate %
select night,100*sum(refund)/sum(gmv) refund_pct from orders where since group by night
-- Q10 Duplicate rows removed
-- Q11 Raw UTC rows
-- Q12 Night orders per assigned user and lift
with u as (select a.user_id,a.arm,count(o.order_id) n from assign a left join orders o on o.user_id=a.user_id and o.since and o.night group by all), g as (select arm,avg(n) v from u group by arm) select f.v free,c.v control,100*(f.v/c.v-1) lift_pct from g f,g c where f.arm='free' and c.arm='control'
