"""Read validated local artifacts. Start with Streamlit from the repository root."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from presentation import (
    STYLE,
    TEAL,
    district_geometry,
    get_json,
    horizontal_bars,
    map_figure,
    theme,
)
from v2_workspaces import atlas_workspace, transfer_workspace, v2_downloads

from climateshield.registry import checked_output

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
RESULTS = ROOT / "artifacts"
REPORT = ROOT / "output" / "pdf" / "dadu-manchar-2022.pdf"
PAGES = (
    "Overview",
    "Flood observations",
    "Exposure",
    "Scenario sensitivity",
    "Rainfall climatology",
    "Model laboratory",
    "Data lineage",
    "Historical flood atlas",
    "Transfer and reliability",
    "Reports and exports",
)

st.set_page_config(page_title="ClimateShield AI | Dadu–Manchar", page_icon="◈", layout="wide")
st.markdown(STYLE, unsafe_allow_html=True)


@st.cache_data(max_entries=4, show_spinner=False)
def table(path, digest):
    path = checked_output(path, digest)
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


def output_json(name, quality):
    path = RESULTS / name
    if path.is_file():
        try:
            result = get_json(path)
            if result.get("data_fingerprint") == quality["fingerprint"]:
                return result
        except (OSError, ValueError):
            pass
    return {}


def scene_total(record):
    return record["state_area_km2"].get("Mapped inundation", 0.0)


def date_title(day):
    return pd.Timestamp(day).strftime("%d %B %Y")


def show_chart(chart, name):
    st.plotly_chart(
        chart, width="stretch", config={"displaylogo": False, "scrollZoom": True}, key=name
    )


def section(title, description):
    st.title(title)
    st.caption(description)


with st.sidebar:
    st.markdown(
        '<div class="sidebar-mark" aria-hidden="true">CS</div>'
        '<div class="brand-name">ClimateShield AI</div>'
        '<div class="brand-detail">Dadu–Manchar flood study</div>',
        unsafe_allow_html=True,
    )
    page = st.radio("Workspace", PAGES, label_visibility="collapsed")
    st.divider()
    st.caption("Sindh, Pakistan · Historical research · v2")


try:
    qa = get_json(DATA / "quality.json")
    boundaries = get_json(DATA / "districts.geojson")
except (FileNotFoundError, ValueError, KeyError):
    st.title("ClimateShield AI")
    st.info(
        "Validated pilot artifacts are unavailable. Build the data foundation from the project README."
    )
    st.stop()

dates = list(qa["observations"])
primary = qa["config"]["primary"]
benchmark = output_json("benchmark.json", qa)
exposure = output_json("exposure.json", qa)
geometries = district_geometry(qa, boundaries)
districts = ["All pilot districts"] + sorted(geometries)
try:
    frame = table(DATA / "observations.parquet", qa["outputs"]["observations.parquet"])
except (OSError, ValueError, KeyError):
    st.error("The local observation table failed validation. Rebuild the data foundation.")
    st.stop()
population = None
cropland = None
if "exposure.csv" in exposure.get("outputs", {}):
    totals = table(RESULTS / "exposure.csv", exposure["outputs"]["exposure.csv"])
    rows = totals[totals.date.eq(primary)]
    population = rows.potentially_exposed_population.sum(min_count=1)
    cropland = rows.potentially_exposed_cropland_km2.sum(min_count=1)


def historical_map(date, district, mode, key):
    values = frame[frame.date.eq(date)]
    field = "valid_fraction" if mode == "coverage" else "fraction_flooded"
    show_chart(map_figure(values, qa, geometries, field, district=district, mode=mode), key)


if page == "Overview":
    st.markdown(
        '<div class="welcome"><strong>Historical flood case study · 2022</strong>'
        "<h1>Dadu–Manchar flood intelligence</h1>"
        "<p>Explore satellite-observed inundation, population and cropland exposure, "
        "and the limits of a spatial susceptibility benchmark.</p></div>",
        unsafe_allow_html=True,
    )
    stats = st.columns(4)
    stats[0].metric("Pilot extent", f"{qa['pilot_km2']:,.0f} km²", border=True)
    stats[1].metric(
        "Mapped inundation · 30 Aug",
        f"{scene_total(qa['observations'][primary]):,.1f} km²",
        border=True,
    )
    stats[2].metric(
        "People potentially exposed",
        f"{population:,.0f}" if pd.notna(population) else "Unavailable",
        border=True,
    )
    stats[3].metric(
        "Cropland potentially exposed",
        f"{cropland:,.1f} km²" if pd.notna(cropland) else "Unavailable",
        border=True,
    )
    left, right = st.columns([2.15, 1])
    with left:
        st.subheader("Observed flood fraction")
        historical_map(primary, districts[0], "flood", "overview-map")
    with right:
        st.subheader("Observation coverage")
        share = qa["observations"][primary]["reliable_land_fraction"]
        st.metric("Reliable observed land", f"{share:.1%}")
        st.caption(
            "Flood fraction uses reliable observed land within each 250 m cell. Grey indicates unavailable flood evidence."
        )
        st.write(
            "Source: Copernicus EMS Global Flood Monitoring. Coverage and masks apply to each acquisition."
        )
        if exposure.get("refusals", {}).get("change"):
            st.warning(exposure["refusals"]["change"])
        st.caption("Research only. Exposure estimates describe overlap with mapped inundation.")

elif page == "Flood observations":
    section(
        "Flood observations",
        "Compare evidence availability and mapped flood fractions by acquisition.",
    )
    options = dates + (["Shared coverage comparison"] if len(dates) == 2 else [])
    cols = st.columns([1, 1, 1])
    date = cols[0].selectbox(
        "Observation", options, format_func=lambda item: date_title(item) if item in dates else item
    )
    district = cols[1].selectbox("District", districts)
    layer = cols[2].selectbox("Map layer", ["Flood fraction", "Reliable coverage"])
    if date not in dates:
        changes = exposure.get("change")
        if changes:
            st.dataframe(pd.DataFrame(changes).T, width="stretch")
        else:
            st.warning(
                exposure.get("refusals", {}).get("change", "Shared valid land is unavailable.")
            )
    else:
        record = qa["observations"][date]
        if not record["reliable_land_fraction"]:
            st.warning(
                "This acquisition has no reliable observed land inside the pilot. Flood area and exposure are withheld."
            )
        historical_map(
            date,
            district,
            "coverage" if layer == "Reliable coverage" else "flood",
            "observations-map",
        )
        chart = (
            pd.Series(record["state_area_km2"], name="Area (km²)")
            .rename_axis("Status")
            .reset_index()
        )
        st.dataframe(chart, width="stretch", hide_index=True)
        st.caption("Extent statistics describe the full pilot. The district control clips the map.")

elif page == "Exposure":
    section("Exposure", "Estimated people and mapped cropland within the observed flood footprint.")
    if "exposure.csv" not in exposure.get("outputs", {}):
        st.info("Verified exposure artifacts are unavailable.")
    else:
        date = st.selectbox("Exposure observation", dates, format_func=date_title)
        district = st.selectbox("District", districts)
        values = table(RESULTS / "exposure.csv", exposure["outputs"]["exposure.csv"])
        values = values[values.date.eq(date)]
        if district in geometries:
            values = values[values.district.eq(district)]
        if len(values):
            for metric, title, unit in (
                (
                    "potentially_exposed_population",
                    "Potential population exposure",
                    "Modelled people",
                ),
                (
                    "potentially_exposed_cropland_km2",
                    "Potential cropland exposure",
                    "Cropland (km²)",
                ),
            ):
                part = values.dropna(subset=[metric])
                if len(part):
                    st.subheader(title)
                    show_chart(horizontal_bars(part, metric, "district", unit), metric)
            st.dataframe(values, width="stretch", hide_index=True)
            if "land_cover.csv" in exposure["outputs"]:
                cover = table(RESULTS / "land_cover.csv", exposure["outputs"]["land_cover.csv"])
                cover = cover[cover.date.eq(date) & cover.district_id.isin(values.district_id)]
                st.subheader("Land cover within inundation")
                st.dataframe(
                    cover.groupby("land_cover")[["observed_km2", "within_inundation_km2"]]
                    .sum()
                    .sort_values("within_inundation_km2", ascending=False),
                    width="stretch",
                )
        else:
            st.warning(
                exposure.get("refusals", {}).get(date, "No validated rows match this selection.")
            )
        st.caption(
            "WorldPop counts are apportioned by overlap. The allocation assumes uniform population within each source cell."
        )

elif page == "Scenario sensitivity":
    section(
        "Scenario sensitivity",
        "Compare threshold, boundary and allocation assumptions for the historical observation.",
    )
    if "scenarios.csv" in exposure.get("outputs", {}):
        options = table(RESULTS / "scenarios.csv", exposure["outputs"]["scenarios.csv"])
        dimension = st.selectbox(
            "Measure", ["Mapped footprint (km²)", "Potentially exposed population"]
        )
        value = {
            "Mapped footprint (km²)": "mapped_footprint_km2",
            "Potentially exposed population": "potentially_exposed_population",
        }[dimension]
        plot_values = options.dropna(subset=[value])
        if not plot_values.empty:
            show_chart(
                horizontal_bars(plot_values, value, "scenario", dimension, height=380),
                "sensitivity",
            )
        st.dataframe(options, hide_index=True, width="stretch")
        st.caption(
            "Each threshold changes the footprint used for exposure calculation. Advisory-inclusive results add lower-confidence pixels."
        )
        st.info(
            "Hydrodynamic simulation and future flood forecasting are outside the scope of this study."
        )
    else:
        st.info("No validated sensitivity runs are available.")

elif page == "Rainfall climatology":
    section(
        "Rainfall climatology",
        "Historical CHIRPS v2 monthly totals for the native grid cells in the acquired analysis window.",
    )
    if "rainfall_monthly.csv" in qa["outputs"]:
        rain = table(DATA / "rainfall_monthly.csv", qa["outputs"]["rainfall_monthly.csv"])
        figure = go.Figure(
            go.Scatter(
                x=rain.time,
                y=rain.precip,
                mode="lines",
                line=dict(color=TEAL, width=1.8),
                name="Monthly mean",
            )
        )
        figure.update_yaxes(title="Mean rainfall (mm/month)")
        show_chart(theme(figure, height=370), "rain-trend")
        normals = rain.groupby("month").precip.mean().rename("mm/month")
        st.bar_chart(normals, x_label="Calendar month", y_label="Rainfall normal (mm/month)")
        st.caption(
            "Native resolution 0.05°. The modelling grid retains the source-pixel values. Period 1991–2020."
        )
    else:
        st.info("The validated rainfall climatology is unavailable.")

elif page == "Model laboratory":
    section(
        "Model laboratory",
        "Spatially held-out evaluation against the 30 August GFM flood reference.",
    )
    if not benchmark or not benchmark.get("experiments"):
        st.warning(benchmark.get("refusal", "No validated benchmark artifacts are available."))
    else:
        summary = []
        chosen = next(row for row in benchmark["experiments"] if row["id"] == benchmark["selected"])
        st.caption(
            f"Contiguous {benchmark['split']['edge']} holdout · {benchmark['split']['holdout_cells']:,} eligible cells"
        )
        for row in benchmark["experiments"]:
            summary.append(
                {
                    "Model": row["model"],
                    "Features": row["feature_set"].replace("_", " "),
                    "Average precision": row["test"]["average_precision"],
                    "Brier score": row["test"]["brier"],
                    "Brier skill": row["test"]["brier_skill"],
                }
            )
        results = pd.DataFrame(summary)
        tabs = st.tabs(["Model comparison", "Reliability", "Relative susceptibility"])
        with tabs[0]:
            group = st.selectbox("Benchmark features", results["Features"].unique())
            show_chart(
                horizontal_bars(
                    results[results.Features.eq(group)],
                    "Average precision",
                    "Model",
                    "Holdout average precision",
                ),
                "benchmark",
            )
            st.dataframe(results, width="stretch", hide_index=True)
            st.subheader("Selected model")
            st.write(f"{chosen['model']} · {chosen['feature_set'].replace('_', ' ')}")
            st.dataframe(
                pd.DataFrame(
                    chosen["test"]["confusion_matrix"],
                    index=["Observed dry", "Observed flood"],
                    columns=["Score below 0.5", "Score at least 0.5"],
                ),
                width="stretch",
            )
            importance = pd.DataFrame(benchmark.get("heldout_permutation", []))
            if len(importance):
                show_chart(
                    horizontal_bars(
                        importance,
                        "ap_change",
                        "feature",
                        "Change in average precision",
                        height=275,
                    ),
                    "feature-importance",
                )
                st.caption(
                    "Within-block permutation measures model reliance in the holdout. Correlated features may exchange importance."
                )
        with tabs[1]:
            if benchmark.get("calibration"):
                cal = pd.DataFrame(benchmark["calibration"])
                chart = go.Figure()
                chart.add_scatter(
                    x=[0, 1],
                    y=[0, 1],
                    mode="lines",
                    line=dict(dash="dash", color="#6b7d76"),
                    name="Perfect agreement",
                )
                chart.add_scatter(
                    x=cal.mean_predicted,
                    y=cal.observed_rate,
                    mode="markers+lines",
                    line=dict(color=TEAL),
                    name="Sigmoid calibration",
                )
                chart.update_xaxes(title="Binned model score", range=[0, 1])
                chart.update_yaxes(title="Observed flood-label rate", range=[0, 1])
                show_chart(theme(chart, height=360, showlegend=True), "calibration")
            st.warning(
                benchmark.get("probability_reason", "Numeric flood probabilities are withheld.")
            )
            if not benchmark.get("intervals", {}).get("supported", False):
                st.caption(
                    benchmark.get("intervals", {}).get("reason", "Block intervals unavailable.")
                )
            if benchmark.get("split_sensitivity"):
                st.dataframe(pd.DataFrame(benchmark["split_sensitivity"]), hide_index=True)
        with tabs[2]:
            if "relative_scores.parquet" in benchmark.get("artifacts", {}):
                ranking = table(
                    RESULTS / "relative_scores.parquet",
                    benchmark["artifacts"]["relative_scores.parquet"],
                )
                use_district = st.selectbox("Model map district", districts)
                show_chart(
                    map_figure(
                        ranking, qa, geometries, "score", district=use_district, mode="rank"
                    ),
                    "rank-map",
                )
                counts = (
                    ranking.withholding.value_counts().rename("Cells").rename_axis("Applicability")
                )
                st.dataframe(counts, width="stretch")
                st.caption(
                    "Relative scores rank model agreement with historical reference labels within the supported region."
                )
            else:
                st.warning(benchmark.get("refusal", "Relative scores are withheld."))

elif page == "Historical flood atlas":
    atlas_workspace(ROOT, geometries)

elif page == "Transfer and reliability":
    transfer_workspace(ROOT)

elif page == "Data lineage":
    section("Data lineage", "Source versions, acquisition timestamps, licences and quality checks.")
    index = get_json(ROOT / "data" / "raw" / "registry.json")
    columns = ["version", "resolution", "temporal", "licence", "acquired_utc", "sha256", "url"]
    st.dataframe(pd.DataFrame.from_dict(index, orient="index")[columns], width="stretch")
    st.metric("Critical feature gaps", f"{qa['critical_feature_missing_cells']:,} cells")
    st.dataframe(
        pd.Series(qa["feature_coverage"], name="Fraction of pilot grid").rename_axis("Feature")
    )
    if qa["missing_sources"]:
        st.warning("Missing manifest assets: " + ", ".join(qa["missing_sources"]))
    st.caption(
        "Source dates and public terms are recorded alongside file or native-window checksums."
    )

else:
    section(
        "Reports and exports",
        "Download the validated case study, analysis summaries and spatial layers.",
    )
    v2_downloads(ROOT)
    files = [
        (DATA / "districts.geojson", "District boundaries (GeoJSON)", "application/geo+json"),
        (DATA / f"observation_{primary}.tif", "30 August observation (GeoTIFF)", "image/tiff"),
    ]
    if benchmark:
        files.append((RESULTS / "benchmark.json", "Experiment metadata (JSON)", "application/json"))
    if "exposure.csv" in exposure.get("outputs", {}):
        files.append((RESULTS / "exposure.csv", "District exposure (CSV)", "text/csv"))
    report_index = output_json("report.json", qa)
    if REPORT.is_file() and report_index:
        files.insert(0, (REPORT, "Case study report (PDF)", "application/pdf"))
    for path, label, mime in files:
        if path.is_file() and path.stat().st_size <= 20 * 1024**2:
            with path.open("rb") as file:
                st.download_button(label, file.read(), file_name=path.name, mime=mime)
    st.caption(
        "Use these outputs for research and reproducibility. Operational decisions require authoritative sources."
    )
