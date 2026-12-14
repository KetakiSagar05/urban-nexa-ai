# Urban Nexus AI — Pune Smart City & ESG Analytics Platform

An interactive urban intelligence platform for the **Pune Metropolitan Region**, combining spatial corridor telemetry, H3 spatial grouping, ESG policy simulation, labor and real estate market analytics, and Power BI executive reporting.

## 🚀 Live App
👉 **[View Live Streamlit Application](https://YOUR_APP_NAME.streamlit.app)**

## 🏙️ Key Modules
1. **Spatial Telemetry & Hotspots:** Interactive Pune corridor map with H3 spatial cell IDs (`88618924...`), cluster groupings, and traffic vs. AQI analytics.
2. **ESG Carbon & Policy Simulator:** Real-time sliders for **EV Fleet Adoption (%)**, **Commercial Solar Grid (%)**, and **Urban Tree Canopy Expansion (%)** to simulate AQI and monthly CO₂ emissions.
3. **Labor & Real Estate Index:** Comparison of tech job openings, average monthly rent (INR), and weighted settlement suitability tiers (`Optimal`, `Balanced`, `Priority Action`), with analytical formula breakdown and CSV export.
4. **Power BI Executive Dashboard:** Pre-modeled Power BI project (`.pbix`) with corridor ESG summaries, KPI callouts, and talent vs. rent scatter metrics.

## 📊 Analytical Scoring Formula
- **Environmental Health (30%):** `100 - Simulated_AQI`
- **Mobility & Traffic (25%):** `100 - Traffic_Index`
- **Job & Talent Proximity (25%):** Normalized job opening density
- **Green Canopy (20%):** Policy-adjusted tree coverage vs. benchmark

## 📂 Project Structure
- `streamlit_app.py`: Main interactive multi-module platform.
- `.streamlit/config.toml`: Light-blue glassmorphism styling configuration.
- `requirements.txt`: Python dependencies (`streamlit`, `pandas`, `plotly`).
- `data/urban_nexus_pune_simulation.csv`: Simulation output dataset.
- `powerbi/urban_nexus_pune.pbix`: Power BI Desktop source dashboard.
- `powerbi/powerbi_dashboard.png`: Exported dashboard visual.
