"""Historical atlas and transfer evidence views backed by verified local artifacts."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import rasterio as rio
import streamlit as st
from presentation import TEAL, horizontal_bars, map_figure, theme
from rasterio.enums import Resampling

from climateshield import CASE_STUDY, CASE_STUDY_MANIFEST
from climateshield.evidence import approved_artifact
from climateshield.processing import read_json
from climateshield.registry import checked_output

NAMES = ("Unknown", "Observed dry", "Mapped flood", "Reference water", "Excluded", "Advisory")
COLORS = ("#e1e8e4", "#bfdbc9", "#06544c", "#6192b1", "#d5a76b", "#b3899e")
CHANGE = (
    "Outside common land",
    "Dry on both dates",
    "Persistent flood",
    "Newly mapped",
    "No longer mapped",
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


def atlas_workspace(root, shapes):
    st.title("Historical flood atlas")
    st.caption(
        "Single acquisitions remain separate from multi-date unions and common-land comparisons."
    )
    folder, data = stage(root, "atlas")
    regions = data["regions"]
    collection = st.columns([1, 1, 1.2])
    region = collection[0].selectbox(
        "Region", list(regions), format_func=lambda key: regions[key]["name"]
    )
    selected = {key: row for key, row in data["observations"].items() if row["region"] == region}
    if not selected:
        status_line(
            "Insufficient evidence", "No qualified acquisition is registered for this window."
        )
        return
    with collection[1]:
        date = st.selectbox(
            "Acquisition", list(selected), format_func=lambda key: selected[key]["date"]
        )
    with collection[2]:
        view = st.selectbox(
            "Evidence layer",
            [
                "Observation quality",
                "Flood fraction",
                "Reliable land fraction",
                "Change on common observed land",
            ],
        )
    grid = regions[region]["grid"]
    outline = shapes if region == "dadu" else {}
    if view == "Change on common observed land":
        changes = data["comparison"].get(date)
        if changes is None:
            status_line(
                "Insufficient evidence",
                "No qualified date pair is registered for this acquisition.",
            )
            return
        st.subheader(f"30 August and {pd.Timestamp(selected[date]['date']):%d %B %Y}")
        status_line(
            changes["status"],
            changes.get(
                "reason", f"{changes['common_land_km2']:,.1f} km² reliably observed on both dates."
            ),
        )
        if changes["status"] != "Supported":
            return
        areas = changes["areas_km2"]
        for card, (field, label) in zip(
            st.columns(3),
            (
                ("persistent", "Persistent inundation"),
                ("newly_mapped", "Newly mapped inundation"),
                ("no_longer_mapped", "No longer mapped"),
            ),
            strict=True,
        ):
            card.metric(label, f"{areas[field]:,.1f} km²", border=True)
        path = approved_artifact(folder, changes["file"], data["outputs"])
        with rio.open(path) as source:
            compared = source.read(
                1, out_shape=(grid["height"], grid["width"]), resampling=Resampling.nearest
            )
        rows, columns = np.indices(compared.shape)
        changes_frame = pd.DataFrame(
            {"row": rows.ravel(), "col": columns.ravel(), "change": compared.ravel()}
        )
        display_map(
            changes_frame,
            grid,
            outline,
            "change",
            "coverage",
            CHANGE,
            ("#e1e8e4", "#baced0", "#06544c", "#d1a05f", "#8286ad"),
            height=476,
        )
        st.caption(
            "Map: European Union, Copernicus EMS Global Flood Monitoring (2022). District outlines: WFP/OCHA COD-AB."
        )
        st.dataframe(pd.Series(areas, name="Area (km²)").rename_axis("Class"))
        return
    row = selected[date]
    status_line(
        row["status"],
        "Historical SAR scene. Surface-water retrieval depends on valid masks."
        if row["coverage"]
        else "This acquisition has no reliable observed land inside the window.",
    )
    cards = st.columns(3)
    cards[0].metric("Reliable land", f"{row['coverage']:.1%}", border=True)
    cards[1].metric(
        "Mapped flood",
        f"{row['classes_km2']['Mapped inundation']:,.1f} km²" if row["coverage"] else "Withheld",
        border=True,
    )
    cards[2].metric("Piloted area", f"{regions[region]['area_km2']:,.0f} km²", border=True)
    st.caption(
        "Coverage score equals the measured fraction of reliable observed land. It does not measure detection accuracy."
    )
    try:
        name = row["table"]
        frame = cells(approved_artifact(folder, name, data["outputs"]), data["outputs"][name])
        if view == "Observation quality":
            display_map(frame, grid, outline, "dominant", "coverage", NAMES, COLORS)
        else:
            column, mode = (
                ("flood_fraction", "flood")
                if view == "Flood fraction"
                else ("valid_fraction", "coverage")
            )
            display_map(frame, grid, outline, column, mode)
    except (OSError, ValueError, KeyError):
        status_line("Unsupported", "The map asset failed its manifest validation.")
        return
    st.caption(f"Copernicus EMS Global Flood Monitoring · {row['version']} · {row['timestamp']}")
    st.subheader("Observation classes")
    st.dataframe(
        pd.Series(row["classes_km2"], name="Area (km²)").rename_axis("Class").reset_index(),
        hide_index=True,
        width="stretch",
    )
    identifier = f"{region}/{row['event']}"
    union = data["union"].get(identifier, {})
    if len(union.get("observations", [])) > 1:
        st.subheader("Multi-date observed union")
        date_labels = ", ".join(data["observations"][key]["date"] for key in union["observations"])
        st.write(
            f"{union['ever_mapped_flood_km2']:,.1f} km² ever mapped as flood across {date_labels}."
        )
    e_folder = root / "artifacts/v2/exposure"
    if (e_folder / "exposure.json").is_file():
        exposure = read_json(e_folder / "exposure.json")
        if exposure["atlas_fingerprint"] == data["fingerprint"]:
            detail = exposure["observations"].get(date)
            if detail:
                st.subheader("Inventory overlap")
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


def transfer_workspace(root, *, reliability):
    st.title("Reliability and uncertainty" if reliability else "Model laboratory")
    st.caption(
        "Spatially separated 2022 training and calibration. Independent episodes were reserved for evaluation."
    )
    result_folder, results = stage(root, "benchmark")
    tests = results["tests"]
    selection = st.selectbox(
        "Evaluation scene",
        list(tests),
        index=list(tests).index("dadu-aug24"),
        format_func=lambda s: {
            "dadu-aug22": "Dadu · 2022 frozen geographic holdout",
            "dadu-aug24": "Dadu · 2024 independent episode",
            "dadu-sep25": "Dadu · 2025 version-shift check",
            "larkana-sep25": "Larkana · 2025 terrain-only check",
        }.get(s, s),
    )
    trial = tests[selection]
    status_line(
        trial["status"],
        trial.get("reason", "Qualified against satellite labels on eligible evaluation cells."),
    )
    if trial.get("support"):
        support = trial["support"]
        c = st.columns(3)
        c[0].metric("Dry cells", f"{support['dry']:,}", border=True)
        c[1].metric("Flood cells", f"{support['flood']:,}", border=True)
        c[2].metric("Spatial blocks", f"{support['blocks']:,}", border=True)
    st.warning(results["probability_reason"])
    if not trial.get("metrics"):
        return
    if not reliability:
        metrics = pd.DataFrame.from_dict(trial["metrics"], orient="index")
        metrics.index.name = "Model"
        chart, summary = st.columns([1.15, 1])
        with chart:
            st.subheader(
                "Independent test performance" if selection == "dadu-aug24" else "Test performance"
            )
            st.plotly_chart(
                horizontal_bars(
                    metrics.reset_index(),
                    "average_precision",
                    "Model",
                    "Average precision",
                    height=315,
                ),
                width="stretch",
                config={"displaylogo": False},
            )
        with summary:
            st.subheader("Benchmark metrics")
            st.dataframe(
                metrics[
                    ["average_precision", "roc_auc", "brier", "brier_skill", "sample_prevalence"]
                ],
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
                    f"Logistic minus terrain AP: {paired['delta']:+.3f} "
                    f"(95% spatial block interval {low:+.3f} to {high:+.3f})."
                )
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
                st.write(
                    f"Deterministic audit example at row {local['row']}, column {local['col']}."
                )
                st.dataframe(
                    pd.Series(local["contributions"], name="Contribution to model log-odds")
                )
            st.caption(
                "Coefficients describe fitted associations with observed labels. They do not establish causes."
            )
        with st.expander("Feature ablation on the same 2022 cells"):
            st.dataframe(
                pd.DataFrame.from_dict(results["ablation"], orient="index")[["test_n", "ap"]],
                width="stretch",
            )
        return

    calibration = trial.get("reliability")
    if calibration:
        chart_col, detail = st.columns([1.05, 1])
        with chart_col:
            st.subheader("Calibration diagnostic")
            points = pd.DataFrame(calibration)
            chart = go.Figure(
                go.Scatter(
                    x=points.prediction,
                    y=points.observed,
                    mode="markers+lines",
                    line=dict(color=TEAL),
                    name="Diagnostic",
                )
            )
            chart.add_scatter(
                x=[0, 1],
                y=[0, 1],
                mode="lines",
                line=dict(color="#7c8b84", dash="dash"),
                name="Reference agreement",
            )
            chart.update_xaxes(title="Diagnostic binned calibration score")
            chart.update_yaxes(title="Observed label frequency")
            st.plotly_chart(theme(chart, 350, True), width="stretch")
            interval = trial.get("brier_skill_blocks", {}).get("interval")
            skill = trial["calibrated_diagnostic"]["brier_skill"]
            if interval:
                st.write(
                    f"Diagnostic Brier skill {skill:+.3f}. Spatial block interval "
                    f"{interval[0]:+.3f} to {interval[1]:+.3f}."
                )
            diagnostic = trial["calibration_intercept_slope"]
            if "slope" in diagnostic:
                st.caption(
                    f"Calibration intercept {diagnostic['intercept']:+.2f} · slope {diagnostic['slope']:.2f}"
                )
        with detail:
            st.subheader("Error and coverage under abstention")
            selective = pd.DataFrame(trial["selective"])
            st.dataframe(
                selective[["coverage", "retained", "flood_retention", "balanced_error"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "coverage": st.column_config.NumberColumn("Coverage", format="percent"),
                    "retained": "Cells retained",
                    "flood_retention": st.column_config.NumberColumn(
                        "Flood retained", format="percent"
                    ),
                    "balanced_error": st.column_config.NumberColumn(
                        "Balanced error", format="%.3f"
                    ),
                },
            )
            st.caption(
                "Error and flood retention use the retained cells. Thresholds were fixed on calibration data."
            )
            with st.expander("Full threshold diagnostics"):
                st.dataframe(selective, width="stretch", hide_index=True)
        score_name = f"scores-{selection}.parquet"
        if score_name in results["outputs"] and len(trial["selective"]) > 1:
            atlas_folder, atlas_data = stage(root, "atlas")
            score = cells(
                approved_artifact(result_folder, score_name, results["outputs"]),
                results["outputs"][score_name],
            ).copy()
            cutoff = trial["selective"][1]["distance_limit"]
            score["retention_class"] = np.where(score["distance"] <= cutoff, 0, 1)
            region_id = atlas_data["observations"][selection]["region"]
            st.subheader("Applicability on evaluated cells")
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
                "Blank areas are outside this evaluated sample. Distance flags can reveal covariate shift but do not certify accuracy."
            )

    else:
        status_line(
            "Unsupported",
            "A separate calibration analysis is unavailable for this terrain-only comparison.",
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
