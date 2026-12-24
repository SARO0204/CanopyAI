import hashlib
import io
import logging
import math

import pandas as pd
import streamlit as st

from i18n import t
from ui_components import render_page_banner
from views.common import (
    GHOST_DATA_DIR,
    asset_bytes,
    ensure_occupancy_analysis,
    read_metadata_upload,
    run_acoustic_analysis,
    run_occupancy_uploads,
    uploaded_assets,
)


logger = logging.getLogger(__name__)


def _upload_signature(audio_assets, image_assets, metadata_upload):
    digest = hashlib.sha256()
    has_upload = False
    for asset_type, assets in (
        ("audio", audio_assets),
        ("image", image_assets),
    ):
        for asset in assets:
            has_upload = True
            digest.update(asset_type.encode("utf-8"))
            digest.update(asset["name"].encode("utf-8", errors="replace"))
            digest.update(asset["data"])
    if metadata_upload is not None:
        has_upload = True
        digest.update(b"metadata")
        digest.update(metadata_upload.name.encode("utf-8", errors="replace"))
        digest.update(metadata_upload.getvalue())
    return digest.hexdigest() if has_upload else ""


def _has_current_ingestion_analysis():
    return (
        st.session_state.get("ingestion_analyzed", False)
        and st.session_state.get("ingestion_upload_signature", "")
        == st.session_state.get("ingestion_analyzed_signature", "")
    )


@st.cache_data(show_spinner=False)
def _cached_image_quality(image_data):
    from audio_engine import check_image_quality

    return check_image_quality(io.BytesIO(image_data))


def _finite_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _display_text(value, default=""):
    if value is None:
        return default
    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    return text or default


def _render_detection_summary():
    if not _has_current_ingestion_analysis():
        return
    if st.session_state.get("canopy_data_source") != "Uploaded survey":
        return

    analysis = st.session_state.get("canopy_analysis")
    if not isinstance(analysis, dict):
        return

    results = analysis.get("results_df")
    if not isinstance(results, pd.DataFrame) or results.empty:
        return

    categories = results.get(
        "triage_category",
        pd.Series("", index=results.index),
    ).fillna("")
    category_counts = categories.value_counts()
    known_count = int(category_counts.get("Known Species", 0))
    novel_count = int(category_counts.get("Novel Biological Candidate", 0))
    noise_count = int(category_counts.get("Environmental Noise", 0))
    ambiguous_count = int(category_counts.get("Ambiguous / Low-Confidence", 0))

    st.subheader("Detection Summary")
    metrics = st.columns(4)
    metrics[0].metric("Total Analyzed", len(results))
    metrics[1].metric("Known Signals", known_count)
    metrics[2].metric("Novel / Candidate Signals", novel_count)
    metrics[3].metric(
        "Environmental Noise / Ambiguous",
        noise_count + ambiguous_count,
    )

    rows = []
    for record in results.to_dict(orient="records"):
        category = _display_text(
            record.get("triage_category"),
            "Unclassified",
        )
        prediction = _display_text(record.get("predicted_species"))
        if category == "Known Species" and prediction:
            category = f"{category} — {prediction}"

        score = _finite_number(record.get("confidence"))
        if score is None or score <= 0:
            score = _finite_number(record.get("signal_clarity"))
        score_text = (
            f"{min(max(score, 0.0), 1.0):.0%}" if score is not None else "—"
        )

        frequency = _finite_number(record.get("dominant_freq_hz"))
        if frequency is not None and frequency > 0:
            measurement = f"{frequency:,.0f} Hz"
        else:
            snr = _finite_number(record.get("snr"))
            measurement = f"SNR {snr:.1f} dB" if snr is not None else "—"

        site_habitat = [
            text
            for text in (
                _display_text(record.get("location")),
                _display_text(record.get("habitat")),
            )
            if text
        ]
        rows.append(
            {
                "Filename": _display_text(record.get("filename"), "—"),
                "Detected Category / Triage": category,
                "Confidence / Score": score_text,
                "Dominant Freq (Hz) / SNR": measurement,
                "Site / Habitat": " · ".join(site_habitat) or "Unspecified",
            }
        )

    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    st.page_link(
        "views/overview.py",
        label="Open Executive Overview →",
        width="stretch",
    )


def _render_image_quality_summary():
    if not _has_current_ingestion_analysis():
        return
    image_assets = st.session_state.get("canopy_image_assets", [])
    if not image_assets:
        return

    rows = []
    for asset in image_assets:
        filename = asset.get("name", "Uploaded image")
        try:
            quality = _cached_image_quality(asset_bytes(asset))
        except Exception:
            logger.exception("Could not assess camera-trap image %s", filename)
            rows.append(
                {
                    "Filename": filename,
                    "Vision QA Status": "Unavailable",
                    "Quality Score (Laplacian Variance)": "—",
                    "Brightness (0–255)": "—",
                }
            )
            continue

        blur_score = _finite_number(quality.get("blur_score"))
        brightness = _finite_number(quality.get("brightness"))
        rows.append(
            {
                "Filename": filename,
                "Vision QA Status": _display_text(
                    quality.get("quality_flag"),
                    "Unavailable",
                ),
                "Quality Score (Laplacian Variance)": (
                    f"{blur_score:,.1f}" if blur_score is not None else "—"
                ),
                "Brightness (0–255)": (
                    f"{brightness:.0f}" if brightness is not None else "—"
                ),
            }
        )

    st.subheader("Camera-Trap Vision QA")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render():
    render_page_banner(t("page_ingestion"), t("inner_ingestion"))

    acoustic_tab, occupancy_tab = st.tabs(
        [t("section_acoustic"), t("section_occupancy")]
    )
    with acoustic_tab:
        with st.container(border=True):
            st.subheader(t("section_acoustic"))
            audio_uploads = st.file_uploader(
                t("upload_audio"),
                type=["wav", "mp3"],
                accept_multiple_files=True,
                key="ingestion_audio",
                help="Select one or more audio recordings.",
            )
            image_uploads = st.file_uploader(
                t("upload_images"),
                type=["jpg", "png"],
                accept_multiple_files=True,
                key="ingestion_images",
            )
            metadata_upload = st.file_uploader(
                t("upload_metadata"),
                type=["csv"],
                key="ingestion_metadata",
                help="Use filename, habitat, location, timestamp, temperature_c, and known_label columns.",
            )

            audio_assets = uploaded_assets(audio_uploads)
            image_assets = uploaded_assets(image_uploads)
            upload_signature = _upload_signature(
                audio_assets,
                image_assets,
                metadata_upload,
            )
            st.session_state.setdefault("ingestion_analyzed", False)
            st.session_state.setdefault("ingestion_analyzed_signature", "")
            st.session_state["ingestion_upload_signature"] = upload_signature
            if upload_signature != st.session_state["ingestion_analyzed_signature"]:
                st.session_state["ingestion_analyzed"] = False

            if audio_assets:
                st.caption(
                    f"{len(audio_assets)} recording(s) selected. Run acoustic "
                    "analysis to calculate signal features."
                )

            analysis_warnings = []
            if st.button(
                t("run_acoustic"),
                type="primary",
                width="stretch",
                key="run_acoustic_analysis",
            ):
                st.session_state["ingestion_analyzed"] = False
                active_audio = (
                    audio_assets
                    if audio_assets
                    else st.session_state.get("canopy_audio_assets", [])
                )
                if not active_audio:
                    st.session_state["ingestion_analyzed"] = False
                    st.warning("Upload at least one WAV or MP3 recording.")
                else:
                    metadata_df = (
                        None
                        if audio_assets
                        else st.session_state.get("canopy_metadata_df")
                    )
                    metadata_warning = None
                    if metadata_upload is not None:
                        metadata_df, metadata_warning = read_metadata_upload(
                            metadata_upload
                        )
                    if metadata_warning:
                        st.warning(metadata_warning)
                    try:
                        with st.spinner("Extracting features and classifying recordings..."):
                            warnings = run_acoustic_analysis(
                                active_audio,
                                (
                                    image_assets
                                    if image_assets
                                    else st.session_state.get(
                                        "canopy_image_assets", []
                                    )
                                ),
                                metadata_df,
                                source=(
                                    "Uploaded survey"
                                    if audio_assets
                                    else st.session_state.get(
                                        "canopy_data_source", "Uploaded survey"
                                    )
                                ),
                            )
                        st.session_state["ingestion_analyzed"] = True
                        st.session_state[
                            "ingestion_analyzed_signature"
                        ] = upload_signature
                        st.success(
                            f"Analysis complete for "
                            f"{len(st.session_state.canopy_records)} recordings."
                        )
                        analysis_warnings = warnings
                    except Exception as error:
                        logger.exception("Acoustic analysis failed")
                        st.error(f"Acoustic analysis could not be completed: {error}")

            _render_detection_summary()
            _render_image_quality_summary()
            for warning in analysis_warnings:
                st.warning(warning)

        records = st.session_state.get("canopy_records", [])
        if records:
            st.caption(
                f"Active survey: {st.session_state.get('canopy_data_source') or 'Current survey'}"
                f" | {len(records)} recordings"
                f" | {len(st.session_state.get('canopy_image_assets', []))} images"
            )
        else:
            st.info("No acoustic survey is loaded. Upload recordings or return to the overview.")

    with occupancy_tab:
        with st.container(border=True):
            st.subheader(t("section_occupancy"))
            occupancy_uploads = st.file_uploader(
                t("upload_occupancy"),
                type=["zip", "csv"],
                accept_multiple_files=True,
                key="ingestion_occupancy",
                help="Upload a ZIP archive or the six occupancy model CSV tables.",
            )
            if st.button(
                t("run_occupancy"),
                type="primary",
                width="stretch",
                key="run_occupancy_model",
            ):
                try:
                    with st.spinner("Estimating occupancy and optimizing field sites..."):
                        if occupancy_uploads:
                            result, warnings = run_occupancy_uploads(
                                occupancy_uploads
                            )
                            source = "Uploaded survey package"
                        elif GHOST_DATA_DIR.is_dir():
                            result = ensure_occupancy_analysis()
                            warnings = []
                            source = "Local survey dataset"
                        else:
                            result, warnings = None, []

                    if result is None:
                        st.warning(
                            "Upload occupancy CSV tables or add a local occupancy dataset."
                        )
                    else:
                        st.session_state["ghost_results"] = result
                        st.session_state["ghost_data_source"] = source
                        st.session_state.canopy_chat_history = []
                        st.session_state["last_synced_at"] = pd.Timestamp.now(
                            tz="UTC"
                        ).to_pydatetime()
                        st.success("Occupancy model completed.")
                        for warning in warnings:
                            st.warning(warning)
                        for warning in result.get("optimizer_stats", {}).get(
                            "data_warnings", []
                        ):
                            st.warning(warning)
                except Exception as error:
                    logger.exception("Occupancy model failed")
                    st.error(f"Occupancy model could not be completed: {error}")

        result = st.session_state.get("ghost_results")
        if result:
            optimizer = result.get("optimizer_stats", {})
            validation = result.get("cal_validation_metrics", {})
            st.caption(
                f"Active occupancy dataset: "
                f"{st.session_state.get('ghost_data_source') or 'Current survey'}"
                f" | {len(result.get('occupancy_df', pd.DataFrame())):,} site-species-wave rows"
                f" | CAL ROC-AUC: "
                f"{validation.get('roc_auc') if validation.get('roc_auc') is not None else 'N/A'}"
                f" | Optimizer budget: {optimizer.get('total_cost', 0)}/"
                f"{optimizer.get('resource_budget', 30)} units"
            )
        else:
            if GHOST_DATA_DIR.is_dir():
                st.info(
                    "Local occupancy data is available. Run the model to calculate "
                    "occupancy and field-site priorities."
                )
            else:
                st.info("No occupancy survey is loaded.")


render()
