import logging
from pathlib import Path

import streamlit as st

from i18n import t
from ui_components import render_page_banner
from views.common import (
    _cached_image_quality,
    _cached_spectrogram_fig,
    asset_bytes,
    display_metadata,
    ensure_acoustic_analysis,
)


logger = logging.getLogger(__name__)


@st.cache_data(max_entries=16, show_spinner=False)
def _feature_figures(values):
    import pandas as pd
    import plotly.express as px

    if len(values) < 34:
        return None

    mfcc = pd.DataFrame(
        {
            "Coefficient": [f"MFCC {index + 1}" for index in range(13)],
            "Mean": values[:13],
        }
    )
    spectral_indices = [26, 28, 30, 32]
    spectral = pd.DataFrame(
        {
            "Feature": [
                "Spectral centroid",
                "Spectral bandwidth",
                "Zero-crossing rate",
                "RMS energy",
            ],
            "Mean": [values[index] for index in spectral_indices],
        }
    )
    mfcc_figure = px.bar(
        mfcc,
        x="Coefficient",
        y="Mean",
        template="plotly_white",
        color_discrete_sequence=["#166534"],
        title="Mean MFCC coefficients",
    )
    mfcc_figure.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=10, r=10, t=48, b=10),
    )
    spectral_figure = px.bar(
        spectral,
        x="Feature",
        y="Mean",
        template="plotly_white",
        color_discrete_sequence=["#64748B"],
        title="Mean spectral descriptors",
    )
    spectral_figure.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=10, r=10, t=48, b=10),
    )
    return mfcc_figure, spectral_figure


def _feature_charts(features):
    values = tuple(float(value) for value in features) if features is not None else ()
    figures = _feature_figures(values)
    if figures is None:
        st.info("Feature breakdown is unavailable for this recording.")
        return

    columns = st.columns(2)
    for column, figure in zip(columns, figures):
        with column:
            st.plotly_chart(figure, width="stretch")


def render():
    render_page_banner(t("page_inspector"), t("inner_inspector"))
    ensure_acoustic_analysis()
    records = st.session_state.get("canopy_records", [])
    audio_assets = st.session_state.get("canopy_audio_assets", [])
    image_assets = st.session_state.get("canopy_image_assets", [])
    if audio_assets and records:
        choices = [
            f"{asset['name']} ({index + 1})"
            for index, asset in enumerate(audio_assets)
        ]
        selected = st.selectbox(
            "Recording",
            choices,
            key="inspector_recording",
        )
        index = choices.index(selected)
        asset = audio_assets[index]
        record = records[index]

        with st.container(border=True):
            st.subheader(asset["name"])
            try:
                st.audio(
                    asset_bytes(asset),
                    format=(
                        "audio/mpeg"
                        if Path(asset["name"]).suffix.casefold() == ".mp3"
                        else "audio/wav"
                    ),
                )
            except Exception as error:
                st.warning(f"Audio preview is unavailable: {error}")

            metric_columns = st.columns(4)
            metric_columns[0].metric(
                t("metric_clarity"), f"{record.get('signal_clarity', 0):.2f}"
            )
            metric_columns[1].metric(
                t("metric_frequency"),
                f"{record.get('dominant_freq_hz', 0):,.1f} Hz",
            )
            metric_columns[2].metric(
                t("metric_duration"),
                f"{record.get('duration', 0):.2f} s",
            )
            metric_columns[3].metric(
                t("metric_classification"),
                st.session_state.canopy_analysis["results_df"].iloc[index][
                    "triage_category"
                ],
            )

            detail_columns = st.columns(2)
            detail_columns[0].markdown(
                f"**Habitat:** {display_metadata(record.get('habitat'))}  \n"
                f"**Location:** {display_metadata(record.get('location'))}"
            )
            detail_columns[1].markdown(
                f"**Timestamp:** {display_metadata(record.get('timestamp'))}  \n"
                f"**Temperature:** {display_metadata(record.get('temperature_c'))}"
            )

            st.markdown(f"#### {t('section_spectrogram')}")
            try:
                figure = _cached_spectrogram_fig(
                    asset_bytes(asset),
                    Path(asset["name"]).suffix or ".wav",
                )
                st.pyplot(figure, clear_figure=True)
                import matplotlib.pyplot as plt

                plt.close(figure)
            except Exception as error:
                logger.exception("Could not render the signal spectrogram")
                st.warning(f"Spectrogram is unavailable: {error}")

        st.markdown(f"### {t('section_features')}")
        _feature_charts(record.get("features"))
    else:
        st.info("No acoustic recordings are loaded. Add files in Data Ingestion.")

    st.markdown(f"### {t('section_images')}")
    if not image_assets:
        st.info("No camera-trap imagery is loaded.")
        return

    for start in range(0, len(image_assets), 2):
        columns = st.columns(2)
        for column, asset in zip(columns, image_assets[start : start + 2]):
            with column:
                with st.container(border=True):
                    try:
                        quality = _cached_image_quality(asset_bytes(asset))
                        st.image(
                            asset_bytes(asset),
                            caption=asset["name"],
                            width="stretch",
                        )
                        st.metric("Quality status", quality["quality_flag"])
                        st.caption(
                            f"Blur score: {quality['blur_score']:.1f} | "
                            f"Brightness: {quality['brightness']:.1f}"
                        )
                    except Exception as error:
                        logger.exception(
                            "Image diagnostics failed for %s",
                            asset["name"],
                        )
                        st.warning(f"Could not inspect {asset['name']}: {error}")


render()
