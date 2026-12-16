"""Live dashboard. Reuses the pipeline's extract and transform steps (no database needed)."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import extract, transform  # noqa: E402


@st.cache_data(ttl=3600)
def load_data() -> pd.DataFrame:
    df = transform(extract())
    # the API also returns the rest of today as a forecast, so keep past hours only
    now = pd.Timestamp.now(tz='Asia/Kolkata').tz_localize(None)
    return df[df['recorded_at'] <= now]


st.set_page_config(page_title='Coimbatore Weather', layout='wide')
st.title('Coimbatore Weather Dashboard')
st.caption('Past 7 days plus today, hourly, from the Open-Meteo API (model estimates). Refreshes every hour.')

try:
    df = load_data()
except Exception:
    st.error('Could not fetch weather data right now. Please reload in a few minutes.')
    st.stop()

latest = df.iloc[-1]
a, b, c, d = st.columns(4)
a.metric('Latest temperature', f"{latest['temperature_c']:.1f} °C")
b.metric('Latest humidity', f"{latest['humidity_pct']:.0f}%")
c.metric('Highest temperature', f"{df['temperature_c'].max():.1f} °C")
d.metric('Total rain', f"{df['rain_mm'].sum():.1f} mm")

hourly = df.set_index('recorded_at')
st.subheader('Temperature (°C)')
st.line_chart(hourly['temperature_c'])
st.subheader('Humidity (%)')
st.line_chart(hourly['humidity_pct'])

daily = df.groupby('reading_date').agg(
    avg_temp=('temperature_c', 'mean'), max_temp=('temperature_c', 'max'),
    min_temp=('temperature_c', 'min'), total_rain_mm=('rain_mm', 'sum'))
daily['change_from_prev_day'] = daily['avg_temp'].diff()
st.subheader('Daily summary')
st.dataframe(daily.round(1), width='stretch')

st.subheader('Three hottest hours of the day, on average')
hottest = df.groupby('hour_of_day')['temperature_c'].mean().nlargest(3).round(1)
st.dataframe(hottest.rename('avg_temp'))
