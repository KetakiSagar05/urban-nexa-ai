import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.express as px
import psycopg2
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Urban Nexus | Pune Smart City & ESG Platform",
    page_icon="🏙️",
    layout="wide",
)


@st.cache_data(ttl=1800)
def fetch_open_meteo_live_aq(lat: float, lon: float) -> dict | None:
    """Fetch latest hourly PM2.5, PM10, NO2 and US AQI from Open-Meteo (free, no key)."""
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={lat}&longitude={lon}"
        "¤t=pm2_5,pm10,nitrogen_dioxide,us_aqi"
        "&timezone=Asia%2FKolkata"
    )
    try:
        resp = requests.get(url, timeout=6)
        resp.raise_for_status()
        current = resp.json().get("current", {})
        if not current:
            return None
        return {
            "pm2_5": current.get("pm2_5"),
            "pm10": current.get("pm10"),
            "no2": current.get("nitrogen_dioxide"),
            "us_aqi": current.get("us_aqi"),
            "time": current.get("time"),
        }
    except Exception:
        return None


def build_rush_hour_curve(base_traffic: float) -> pd.DataFrame:
    """Generate a realistic 24-hour Pune diurnal congestion curve anchored to the corridor baseline."""
    hours = list(range(24))
    # Normalized weights capturing morning (9-11 AM) and evening (6-8:30 PM) Pune rush hours
    pattern = [
        0.32, 0.25, 0.22, 0.20, 0.24, 0.35,
        0.55, 0.78, 0.96, 1.08, 1.02, 0.88,
        0.80, 0.76, 0.78, 0.85, 0.95, 1.10,
        1.15, 1.08, 0.88, 0.68, 0.50, 0.40,
    ]
    values = [min(100.0, round(base_traffic * w, 1)) for w in pattern]
    labels = [f"{h:02d}:00" for h in hours]
    return pd.DataFrame({"Hour": hours, "Time": labels, "Congestion_Index": values})


def get_neon_connection():
    db_url = None
    if "DATABASE_URL" in st.secrets:
        db_url = st.secrets["DATABASE_URL"]
    elif "connections" in st.secrets and "neon" in st.secrets["connections"]:
        db_url = st.secrets["connections"]["neon"].get("url")
    if not db_url:
        return None
    return psycopg2.connect(db_url)


def log_simulation_run(
    zone: str,
    ev_adoption: int,
    solar_share: int,
    green_boost: int,
    simulated_aqi: float,
    simulated_co2: float,
    suitability_index: float,
) -> bool:
    conn = get_neon_connection()
    if conn is None:
        return False
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS simulation_logs (
                        id SERIAL PRIMARY KEY,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        zone TEXT NOT NULL,
                        ev_adoption INTEGER NOT NULL,
                        solar_share INTEGER NOT NULL,
                        green_boost INTEGER NOT NULL,
                        simulated_aqi DOUBLE PRECISION NOT NULL,
                        simulated_co2 DOUBLE PRECISION NOT NULL,
                        suitability_index DOUBLE PRECISION NOT NULL
                    );
                """)
                cur.execute(
                    """
                    INSERT INTO simulation_logs (
                        zone, ev_adoption, solar_share, green_boost,
                        simulated_aqi, simulated_co2, suitability_index
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s);
                    """,
                    (
                        zone,
                        ev_adoption,
                        solar_share,
                        green_boost,
                        simulated_aqi,
                        simulated_co2,
                        suitability_index,
                    ),
                )
        conn.close()
        return True
    except Exception:
        try:
            conn.close()
        except Exception:
            pass
        return False


# Classic Light-Blue Glassmorphism Styling
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 45%, #e2e8f0 100%);
    }
    div[data-testid="stMetric"], div[data-testid="stExpander"] {
        background: rgba(255, 255, 255, 0.72);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.85);
        border-radius: 16px;
        padding: 16px 20px;
        box-shadow: 0 8px 24px rgba(14, 116, 144, 0.08);
    }
    .glass-banner {
        background: rgba(255, 255, 255, 0.78);
        backdrop-filter: blur(14px);
        border: 1px solid rgba(186, 230, 253, 0.9);
        border-radius: 18px;
        padding: 20px 26px;
        margin-bottom: 18px;
        box-shadow: 0 10px 30px rgba(2, 132, 199, 0.09);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# Pune Corridor Dataset + Spatial H3 Cell Reference IDs & Clusters
PUNE_ZONES = pd.DataFrame(
    [
        {"H3_Cell": "8861892413fffff", "H3_Cluster": "NW IT & Transit (H3-NW1)", "Zone": "Hinjawadi IT Park", "lat": 18.5913, "lon": 73.7389, "Traffic_Index": 86, "AQI": 94, "Green_Cover_%": 24, "Scope1_2_tCO2": 420, "Tech_Job_Openings": 1450, "Avg_Rent_INR": 24500, "Top_Skill": "AI/ML & Cloud"},
        {"H3_Cell": "8861892417fffff", "H3_Cluster": "NW IT & Transit (H3-NW1)", "Zone": "Wakad", "lat": 18.5987, "lon": 73.7688, "Traffic_Index": 78, "AQI": 85, "Green_Cover_%": 28, "Scope1_2_tCO2": 310, "Tech_Job_Openings": 820, "Avg_Rent_INR": 22000, "Top_Skill": "Data Engineering"},
        {"H3_Cell": "886189245bfffff", "H3_Cluster": "West Growth & Green (H3-W2)", "Zone": "Baner - Balewadi", "lat": 18.5642, "lon": 73.7769, "Traffic_Index": 74, "AQI": 79, "Green_Cover_%": 33, "Scope1_2_tCO2": 290, "Tech_Job_Openings": 1120, "Avg_Rent_INR": 27000, "Top_Skill": "Analytics & Product"},
        {"H3_Cell": "8861892453fffff", "H3_Cluster": "West Growth & Green (H3-W2)", "Zone": "Kothrud", "lat": 18.5074, "lon": 73.8077, "Traffic_Index": 69, "AQI": 72, "Green_Cover_%": 41, "Scope1_2_tCO2": 210, "Tech_Job_Openings": 540, "Avg_Rent_INR": 21500, "Top_Skill": "Embedded & IoT"},
        {"H3_Cell": "8861892447fffff", "H3_Cluster": "Central Urban Core (H3-C3)", "Zone": "Shivajinagar", "lat": 18.5308, "lon": 73.8475, "Traffic_Index": 82, "AQI": 91, "Green_Cover_%": 31, "Scope1_2_tCO2": 365, "Tech_Job_Openings": 760, "Avg_Rent_INR": 23000, "Top_Skill": "FinTech & BI"},
        {"H3_Cell": "8861892463fffff", "H3_Cluster": "East Airport & SE Tech (H3-E4)", "Zone": "Viman Nagar", "lat": 18.5679, "lon": 73.9143, "Traffic_Index": 71, "AQI": 76, "Green_Cover_%": 35, "Scope1_2_tCO2": 275, "Tech_Job_Openings": 980, "Avg_Rent_INR": 26500, "Top_Skill": "Enterprise SaaS"},
        {"H3_Cell": "8861892467fffff", "H3_Cluster": "East Airport & SE Tech (H3-E4)", "Zone": "Hadapsar - Magarpatta", "lat": 18.5089, "lon": 73.9259, "Traffic_Index": 80, "AQI": 88, "Green_Cover_%": 34, "Scope1_2_tCO2": 390, "Tech_Job_Openings": 1240, "Avg_Rent_INR": 23500, "Top_Skill": "Cybersecurity & Data"},
    ]
)

# Sidebar Controls
with st.sidebar:
    st.header("Urban Nexus Controls")
    selected_zone = st.selectbox("Focus Pune Corridor", PUNE_ZONES["Zone"])
    cluster_filter = st.multiselect(
        "Filter H3 Spatial Clusters",
        options=sorted(PUNE_ZONES["H3_Cluster"].unique()),
        default=sorted(PUNE_ZONES["H3_Cluster"].unique()),
    )
    st.divider()
    st.subheader("Policy Simulation Sliders")
    ev_adoption = st.slider("EV Fleet Adoption (%)", 0, 80, 25)
    solar_share = st.slider("Commercial Solar Grid (%)", 0, 75, 20)
    green_boost = st.slider("Urban Tree Canopy Expansion (%)", 0, 30, 10)
    st.caption("Adjust sliders to simulate real-time AQI & CO₂ reductions across Pune.")

# Dynamic Policy & Suitability Calculations
df = PUNE_ZONES.copy()
df["Simulated_AQI"] = (df["AQI"] * (1 - 0.0025 * ev_adoption - 0.003 * green_boost)).round(1)
df["Simulated_CO2"] = (df["Scope1_2_tCO2"] * (1 - 0.003 * ev_adoption - 0.004 * solar_share)).round(1)
df["Effective_Green_%"] = (df["Green_Cover_%"] * (1 + green_boost / 100)).round(1)

df["Env_Health_Score"] = (100 - df["Simulated_AQI"]).clip(0, 100).round(1)
df["Mobility_Score"] = (100 - df["Traffic_Index"]).clip(0, 100).round(1)
df["Job_Access_Score"] = ((df["Tech_Job_Openings"] / df["Tech_Job_Openings"].max()) * 100).clip(0, 100).round(1)
df["Green_Score"] = ((df["Effective_Green_%"] / 50) * 100).clip(0, 100).round(1)

df["Suitability_Index"] = (
    0.30 * df["Env_Health_Score"]
    + 0.25 * df["Mobility_Score"]
    + 0.25 * df["Job_Access_Score"]
    + 0.20 * df["Green_Score"]
).round(1)

df["Suitability_Tier"] = pd.cut(
    df["Suitability_Index"],
    bins=[-1, 46, 51, 101],
    labels=["Priority Action", "Balanced", "Optimal"],
).astype(str)


if cluster_filter:
    filtered_df = df[df["H3_Cluster"].isin(cluster_filter)].copy()
else:
    filtered_df = df.copy()

zone_matches = df[df["Zone"] == selected_zone]
zone_row = zone_matches.iloc[0] if not zone_matches.empty else filtered_df.iloc[0]

with st.sidebar:
    st.divider()
    if st.button("Save Scenario to PostgreSQL"):
        saved = log_simulation_run(
            zone=str(zone_row["Zone"]),
            ev_adoption=int(ev_adoption),
            solar_share=int(solar_share),
            green_boost=int(green_boost),
            simulated_aqi=float(zone_row["Simulated_AQI"]),
            simulated_co2=float(zone_row["Simulated_CO2"]),
            suitability_index=float(zone_row["Suitability_Index"]),
        )
        if saved:
            st.success("Saved scenario to Neon PostgreSQL!")
        else:
            st.info("PostgreSQL not connected yet — check DATABASE_URL in Secrets.")

# Header Banner
st.markdown(
    """
    <div class="glass-banner">
        <h1 style="margin:0; color:#0f172a;">🏙️ Urban Nexus </h1>
        <p style="margin:4px 0 0 0; color:#334155; font-size:1.05rem;">
            Multi-Modal Urban Telemetry, ESG Carbon Analytics & Labor Intelligence Engine — Pune Metropolitan Region
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Top KPI Cards
k1, k2, k3, k4 = st.columns(4)
k1.metric("Selected Corridor", zone_row["Zone"], delta=zone_row["H3_Cluster"].split("(")[-1].replace(")", ""), delta_color="off")
k2.metric(
    "Simulated AQI",
    f"{zone_row['Simulated_AQI']}",
    delta=f"{round(zone_row['Simulated_AQI'] - zone_row['AQI'], 1)} vs baseline",
    delta_color="inverse",
)
k3.metric(
    "Net Carbon (tCO₂/mo)",
    f"{zone_row['Simulated_CO2']}",
    delta=f"{round(zone_row['Simulated_CO2'] - zone_row['Scope1_2_tCO2'], 1)} tCO₂",
    delta_color="inverse",
)
k4.metric("Settlement Suitability", f"{zone_row['Suitability_Index']} / 100", delta=zone_row["Suitability_Tier"], delta_color="off")

# Navigation Tabs
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "🗺️ Spatial Telemetry & Hotspots",
        "🌿 ESG Carbon & Policy Simulator",
        "💼 Labor & Real Estate Index",
        "📊 Power BI Integration",
    ]
)

with tab1:
    map_mode = st.radio(
        "Map Engine View",
        ["Spatial H3 & Telemetry Map", "Google Maps Corridor View"],
        horizontal=True,
    )
    color_metric = st.selectbox(
        "Color Map Markers By",
        ["Simulated_AQI", "Suitability_Index", "H3_Cluster"],
    )

    if map_mode == "Spatial H3 & Telemetry Map":
        st.subheader("Pune Urban Hotspot Map (H3 Spatial Corridors)")
        fig_map = px.scatter_map(
            filtered_df,
            lat="lat",
            lon="lon",
            size="Traffic_Index",
            color=color_metric,
            hover_name="Zone",
            hover_data={
                "H3_Cell": True,
                "H3_Cluster": True,
                "Traffic_Index": True,
                "Simulated_AQI": True,
                "Suitability_Index": True,
                "Suitability_Tier": True,
                "lat": False,
                "lon": False,
            },
            color_continuous_scale=["#0ea5e9", "#f59e0b", "#ef4444"] if color_metric != "H3_Cluster" else None,
            size_max=28,
            zoom=10.8,
            center={"lat": 18.555, "lon": 73.835},
            map_style="carto-positron",
            height=440,
        )
        fig_map.update_layout(margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig_map, width="stretch")
    else:
        st.subheader(f"Google Maps View — {zone_row['Zone']}")
        gmaps_key = ""
        try:
            gmaps_key = st.secrets.get("GOOGLE_MAPS_API_KEY", "")
        except Exception:
            gmaps_key = ""

        if gmaps_key:
            embed_src = (
                f"https://www.google.com/maps/embed/v1/place?key={gmaps_key}"
                f"&q={zone_row['lat']},{zone_row['lon']}&zoom=13"
            )
            components.iframe(embed_src, height=440, scrolling=True)
        else:
            custom_gmap_url = st.text_input(
                "Optional Google Maps Embed URL (leave blank for automatic corridor view)",
                placeholder="https://www.google.com/maps/embed?pb=...",
            ).strip()
            encoded_query = urllib.parse.quote(f"{zone_row['Zone']}, Pune, Maharashtra, India")
            if custom_gmap_url.startswith("https://www.google.com/maps/embed"):
                auto_embed_src = custom_gmap_url
            else:
                auto_embed_src = f"https://maps.google.com/maps?q={encoded_query}&t=&z=13&ie=UTF8&iwloc=&output=embed"
            components.iframe(auto_embed_src, height=440, scrolling=True)

    st.subheader("Traffic Congestion vs. Simulated AQI by Corridor")
    fig_bar = px.bar(
        filtered_df.sort_values("Traffic_Index", ascending=True),
        x="Traffic_Index",
        y="Zone",
        orientation="h",
        color="Simulated_AQI",
        color_continuous_scale=["#0284c7", "#38bdf8", "#f97316"],
        hover_data=["H3_Cell", "Suitability_Index"],
        labels={
            "Traffic_Index": "Traffic Index",
            "Zone": "Pune Corridor",
            "Simulated_AQI": "Simulated AQI",
        },
        height=390,
    )
    fig_bar.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.55)",
        margin=dict(l=20, r=30, t=20, b=50),
    )
    st.plotly_chart(fig_bar, width="stretch")

    st.markdown("---")
    st.subheader(f"Live Telemetry & Peak Rush-Hour Profile — {zone_row['Zone']}")

    corridor_lat = float(zone_row["lat"])
    corridor_lon = float(zone_row["lon"])
    corridor_traffic = float(zone_row["Traffic_Index"])

    @st.fragment(run_every="60s")
    def render_live_panel():
        live_aq = fetch_open_meteo_live_aq(corridor_lat, corridor_lon)
        now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
        current_hour = now_ist.hour

        if live_aq:
            st.caption(
                f"Source: Open-Meteo Air Quality API (updated {live_aq['time']} IST) | "
                f"Last checked: {now_ist.strftime('%H:%M:%S')} IST"
            )
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Live PM2.5 (µg/m³)", f"{live_aq['pm2_5']}")
            c2.metric("Live PM10 (µg/m³)", f"{live_aq['pm10']}")
            c3.metric("Live NO2 (µg/m³)", f"{live_aq['no2']}")
            c4.metric("Live US AQI", f"{live_aq['us_aqi']}")
        else:
            st.info("Live Open-Meteo feed temporarily unavailable — showing calibrated baseline.")

        rush_df = build_rush_hour_curve(corridor_traffic)
        fig_rush = px.line(
            rush_df,
            x="Time",
            y="Congestion_Index",
            markers=True,
            title=f"24-Hour Peak Rush-Hour Curve (Current Hour: {current_hour:02d}:00 IST)",
        )
        now_val = rush_df.loc[rush_df["Hour"] == current_hour, "Congestion_Index"].iloc[0]
        fig_rush.add_scatter(
            x=[f"{current_hour:02d}:00"],
            y=[now_val],
            mode="markers+text",
            marker=dict(size=14, color="red"),
            text=["Now"],
            textposition="top center",
            name="Current Hour",
        )
        fig_rush.update_layout(height=340, xaxis_title="Time (IST)", yaxis_title="Congestion Index (0-100)")
        st.plotly_chart(fig_rush, use_container_width=True)

    render_live_panel()

with tab2:
    st.subheader("Scope 1–3 Carbon Emissions: Baseline vs. Policy Simulation")
    esg_df = filtered_df[["Zone", "Scope1_2_tCO2", "Simulated_CO2"]].melt(
        id_vars="Zone", var_name="Scenario", value_name="Tonnes_CO2"
    )
    fig_esg = px.bar(
        esg_df,
        x="Zone",
        y="Tonnes_CO2",
        color="Scenario",
        barmode="group",
        color_discrete_map={"Scope1_2_tCO2": "#94a3b8", "Simulated_CO2": "#0ea5e9"},
        labels={"Tonnes_CO2": "Emissions (tCO₂/mo)", "Zone": "Pune Corridor"},
        height=390,
    )
    fig_esg.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.55)",
        margin=dict(l=20, r=20, t=20, b=50),
    )
    st.plotly_chart(fig_esg, width="stretch")

    st.info(
        f"Active Policy Mix: **{ev_adoption}% EV Adoption**, **{solar_share}% Solar Grid**, and **{green_boost}% Green Canopy Expansion**."
    )

with tab3:
    st.subheader("Pune Talent Demand, Rental Valuations & Suitability Score")
    fig_scatter = px.scatter(
        filtered_df,
        x="Avg_Rent_INR",
        y="Tech_Job_Openings",
        size="Suitability_Index",
        color="Suitability_Tier",
        text="Zone",
        color_discrete_map={"Optimal": "#0284c7", "Balanced": "#0d9488", "Priority Action": "#ea580c"},
        hover_data=["H3_Cell", "H3_Cluster", "Top_Skill"],
        labels={"Avg_Rent_INR": "Average Monthly Rent (INR)", "Tech_Job_Openings": "Tech Job Openings"},
        height=410,
    )
    fig_scatter.update_traces(textposition="top center")
    fig_scatter.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.55)",
        margin=dict(l=20, r=20, t=20, b=50),
    )
    st.plotly_chart(fig_scatter, width="stretch")

    with st.expander("Viva & Analytical Formula: How Settlement Suitability Is Scored"):
        st.markdown(
            """
            - **Environmental Health (30%):** `100 - Simulated_AQI`
            - **Mobility & Traffic (25%):** `100 - Traffic_Index`
            - **Job & Talent Proximity (25%):** Relative tech openings scaled to `0–100`
            - **Green Canopy (20%):** Policy-adjusted green cover scaled against a `50%` benchmark
            """
        )

    export_cols = [
        "H3_Cell",
        "H3_Cluster",
        "Zone",
        "Top_Skill",
        "Tech_Job_Openings",
        "Avg_Rent_INR",
        "Traffic_Index",
        "Simulated_AQI",
        "Simulated_CO2",
        "Suitability_Index",
        "Suitability_Tier",
    ]
    st.dataframe(filtered_df[export_cols], width="stretch")

    st.download_button(
        label="⬇️ Download Simulated Corridor Dataset (CSV)",
        data=filtered_df[export_cols].to_csv(index=False).encode("utf-8"),
        file_name="urban_nexus_pune_simulation.csv",
        mime="text/csv",
    )

with tab4:
    st.subheader("📊 Power BI Executive Analytics Dashboard")

    # Display the saved Power BI dashboard preview directly
    try:
        st.image(
            "powerbi/powerbi_dashboard.png",
            caption="Pune Smart City & ESG Analytics — Power BI Desktop Executive Report",
            width="stretch",
        )
    except Exception:
        st.info("Power BI Report View: Save your Power BI dashboard screenshot as 'powerbi/powerbi_dashboard.png' in GitHub to display it here.")

    st.markdown("---")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### 📥 Project Artifacts")
        st.write("Evaluate or download the working Power BI dashboard and simulated telemetry dataset:")
        st.markdown(
            """
            - **Power BI File:** [Download `urban_nexus_pune.pbix`](https://github.com/KetakiSagar05/urban-nexus-ai/raw/main/powerbi/urban_nexus_pune.pbix)
            - **Simulated Dataset:** [Download `urban_nexus_pune_simulation.csv`](https://github.com/KetakiSagar05/urban-nexus-ai/raw/main/data/urban_nexus_pune_simulation.csv)
            """
        )
    with c2:
        st.markdown("### 🔗 Cloud Service Embedding (Optional)")
        pbi_url = st.text_input(
            "Power BI Service Embed Link (for Microsoft Org/Pro Accounts)",
            placeholder="https://app.powerbi.com/reportEmbed?reportId=...",
        )
        if pbi_url:
            components.iframe(pbi_url, height=580, scrolling=True)


def generate_corridor_advice(row, ev_pct, solar_pct, green_pct, all_df, question=""):
    pros = []
    cons = []

    if row["Suitability_Index"] >= 50:
        pros.append(f"Strong overall suitability score ({row['Suitability_Index']}/100 — {row['Suitability_Tier']}).")
    else:
        cons.append(f"Moderate/lower suitability score ({row['Suitability_Index']}/100 — {row['Suitability_Tier']}).")

    if row["Tech_Job_Openings"] >= all_df["Tech_Job_Openings"].median():
        pros.append(f"High tech hiring hub ({int(row['Tech_Job_Openings'])} openings; top skill: {row['Top_Skill']}).")
    else:
        cons.append(f"Fewer tech openings ({int(row['Tech_Job_Openings'])}) compared to top Pune IT corridors.")

    if row["Effective_Green_%"] >= 33:
        pros.append(f"Healthy green cover ({row['Effective_Green_%']}% after +{green_pct}% canopy expansion).")
    else:
        cons.append(f"Lower green canopy ({row['Effective_Green_%']}%), which limits natural cooling.")

    if row["Traffic_Index"] >= 78:
        cons.append(f"Heavy congestion (Traffic Index: {row['Traffic_Index']}), especially during peak commute hours.")
    else:
        pros.append(f"Relatively manageable traffic load (Traffic Index: {row['Traffic_Index']}).")

    if row["Simulated_AQI"] > 80:
        cons.append(f"Elevated simulated AQI ({row['Simulated_AQI']}) under current {ev_pct}% EV / {green_pct}% green policy.")
    else:
        pros.append(f"Favorable simulated air quality (AQI: {row['Simulated_AQI']}).")

    if row["Avg_Rent_INR"] > all_df["Avg_Rent_INR"].median():
        cons.append(f"Higher average monthly rent (₹{int(row['Avg_Rent_INR']):,}).")
    else:
        pros.append(f"More budget-friendly average rent (₹{int(row['Avg_Rent_INR']):,}/mo).")

    verdict = (
        f"**Visit / Relocate Verdict for {row['Zone']}:** "
        + (
            "Recommended—balances career access, livability, and current policy conditions well."
            if row["Suitability_Tier"] == "Optimal"
            else "Conditional—good for specific priorities (like jobs or greenery), but weigh traffic, AQI, and rent."
        )
    )

    q_lower = question.lower().strip()
    extra_answer = ""
    if q_lower:
        if "rent" in q_lower or "cost" in q_lower or "budget" in q_lower:
            extra_answer = f"Average rent in **{row['Zone']}** is **₹{int(row['Avg_Rent_INR']):,}/month**."
        elif "job" in q_lower or "work" in q_lower or "career" in q_lower or "skill" in q_lower:
            extra_answer = f"**{row['Zone']}** currently reflects **{int(row['Tech_Job_Openings'])} tech openings**, led by **{row['Top_Skill']}**."
        elif "air" in q_lower or "aqi" in q_lower or "pollution" in q_lower or "co2" in q_lower or "ev" in q_lower or "solar" in q_lower:
            extra_answer = (
                f"With **{ev_pct}% EV**, **{solar_pct}% solar**, and **{green_pct}% green expansion**, "
                f"**{row['Zone']}** has a simulated AQI of **{row['Simulated_AQI']}** and net emissions of **{row['Simulated_CO2']} tCO₂/mo**."
            )
        elif "traffic" in q_lower or "commute" in q_lower:
            extra_answer = f"Traffic Index for **{row['Zone']}** is **{row['Traffic_Index']}** (Mobility Score: **{row['Mobility_Score']}/100**)."
        else:
            extra_answer = (
                f"For **{row['Zone']}** (Suitability **{row['Suitability_Index']}/100**, Tier **{row['Suitability_Tier']}**), "
                f"key trade-offs sit between tech demand ({int(row['Tech_Job_Openings'])} roles), rent (₹{int(row['Avg_Rent_INR']):,}), "
                f"AQI ({row['Simulated_AQI']}), and traffic ({row['Traffic_Index']})."
            )

    return verdict, pros, cons, extra_answer


# Bottom-Left Circular Launcher Style + Interactive Corridor Advisor
st.markdown(
    """
    <style>
    .nexus-fab {
        position: fixed;
        bottom: 22px;
        left: 22px;
        width: 56px;
        height: 56px;
        border-radius: 50%;
        background: linear-gradient(135deg, #0284c7, #0ea5e9);
        color: #ffffff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 24px;
        box-shadow: 0 10px 25px rgba(2, 132, 199, 0.35);
        z-index: 999;
        border: 2px solid rgba(255, 255, 255, 0.9);
    }
    </style>
    <div class="nexus-fab" title="Urban Nexus AI Corridor Advisor">🤖</div>
    """,
    unsafe_allow_html=True,
)

with st.expander(f"🤖 Urban Nexus AI Agent — Ask About {zone_row['Zone']} (Pros, Cons & Visit Advice)", expanded=False):
    preset_q = st.pills(
        "Quick Questions",
        ["Should I visit / stay here?", "Pros & Cons", "Rent & Jobs", "AQI, CO₂ & Policy Impact"],
        default="Should I visit / stay here?",
    )
    user_q = st.text_input(
        "Ask a question about this corridor",
        placeholder=f"e.g., Is {zone_row['Zone']} good for tech jobs and reasonable rent?",
    )
    verdict, pros, cons, extra_answer = generate_corridor_advice(
        zone_row, ev_adoption, solar_share, green_boost, df, question=user_q or preset_q or ""
    )
    st.markdown(verdict)
    if extra_answer:
        st.markdown(extra_answer)

    col_p, col_c = st.columns(2)
    with col_p:
        st.markdown("**Pros**")
        for item in pros:
            st.markdown(f"- {item}")
    with col_c:
        st.markdown("**Cons**")
        for item in cons:
            st.markdown(f"- {item}")
