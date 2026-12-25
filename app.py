import altair as alt, pandas as pd, streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
load = st.cache_data(lambda: pd.read_parquet("orders_clean.parquet"))
df = load()

st.title("Zippto Night Owl")
st.caption("Cleaned, delivered orders (IST). Night delivery launched in week 9. "
           "Margin includes night store cost and excludes refunds.")
BANDS = {"All hours": (0, 24), "Night 00-04": (0, 4), "Day 04-24": (4, 24), "00-02": (0, 2), "02-04": (2, 4),
         "04-06": (4, 6), "06-12": (6, 12), "12-18": (12, 18), "18-22": (18, 22), "22-24": (22, 24)}
s = st.sidebar
city = s.selectbox("City", ["All"] + sorted(df.city.unique()))
band = s.selectbox("Hour band", list(BANDS))
w0, w1 = s.slider("Weeks", 1, 16, (9, 16))
grp = s.selectbox("Experiment group", ["All", "control", "free_delivery"])

lo, hi = BANDS[band]
f = df[(df.hour >= lo) & (df.hour < hi)]
if city != "All":
    f = f[f.city == city]
if grp != "All":
    f = f[f.grp == grp]
allweeks = f
f = f[f.week.between(w0, w1)]
if f.empty:
    st.warning("No orders for these filters. Night orders start in week 9.")
    st.stop()

def kpis(x):
    per_customer = x.customer_id.value_counts()
    return {"Orders": len(x), "GMV (Rs)": x.gmv.sum(), "AOV (Rs)": x.gmv.mean(), "Margin/order (Rs)": x.cm.mean(),
            "Repeat rate %": 100 * (per_customer >= 2).mean(), "On-time %": 100 * x.on_time.mean()}

for col, (name, v) in zip(st.columns(6), kpis(f).items()):
    col.metric(name, f"{v:,.0f}" if name in ("Orders", "GMV (Rs)") else f"{v:,.1f}")

metric = st.selectbox("Weekly trend", list(kpis(f)))
trend = pd.DataFrame([(w, kpis(x)[metric]) for w, x in allweeks.groupby("week")], columns=["Week", metric])
y = alt.Y(f"{metric.replace('.', '')}:Q", title=metric,
          scale=alt.Scale(domain=[min(0, trend[metric].min() * 1.15), max(0, trend[metric].max()) * 1.15]))
base = alt.Chart(trend.rename(columns={metric: metric.replace('.', '')})).encode(x=alt.X("Week:O"), y=y)
labels = base.mark_text(dy=-8, color="gray").encode(text=alt.Text(f"{metric.replace('.', '')}:Q", format=",.0f" if trend[metric].abs().max() > 1000 else ",.1f"))
st.altair_chart((base.mark_bar() + labels).properties(height=380))

st.subheader("Drill down")
def table(x, by):
    st.dataframe(pd.DataFrame({k: kpis(g) for k, g in x.groupby(by)}).T.round(1))

table(f, "city")
c = st.selectbox("Open a city", ["-"] + sorted(f.city.unique()))
if c != "-":
    fc = f[f.city == c]
    table(fc, "store_id")
    store = st.selectbox("Open a store", ["-"] + sorted(fc.store_id.unique()))
    if store != "-":
        st.caption("Latest 200 orders")
        st.dataframe(fc[fc.store_id == store].tail(200).iloc[::-1], hide_index=True)
