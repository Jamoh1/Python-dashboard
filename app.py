import json
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

BASE = Path(__file__).parent
DATA = BASE / "data"

st.set_page_config(
    page_title="Kenya Agriculture Spatial Dashboard",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Kenya Agriculture Spatial Dashboard")
st.caption("County-level food crop, livestock and beehive statistics | 2024–2025 crop comparison")

@st.cache_data
def load_geojson():
    with open(DATA / "kenya_counties.geojson", "r", encoding="utf-8") as f:
        return json.load(f)

def clean_county(value):
    return re.sub(r"\s+", " ", str(value).strip()).casefold()

def parse_number(value):
    """Convert formatted numbers to numeric. A dot or blank is treated as missing, not zero."""
    if pd.isna(value):
        return float("nan")
    s = str(value).strip()
    if s in {"", ".", "-", "—", "NA", "N/A"}:
        return float("nan")
    s = s.replace(",", "")
    s = re.sub(r"\s*(ha|tons?|t)\s*$", "", s, flags=re.IGNORECASE).strip()
    s = re.sub(r"[^0-9.\-]", "", s)
    try:
        return float(s) if s else float("nan")
    except ValueError:
        return float("nan")

@st.cache_data
def load_tables():
    crops = pd.read_csv(DATA / "food_crops_2024_2025.csv", dtype=str)
    livestock = pd.read_csv(DATA / "livestock_and_hives.csv", dtype=str)
    for df in (crops, livestock):
        df.columns = [str(c).strip() for c in df.columns]
        df["County"] = df["County"].astype(str).str.strip()
        df["_county_key"] = df["County"].map(clean_county)
        for col in df.columns:
            if col not in {"County", "_county_key"}:
                df[col] = df[col].map(parse_number)
    return crops, livestock

crops, livestock = load_tables()
geojson = load_geojson()

crop_options = {
    "Maize — area harvested/planted (ha)": "area_maize",
    "Maize — production (tonnes)": "prod_maize",
    "Beans — area (ha)": "area_beans",
    "Beans — production (tonnes)": "prod_beans",
    "Irish potato — area (ha)": "area_potato",
    "Irish potato — production (tonnes)": "prod_potato",
}

# Map source columns explicitly, preserving the labels used in the supplied CSV.
crop_columns = {
    "area_maize": {
        "2024": "Area In Ha Under Maize in 2024",
        "2025": "Area in HaUnder Maize in 2025",
    },
    "prod_maize": {
        "2024": "Maize Production in Ton for 2024",
        "2025": "Maize Production in Ton in 2025",
    },
    "area_beans": {
        "2024": "Area in Ha Under Bean in 2024",
        "2025": "Area in Ha Under Beans Production in 2025",
    },
    "prod_beans": {
        "2024": "Beans Production in Tons for 2024",
        "2025": "Beans Production in Tons for 2025",
    },
    "area_potato": {
        "2024": "Area in Ha Under Irish Potato for 2024",
        "2025": "Area Under Irish Potato in Ha for 2025",
    },
    "prod_potato": {
        "2024": "Irish Potato Production in Tons for 2024",
        "2025": "Irish Potato Production in Tons for 2025",
    },
}

with st.sidebar:
    st.header("Dashboard controls")
    dataset = st.radio("Agriculture theme", ["Food crops", "Livestock and beehives"])
    county_filter = st.selectbox("County", ["All counties"] + sorted(crops["County"].tolist()))
    if dataset == "Food crops":
        metric_label = st.selectbox("Indicator", list(crop_options.keys()))
        metric_key = crop_options[metric_label]
        year = st.selectbox("Year", ["2024", "2025"])
        source_col = crop_columns[metric_key][year]
        st.caption("Crop indicators are available for 2024 and 2025.")
        current = crops[["County", "_county_key", source_col]].rename(columns={source_col: "Value"})
        unit = "ha" if metric_key.startswith("area") else "tonnes"
        chart_title = f"{metric_label} — {year}"
    else:
        livestock_cols = [c for c in livestock.columns if c not in {"County", "_county_key"}]
        metric_label = st.selectbox("Indicator", livestock_cols)
        current = livestock[["County", "_county_key", metric_label]].rename(columns={metric_label: "Value"})
        unit = "reported count"
        chart_title = f"{metric_label} by county"
        st.caption("The livestock and hive CSV contains one set of county values; no reference year is specified in the file.")

current["Value"] = pd.to_numeric(current["Value"], errors="coerce")
if county_filter != "All counties":
    current = current[current["County"] == county_filter].copy()

# Match the supplied county GeoJSON to the two statistical tables.
feature_counties = [f.get("properties", {}).get("County", "") for f in geojson.get("features", [])]
geo_keys = {clean_county(n) for n in feature_counties}
data_keys = set(current["_county_key"].tolist())
missing_geo = sorted(data_keys - geo_keys)
missing_data = sorted(geo_keys - data_keys)

st.markdown("### Key figures")
valid = current["Value"].dropna()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Counties in selection", f"{current['County'].nunique():,}")
c2.metric("Total", f"{valid.sum():,.0f}" if len(valid) else "No data")
c3.metric("County average", f"{valid.mean():,.1f}" if len(valid) else "No data")
c4.metric("Highest county value", f"{valid.max():,.0f}" if len(valid) else "No data")

left, right = st.columns([1.55, 1])
with left:
    st.subheader("County distribution map")
    map_df = current.dropna(subset=["Value"]).copy()
    if county_filter == "All counties":
        fig = px.choropleth(
            map_df,
            geojson=geojson,
            locations="_county_key",
            featureidkey="properties._county_key",
            color="Value",
            hover_name="County",
            hover_data={"Value": ":,.2f", "_county_key": False},
            color_continuous_scale="YlGn",
            labels={"Value": unit},
            title=chart_title,
        )
        # Add normalized county keys to a copy of the feature properties for reliable matching.
        geo_for_plot = json.loads(json.dumps(geojson))
        for feature in geo_for_plot["features"]:
            feature["properties"]["_county_key"] = clean_county(feature["properties"].get("County", ""))
        fig = px.choropleth(
            map_df, geojson=geo_for_plot, locations="_county_key",
            featureidkey="properties._county_key", color="Value",
            hover_name="County", hover_data={"Value": ":,.2f", "_county_key": False},
            color_continuous_scale="YlGn", labels={"Value": unit}, title=chart_title
        )
        fig.update_geos(fitbounds="locations", visible=False)
        fig.update_layout(margin=dict(l=0, r=0, t=45, b=0), height=620)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info(f"County selected: {county_filter}. The national choropleth is shown when 'All counties' is selected.")
        st.dataframe(current[["County", "Value"]], use_container_width=True, hide_index=True)

with right:
    st.subheader("County ranking")
    ranked = current.dropna(subset=["Value"]).sort_values("Value", ascending=False)
    if not ranked.empty:
        bar = px.bar(
            ranked.head(15).sort_values("Value"),
            x="Value", y="County", orientation="h",
            title="Top 15 counties", labels={"Value": unit},
            color="Value", color_continuous_scale="YlGn"
        )
        bar.update_layout(height=620, margin=dict(l=0, r=0, t=45, b=0), coloraxis_showscale=False)
        st.plotly_chart(bar, use_container_width=True)
    else:
        st.info("No numeric values are available for this selection.")

st.subheader("County statistics table")
table = current[["County", "Value"]].sort_values("Value", ascending=False, na_position="last")
st.dataframe(table, use_container_width=True, hide_index=True)
st.download_button(
    "Download selected indicator as CSV",
    data=table.to_csv(index=False).encode("utf-8"),
    file_name="kenya_agriculture_selected_indicator.csv",
    mime="text/csv",
)

with st.expander("Data quality and source notes"):
    st.write(
        "- The supplied county boundary archive contains a GeoJSON layer with 47 county features. "
        "The dashboard uses its `County` property to join the statistical tables."
    )
    st.write(
        "- Both statistical CSVs contain 47 county records. County names were matched after trimming "
        "whitespace and ignoring letter case."
    )
    st.write(
        "- Commas are removed from formatted numeric values. Suffixes such as `Ha`, `T` and `Tons` "
        "are removed before conversion."
    )
    st.write(
        "- A dot (`.`) or blank cell is treated as missing data, not as zero. This distinction is "
        "important in the livestock and beehive table."
    )
    st.write(
        "- The food-crop file includes maize, beans and Irish potato area/production indicators for "
        "2024 and 2025. The livestock and beehive file does not specify a reference year."
    )
    if missing_geo:
        st.warning("County names in tables not found in boundary file: " + ", ".join(missing_geo))
    if missing_data:
        st.warning("Boundary names without a corresponding table record: " + ", ".join(missing_data))

st.caption("Prototype built from the three files supplied in this conversation. Validate indicator definitions and reference periods with the data owner before official publication.")
