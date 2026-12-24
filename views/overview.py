from datetime import datetime, timedelta, timezone

import streamlit as st

from adaption_brain import get_adaption_status
from i18n import t
from ui_components import render_overview_hero
from views.common import (
    LIVE_COLUMNS,
    initialize_session,
    refresh_telemetry,
    simulate_incoming_batch,
)


TRIAGE_COLORS = {
    "Known Species": "#166534",
    "Novel Biological Candidate": "#DC2626",
    "Ambiguous / Low-Confidence": "#D97706",
    "Environmental Noise": "#64748B",
}


@st.cache_data(ttl=300, max_entries=32, show_spinner=False)
def _triage_figure(distribution, title):
    import plotly.express as px

    figure = px.bar(
        distribution,
        x="Triage Category",
        y="Detections",
        color="Triage Category",
        color_discrete_map=TRIAGE_COLORS,
        template="plotly_white",
        title=title,
    )
    figure.update_layout(
        showlegend=False,
        margin=dict(l=12, r=12, t=48, b=8),
        xaxis_title=None,
        yaxis_title="Recordings",
    )
    return figure


@st.cache_data(ttl=300, max_entries=32, show_spinner=False)
def _activity_figure(activity_chart, title):
    import plotly.express as px

    figure = px.line(
        activity_chart,
        x="time",
        y="detections",
        color="habitat",
        markers=True,
        template="plotly_white",
        title=title,
        color_discrete_sequence=["#166534", "#2563EB", "#D97706", "#64748B"],
    )
    figure.update_layout(
        margin=dict(l=12, r=12, t=48, b=8),
        xaxis_title=None,
        yaxis_title="Detections",
    )
    return figure


@st.cache_data(ttl=300, max_entries=32, show_spinner=False)
def _signal_figure(signal_data, title):
    import plotly.express as px

    figure = px.scatter(
        signal_data,
        x="dominant_freq_hz",
        y="signal_clarity",
        color="triage_category",
        color_discrete_map=TRIAGE_COLORS,
        hover_name="filename",
        hover_data=["habitat", "sensor_node"],
        template="plotly_white",
        title=title,
    )
    figure.update_layout(
        margin=dict(l=12, r=12, t=48, b=8),
        xaxis_title="Dominant frequency (Hz)",
        yaxis_title="Signal clarity",
    )
    return figure


def _metric_card(label, value, help_text=None):
    help_attribute = f'title="{help_text}"' if help_text else ""
    st.markdown(
        f"""<div class="kpi-card" {help_attribute}>
<div class="kpi-label">{label}</div>
<div class="kpi-value">{value}</div>
</div>""",
        unsafe_allow_html=True,
    )


def _filtered_live_df(live_df, habitats, categories, nodes):
    filtered = live_df.copy()
    if habitats:
        filtered = filtered[filtered["habitat"].isin(habitats)]
    if categories:
        filtered = filtered[filtered["triage_category"].isin(categories)]
    if nodes:
        filtered = filtered[filtered["sensor_node"].isin(nodes)]
    return filtered


def run():
    import pandas as pd

    initialize_session()
    render_overview_hero()

    warnings = st.session_state.get("initialization_warnings", [])
    for warning in warnings:
        st.info(warning)

    controls = st.columns([1.6, 1, 1])
    with controls[0]:
        st.toggle(
            t("live_toggle"),
            key="live_telemetry_enabled",
            help="Append a simulated field detection every three seconds.",
        )
    with controls[1]:
        if st.button(
            t("simulate_batch"),
            width="stretch",
            key="simulate_sensor_batch",
        ):
            simulate_incoming_batch()
    with controls[2]:
        if st.button(t("refresh_telemetry"), width="stretch"):
            with st.spinner("Refreshing available telemetry..."):
                refresh_warnings = refresh_telemetry()
            for warning in refresh_warnings:
                st.warning(warning)
            st.rerun()

    @st.fragment(
        run_every=3 if st.session_state.get("live_telemetry_enabled", False) else None
    )
    def telemetry_dashboard():
        live_df = st.session_state.get("live_df")
        if live_df is None:
            live_df = pd.DataFrame(columns=LIVE_COLUMNS)
        if st.session_state.get("live_telemetry_enabled", False):
            simulate_incoming_batch(1)
            live_df = st.session_state.get("live_df", live_df)
        live_df = live_df.copy()
        for column in LIVE_COLUMNS:
            if column not in live_df:
                live_df[column] = None
        live_df["timestamp"] = pd.to_datetime(
            live_df["timestamp"],
            errors="coerce",
            utc=True,
        )

        habitats = sorted(live_df["habitat"].dropna().astype(str).unique().tolist())
        categories = sorted(
            live_df["triage_category"].dropna().astype(str).unique().tolist()
        )
        nodes = sorted(
            live_df["sensor_node"].dropna().astype(str).unique().tolist()
        )
        filter_columns = st.columns(3)
        with filter_columns[0]:
            habitat_filter = st.multiselect(
                t("filter_habitat"),
                habitats,
                key="overview_habitat_filter",
                placeholder="All habitats",
            )
        with filter_columns[1]:
            category_filter = st.multiselect(
                t("filter_category"),
                categories,
                key="overview_category_filter",
                placeholder="All categories",
            )
        with filter_columns[2]:
            node_filter = st.multiselect(
                t("filter_node"),
                nodes,
                key="overview_sensor_filter",
                placeholder="All nodes",
            )
        filtered = _filtered_live_df(
            live_df,
            habitat_filter,
            category_filter,
            node_filter,
        )

        last_synced = st.session_state.get("last_synced_at")
        if last_synced is None:
            last_synced = datetime.now(timezone.utc)
        elif isinstance(last_synced, str):
            try:
                last_synced = datetime.fromisoformat(last_synced)
            except ValueError:
                last_synced = datetime.now(timezone.utc)
        if last_synced.tzinfo is None:
            last_synced = last_synced.replace(tzinfo=timezone.utc)
        synced_ist = last_synced.astimezone(
            timezone(timedelta(hours=5, minutes=30))
        )
        active_nodes = int(filtered["sensor_node"].nunique()) if not filtered.empty else 0
        status_columns = st.columns([1, 1, 1, 1])
        status_columns[0].markdown(
            f"**{t('active_nodes')}**  \n{active_nodes}"
        )
        status_columns[1].markdown(
            f"**{t('last_synced')}**  \n{synced_ist.strftime('%H:%M:%S IST')}"
        )
        is_live, _ = get_adaption_status()
        status_columns[2].markdown(
            f"**{t('reasoning_engine')}**  \n"
            f"{t('cloud_connected') if is_live else t('offline_local')}"
        )
        status_columns[3].markdown(
            f"**{t('visible_detections')}**  \n{len(filtered):,}"
        )

        category_counts = (
            filtered["triage_category"].value_counts()
            if not filtered.empty
            else pd.Series(dtype=int)
        )
        known_count = int(category_counts.get("Known Species", 0))
        novel_count = int(category_counts.get("Novel Biological Candidate", 0))
        ambiguous_count = int(
            category_counts.get("Ambiguous / Low-Confidence", 0)
        )
        noise_count = int(category_counts.get("Environmental Noise", 0))
        efficiency = (
            100 * (known_count + novel_count) / len(filtered)
            if len(filtered)
            else 0
        )

        metric_columns = st.columns(4)
        with metric_columns[0]:
            _metric_card(t("kpi_detections"), f"{len(filtered):,}")
        with metric_columns[1]:
            _metric_card(t("kpi_known"), f"{known_count:,}")
        with metric_columns[2]:
            _metric_card(t("kpi_novel"), f"{novel_count:,}")
        with metric_columns[3]:
            _metric_card(
                t("kpi_efficiency"),
                f"{efficiency:.1f}%",
                "Known and novel biological classifications divided by visible detections.",
            )
        st.subheader(t("section_activity"))
        charts = st.columns(2)
        with charts[0]:
            distribution = pd.DataFrame(
                {
                    "Triage Category": [
                        "Known Species",
                        "Novel Biological Candidate",
                        "Ambiguous / Low-Confidence",
                        "Environmental Noise",
                    ],
                    "Detections": [
                        known_count,
                        novel_count,
                        ambiguous_count,
                        noise_count,
                    ],
                }
            )
            figure = _triage_figure(distribution, t("chart_triage"))
            st.plotly_chart(figure, width="stretch")

        with charts[1]:
            activity = filtered.dropna(subset=["timestamp"]).copy()
            if not activity.empty:
                activity["time"] = activity["timestamp"].dt.floor("h")
                activity_chart = (
                    activity.groupby(["time", "habitat"], dropna=False)
                    .size()
                    .reset_index(name="detections")
                )
                figure = _activity_figure(
                    activity_chart,
                    t("chart_habitat"),
                )
                st.plotly_chart(figure, width="stretch")
            else:
                st.info("Timestamped field activity will appear here.")

        lower = st.columns([1, 1.25])
        with lower[0]:
            signal_data = filtered.copy()
            signal_data["signal_clarity"] = pd.to_numeric(
                signal_data["signal_clarity"],
                errors="coerce",
            )
            signal_data["dominant_freq_hz"] = pd.to_numeric(
                signal_data["dominant_freq_hz"],
                errors="coerce",
            )
            signal_data = signal_data.dropna(
                subset=["signal_clarity", "dominant_freq_hz"]
            )
            if not signal_data.empty:
                figure = _signal_figure(
                    signal_data[
                        [
                            "dominant_freq_hz",
                            "signal_clarity",
                            "triage_category",
                            "filename",
                            "habitat",
                            "sensor_node",
                        ]
                    ],
                    t("chart_signal"),
                )
                st.plotly_chart(figure, width="stretch")
            else:
                st.info("Signal measurements will appear after acoustic analysis.")
        with lower[1]:
            st.subheader(t("section_recent"))
            feed = filtered.sort_values(
                "timestamp",
                ascending=False,
                na_position="last",
            ).head(12)
            st.dataframe(
                feed[
                    [
                        "timestamp",
                        "filename",
                        "sensor_node",
                        "habitat",
                        "triage_category",
                        "predicted_species",
                        "signal_clarity",
                    ]
                ],
                width="stretch",
                hide_index=True,
                column_config={
                    "timestamp": st.column_config.DatetimeColumn(
                        "Observed at",
                        format="YYYY-MM-DD HH:mm:ss",
                    ),
                    "signal_clarity": st.column_config.NumberColumn(
                        "Clarity",
                        format="%.2f",
                    ),
                },
            )

    telemetry_dashboard()


if __name__ == "__main__":
    run()
