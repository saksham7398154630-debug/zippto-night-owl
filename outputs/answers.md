# Answers

## Q1 Delivered orders, all weeks

|   orders |
|---------:|
|   316981 |

```sql
select count(*) orders from orders
```

## Q2 Net GMV by city since launch

| city      |     net_gmv |
|:----------|------------:|
| Bengaluru | 32123771.74 |
| Mumbai    | 29164027.49 |
| Gurugram  | 17017372.66 |
| Hyderabad | 16815852.52 |

```sql
select city,sum(gmv-refund) net_gmv from orders where since group by city order by 2 desc
```

## Q3 Night share %

|   night_pct |
|------------:|
|       16.89 |

```sql
select 100.0*avg(night::int) night_pct from orders where since
```

## Q4 AOV night vs day

| night   |    aov |
|:--------|-------:|
| True    | 475.08 |
| False   | 575.30 |

```sql
select night,avg(gmv) aov from orders where since group by night
```

## Q5 On-time % night vs day

| night   |   ontime_pct |
|:--------|-------------:|
| False   |        66.58 |
| True    |        80.31 |

```sql
select night,100*avg(ontime) ontime_pct from orders where since group by night
```

## Q6 Contribution margin per order

| night   |   cm_per_order |
|:--------|---------------:|
| False   |          94.88 |
| True    |         -24.36 |

```sql
select night,sum(cm)/count(*) cm_per_order from orders where since group by night
```

## Q7 Most negative city per night order

| city      |     cm |
|:----------|-------:|
| Hyderabad | -54.67 |

```sql
select city,avg(cm) cm from orders where since and night group by city order by cm limit 1
```

## Q8 Night repeat rate %

|   repeat_pct |
|-------------:|
|        85.72 |

```sql
select 100.0*avg((n>=2)::int) repeat_pct from (select user_id,count(*) n from orders where since and night group by user_id)
```

## Q9 Refund rate %

| night   |   refund_pct |
|:--------|-------------:|
| True    |         2.72 |
| False   |         1.81 |

```sql
select night,100*sum(refund)/sum(gmv) refund_pct from orders where since group by night
```

## Q10 Duplicate rows removed

3579

```sql
-- pipeline.py: non-refund rows minus unique order_id
```

## Q11 Raw UTC rows

102224

```sql
-- pipeline.py: rows with Z / UTC / +00:00 marker or tz=UTC
```

## Q12 Night orders per assigned user and lift

|   free |   control |   lift_pct |
|-------:|----------:|-----------:|
|   0.75 |      0.65 |      14.85 |

```sql
with u as (select a.user_id,a.arm,count(o.order_id) n from assign a left join orders o on o.user_id=a.user_id and o.since and o.night group by all), g as (select arm,avg(n) v from u group by arm) select f.v free,c.v control,100*(f.v/c.v-1) lift_pct from g f,g c where f.arm='free' and c.arm='control'
```
