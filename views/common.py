import hashlib
import io
import logging
import os
import random
import tempfile
import zipfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st


logger = logging.getLogger(__name__)
PROJECT_DIR = Path(__file__).resolve().parents[1]
SAMPLE_DATA_DIR = PROJECT_DIR / "sample_data"
GHOST_DATA_DIR = PROJECT_DIR / "ghost_data"
GHOST_CSV_NAMES = {
    "detector_outputs.csv",
    "habitat_by_wave.csv",
    "reference_occupancy.csv",
    "sites.csv",
    "species.csv",
    "surveys.csv",
}
LIVE_COLUMNS = [
    "filename",
    "sensor_node",
    "habitat",
    "timestamp",
    "triage_category",
    "predicted_species",
    "known_label",
    "signal_clarity",
    "dominant_freq_hz",
    "is_simulated",
]


@st.cache_data(max_entries=2, show_spinner=False)
def _cached_sample_manifest(data_dir, fingerprint):
    import pandas as pd

    directory = Path(data_dir)
    paths = sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.casefold() in {".wav", ".mp3"}
    )
    metadata_path = directory / "metadata.csv"
    metadata = None
    if metadata_path.is_file():
        metadata = pd.read_csv(metadata_path)
        metadata.columns = [
            str(column).strip().casefold() for column in metadata.columns
        ]
    assets = [{"name": path.name, "path": str(path)} for path in paths]
    return assets, metadata


@st.cache_data(max_entries=64, show_spinner=False)
def _cached_extract_audio_features(audio_data, suffix):
    from audio_engine import extract_audio_features

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix or ".wav", delete=False) as file:
            file.write(audio_data)
            temporary_path = file.name
        return extract_audio_features(temporary_path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.remove(temporary_path)
            except OSError as error:
                logger.warning("Could not remove cached audio input: %s", error)


@st.cache_data(max_entries=256, show_spinner=False)
def _cached_image_quality(image_data):
    from audio_engine import check_image_quality

    return check_image_quality(io.BytesIO(image_data))


@st.cache_data(max_entries=4, show_spinner=False)
def _cached_spectrogram_fig(audio_data, suffix):
    from audio_engine import generate_spectrogram_fig

    asset = {"name": f"cached-input{suffix or '.wav'}", "data": audio_data}
    with local_asset_path(asset) as path:
        return generate_spectrogram_fig(path)


@st.cache_data(max_entries=8, show_spinner=False)
def _cached_analyze_dataset(records):
    from ml_engine import analyze_dataset

    return analyze_dataset(records)


@st.cache_data(max_entries=2, show_spinner=False)
def _cached_ghost_analysis(_data_dir, fingerprint):
    from ghost_engine import run_ghost_analysis

    del fingerprint
    return run_ghost_analysis(_data_dir)


def _directory_fingerprint(directory):
    root = Path(directory)
    if not root.is_dir():
        return ()
    return tuple(
        sorted(
            (
                str(path.relative_to(root)),
                path.stat().st_size,
                hashlib.sha256(path.read_bytes()).hexdigest(),
            )
            for path in root.rglob("*.csv")
            if path.is_file()
        )
    )


def _sample_fingerprint():
    return _directory_fingerprint(SAMPLE_DATA_DIR)


def _metadata_value(value, default=""):
    import pandas as pd

    if value is None:
        return default
    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass
    if isinstance(value, str):
        return value.strip() or default
    return value


def _metadata_by_filename(metadata_df):
    if metadata_df is None or metadata_df.empty:
        return {}
    normalized = metadata_df.copy()
    normalized.columns = [
        str(column).strip().casefold() for column in normalized.columns
    ]
    if "filename" not in normalized:
        return {}
    result = {}
    for row in normalized.to_dict(orient="records"):
        filename = _metadata_value(row.get("filename"))
        if filename:
            result.setdefault(Path(str(filename)).name.casefold(), row)
    return result


def _triage_from_label(label):
    value = str(label or "").strip().casefold()
    if value in {"noise", "wind", "rain", "wind/rain", "environmental noise"}:
        return "Environmental Noise"
    if value:
        return "Known Species"
    return "Ambiguous / Low-Confidence"


def _metadata_live_frame(audio_assets, metadata_df):
    import pandas as pd

    metadata = _metadata_by_filename(metadata_df)
    rows = []
    for index, asset in enumerate(audio_assets):
        row = metadata.get(Path(asset["name"]).name.casefold(), {})
        known_label = _metadata_value(row.get("known_label"))
        location = _metadata_value(row.get("location"))
        rows.append(
            {
                "filename": asset["name"],
                "sensor_node": location or f"NODE-{index + 1:03d}",
                "habitat": _metadata_value(row.get("habitat"), "Unspecified"),
                "timestamp": _metadata_value(row.get("timestamp")),
                "triage_category": _triage_from_label(known_label),
                "predicted_species": known_label or "Unclassified",
                "known_label": known_label,
                "signal_clarity": float("nan"),
                "dominant_freq_hz": float("nan"),
                "is_simulated": False,
            }
        )
    return pd.DataFrame(rows, columns=LIVE_COLUMNS)


def _merge_live_frame(incoming, replace_survey=False):
    import pandas as pd

    if incoming is None or incoming.empty:
        return
    current = st.session_state.get("live_df")
    if current is None or current.empty:
        merged = incoming.copy()
    else:
        if replace_survey:
            retained = current[current["is_simulated"]]
        else:
            filenames = set(incoming.loc[~incoming["is_simulated"], "filename"])
            retained = current[
                current["is_simulated"] | ~current["filename"].isin(filenames)
            ]
        merged = pd.concat([retained, incoming], ignore_index=True)
    merged = merged.reindex(columns=LIVE_COLUMNS)
    merged["timestamp"] = pd.to_datetime(merged["timestamp"], errors="coerce", utc=True)
    merged = merged.sort_values("timestamp", na_position="first").tail(500)
    st.session_state["live_df"] = merged.reset_index(drop=True)


def initialize_session():
    if st.session_state.get("initial_data_loaded"):
        return
    import pandas as pd

    defaults = {
        "canopy_analysis": None,
        "canopy_records": [],
        "canopy_audio_assets": [],
        "canopy_image_assets": [],
        "canopy_metadata_df": None,
        "canopy_data_source": "",
        "canopy_chat_history": [],
        "canopy_field_brief": "",
        "ghost_results": None,
        "ghost_data_source": "",
        "last_synced_at": None,
        "initialization_warnings": [],
        "live_df": pd.DataFrame(columns=LIVE_COLUMNS),
        "live_upload_signature": "",
        "initial_data_loaded": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
    warnings = []
    if SAMPLE_DATA_DIR.is_dir():
        try:
            assets, metadata_df = _cached_sample_manifest(
                str(SAMPLE_DATA_DIR),
                _sample_fingerprint(),
            )
            st.session_state.canopy_audio_assets = assets
            st.session_state.canopy_metadata_df = metadata_df
            st.session_state.canopy_data_source = "Sample survey"
            st.session_state["live_df"] = _metadata_live_frame(
                assets,
                metadata_df,
            )
            if not assets:
                warnings.append("No sample audio recordings were found.")
        except Exception as error:
            logger.exception("Could not initialize sample survey metadata")
            warnings.append(f"Sample survey metadata could not be loaded: {error}")

    st.session_state["initialization_warnings"] = warnings
    st.session_state["last_synced_at"] = datetime.now(timezone.utc)
    st.session_state["initial_data_loaded"] = True


def display_metadata(value, default="Not provided"):
    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    try:
        import pandas as pd

        if pd.isna(value):
            return default
    except (ImportError, TypeError, ValueError):
        pass
    return str(value)


@contextmanager
def local_asset_path(asset):
    if asset.get("path"):
        yield asset["path"]
        return

    suffix = Path(asset.get("name", "audio.wav")).suffix or ".wav"
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as file:
            file.write(asset.get("data", b""))
            temporary_path = file.name
        yield temporary_path
    finally:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.remove(temporary_path)
            except OSError as error:
                logger.warning("Could not remove temporary media file: %s", error)


def asset_bytes(asset):
    if "data" in asset:
        return asset["data"]
    return Path(asset["path"]).read_bytes()


def uploaded_assets(uploaded_files):
    return [
        {"name": item.name, "data": item.getvalue()}
        for item in (uploaded_files or [])
    ]


def read_metadata_upload(metadata_file):
    import pandas as pd

    if metadata_file is None:
        return None, None
    try:
        metadata_df = pd.read_csv(io.BytesIO(metadata_file.getvalue()))
    except Exception as error:
        return None, f"Could not read metadata CSV: {error}. Defaults will be used."
    metadata_df.columns = [
        str(column).strip().casefold() for column in metadata_df.columns
    ]
    if "filename" not in metadata_df.columns:
        return None, "Metadata CSV has no 'filename' column; defaults will be used."
    return metadata_df, None


def preview_uploaded_survey(audio_uploads=None, image_uploads=None, metadata_upload=None):
    warnings = []
    uploaded_audio = uploaded_assets(audio_uploads)
    uploaded_images = uploaded_assets(image_uploads)
    if uploaded_images:
        st.session_state.canopy_image_assets = uploaded_images
    if not uploaded_audio and metadata_upload is None:
        return warnings
    metadata_df = (
        None
        if uploaded_audio
        else st.session_state.get("canopy_metadata_df")
    )

    if metadata_upload is not None:
        metadata_df, warning = read_metadata_upload(metadata_upload)
        if warning:
            warnings.append(warning)
    if uploaded_audio:
        assets = uploaded_audio
    else:
        assets = st.session_state.get("canopy_audio_assets", [])
    if not assets:
        return warnings
    if uploaded_images:
        images = uploaded_images
    else:
        images = st.session_state.get("canopy_image_assets", [])

    digest = hashlib.sha256()
    for asset in assets:
        digest.update(asset["name"].encode("utf-8"))
        digest.update(asset_bytes(asset))
    if metadata_df is not None:
        digest.update(
            metadata_df.to_csv(index=False).encode("utf-8", errors="replace")
        )
    if digest.hexdigest() == st.session_state.get("live_upload_signature"):
        return warnings

    st.session_state.canopy_audio_assets = assets
    st.session_state.canopy_image_assets = images
    st.session_state.canopy_metadata_df = metadata_df
    st.session_state.canopy_records = []
    st.session_state.canopy_analysis = None
    st.session_state.canopy_data_source = "Uploaded survey"
    st.session_state["live_upload_signature"] = digest.hexdigest()
    _merge_live_frame(
        _metadata_live_frame(assets, metadata_df),
        replace_survey=bool(uploaded_audio),
    )
    st.session_state["last_synced_at"] = datetime.now(timezone.utc)
    st.session_state.canopy_chat_history = []
    return warnings


def build_records(audio_assets, metadata_df=None):
    metadata_by_name = _metadata_by_filename(metadata_df)
    records = []
    warnings = []
    for asset in audio_assets:
        filename = asset["name"]
        metadata = metadata_by_name.get(Path(filename).name.casefold(), {})
        features = _cached_extract_audio_features(
            asset_bytes(asset),
            Path(filename).suffix,
        )
        if features["duration"] <= 0:
            warnings.append(
                f"Audio features could not be extracted for {filename}; "
                "the recording is retained with fallback features."
            )
        records.append(
            {
                "filename": filename,
                "features": features["features"],
                "signal_clarity": features["signal_clarity"],
                "is_likely_noise": features["is_likely_noise"],
                "known_label": _metadata_value(metadata.get("known_label")),
                "habitat": _metadata_value(metadata.get("habitat")),
                "location": _metadata_value(metadata.get("location")),
                "timestamp": _metadata_value(metadata.get("timestamp")),
                "temperature_c": _metadata_value(
                    metadata.get("temperature_c"), None
                ),
                "duration": features["duration"],
                "dominant_freq_hz": features["dominant_freq_hz"],
            }
        )
    return records, warnings


def _records_live_frame(records, analysis):
    import pandas as pd

    results = analysis.get("results_df", pd.DataFrame())
    rows = []
    for index, record in enumerate(records):
        result = results.iloc[index] if index < len(results) else {}
        rows.append(
            {
                "filename": record.get("filename", ""),
                "sensor_node": record.get("location") or f"NODE-{index + 1:03d}",
                "habitat": record.get("habitat") or "Unspecified",
                "timestamp": record.get("timestamp"),
                "triage_category": result.get(
                    "triage_category", "Ambiguous / Low-Confidence"
                ),
                "predicted_species": result.get("predicted_species") or "Unclassified",
                "known_label": record.get("known_label", ""),
                "signal_clarity": record.get("signal_clarity"),
                "dominant_freq_hz": record.get("dominant_freq_hz"),
                "is_simulated": False,
            }
        )
    return pd.DataFrame(rows, columns=LIVE_COLUMNS)


def run_acoustic_analysis(audio_assets, image_assets, metadata_df=None, source=""):
    records, warnings = build_records(audio_assets, metadata_df)
    analysis = _cached_analyze_dataset(records)
    st.session_state.canopy_audio_assets = audio_assets
    st.session_state.canopy_image_assets = image_assets
    st.session_state.canopy_metadata_df = metadata_df
    st.session_state.canopy_records = records
    st.session_state.canopy_analysis = analysis
    st.session_state.canopy_data_source = source
    st.session_state.canopy_chat_history = []
    st.session_state.canopy_field_brief = ""
    _merge_live_frame(_records_live_frame(records, analysis))
    st.session_state["last_synced_at"] = datetime.now(timezone.utc)
    digest = hashlib.sha256()
    for asset in audio_assets:
        digest.update(asset["name"].encode("utf-8"))
        digest.update(asset_bytes(asset))
    if metadata_df is not None:
        digest.update(metadata_df.to_csv(index=False).encode("utf-8", errors="replace"))
    st.session_state["live_upload_signature"] = digest.hexdigest()
    return warnings


def load_sample_survey(analyze=False):
    if not SAMPLE_DATA_DIR.is_dir():
        raise FileNotFoundError(f"Sample survey directory not found: {SAMPLE_DATA_DIR}")
    assets, metadata_df = _cached_sample_manifest(
        str(SAMPLE_DATA_DIR),
        _sample_fingerprint(),
    )
    st.session_state.canopy_audio_assets = assets
    st.session_state.canopy_metadata_df = metadata_df
    st.session_state.canopy_data_source = "Sample survey"
    _merge_live_frame(
        _metadata_live_frame(assets, metadata_df),
        replace_survey=True,
    )
    if analyze:
        return run_acoustic_analysis(
            assets,
            st.session_state.get("canopy_image_assets", []),
            metadata_df,
            source="Sample survey",
        )
    st.session_state["last_synced_at"] = datetime.now(timezone.utc)
    return []


def ensure_acoustic_analysis():
    if st.session_state.get("canopy_analysis") is not None:
        return []
    assets = st.session_state.get("canopy_audio_assets", [])
    if not assets:
        return []
    return run_acoustic_analysis(
        assets,
        st.session_state.get("canopy_image_assets", []),
        st.session_state.get("canopy_metadata_df"),
        source=st.session_state.get("canopy_data_source", ""),
    )


def _load_local_occupancy():
    if not GHOST_DATA_DIR.is_dir():
        return None
    result = _cached_ghost_analysis(
        str(GHOST_DATA_DIR),
        _directory_fingerprint(GHOST_DATA_DIR),
    )
    st.session_state["ghost_results"] = result
    st.session_state["ghost_data_source"] = "Local survey dataset"
    return result


def ensure_occupancy_analysis():
    result = st.session_state.get("ghost_results")
    if result is not None:
        return result
    return _load_local_occupancy()


def save_occupancy_uploads(uploaded_files, output_dir):
    expected = {name.casefold() for name in GHOST_CSV_NAMES}
    saved = set()
    warnings = []

    def save_table(name, content):
        if len(content) > 100 * 1024 * 1024:
            warnings.append(f"{name} exceeds the 100 MB upload limit and was skipped.")
            return
        if name in saved:
            warnings.append(f"Duplicate {name} upload ignored.")
            return
        (Path(output_dir) / name).write_bytes(content)
        saved.add(name)

    for item in uploaded_files or []:
        filename = Path(item.name).name.casefold()
        if filename.endswith(".csv"):
            if filename in expected:
                save_table(filename, item.getvalue())
            else:
                warnings.append(f"Ignored unrecognized CSV {item.name!r}.")
            continue
        if not filename.endswith(".zip"):
            warnings.append(f"Ignored unsupported occupancy file {filename!r}.")
            continue
        try:
            with zipfile.ZipFile(io.BytesIO(item.getvalue())) as archive:
                for member in archive.infolist():
                    member_name = member.filename.replace("\\", "/").rsplit("/", 1)[-1]
                    canonical_name = member_name.casefold()
                    if member.is_dir() or canonical_name not in expected:
                        continue
                    if member.file_size > 100 * 1024 * 1024:
                        warnings.append(
                            f"{member_name} exceeds the 100 MB upload limit and was skipped."
                        )
                        continue
                    with archive.open(member) as source:
                        save_table(
                            canonical_name,
                            source.read(100 * 1024 * 1024 + 1),
                        )
        except (OSError, RuntimeError, zipfile.BadZipFile) as error:
            warnings.append(f"Could not read {item.name!r}: {error}")
    return saved, warnings


def run_occupancy_uploads(uploaded_files):
    warnings = []
    with tempfile.TemporaryDirectory(prefix="canopy-occupancy-") as directory:
        saved, upload_warnings = save_occupancy_uploads(uploaded_files, directory)
        warnings.extend(upload_warnings)
        if not saved:
            return None, warnings
        missing = sorted(GHOST_CSV_NAMES - saved)
        if missing:
            warnings.append("Override is missing tables: " + ", ".join(missing))
        result = _cached_ghost_analysis(
            directory,
            _directory_fingerprint(directory),
        )
    return result, warnings


def _append_live_frame(frame):
    import pandas as pd

    current = st.session_state.get("live_df")
    if current is None:
        current = pd.DataFrame(columns=LIVE_COLUMNS)
    combined = pd.concat([current, frame], ignore_index=True)
    combined["timestamp"] = pd.to_datetime(
        combined["timestamp"],
        errors="coerce",
        utc=True,
    )
    combined = combined.drop_duplicates(
        subset=["filename", "timestamp"],
        keep="last",
    )
    st.session_state["live_df"] = combined.sort_values(
        "timestamp",
        na_position="first",
    ).tail(500).reset_index(drop=True)
    st.session_state["last_synced_at"] = datetime.now(timezone.utc)


def simulate_incoming_batch(count=3):
    habitats = ["Montane forest", "Riparian corridor", "Shola grassland", "Forest edge"]
    nodes = [f"SENSOR-{number:03d}" for number in range(1, 13)]
    species = ["Canopy bird", "Understory bird", "Small mammal", "Amphibian"]
    categories = [
        "Known Species",
        "Novel Biological Candidate",
        "Ambiguous / Low-Confidence",
        "Environmental Noise",
    ]
    rows = []
    now = datetime.now(timezone.utc)
    for index in range(count):
        category = random.choices(categories, weights=(0.46, 0.2, 0.2, 0.14))[0]
        if category == "Known Species":
            species_name = random.choice(species)
            clarity = random.uniform(0.62, 0.98)
            frequency = random.uniform(250, 6500)
        elif category == "Novel Biological Candidate":
            species_name = "Unclassified candidate"
            clarity = random.uniform(0.48, 0.88)
            frequency = random.uniform(350, 8500)
        elif category == "Environmental Noise":
            species_name = "Environmental noise"
            clarity = random.uniform(0.05, 0.42)
            frequency = random.uniform(40, 11000)
        else:
            species_name = "Unresolved signal"
            clarity = random.uniform(0.2, 0.62)
            frequency = random.uniform(100, 9000)
        timestamp = now - timedelta(seconds=random.randint(0, 45))
        rows.append(
            {
                "filename": (
                    f"telemetry-{timestamp.strftime('%Y%m%dT%H%M%S%f')}-{index}.wav"
                ),
                "sensor_node": random.choice(nodes),
                "habitat": random.choice(habitats),
                "timestamp": timestamp,
                "triage_category": category,
                "predicted_species": species_name,
                "known_label": species_name if category == "Known Species" else "",
                "signal_clarity": round(clarity, 3),
                "dominant_freq_hz": round(frequency, 1),
                "is_simulated": True,
            }
        )
    import pandas as pd

    _append_live_frame(pd.DataFrame(rows, columns=LIVE_COLUMNS))


def refresh_telemetry():
    warnings = []
    if st.session_state.get("canopy_analysis") is None:
        warnings.extend(ensure_acoustic_analysis())
    if st.session_state.get("ghost_results") is not None:
        _load_local_occupancy()
    st.session_state["last_synced_at"] = datetime.now(timezone.utc)
    return warnings


def ghost_qa_context(ghost_results):
    import pandas as pd

    region_summary = ghost_results.get("region_summary_df", pd.DataFrame())
    trends = ghost_results.get("trends_df", pd.DataFrame())
    selected_sites = ghost_results.get("selected_sites_df", pd.DataFrame())
    metrics = ghost_results.get("cal_validation_metrics", {})
    optimizer = ghost_results.get("optimizer_stats", {})

    def top_regions(column):
        if region_summary.empty or column not in region_summary:
            return []
        ranked = region_summary[region_summary[column].fillna(0).gt(0)].sort_values(
            [column, "mean_investigation_priority"],
            ascending=[False, False],
        )
        return [
            {"region": row["region"], "count": int(row[column])}
            for _, row in ranked.head(3).iterrows()
        ]

    counts = (
        trends["trend_classification"].value_counts().to_dict()
        if not trends.empty and "trend_classification" in trends
        else {}
    )
    columns = [
        column
        for column in (
            "site_id",
            "region",
            "audit_cost",
            "investigation_priority",
            "site_split",
        )
        if column in selected_sites
    ]
    selected = (
        selected_sites[columns].to_dict(orient="records") if columns else []
    )
    return {
        "cal_validation_metrics": metrics,
        "trend_counts": {
            "Genuine Local Loss": int(counts.get("Genuine Local Loss", 0)),
            "Sampling-biased persistence": int(
                counts.get("Ghost Population (Sampling Bias)", 0)
            ),
            "Apparent Increase (Effort Bias)": int(
                counts.get("Apparent Increase (Effort Bias)", 0)
            ),
            "Stable": int(counts.get("Stable", 0)),
        },
        "top_genuine_loss_regions": top_regions("genuine_local_loss_pairs"),
        "top_sampling_bias_regions": top_regions("ghost_population_pairs"),
        "optimizer": {
            "total_cost": optimizer.get("total_cost", 0),
            "resource_budget": optimizer.get("resource_budget", 30),
            "sites_per_region": optimizer.get("sites_per_region", {}),
            "optimal": optimizer.get("optimal", False),
            "constraints_satisfied": optimizer.get(
                "constraints_satisfied", False
            ),
        },
        "selected_sites": selected,
    }


def analysis_context():
    import pandas as pd

    analysis = st.session_state.get("canopy_analysis")
    records = st.session_state.get("canopy_records", [])
    notes = []
    if analysis is not None:
        for note in analysis["results_df"].get(
            "ecological_note", pd.Series(dtype=object)
        ).tolist():
            if isinstance(note, str) and note.strip():
                notes.extend(part.strip() for part in note.split(";") if part.strip())

    live_df = st.session_state.get("live_df", pd.DataFrame())
    context = {
        "metrics": analysis.get("metrics", {}) if analysis else {},
        "top_unknown_clusters": (
            analysis.get("cluster_summary", [])[:5] if analysis else []
        ),
        "ecological_notes": list(dict.fromkeys(notes))[:12],
        "sample_filenames": [record.get("filename", "") for record in records[:12]],
        "live_detection_count": len(live_df),
        "live_category_counts": (
            live_df["triage_category"].value_counts().to_dict()
            if not live_df.empty
            else {}
        ),
        "recent_sensor_nodes": (
            live_df["sensor_node"].dropna().astype(str).unique().tolist()[-12:]
            if not live_df.empty
            else []
        ),
    }
    ghost_results = st.session_state.get("ghost_results")
    if ghost_results is not None:
        ghost_context = ghost_qa_context(ghost_results)
        context["occupancy_and_bias"] = ghost_context
        metrics = ghost_context["cal_validation_metrics"]
        optimizer = ghost_context["optimizer"]
        loss_regions = ", ".join(
            f"{item['region']} ({item['count']})"
            for item in ghost_context["top_genuine_loss_regions"]
        ) or "none reported"
        bias_regions = ", ".join(
            f"{item['region']} ({item['count']})"
            for item in ghost_context["top_sampling_bias_regions"]
        ) or "none reported"
        site_ids = ", ".join(
            str(site.get("site_id", ""))
            for site in ghost_context["selected_sites"]
        )
        context["ecological_notes"].insert(
            0,
            "Occupancy analysis: CAL ROC-AUC="
            f"{metrics.get('roc_auc')}; Brier score={metrics.get('brier_score')}; "
            f"genuine-loss regions={loss_regions}; sampling-bias regions={bias_regions}; "
            f"optimizer cost={optimizer.get('total_cost')}/"
            f"{optimizer.get('resource_budget')}; selected site IDs={site_ids}.",
        )
    return context


