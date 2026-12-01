"""Historical atlas and transfer evidence views backed by verified local artifacts."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import rasterio as rio
import streamlit as st
from cartography import CHANGE_LEGEND, MAP_CONFIG, OBSERVATION_LEGEND, observation_map
from design import fact_list, panel_title
from presentation import TEAL, horizontal_bars, map_figure, theme

from climateshield import CASE_STUDY, CASE_STUDY_MANIFEST
from climateshield.evidence import approved_artifact
from climateshield.processing import read_json
from climateshield.registry import checked_output

SCENES = {
    "dadu-aug22": ("Dadu · Aug 2022", "Dadu · 2022 frozen geographic holdout"),
    "dadu-aug24": ("Dadu · Aug 2024", "Dadu · 2024 independent episode"),
    "dadu-sep25": ("Dadu · Sep 2025", "Dadu · 2025 version-shift check"),
    "larkana-sep25": ("Larkana · Sep 2025", "Larkana · 2025 terrain-only check"),
}
COMMON_AREAS = (
    ("persistent", "Persistent inundation", CHANGE_LEGEND[2][1]),
    ("newly_mapped", "Newly mapped inundation", CHANGE_LEGEND[3][1]),
    ("no_longer_mapped", "No longer mapped", CHANGE_LEGEND[4][1]),
    ("dry_both", "Dry on both dates", CHANGE_LEGEND[1][1]),
)
MAP_SOURCE = (
    "European Union, Copernicus EMS Global Flood Monitoring. District outlines: WFP/OCHA COD-AB."
)


def status_line(status, explanation):
    message = f"**{status}** · {explanation}"
    if status == "Supported":
        st.success(message)
    elif status == "Exploratory":
        st.info(message)
    else:
        st.warning(message)


def stage(root, name):
    folder = root / "artifacts" / "v2" / name
    try:
        return folder, read_json(folder / f"{name}.json")
    except (OSError, ValueError):
        st.warning(f"The verified {name} artifact is unavailable.")
        st.stop()


@st.cache_data(max_entries=5, show_spinner=False)
def cells(path, digest):
    return pd.read_parquet(checked_output(path, digest))


def display_map(frame, meta, shapes, value, mode, categories=None, colors=None, *, height=530):
    figure = map_figure(
        frame, {"grid": meta}, shapes, value, district="All pilot districts", mode=mode
    )
    if categories:
        maximum = len(categories) - 1
        bands = []
        for i, color in enumerate(colors):
            bands.extend(
                [(max(i - 0.5, 0) / maximum, color), (min(i + 0.5, maximum) / maximum, color)]
            )
        figure.data[0].update(
            zmin=0,
            zmax=maximum,
            colorscale=bands,
            colorbar=dict(
                title=dict(text=""),
                tickvals=list(range(len(categories))),
                ticktext=categories,
                len=0.76,
                thickness=11,
            ),
            hovertemplate="Easting %{x:.1f} km<br>Northing %{y:.1f} km<extra></extra>",
        )
    figure.update_layout(height=height)
    st.plotly_chart(figure, width="stretch", config={"displaylogo": False})


def atlas_record(root, name, source_fingerprint):
    """Use the optional richer registries only when tied to the expected evidence."""
    try:
        data = read_json(root / "artifacts" / "v2" / name / f"{name}.json")
        key = "source_fingerprint" if name == "atlas" else "atlas_fingerprint"
        if data.get(key) == source_fingerprint:
            return data
    except (OSError, ValueError):
        pass
    return {}


def draw_observation(root, folder, name, hashes, outlines, legend, *, context=False, height=475):
    path = approved_artifact(folder, name, hashes)
    chart, context_shown = observation_map(
        root, path, hashes[name], outlines, legend, use_context=context, height=height
    )
    st.plotly_chart(chart, width="stretch", config=MAP_CONFIG)
    attribution = MAP_SOURCE
    if context_shown:
        attribution += (
            " Context: ESA WorldCover 2021 v200, reprojected for display. "
            "Contains modified Copernicus Sentinel data (2021)."
        )
    st.caption(attribution)


def temporal_facts(comparison):
    if comparison.get("status") != "Supported":
        st.caption(comparison.get("reason", "A supported date pair is unavailable."))
        return
    st.caption(f"{comparison['common_land_km2']:,.1f} km² reliably observed on both dates.")
    areas = comparison["areas_km2"]
    fact_list((label, color, f"{areas[key]:,.1f} km²") for key, label, color in COMMON_AREAS)


def coverage_chart(observed_km2, extent_km2):
    colors = ("#18785f", "#e0e8e4")
    series = (observed_km2, extent_km2 - observed_km2)
    labels = ("Reliable observed land", "Outside reliable observed land")
    donut = go.Figure(
        go.Pie(
            labels=labels,
            values=series,
            marker=dict(colors=colors),
            hole=0.72,
            sort=False,
            textinfo="none",
            hovertemplate="%{label}<br>%{value:,.1f} km²<extra></extra>",
        )
    )
    donut.add_annotation(
        text=f"{observed_km2 / extent_km2:.1%}",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=22, color="#0b3b32"),
    )
    donut = theme(donut, 152)
    donut.update_layout(margin=dict(l=0, r=0, t=2, b=2))
    chart, facts = st.columns([0.7, 1], vertical_alignment="center")
    chart.plotly_chart(donut, width="stretch", config={"displayModeBar": False})
    with facts:
        fact_list(
            (label, color, f"{value:,.1f} km²")
            for label, color, value in zip(labels, colors, series, strict=True)
        )


def inventory_overlap(records, keys, dates):
    rows = [(dates[key], records.get(key, {}).get("strict")) for key in keys]
    if any(values is None for _, values in rows):
        st.info("Verified overlap for this date pair is unavailable.")
        return
    columns = st.columns(2)
    for target, (metric, title, unit) in zip(
        columns,
        (
            ("modelled_people", "Population", "people"),
            ("cropland_km2", "Cropland", "km²"),
        ),
        strict=True,
    ):
        chart = go.Figure(
            go.Bar(
                x=[row[metric] for _, row in rows],
                y=[date for date, _ in rows],
                orientation="h",
                marker_color=["#0b6558", "#4db9bc"],
                texttemplate="%{x:,.0f}" if metric == "modelled_people" else "%{x:,.1f}",
                textposition="auto",
                hovertemplate=f"%{{y}}<br>%{{x:,.1f}} {unit}<extra></extra>",
            )
        )
        chart.update_xaxes(title=unit, rangemode="tozero")
        chart.update_yaxes(autorange="reversed")
        with target:
            st.markdown(f"**{title}**")
            st.plotly_chart(theme(chart, 152), width="stretch", config={"displayModeBar": False})


def atlas_workspace(root, shapes):
    folder, data = stage(root, "atlas")
    regions = data["regions"]
    heading, filters = st.columns([1.1, 1.65], vertical_alignment="center")
    with heading:
        st.title("Historical flood atlas")
        st.caption("Satellite-derived extent, observation coverage and change on common land.")
    with filters:
        collection = st.columns([1, 1, 1.3])
    region = collection[0].selectbox(
        "Region", list(regions), format_func=lambda key: regions[key]["name"]
    )
    selected = {key: row for key, row in data["observations"].items() if row["region"] == region}
    if not selected:
        status_line(
            "Insufficient evidence", "No qualified acquisition is registered for this window."
        )
        return
    keys = list(selected)
    pair_is_ready = (
        "dadu-sep22" in selected
        and data["comparison"].get("dadu-sep22", {}).get("status") == "Supported"
    )
    date = collection[1].selectbox(
        "Acquisition",
        keys,
        index=keys.index("dadu-sep22") if pair_is_ready else 0,
        format_func=lambda key: selected[key]["date"],
        key=f"atlas-date-{region}",
    )
    view = collection[2].selectbox(
        "Evidence layer",
        [
            "Observation quality",
            "Flood fraction",
            "Reliable land fraction",
            "Change on common observed land",
        ],
        index=3 if pair_is_ready else 0,
        key=f"atlas-view-{region}",
    )
    row = selected[date]
    grid = regions[region]["grid"]
    area = regions[region]["area_km2"]
    exposure = atlas_record(root, "exposure", data["fingerprint"]).get("observations", {})
    changes = data["comparison"].get(date, {})
    comparison = view == "Change on common observed land"
    if comparison and changes.get("status") != "Supported":
        status_line(
            changes.get("status", "Insufficient evidence"),
            changes.get("reason", "No qualified date pair is registered for this acquisition."),
        )
        return
    if not comparison and not row["coverage"]:
        status_line(
            row["status"], "This acquisition has no reliable observed land inside the window."
        )
    summary = exposure.get(date, {}).get("strict", {})
    cards = st.columns(5)
    stats = (
        ("Pilot area", f"{area:,.0f} km²", "map"),
        ("Reliable observed land", f"{row['coverage']:.1%}", "layers"),
        (
            "Mapped inundation",
            f"{row['classes_km2']['Mapped inundation']:,.1f} km²"
            if row["coverage"]
            else "Withheld",
            "waves",
        ),
        (
            "Modelled population overlap",
            f"{summary['modelled_people']:,.0f}" if summary else "Withheld",
            "groups",
        ),
        (
            "Mapped cropland overlap",
            f"{summary['cropland_km2']:,.1f} km²" if summary else "Withheld",
            "eco",
        ),
    )
    for card, (label, value, icon) in zip(cards, stats, strict=True):
        card.metric(label, value, icon=f":material/{icon}:", border=True)
    left, right = st.columns([3.35, 1.05])
    legend = CHANGE_LEGEND if comparison else OBSERVATION_LEGEND
    with right:
        with st.container(border=True, key="panel-atlas-layers"):
            panel_title("Map layers")
            outline = st.checkbox(
                "District boundaries", value=region == "dadu", disabled=region != "dadu"
            )
            context = st.checkbox(
                "WorldCover 2021 context",
                value=region == "dadu",
                disabled=region != "dadu" or (not comparison and view != "Observation quality"),
            )
            st.caption(
                "WorldCover context applies to categorical maps. Numeric layers use the analysis grid."
            )
        with st.container(border=True, key="panel-atlas-legend"):
            panel_title("Change legend" if comparison else "Observation classes")
            if comparison or view == "Observation quality":
                fact_list((label, color, "") for label, color in legend)
            else:
                st.caption(
                    "The map colour bar shows the percentage of observed land or mapped flood."
                )
    with left, st.container(border=True, key="panel-atlas-map"):
        title = (
            f"30 August and {pd.Timestamp(row['date']):%d %B %Y}"
            if comparison
            else pd.Timestamp(row["date"]).strftime("%d %B %Y")
        )
        panel_title(title, regions[region]["name"], map_header=True)
        map_area = st.container()
        if comparison:
            map_area, summary_area = st.columns([2.35, 1])
            with summary_area:
                st.subheader("Temporal change")
                temporal_facts(changes)
                with st.expander("Exact change areas"):
                    st.dataframe(
                        pd.Series(changes["areas_km2"], name="Area (km²)").rename_axis("Class")
                    )
        try:
            with map_area:
                shapes_here = shapes if outline and region == "dadu" else {}
                if comparison or view == "Observation quality":
                    draw_observation(
                        root,
                        folder,
                        changes["file"] if comparison else row["state"],
                        data["outputs"],
                        shapes_here,
                        legend,
                        context=context and region == "dadu",
                        height=395,
                    )
                else:
                    name = row["table"]
                    frame = cells(
                        approved_artifact(folder, name, data["outputs"]), data["outputs"][name]
                    )
                    column, mode = (
                        ("flood_fraction", "flood")
                        if view == "Flood fraction"
                        else ("valid_fraction", "coverage")
                    )
                    display_map(frame, grid, shapes_here, column, mode, height=432)
                    st.caption(MAP_SOURCE)
        except (OSError, ValueError, KeyError, rio.errors.RasterioError):
            status_line("Unsupported", "The map asset failed its manifest validation.")
            return
        if not comparison:
            st.caption(f"{row['version']} · {row['timestamp']}")
    if comparison:
        with st.container(border=True, key="panel-atlas-exposure"):
            panel_title("Fixed-inventory exposure", "WorldPop 2022 · WorldCover 2021")
            inventory_overlap(
                exposure,
                ["dadu-aug22", date],
                {
                    key: pd.Timestamp(record["date"]).strftime("%d %b %Y")
                    for key, record in selected.items()
                },
            )
            st.caption("Potential overlap only. Exposure totals use each acquisition's footprint.")
        return
    with st.container(border=True, key="panel-atlas-observation"):
        panel_title("Observation classes", "Area within study window")
        st.dataframe(
            pd.Series(row["classes_km2"], name="Area (km²)").rename_axis("Class").reset_index(),
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Coverage measures reliable observed land. It does not measure detection accuracy."
        )
        identifier = f"{region}/{row['event']}"
        union = data["union"].get(identifier, {})
        if len(union.get("observations", [])) > 1:
            st.subheader("Multi-date observed union")
            date_labels = ", ".join(
                data["observations"][key]["date"] for key in union["observations"]
            )
            st.write(
                f"{union['ever_mapped_flood_km2']:,.1f} km² ever mapped as flood across {date_labels}."
            )
    if detail := exposure.get(date):
        with st.container(border=True, key="panel-atlas-inventory"):
            panel_title("Inventory overlap")
            status_line(detail["status"], detail.get("reason", detail.get("inventory", "")))
            if "strict" in detail:
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Strict": detail["strict"],
                            "Advisory included": detail["advisory_inclusive"],
                        }
                    )
                )
                st.caption(
                    "Later acquisitions use fixed inventory vintages. These sensitivity scenarios do not measure impacts."
                )


def scene_title(key, *, short=False):
    compact, full = SCENES.get(key, (key, key))
    return compact if short else full


def benchmark_comparison(tests):
    """Expose the shared comparison without dropping the remaining scene-specific models."""

    def value(trial, name):
        metrics = trial.get("metrics", {})
        if name == "Prevalence" and name not in metrics and metrics:
            return next(iter(metrics.values()))["sample_prevalence"]
        return metrics.get(name, {}).get("average_precision")

    methods = (
        ("Logistic regression", "Logistic regression", "#0a5b50"),
        ("Terrain heuristic", "Terrain heuristic", "#35a292"),
        ("Prevalence", "Prevalence baseline", "#9aaeb1"),
    )
    keys = list(tests)
    chart = go.Figure()
    for name, label, color in methods:
        chart.add_bar(
            x=[scene_title(key, short=True) for key in keys],
            y=[value(tests[key], name) for key in keys],
            name=label,
            marker_color=color,
            texttemplate="%{y:.3f}",
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>%{fullData.name}: %{y:.4f}<extra></extra>",
        )
    chart.update_layout(
        barmode="group",
        legend=dict(orientation="h", y=-0.23),
        uniformtext_minsize=10,
        uniformtext_mode="hide",
    )
    chart.update_yaxes(title="Average precision", rangemode="tozero", gridcolor="#e3ebe8")
    chart = theme(chart, 235, True)
    records = [
        {
            "Evaluation scene": scene_title(k, short=True),
            "Status": trial["status"],
            "Logistic AP": value(trial, "Logistic regression"),
            "Terrain AP": value(trial, "Terrain heuristic"),
            "Prevalence": value(trial, "Prevalence"),
            "Paired Δ AP": trial.get("paired_logistic_vs_terrain", {}).get("delta"),
        }
        for k, trial in tests.items()
    ]
    return chart, pd.DataFrame(records)


def calibration_panel(trial):
    panel_title("Calibration diagnostic")
    calibration = trial.get("reliability")
    if not calibration:
        status_line(
            "Unsupported", "A separate calibration analysis is unavailable for this comparison."
        )
        return
    chart = go.Figure(
        go.Scatter(
            x=[point["prediction"] for point in calibration],
            y=[point["observed"] for point in calibration],
            mode="markers+lines",
            line=dict(color=TEAL, width=2.5),
            name="Observed agreement",
            fill="tozeroy",
            fillcolor="rgba(24,120,95,.14)",
            hovertemplate="Binned score %{x:.3f}<br>Observed %{y:.3f}<extra></extra>",
        )
    )
    chart.add_scatter(
        x=[0, 1],
        y=[0, 1],
        mode="lines",
        line=dict(color="#5e7670", dash="dash"),
        name="Reference agreement",
    )
    chart.update_xaxes(title="Diagnostic binned score", range=[0, 1], gridcolor="#e3ebe8")
    chart.update_yaxes(title="Observed label frequency", range=[0, 1], gridcolor="#e3ebe8")
    chart.update_layout(legend=dict(orientation="h", y=-0.30))
    st.plotly_chart(theme(chart, 235, True), width="stretch", config={"displayModeBar": False})
    interval = trial.get("brier_skill_blocks", {}).get("interval")
    skill = trial["calibrated_diagnostic"]["brier_skill"]
    if interval:
        st.caption(
            f"Diagnostic Brier skill {skill:+.3f} · 95% spatial block interval {interval[0]:+.3f} to {interval[1]:+.3f}."
        )
    else:
        st.caption(f"Diagnostic Brier skill {skill:+.3f} · spatial interval withheld.")
    diagnostic = trial["calibration_intercept_slope"]
    if "slope" in diagnostic:
        st.caption(
            f"Calibration intercept {diagnostic['intercept']:+.2f} · slope {diagnostic['slope']:.2f}"
        )


def abstention_panel(trial, *, detailed=False):
    panel_title("Selective prediction")
    rows = trial.get("selective", [])
    if len(rows) < 2:
        st.caption("This evaluation lacks qualified selective-prediction diagnostics.")
        return
    table = pd.DataFrame(rows).sort_values("coverage")
    chart = go.Figure()
    for column, label, color, symbol in (
        ("balanced_error", "Balanced error", "#126f54", "circle"),
        ("flood_retention", "Flood-cell retention", "#168b9b", "square"),
    ):
        chart.add_scatter(
            x=table.coverage,
            y=table[column],
            mode="lines+markers",
            name=label,
            line=dict(color=color, width=2.2),
            marker=dict(symbol=symbol, size=8),
            hovertemplate="%{fullData.name}: %{y:.1%}<br>Coverage %{x:.1%}<extra></extra>",
        )
    chart.update_xaxes(title="Retained evaluation coverage", tickformat=".0%", range=[0, 1.04])
    chart.update_yaxes(tickformat=".0%", range=[0, 1.04], gridcolor="#e3ebe8")
    chart.update_layout(legend=dict(orientation="h", y=-0.3))
    st.plotly_chart(theme(chart, 235, True), width="stretch", config={"displayModeBar": False})
    st.caption(
        "Distance cutoffs were fixed on calibration data. Error and flood retention use the retained cells."
    )
    if detailed:
        st.dataframe(
            table[["coverage", "retained", "flood_retention", "balanced_error"]],
            hide_index=True,
            width="stretch",
            column_config={
                "coverage": st.column_config.NumberColumn("Coverage", format="percent"),
                "retained": "Cells retained",
                "flood_retention": st.column_config.NumberColumn(
                    "Flood retained", format="percent"
                ),
                "balanced_error": st.column_config.NumberColumn("Balanced error", format="%.3f"),
            },
        )
        with st.expander("Full threshold diagnostics"):
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def selected_metrics(trial, selection):
    support = trial.get("support")
    if support:
        st.caption(
            f"{support['dry']:,} dry cells · {support['flood']:,} flood cells · {support['blocks']:,} spatial blocks"
        )
    if not trial.get("metrics"):
        return
    metrics = pd.DataFrame.from_dict(trial["metrics"], orient="index")
    metrics.index.name = "Model"
    left, right = st.columns([1, 1.35])
    with left:
        st.subheader(
            "Independent test performance" if selection == "dadu-aug24" else "Test performance"
        )
        st.plotly_chart(
            horizontal_bars(
                metrics.reset_index(), "average_precision", "Model", "Average precision", height=280
            ),
            width="stretch",
            config={"displaylogo": False},
        )
    with right:
        st.subheader("Benchmark metrics")
        st.dataframe(
            metrics[["average_precision", "roc_auc", "brier", "brier_skill", "sample_prevalence"]],
            width="stretch",
            column_config={
                "average_precision": "Average precision",
                "roc_auc": "ROC AUC",
                "brier": "Brier",
                "brier_skill": "Brier skill",
                "sample_prevalence": "Prevalence",
            },
        )
        paired = trial.get("paired_logistic_vs_terrain", {})
        if "interval" in paired:
            low, high = paired["interval"]
            st.write(
                f"Logistic minus terrain AP: {paired['delta']:+.3f} (95% spatial block interval {low:+.3f} to {high:+.3f})."
            )


def transfer_workspace(root, shapes, quality, *, reliability):
    result_folder, results = stage(root, "benchmark")
    tests = results["tests"]
    available = list(tests)
    heading, filter_col = st.columns([1.8, 1], vertical_alignment="center")
    with heading:
        st.title("Reliability and uncertainty" if reliability else "Model laboratory")
        st.caption(
            "Spatially separated 2022 training and calibration. Independent episodes were reserved for evaluation."
        )
        if not reliability:
            st.caption("Numeric flood probabilities are withheld.")
    with filter_col:
        selection = st.selectbox(
            "Evaluation scene",
            available,
            index=available.index("dadu-aug24") if "dadu-aug24" in tests else 0,
            format_func=scene_title,
        )
        trial = tests[selection]
        if trial["status"] == "Supported":
            st.caption(
                "Supported · Qualified against satellite labels on eligible evaluation cells."
            )
        else:
            status_line(
                trial["status"], trial.get("reason", "See evaluation coverage and source version.")
            )
    support = trial.get("support", {})
    if reliability:
        for card, (field, label, icon) in zip(
            st.columns(3),
            (
                ("dry", "Dry cells", "grid_on"),
                ("flood", "Flood cells", "waves"),
                ("blocks", "Spatial blocks", "layers"),
            ),
            strict=True,
        ):
            card.metric(
                label,
                f"{support[field]:,}" if field in support else "Withheld",
                icon=f":material/{icon}:",
                border=True,
            )
        st.warning(results["probability_reason"])
        a, b = st.columns(2)
        with a, st.container(border=True, key="panel-reliability-calibration"):
            calibration_panel(trial)
        with b, st.container(border=True, key="panel-reliability-abstention"):
            abstention_panel(trial, detailed=True)
        score_name = f"scores-{selection}.parquet"
        atlas_data = atlas_record(root, "atlas", quality["fingerprint"])
        if (
            score_name in results["outputs"]
            and len(trial.get("selective", [])) > 1
            and atlas_data
            and atlas_data["fingerprint"] == results["atlas_fingerprint"]
        ):
            score = cells(
                approved_artifact(result_folder, score_name, results["outputs"]),
                results["outputs"][score_name],
            ).copy()
            cutoff = trial["selective"][1]["distance_limit"]
            score["retention_class"] = np.where(score["distance"] <= cutoff, 0, 1)
            region_id = atlas_data["observations"][selection]["region"]
            with st.container(border=True, key="panel-spatial-applicability"):
                panel_title("Applicability on evaluated cells")
                display_map(
                    score,
                    atlas_data["regions"][region_id]["grid"],
                    {},
                    "retention_class",
                    "coverage",
                    ("Retained", "Withheld by feature distance"),
                    ("#147a6b", "#ce916b"),
                )
                st.caption(
                    "Blank areas are outside the evaluated sample. Distance flags reveal possible covariate shift and do not certify accuracy."
                )
        return

    best_metric = max(
        trial.get("metrics", {}).items(),
        key=lambda entry: entry[1]["average_precision"],
        default=None,
    )
    skill = trial.get("calibrated_diagnostic", {}).get("brier_skill")
    for card, (label, value, icon) in zip(
        st.columns(5),
        (
            ("Evaluation scenes", f"{len(tests):,}", "layers"),
            (
                "Selected scene cells",
                f"{sum(support[k] for k in ('dry', 'flood')):,}" if support else "Withheld",
                "grid_on",
            ),
            (
                "Best average precision",
                f"{best_metric[1]['average_precision']:.3f}" if best_metric else "Withheld",
                "monitoring",
            ),
            ("Leading model", best_metric[0] if best_metric else "Withheld", "bar_chart"),
            (
                "Diagnostic Brier skill",
                f"{skill:+.3f}" if skill is not None else "Withheld",
                "verified_user",
            ),
        ),
        strict=True,
    ):
        card.metric(label, value, icon=f":material/{icon}:", border=True)

    left, right = st.columns([0.94, 1.55])
    with left, st.container(border=True, key="panel-benchmark-map"):
        panel_title("Observed inundation", "30 August 2022", map_header=True)
        try:
            draw_observation(
                root,
                root / "data/processed",
                f"observation_{quality['config']['primary']}.tif",
                quality["outputs"],
                shapes,
                OBSERVATION_LEGEND,
                height=410,
            )
        except (OSError, ValueError, KeyError):
            st.warning("The baseline observation failed its manifest validation.")
        fact_list(((label, color, "") for label, color in OBSERVATION_LEGEND), compact=True)
    with right:
        with st.container(border=True, key="panel-benchmark-comparison"):
            panel_title("Model comparison", "Average precision")
            chart, table = benchmark_comparison(tests)
            st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})
        a, b = st.columns(2)
        with a, st.container(border=True, key="panel-model-calibration"):
            calibration_panel(trial)
        with b, st.container(border=True, key="panel-model-abstention"):
            abstention_panel(trial)
    st.warning(results["probability_reason"])
    st.caption(
        "Prevalence is the observed positive share. Changes in support, prevalence and GFM version limit direct cross-event score comparisons."
    )
    with st.container(border=True, key="panel-benchmark-results"):
        panel_title("Detailed results")
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            column_config={
                name: st.column_config.NumberColumn(name, format="%.3f")
                for name in ("Logistic AP", "Terrain AP", "Prevalence", "Paired Δ AP")
            },
        )
        with st.expander("All models for the selected scene"):
            selected_metrics(trial, selection)
    if selection in results["paired_events"]:
        with st.expander("Common-cell comparison with 2022"):
            st.json(results["paired_events"][selection], expanded=False)
    with st.expander("Model coefficients and local explanation"):
        st.subheader("Dadu logistic model coefficients")
        st.dataframe(
            pd.Series(
                results["standardized_coefficients"], name="Standardized coefficient"
            ).rename_axis("Feature")
        )
        if "local_explanation" in trial:
            local = trial["local_explanation"]
            st.write(f"Deterministic audit example at row {local['row']}, column {local['col']}.")
            st.dataframe(pd.Series(local["contributions"], name="Contribution to model log-odds"))
        st.caption(
            "Coefficients describe fitted associations with observed labels. They do not establish causes."
        )
    with st.expander("Feature ablation on the same 2022 cells"):
        st.dataframe(
            pd.DataFrame.from_dict(results["ablation"], orient="index")[["test_n", "ap"]],
            width="stretch",
        )


def v2_downloads(root: Path):
    marker = root / CASE_STUDY_MANIFEST
    pdf = root / CASE_STUDY
    st.subheader("Case study and v2 evidence")
    if marker.is_file() and pdf.is_file():
        try:
            metadata = read_json(marker)
            value = checked_output(pdf, metadata["sha256"], 20 * 1024**2).read_bytes()
            st.download_button(
                "Research case study (PDF)", value, file_name=pdf.name, mime="application/pdf"
            )
        except (OSError, ValueError, KeyError):
            st.caption("The case study failed its checksum.")

    benchmarks = root / "artifacts/v2/benchmark"
    exposure = root / "artifacts/v2/exposure"
    analysis = benchmarks / "benchmark.json"
    if analysis.is_file() and analysis.stat().st_size <= 2 * 1024**2:
        st.download_button(
            "v2 transfer evidence (JSON)",
            analysis.read_bytes(),
            file_name="climateshield-v2-transfer.json",
            mime="application/json",
        )
    register = exposure / "exposure.json"
    if register.is_file():
        try:
            exp = read_json(register)
            csv = approved_artifact(exposure, "district-overlap.csv", exp["outputs"], 2 * 1024**2)
            st.download_button(
                "v2 fixed-inventory overlap (CSV)",
                csv.read_bytes(),
                file_name=csv.name,
                mime="text/csv",
            )
        except (OSError, ValueError, KeyError):
            st.caption("The v2 overlap table is unavailable.")
