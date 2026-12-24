import pandas as pd
import plotly.express as px
import streamlit as st

from i18n import t
from ui_components import render_page_banner
from views.common import ensure_occupancy_analysis


def render():
    render_page_banner(t("page_occupancy"), t("inner_occupancy"))
    result = st.session_state.get("ghost_results")
    if result is None:
        if st.button(t("run_occupancy"), type="primary"):
            try:
                with st.spinner("Loading and analyzing occupancy survey data..."):
                    result = ensure_occupancy_analysis()
            except Exception as error:
                st.error(f"Occupancy analysis could not be completed: {error}")
                return
        else:
            try:
                with st.spinner("Loading available occupancy survey data..."):
                    result = ensure_occupancy_analysis()
            except Exception as error:
                st.error(f"Occupancy analysis could not be completed: {error}")
                return
    if result is None:
        st.info("Add an occupancy dataset in Data Ingestion to begin.")
        return

    occupancy = result.get("occupancy_df", pd.DataFrame())
    trends = result.get("trends_df", pd.DataFrame())
    regions = result.get("region_summary_df", pd.DataFrame())
    selected = result.get("selected_sites_df", pd.DataFrame())
    optimizer = result.get("optimizer_stats", {})
    validation = result.get("cal_validation_metrics", {})

    columns = st.columns(5)
    columns[0].metric(
        t("metric_roc_auc"),
        (
            f"{float(validation['roc_auc']):.3f}"
            if validation.get("roc_auc") is not None
            else "N/A"
        ),
    )
    columns[1].metric(
        t("metric_brier"),
        (
            f"{float(validation['brier_score']):.3f}"
            if validation.get("brier_score") is not None
            else "N/A"
        ),
    )
    columns[2].metric(
        t("metric_budget"),
        f"{optimizer.get('total_cost', 0):g} / "
        f"{optimizer.get('resource_budget', 30):g}",
    )
    columns[3].metric(t("metric_selected_sites"), len(selected))
    columns[4].metric(
        t("metric_validation_sites"),
        validation.get("validation_sites", 0),
    )

    st.markdown(f"### {t('section_trends')}")
    if trends.empty:
        st.info("No trend rows are available.")
    else:
        regional_trends = trends.groupby("region", as_index=False).agg(
            raw_trend=("raw_trend", "mean"),
            corrected_trend=("corrected_trend", "mean"),
        )
        chart_data = regional_trends.melt(
            id_vars="region",
            value_vars=["raw_trend", "corrected_trend"],
            var_name="trend_measure",
            value_name="mean_change",
        )
        chart_data["trend_measure"] = chart_data["trend_measure"].map(
            {
                "raw_trend": "Raw detection trend",
                "corrected_trend": "Bias-corrected occupancy trend",
            }
        )
        figure = px.bar(
            chart_data,
            x="region",
            y="mean_change",
            color="trend_measure",
            barmode="group",
            template="plotly_white",
            color_discrete_map={
                "Raw detection trend": "#64748B",
                "Bias-corrected occupancy trend": "#166534",
            },
            labels={
                "region": "Region",
                "mean_change": "Mean change (late minus early)",
                "trend_measure": "Measure",
            },
        )
        figure.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            margin=dict(l=10, r=10, t=25, b=10),
        )
        st.plotly_chart(figure, width="stretch")

    st.markdown(f"### {t('section_wave')}")
    if occupancy.empty:
        st.info("No occupancy predictions are available.")
    else:
        wave_summary = occupancy.groupby(
            ["wave", "site_split"],
            as_index=False,
        ).agg(
            pred_occupancy=("pred_occupancy", "mean"),
            pred_uncertainty=("pred_uncertainty", "mean"),
            row_count=("site_id", "size"),
        )
        wave_order = sorted(
            wave_summary["wave"].unique(),
            key=lambda wave: int(str(wave)[1:])
            if str(wave).startswith("W") and str(wave)[1:].isdigit()
            else 0,
        )
        long_data = wave_summary.melt(
            id_vars=["wave", "site_split"],
            value_vars=["pred_occupancy", "pred_uncertainty"],
            var_name="measure",
            value_name="probability",
        )
        long_data["measure"] = long_data["measure"].map(
            {
                "pred_occupancy": "Predicted occupancy",
                "pred_uncertainty": "Prediction uncertainty",
            }
        )
        figure = px.line(
            long_data,
            x="wave",
            y="probability",
            color="measure",
            line_dash="site_split",
            markers=True,
            category_orders={"wave": wave_order},
            color_discrete_map={
                "Predicted occupancy": "#166534",
                "Prediction uncertainty": "#D97706",
            },
            template="plotly_white",
            labels={
                "wave": "Survey wave",
                "probability": "Mean probability",
                "measure": "Metric",
                "site_split": "Site cohort",
            },
        )
        figure.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            yaxis_range=[0, 1],
            margin=dict(l=10, r=10, t=25, b=10),
        )
        st.plotly_chart(figure, width="stretch")

    if not regions.empty:
        st.markdown(f"### {t('section_regional')}")
        st.dataframe(regions, width="stretch", hide_index=True)

    st.markdown(f"### {t('section_optimizer')}")
    budget = float(optimizer.get("resource_budget", 30))
    total_cost = float(optimizer.get("total_cost", 0))
    sites_per_region = optimizer.get("sites_per_region", {})
    verified = bool(
        optimizer.get("constraints_satisfied")
        and total_cost <= budget + 1e-8
        and sites_per_region
        and all(int(count) >= 2 for count in sites_per_region.values())
    )
    breakdown = " | ".join(
        f"{region}: {count}" for region, count in sorted(sites_per_region.items())
    ) or "No site selections"
    if verified:
        st.success(
            f"Constraints verified: budget within {budget:g} units and at least "
            f"two sites per region. {breakdown}"
        )
    else:
        st.warning(
            f"Constraints are not fully satisfied. Cost {total_cost:g}/{budget:g}. "
            f"{breakdown}"
        )

    visible_columns = [
        column
        for column in (
            "site_id",
            "region",
            "audit_cost",
            "investigation_priority",
            "site_split",
        )
        if column in selected
    ]
    display = selected[visible_columns].rename(
        columns={
            "site_id": "Site ID",
            "region": "Region",
            "audit_cost": "Cost",
            "investigation_priority": "Priority Score",
            "site_split": "Cohort",
        }
    )
    if display.empty:
        st.info("No feasible sites were selected.")
    else:
        st.dataframe(display, width="stretch", hide_index=True)
    st.download_button(
        t("download_sites"),
        selected[visible_columns].to_csv(index=False).encode("utf-8"),
        file_name="selected_sites.csv",
        mime="text/csv",
        disabled=selected.empty,
    )


render()
