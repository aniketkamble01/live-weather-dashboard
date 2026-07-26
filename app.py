import requests
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Weather Dashboard", page_icon="", layout="wide")

st.title("Live Weather Dashboard")
st.caption("Data by Open-Meteo.com (CC BY 4.0) — no API key required.")

# ---------------------------------------------------------------------------
# Predefined cities (name -> lat, lon). A city selector is our first input widget.
# ---------------------------------------------------------------------------
CITIES = {
    "Pune, India": (18.5204, 73.8567),
    "Mumbai, India": (19.0760, 72.8777),
    "Delhi, India": (28.6139, 77.2090),
    "London, UK": (51.5074, -0.1278),
    "New York, USA": (40.7128, -74.0060),
    "Tokyo, Japan": (35.6762, 139.6503),
    "Sydney, Australia": (-33.8688, 151.2093),
}

# --- Input widget 1: city selector ---
city_name = st.selectbox("Choose a city", list(CITIES.keys()), index=0)

# --- Input widget 2: forecast horizon slider ---
forecast_days = st.slider("Forecast horizon (days)", min_value=1, max_value=7, value=3)

lat, lon = CITIES[city_name]


@st.cache_data(ttl=600)
def fetch_weather(latitude: float, longitude: float, days: int) -> dict:
    """
    GET request to the Open-Meteo Forecast API (free, no API key needed).
    Endpoint: https://api.open-meteo.com/v1/forecast
    Returns hourly temperature, precipitation, and wind speed for the
    requested location and horizon.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "forecast_days": days,
        "timezone": "auto",
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


with st.spinner(f"Fetching live forecast for {city_name}..."):
    try:
        data = fetch_weather(lat, lon, forecast_days)
    except requests.exceptions.RequestException as exc:
        st.error(f"Could not reach the Open-Meteo API: {exc}")
        st.stop()

hourly = data.get("hourly", {})
df = pd.DataFrame(
    {
        "time": pd.to_datetime(hourly.get("time", [])),
        "Temperature (°C)": hourly.get("temperature_2m", []),
        "Precipitation (mm)": hourly.get("precipitation", []),
        "Wind Speed (km/h)": hourly.get("wind_speed_10m", []),
    }
).set_index("time")

st.subheader(f"Hourly forecast — {city_name} ({forecast_days}-day horizon)")

col1, col2, col3 = st.columns(3)
col1.metric("Current Temperature", f"{df['Temperature (°C)'].iloc[0]:.1f} °C")
col2.metric("Max Wind Speed (period)", f"{df['Wind Speed (km/h)'].max():.1f} km/h")
col3.metric("Total Precipitation (period)", f"{df['Precipitation (mm)'].sum():.1f} mm")

# --- Chart 1: line chart ---
st.markdown("**Temperature over time**")
st.line_chart(df["Temperature (°C)"])

# --- Chart 2: bar chart ---
st.markdown("**Precipitation over time**")
st.bar_chart(df["Precipitation (mm)"])

# --- Chart 3: area/line chart ---
st.markdown("**Wind speed over time**")
st.area_chart(df["Wind Speed (km/h)"])

# --- Data table that responds to the widgets above ---
st.subheader("Raw hourly data")
st.dataframe(df, use_container_width=True)

st.caption(
    "Source: Open-Meteo.com Forecast API — "
    "https://api.open-meteo.com/v1/forecast (GET request, no authentication)."
)