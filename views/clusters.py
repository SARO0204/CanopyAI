import streamlit as st

from adaption_brain import generate_field_brief
from i18n import t
from ui_components import render_page_banner
from views.common import ensure_acoustic_analysis


TRIAGE_COLORS = {
    "Known Species": "#166534",
    "Novel Biological Candidate": "#DC2626",
    "Ambiguous / Low-Confidence": "#D97706",
    "Environmental Noise": "#64748B",
}


@st.cache_data(ttl=300, max_entries=16, show_spinner=False)
def _projection_figure(results, cluster_summary):
    import plotly.express as px

    plot_data = results.copy()
    plot_data["plot_group"] = plot_data.apply(
        lambda row: row["cluster_id"]
        if row.get("cluster_id")
        else row["triage_category"],
        axis=1,
    )
    colors = dict(TRIAGE_COLORS)
    for cluster in cluster_summary:
        colors[cluster["cluster_id"]] = "#166534"

    figure = px.scatter(
        plot_data,
        x="x",
        y="y",
        color="plot_group",
        color_discrete_map=colors,
        hover_data={
            "filename": True,
            "triage_category": True,
            "predicted_species": True,
            "cluster_id": True,
            "signal_clarity": ":.2f",
            "habitat": True,
            "x": False,
            "y": False,
            "plot_group": False,
        },
        template="plotly_white",
        labels={
            "x": "Principal component 1",
            "y": "Principal component 2",
            "plot_group": "Cluster / classification",
        },
        title="Acoustic feature-space projection",
    )
    figure.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=10, r=10, t=48, b=10),
    )
    return figure


@st.cache_data(ttl=300, max_entries=16, show_spinner=False)
def _priority_figure(summary, title):
    import plotly.express as px

    figure = px.bar(
        summary.sort_values("priority_score"),
        x="priority_score",
        y="cluster_id",
        orientation="h",
        template="plotly_white",
        color_discrete_sequence=["#166534"],
        labels={
            "priority_score": "Discovery priority (0-100)",
            "cluster_id": "Candidate cluster",
        },
        title=title,
    )
    figure.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=10, r=10, t=48, b=10),
        xaxis_range=[0, 100],
    )
    return figure


def render():
    render_page_banner(t("page_clusters"), t("inner_clusters"))
    ensure_acoustic_analysis()
    analysis = st.session_state.get("canopy_analysis")
    if analysis is None:
        st.info("Load or analyze an acoustic survey to view novelty clusters.")
        return

    import pandas as pd

    results = analysis.get("results_df", pd.DataFrame())
    if not results.empty:
        plot_columns = [
            "filename",
            "triage_category",
            "predicted_species",
            "cluster_id",
            "signal_clarity",
            "habitat",
            "x",
            "y",
        ]
        figure = _projection_figure(
            results[plot_columns].copy(),
            analysis.get("cluster_summary", []),
        )
        st.plotly_chart(figure, width="stretch")
    else:
        st.info("No records are available for the projection.")

    summary = pd.DataFrame(analysis.get("cluster_summary", []))
    if summary.empty:
        st.info("No novel biological candidate clusters were identified.")
        return

    summary = summary.sort_values("priority_score", ascending=False)
    left, right = st.columns([1, 1.25])
    with left:
        figure = _priority_figure(
            summary[["priority_score", "cluster_id"]].copy(),
            t("section_priority"),
        )
        st.plotly_chart(figure, width="stretch")
    with right:
        st.markdown(f"#### {t('section_summary')}")
        st.dataframe(summary, width="stretch", hide_index=True)

    highest_priority = summary.iloc[0].to_dict()
    if st.button(t("field_brief"), type="primary"):
        cluster_id = highest_priority.get("cluster_id")
        members = results[results["cluster_id"] == cluster_id]
        details = dict(highest_priority)
        details["member_filenames"] = members["filename"].tolist()
        details["ecological_notes"] = [
            note
            for note in members.get("ecological_note", pd.Series(dtype=object)).tolist()
            if isinstance(note, str) and note.strip()
        ]
        st.session_state.canopy_field_brief = generate_field_brief(
            details,
            analysis.get("metrics", {}),
            language=st.session_state.get("lang", "EN"),
        )
    brief = st.session_state.get("canopy_field_brief")
    if brief:
        with st.container(border=True):
            st.markdown(brief)


render()
