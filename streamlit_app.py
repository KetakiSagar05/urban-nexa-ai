import pandas as pd
import streamlit as st

st.set_page_config(page_title="Urban Nexus AI", layout="wide")

st.title("Urban Nexus AI")
st.write("Urban telemetry, sustainability & city intelligence starter app.")

st.sidebar.header("Filters")
ward = st.sidebar.selectbox("Select Area", ["Kothrud", "Hinjawadi", "Shivajinagar", "Viman Nagar"])
metric = st.sidebar.selectbox("Select Metric", ["Traffic Index", "AQI Score", "Power Load"])

data = {
    "Kothrud": {"Traffic Index": 72, "AQI Score": 88, "Power Load": 64},
    "Hinjawadi": {"Traffic Index": 85, "AQI Score": 94, "Power Load": 81},
    "Shivajinagar": {"Traffic Index": 79, "AQI Score": 91, "Power Load": 70},
    "Viman Nagar": {"Traffic Index": 68, "AQI Score": 76, "Power Load": 61},
}

df = pd.DataFrame(
    {
        "Area": list(data.keys()),
        metric: [data[area][metric] for area in data],
    }
)

col1, col2 = st.columns(2)
col1.metric("Selected Area", ward)
col2.metric(f"{ward} - {metric}", data[ward][metric])

st.subheader(f"{metric} Across Areas")
st.bar_chart(df.set_index("Area"))

st.dataframe(df, use_container_width=True)
