"""Smog dashboard on top of the dbt marts. Run with: streamlit run dashboard/app.py"""

import os
from pathlib import Path

import charts
import duckdb
import pandas as pd
import streamlit as st

DATA_DIR = Path(os.environ.get("AIRQ_DATA_DIR", Path(__file__).resolve().parents[1] / "data"))

st.set_page_config(page_title="Pakistan smog tracker", page_icon="🌫️", layout="wide")


@st.cache_data(ttl=600)
def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    # Open and close per query, so the pipeline can take the write lock in between.
    with duckdb.connect(str(DATA_DIR / "warehouse.duckdb"), read_only=True) as con:
        return con.execute(sql, params).df()


if not (DATA_DIR / "warehouse.duckdb").exists():
    st.error(f"No warehouse in {DATA_DIR}. Run the pipeline first (see the README).")
    st.stop()

cities = query("select city_id, city_name from marts.dim_city order by city_name")
names = dict(zip(cities["city_id"], cities["city_name"], strict=True))

left, right = st.columns([3, 1], vertical_alignment="bottom")
left.title("Pakistan smog tracker")
default = list(names).index("lahore")
city = right.selectbox("City", list(names), index=default, format_func=names.get)

daily = query(
    "select * from marts.fct_air_quality_daily where city_id = ? order by date_local", (city,)
)
episodes = query(
    "select * from marts.fct_smog_episodes where city_id = ? order by days desc, started_on",
    (city,),
)
latest, year = daily.iloc[-1], daily.tail(365)

st.caption(
    f"{len(names)} cities, updated to {latest['date_local']:%d %B %Y}. "
    "PM2.5 comes from the CAMS global model, not from street-level sensors."
)

a, b, c, d = st.columns(4)
a.metric(f"AQI on {latest['date_local']:%d %b}", int(latest["aqi"]), border=True)
b.metric("Mean PM2.5, last 365 days", f"{year['pm2_5_avg'].mean():.0f} µg/m³", border=True)
c.metric(
    "Days above WHO guideline, last 365",
    f"{year['is_above_who_guideline'].mean():.0%}",
    border=True,
)
d.metric(
    "Longest smog episode",
    f"{int(episodes['days'].iloc[0])} days" if len(episodes) else "None",
    border=True,
)

st.subheader("Monthly PM2.5 by city")
st.plotly_chart(
    charts.heatmap(query("select * from marts.agg_city_month join marts.dim_city using (city_id)")),
    width="stretch",
)

st.subheader(f"Daily PM2.5 in {names[city]}, with a 14-day average")
st.plotly_chart(charts.daily_line(daily), width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Winter PM2.5 by daily wind speed")
    st.plotly_chart(
        charts.wind_bars(
            query("select * from marts.agg_wind_effect where city_id = ? order by 2", (city,))
        ),
        width="stretch",
    )
with right:
    st.subheader("Longest smog episodes")
    st.dataframe(
        episodes[["started_on", "ended_on", "days", "pm2_5_avg", "peak_aqi"]].head(9),
        hide_index=True,
        width="stretch",
        column_config={
            "started_on": st.column_config.DateColumn("From", format="D MMM YYYY"),
            "ended_on": st.column_config.DateColumn("To", format="D MMM YYYY"),
            "days": "Days",
            "pm2_5_avg": st.column_config.NumberColumn("Mean PM2.5", format="%.0f"),
            "peak_aqi": "Peak AQI",
        },
    )
    st.caption("Three or more days in a row with an AQI of 201 or higher.")
