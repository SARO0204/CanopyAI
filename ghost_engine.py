import logging
import re
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st


logger = logging.getLogger(__name__)

_CSV_NAMES = (
    "detector_outputs.csv",
    "habitat_by_wave.csv",
    "reference_occupancy.csv",
    "sites.csv",
    "species.csv",
    "surveys.csv",
)
_EXPECTED_COLUMNS = {
    "detector_outputs.csv": [
        "survey_id",
        "species_id",
        "reported_detection",
        "model_score",
        "event_count",
    ],
    "habitat_by_wave.csv": [
        "site_id",
        "wave",
        "canopy_fraction",
        "fragmentation",
        "disturbance_index",
        "water_availability",
    ],
    "reference_occupancy.csv": ["site_id", "species_id", "wave", "occupied"],
    "sites.csv": [
        "site_id",
        "region",
        "elevation_m",
        "initial_canopy",
        "initial_isolation",
        "audit_cost",
    ],
    "species.csv": [
        "species_id",
        "guild",
        "audio_suitability",
        "camera_suitability",
        "conservation_weight",
    ],
    "surveys.csv": [
        "survey_id",
        "site_id",
        "wave",
        "replicate",
        "modality",
        "scheduled_minutes",
        "active_minutes",
        "noise_index",
        "obstruction_index",
        "rain_index",
        "firmware",
        "time_of_day",
    ],
}
_HABITAT_FEATURES = [
    "canopy_fraction",
    "fragmentation",
    "disturbance_index",
    "water_availability",
]
_MODEL_NUMERIC_FEATURES = [
    "elevation_m",
    "initial_canopy",
    "initial_isolation",
    "audit_cost",
    *_HABITAT_FEATURES,
    "wave_index",
    "survey_count",
    "scheduled_minutes",
    "active_minutes",
    "effort_ratio",
    "survey_coverage",
    "survey_quality",
    "mean_noise_index",
    "mean_obstruction_index",
    "mean_rain_index",
    "audio_survey_fraction",
    "camera_survey_fraction",
    "dawn_survey_fraction",
    "night_survey_fraction",
    "new_firmware_fraction",
    "detector_survey_count",
    "detector_coverage",
    "raw_detection_rate",
    "mean_detector_confidence",
    "detected_event_count",
    "audio_suitability",
    "camera_suitability",
    "conservation_weight",
]
_EMPTY_OCCUPANCY_COLUMNS = [
    "site_id",
    "region",
    "species_id",
    "wave",
    "site_split",
    "raw_detection_rate",
    "survey_count",
    "survey_effort_minutes",
    "mean_detector_confidence",
    "detector_coverage",
    "survey_coverage",
    "survey_quality",
    "reference_occupied",
    "pred_occupancy",
    "pred_uncertainty",
    "investigation_priority",
]
_EMPTY_TREND_COLUMNS = [
    "site_id",
    "region",
    "species_id",
    "early_wave",
    "late_wave",
    "raw_trend",
    "corrected_trend",
    "quality_trend",
    "effort_trend",
    "investigation_priority",
    "trend_classification",
]


def _is_missing(value):
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _normalize_site_id(value):
    if _is_missing(value):
        return ""
    compact = re.sub(r"\s+", "", str(value)).upper()
    match = re.fullmatch(r"SITE-0*(\d+)", compact)
    if match:
        return f"SITE-{int(match.group(1)):03d}"
    return compact


def _normalize_species_id(value):
    if _is_missing(value):
        return ""
    compact = re.sub(r"\s+", "", str(value)).upper()
    match = re.fullmatch(r"SP0*(\d+)", compact)
    if match:
        return f"SP{int(match.group(1)):02d}"
    return compact


def _normalize_wave(value):
    if _is_missing(value):
        return ""
    compact = re.sub(r"\s+", "", str(value)).upper()
    match = re.fullmatch(r"W0*(\d+)", compact)
    if match:
        return f"W{int(match.group(1))}"
    return ""


def _parse_survey_id(value):
    if _is_missing(value):
        return "", "", ""
    compact = re.sub(r"\s+", "", str(value)).upper()
    match = re.search(r"(SITE-0*\d+)-W0*(\d+)-V0*(\d+)", compact)
    if not match:
        return "", "", ""
    site_id = _normalize_site_id(match.group(1))
    wave = _normalize_wave(f"W{match.group(2)}")
    survey_key = f"{site_id}-{wave}-V{int(match.group(3)):02d}"
    return survey_key, site_id, wave


def _numeric(series, lower=None, upper=None):
    values = pd.to_numeric(series, errors="coerce")
    if lower is not None or upper is not None:
        values = values.clip(lower=lower, upper=upper)
    return values.replace([np.inf, -np.inf], np.nan)


def _mode(series):
    values = series.dropna().astype(str).str.strip()
    values = values[values.ne("")]
    if values.empty:
        return ""
    modes = values.mode()
    return modes.iloc[0] if not modes.empty else values.iloc[0]


def _resolve_data_dir(data_dir):
    requested = Path(data_dir)
    if not requested.is_absolute():
        if not requested.exists():
            requested = Path(__file__).resolve().parent / requested
    if not requested.is_dir():
        return requested

    direct_matches = sum((requested / filename).is_file() for filename in _CSV_NAMES)
    candidates = []
    for child in requested.iterdir():
        if child.is_dir():
            matching = sum((child / filename).is_file() for filename in _CSV_NAMES)
            if matching:
                candidates.append((matching, child))
    if candidates:
        matching, child = max(candidates, key=lambda item: item[0])
        if matching > direct_matches:
            return child
    return requested


def _load_tables(data_dir):
    data_dir = _resolve_data_dir(data_dir)
    tables = {}
    warnings = []
    for filename in _CSV_NAMES:
        path = data_dir / filename
        try:
            frame = pd.read_csv(path, low_memory=False)
        except FileNotFoundError:
            warnings.append(f"Missing {filename}; default empty data was used.")
            frame = pd.DataFrame()
        except Exception as error:
            logger.warning("Could not read %s: %s", path, error)
            warnings.append(
                f"Could not read {filename} ({type(error).__name__}); "
                "default empty data was used."
            )
            frame = pd.DataFrame()

        frame.columns = [str(column).strip().casefold() for column in frame.columns]
        for column in _EXPECTED_COLUMNS[filename]:
            if column not in frame.columns:
                frame[column] = np.nan
                if not frame.empty:
                    warnings.append(f"{filename} is missing the {column!r} column.")
        tables[filename] = frame
    return data_dir, tables, warnings


def _clean_sites(frame, surveys, habitat, reference):
    sites = frame.copy()
    sites["site_id"] = sites["site_id"].map(_normalize_site_id)
    sites = sites[sites["site_id"].ne("")].drop_duplicates("site_id", keep="first")

    if sites.empty:
        inferred_ids = set()
        for source in (surveys, habitat, reference):
            if "site_id" in source:
                inferred_ids.update(value for value in source["site_id"] if value)
        sites = pd.DataFrame({"site_id": sorted(inferred_ids)})

    if "region" not in sites:
        sites["region"] = "UNKNOWN"
    sites["region"] = (
        sites["region"].fillna("UNKNOWN").astype(str).str.strip().str.upper()
    )
    sites.loc[sites["region"].eq(""), "region"] = "UNKNOWN"

    for column in ("elevation_m", "initial_canopy", "initial_isolation", "audit_cost"):
        if column not in sites:
            sites[column] = np.nan
        sites[column] = _numeric(sites[column])

    split_column = next(
        (
            column
            for column in ("site_split", "split", "site_type", "type")
            if column in sites.columns
        ),
        None,
    )
    if split_column:
        split_values = sites[split_column].fillna("").astype(str).str.strip().str.upper()
        cal_ids = set(
            sites.loc[
                split_values.isin({"CAL", "CALIBRATION", "TRAIN", "TRAINING"}),
                "site_id",
            ]
        )
        explicit_blind = set(
            sites.loc[
                split_values.isin({"BLIND", "TEST", "HOLDOUT"}),
                "site_id",
            ]
        )
    else:
        cal_ids = set()
        explicit_blind = set()

    if not cal_ids:
        # This dataset has no split column; reference-bearing sites are the CAL cohort.
        cal_ids = set(reference["site_id"].dropna().astype(str))
    cal_ids -= explicit_blind
    sites["site_split"] = sites["site_id"].map(
        lambda site_id: "CAL" if site_id in cal_ids else "BLIND"
    )
    return sites, cal_ids, split_column


def _clean_species(frame, detector, reference):
    species = frame.copy()
    species["species_id"] = species["species_id"].map(_normalize_species_id)
    species = species[species["species_id"].ne("")].drop_duplicates(
        "species_id", keep="first"
    )

    observed_ids = set(species["species_id"])
    observed_ids.update(value for value in detector["species_id"] if value)
    observed_ids.update(value for value in reference["species_id"] if value)
    if not species.empty:
        missing_ids = observed_ids - set(species["species_id"])
        if missing_ids:
            species = pd.concat(
                [
                    species,
                    pd.DataFrame(
                        {
                            "species_id": sorted(missing_ids),
                            "guild": "unknown",
                            "audio_suitability": 0.5,
                            "camera_suitability": 0.5,
                            "conservation_weight": 1.0,
                        }
                    ),
                ],
                ignore_index=True,
            )
    else:
        species = pd.DataFrame({"species_id": sorted(observed_ids)})

    if species.empty:
        for column, default in (
            ("guild", "unknown"),
            ("audio_suitability", 0.5),
            ("camera_suitability", 0.5),
            ("conservation_weight", 1.0),
        ):
            if column not in species:
                species[column] = default
    else:
        if "guild" not in species:
            species["guild"] = "unknown"
        for column, default in (
            ("audio_suitability", 0.5),
            ("camera_suitability", 0.5),
            ("conservation_weight", 1.0),
        ):
            if column not in species:
                species[column] = default
        species["guild"] = (
            species["guild"].fillna("unknown").astype(str).str.strip().str.lower()
        )
        species.loc[species["guild"].eq(""), "guild"] = "unknown"
        for column, default in (
            ("audio_suitability", 0.5),
            ("camera_suitability", 0.5),
            ("conservation_weight", 1.0),
        ):
            species[column] = _numeric(species[column], lower=0, upper=1)
            species[column] = species[column].fillna(default)
    return species


def _clean_surveys(frame):
    surveys = frame.copy()
    parsed = surveys["survey_id"].map(_parse_survey_id)
    surveys["survey_key"] = parsed.map(lambda values: values[0])
    parsed_sites = parsed.map(lambda values: values[1])
    parsed_waves = parsed.map(lambda values: values[2])

    raw_sites = surveys["site_id"].map(_normalize_site_id)
    raw_waves = surveys["wave"].map(_normalize_wave)
    surveys["site_id"] = parsed_sites.where(parsed_sites.ne(""), raw_sites)
    surveys["wave"] = parsed_waves.where(parsed_waves.ne(""), raw_waves)

    def fallback_key(row, index):
        if row["survey_key"]:
            return row["survey_key"]
        replicate = pd.to_numeric(row.get("replicate"), errors="coerce")
        if row["site_id"] and row["wave"] and pd.notna(replicate):
            return f"{row['site_id']}-{row['wave']}-V{int(replicate):02d}"
        return f"ROW-{index:08d}"

    surveys["survey_key"] = [
        fallback_key(row, index)
        for index, row in surveys.iterrows()
    ]
    surveys = surveys[
        surveys["site_id"].ne("") & surveys["wave"].ne("")
    ].copy()

    numeric_columns = [
        "scheduled_minutes",
        "active_minutes",
        "noise_index",
        "obstruction_index",
        "rain_index",
    ]
    for column in numeric_columns:
        surveys[column] = _numeric(
            surveys[column],
            lower=0 if column.endswith("_minutes") else 0,
            upper=1 if column.endswith("_index") else None,
        )
    for column in ("modality", "firmware", "time_of_day"):
        surveys[column] = (
            surveys[column].fillna("").astype(str).str.strip().str.lower()
        )

    aggregation = {
        "site_id": "first",
        "wave": "first",
        "replicate": "median",
        "modality": _mode,
        "firmware": _mode,
        "time_of_day": _mode,
        **{column: "median" for column in numeric_columns},
    }
    return surveys.groupby("survey_key", as_index=False).agg(aggregation)


def _aggregate_surveys(surveys):
    if surveys.empty:
        return pd.DataFrame(
            columns=[
                "site_id",
                "wave",
                "survey_count",
                "scheduled_minutes",
                "active_minutes",
                "effort_ratio",
                "survey_coverage",
                "mean_noise_index",
                "mean_obstruction_index",
                "mean_rain_index",
                "survey_quality",
                "audio_survey_count",
                "camera_survey_count",
                "dawn_survey_fraction",
                "night_survey_fraction",
                "new_firmware_fraction",
            ]
        )

    surveys = surveys.copy()
    surveys["active_survey"] = surveys["active_minutes"].fillna(0).gt(0)
    surveys["is_audio"] = surveys["modality"].eq("audio")
    surveys["is_camera"] = surveys["modality"].eq("camera")
    surveys["is_dawn"] = surveys["time_of_day"].eq("dawn")
    surveys["is_night"] = surveys["time_of_day"].isin({"night", "dusk"})
    surveys["is_new_firmware"] = surveys["firmware"].str.contains(
        r"(?:F|V)\s*(?:[2-9]|\d{2,})", regex=True, na=False
    )
    grouped = surveys.groupby(["site_id", "wave"], as_index=False).agg(
        survey_count=("survey_key", "nunique"),
        scheduled_minutes=("scheduled_minutes", "sum"),
        active_minutes=("active_minutes", "sum"),
        active_survey_count=("active_survey", "sum"),
        mean_noise_index=("noise_index", "mean"),
        mean_obstruction_index=("obstruction_index", "mean"),
        mean_rain_index=("rain_index", "mean"),
        audio_survey_count=("is_audio", "sum"),
        camera_survey_count=("is_camera", "sum"),
        dawn_survey_count=("is_dawn", "sum"),
        night_survey_count=("is_night", "sum"),
        new_firmware_count=("is_new_firmware", "sum"),
    )
    grouped["effort_ratio"] = (
        grouped["active_minutes"] / grouped["scheduled_minutes"].replace(0, np.nan)
    ).clip(0, 1)
    grouped["survey_coverage"] = (
        grouped["active_survey_count"] / grouped["survey_count"].replace(0, np.nan)
    ).clip(0, 1)
    denominator = grouped["survey_count"].replace(0, np.nan)
    for target, source in (
        ("audio_survey_fraction", "audio_survey_count"),
        ("camera_survey_fraction", "camera_survey_count"),
        ("dawn_survey_fraction", "dawn_survey_count"),
        ("night_survey_fraction", "night_survey_count"),
        ("new_firmware_fraction", "new_firmware_count"),
    ):
        grouped[target] = (grouped[source] / denominator).clip(0, 1)

    grouped["survey_quality"] = (
        grouped["effort_ratio"].fillna(0)
        * grouped["survey_coverage"].fillna(0)
        * (1 - grouped["mean_noise_index"].fillna(1))
        * (1 - grouped["mean_obstruction_index"].fillna(1))
        * (1 - grouped["mean_rain_index"].fillna(1))
    ).clip(0, 1)
    return grouped


def _parse_detection(value):
    if _is_missing(value):
        return np.nan
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized in {"true", "yes", "y"}:
            return 1.0
        if normalized in {"false", "no", "n"}:
            return 0.0
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return np.nan
    if not np.isfinite(numeric):
        return np.nan
    return float(np.clip(numeric, 0, 1))


def _aggregate_detectors(frame):
    detectors = frame.copy()
    detectors["survey_key"] = detectors["survey_id"].map(
        lambda value: _parse_survey_id(value)[0]
    )
    detectors["species_id"] = detectors["species_id"].map(_normalize_species_id)
    detectors = detectors[
        detectors["survey_key"].ne("") & detectors["species_id"].ne("")
    ].copy()
    if detectors.empty:
        return pd.DataFrame(
            columns=[
                "site_id",
                "species_id",
                "wave",
                "detector_survey_count",
                "raw_detection_rate",
                "raw_detection_count",
                "mean_detector_confidence",
                "detected_event_count",
            ]
        )

    detectors["reported_detection"] = detectors["reported_detection"].map(
        _parse_detection
    )
    detectors["model_score"] = _numeric(detectors["model_score"], lower=0, upper=1)
    detectors["event_count"] = _numeric(detectors["event_count"], lower=0)
    per_survey_species = detectors.groupby(
        ["survey_key", "species_id"], as_index=False
    ).agg(
        reported_detection=("reported_detection", "max"),
        model_score=("model_score", "mean"),
        event_count=("event_count", "max"),
        detector_row_count=("survey_id", "size"),
    )

    parsed = per_survey_species["survey_key"].map(_parse_survey_id)
    per_survey_species["site_id"] = parsed.map(lambda values: values[1])
    per_survey_species["wave"] = parsed.map(lambda values: values[2])
    per_survey_species = per_survey_species[
        per_survey_species["site_id"].ne("") & per_survey_species["wave"].ne("")
    ]
    per_site_species_wave = per_survey_species.groupby(
        ["site_id", "species_id", "wave"], as_index=False
    ).agg(
        detector_survey_count=("survey_key", "nunique"),
        raw_detection_rate=("reported_detection", "mean"),
        raw_detection_count=("reported_detection", "sum"),
        mean_detector_confidence=("model_score", "mean"),
        detected_event_count=("event_count", "sum"),
        detector_duplicate_rows=("detector_row_count", lambda values: (values - 1).sum()),
    )
    return per_site_species_wave


def _clean_habitat(frame):
    habitat = frame.copy()
    habitat["site_id"] = habitat["site_id"].map(_normalize_site_id)
    habitat["wave"] = habitat["wave"].map(_normalize_wave)
    for column in _HABITAT_FEATURES:
        habitat[column] = _numeric(habitat[column], lower=0, upper=1)
    habitat = habitat[
        habitat["site_id"].ne("") & habitat["wave"].ne("")
    ].copy()
    return habitat.groupby(["site_id", "wave"], as_index=False)[
        _HABITAT_FEATURES
    ].median()


def _clean_reference(frame):
    reference = frame.copy()
    reference["site_id"] = reference["site_id"].map(_normalize_site_id)
    reference["species_id"] = reference["species_id"].map(_normalize_species_id)
    reference["wave"] = reference["wave"].map(_normalize_wave)
    reference["occupied"] = _numeric(reference["occupied"], lower=0, upper=1)
    reference = reference[
        reference["site_id"].ne("")
        & reference["species_id"].ne("")
        & reference["wave"].ne("")
        & reference["occupied"].isin([0, 1])
    ]
    return reference.groupby(
        ["site_id", "species_id", "wave"], as_index=False
    )["occupied"].mean()


def _model_features(panel):
    feature_frame = panel.copy()
    for column in _MODEL_NUMERIC_FEATURES:
        if column not in feature_frame:
            feature_frame[column] = np.nan
        feature_frame[column] = pd.to_numeric(
            feature_frame[column], errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)

    categorical = pd.DataFrame(
        {
            "region": feature_frame["region"].fillna("UNKNOWN").astype(str),
            "guild": feature_frame["guild"].fillna("unknown").astype(str),
            "wave": feature_frame["wave"].fillna("UNKNOWN").astype(str),
        },
        index=feature_frame.index,
    )
    encoded = pd.get_dummies(categorical, dtype=float)
    result = pd.concat(
        [feature_frame[_MODEL_NUMERIC_FEATURES].astype(float), encoded],
        axis=1,
    )
    return result.replace([np.inf, -np.inf], np.nan)


def _make_classifier(labels):
    from sklearn.dummy import DummyClassifier
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline

    if np.unique(labels).size < 2:
        estimator = DummyClassifier(strategy="constant", constant=int(labels[0]))
    else:
        estimator = RandomForestClassifier(
            n_estimators=120,
            max_depth=12,
            min_samples_leaf=4,
            max_features="sqrt",
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=1,
        )
    return make_pipeline(SimpleImputer(strategy="median"), estimator)


def _usable_feature_frames(training_features, other_features):
    columns = training_features.columns[training_features.notna().any(axis=0)]
    if len(columns):
        return (
            training_features.loc[:, columns],
            other_features.reindex(columns=columns),
        )
    return (
        pd.DataFrame({"_constant_prior": np.zeros(len(training_features))}),
        pd.DataFrame({"_constant_prior": np.zeros(len(other_features))}),
    )


def _positive_probability(model, features):
    probabilities = model.predict_proba(features)
    classes = model.steps[-1][1].classes_
    positive_columns = np.flatnonzero(classes == 1)
    if positive_columns.size:
        return probabilities[:, positive_columns[0]]
    return np.zeros(len(features), dtype=float)


def _fit_occupancy_model(panel, cal_site_ids, warnings):
    from sklearn.metrics import brier_score_loss, roc_auc_score
    from sklearn.model_selection import GroupShuffleSplit

    feature_matrix = _model_features(panel)
    targets = pd.to_numeric(panel["reference_occupied"], errors="coerce")
    cal_mask = panel["site_id"].isin(cal_site_ids) & targets.isin([0, 1])
    cal_positions = np.flatnonzero(cal_mask.to_numpy())
    all_probabilities = np.full(len(panel), 0.5, dtype=float)
    metrics = {
        "roc_auc": None,
        "brier_score": None,
        "calibration_sites": int(panel.loc[cal_mask, "site_id"].nunique()),
        "calibration_rows": int(cal_mask.sum()),
        "validation_sites": 0,
        "validation_rows": 0,
        "model": "RandomForestClassifier",
        "note": "",
    }
    if not len(cal_positions):
        metrics["note"] = "No CAL reference targets were available; using 0.5 priors."
        return all_probabilities, metrics

    cal_features = feature_matrix.iloc[cal_positions]
    cal_labels = targets.iloc[cal_positions].astype(int).to_numpy()
    cal_groups = panel.iloc[cal_positions]["site_id"].to_numpy()

    if np.unique(cal_groups).size >= 2:
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        try:
            train_local, validation_local = next(
                splitter.split(cal_features, cal_labels, groups=cal_groups)
            )
            train_features, validation_features = _usable_feature_frames(
                cal_features.iloc[train_local],
                cal_features.iloc[validation_local],
            )
            validation_model = _make_classifier(cal_labels[train_local])
            validation_model.fit(
                train_features,
                cal_labels[train_local],
            )
            validation_probabilities = _positive_probability(
                validation_model,
                validation_features,
            )
            validation_labels = cal_labels[validation_local]
            metrics["validation_sites"] = int(
                np.unique(cal_groups[validation_local]).size
            )
            metrics["validation_rows"] = int(len(validation_local))
            metrics["brier_score"] = float(
                brier_score_loss(validation_labels, validation_probabilities)
            )
            if np.unique(validation_labels).size == 2:
                metrics["roc_auc"] = float(
                    roc_auc_score(validation_labels, validation_probabilities)
                )
            else:
                metrics["note"] = (
                    "ROC-AUC unavailable because the CAL validation fold "
                    "contains one class."
                )
        except Exception as error:
            logger.warning("CAL validation split failed: %s", error)
            metrics["note"] = (
                f"CAL validation metrics unavailable ({type(error).__name__})."
            )
    else:
        metrics["note"] = (
            "Validation was skipped because fewer than two CAL sites have labels."
        )

    try:
        full_cal_features, all_features = _usable_feature_frames(
            cal_features,
            feature_matrix,
        )
        final_model = _make_classifier(cal_labels)
        final_model.fit(full_cal_features, cal_labels)
        all_probabilities = _positive_probability(final_model, all_features)
    except Exception as error:
        logger.warning("CAL occupancy model failed; using CAL prevalence: %s", error)
        warnings.append(
            f"Occupancy model failed ({type(error).__name__}); CAL prevalence was used."
        )
        all_probabilities.fill(float(np.mean(cal_labels)))

    return np.clip(all_probabilities, 0, 1), metrics


def _classify_trend(row):
    corrected_trend = row["corrected_trend"]
    raw_trend = row["raw_trend"]
    late_occupancy = row["late_pred_occupancy"]
    if pd.notna(corrected_trend) and corrected_trend <= -0.25:
        return "Genuine Local Loss"
    if (
        pd.notna(raw_trend)
        and raw_trend <= -0.25
        and pd.notna(corrected_trend)
        and corrected_trend >= -0.15
        and pd.notna(late_occupancy)
        and late_occupancy >= 0.5
    ):
        return "Ghost Population (Sampling Bias)"

    sampling_quality_improved = any(
        pd.notna(row.get(column)) and row.get(column) >= 0.1
        for column in (
            "quality_trend",
            "effort_trend",
            "survey_count_trend",
            "detector_coverage_trend",
            "detector_confidence_trend",
        )
    )
    if (
        pd.notna(raw_trend)
        and raw_trend >= 0.2
        and pd.notna(corrected_trend)
        and corrected_trend <= 0.15
        and sampling_quality_improved
    ):
        return "Apparent Increase (Effort Bias)"
    return "Stable"


def _build_trends(occupancy, waves):
    if occupancy.empty:
        return pd.DataFrame(columns=_EMPTY_TREND_COLUMNS), "", ""

    ordered_waves = sorted(
        waves,
        key=lambda value: int(value[1:]) if value.startswith("W") and value[1:].isdigit() else 0,
    )
    early_wave = ordered_waves[0]
    late_wave = ordered_waves[-1]
    metric_columns = [
        "raw_detection_rate",
        "pred_occupancy",
        "pred_uncertainty",
        "survey_quality",
        "effort_ratio",
        "survey_count",
        "detector_coverage",
        "mean_detector_confidence",
    ]
    early = occupancy[occupancy["wave"].eq(early_wave)][
        ["site_id", "region", "species_id", *metric_columns]
    ].rename(columns={column: f"early_{column}" for column in metric_columns})
    late = occupancy[occupancy["wave"].eq(late_wave)][
        ["site_id", "species_id", *metric_columns]
    ].rename(columns={column: f"late_{column}" for column in metric_columns})
    trends = early.merge(late, on=["site_id", "species_id"], how="outer")
    trends["early_wave"] = early_wave
    trends["late_wave"] = late_wave
    trends["raw_trend"] = (
        trends["late_raw_detection_rate"] - trends["early_raw_detection_rate"]
    )
    trends["corrected_trend"] = (
        trends["late_pred_occupancy"] - trends["early_pred_occupancy"]
    )
    trends["quality_trend"] = (
        trends["late_survey_quality"] - trends["early_survey_quality"]
    )
    trends["effort_trend"] = (
        trends["late_effort_ratio"] - trends["early_effort_ratio"]
    )
    trends["survey_count_trend"] = (
        (trends["late_survey_count"] - trends["early_survey_count"])
        / trends["early_survey_count"].replace(0, np.nan)
    )
    trends["detector_coverage_trend"] = (
        trends["late_detector_coverage"] - trends["early_detector_coverage"]
    )
    trends["detector_confidence_trend"] = (
        trends["late_mean_detector_confidence"]
        - trends["early_mean_detector_confidence"]
    )
    trends["trend_classification"] = trends.apply(_classify_trend, axis=1)
    return trends, early_wave, late_wave


def _site_priorities(sites, occupancy, trends):
    site_scores = sites.copy()
    if occupancy.empty:
        uncertainty = pd.DataFrame(columns=["site_id", "mean_uncertainty"])
    else:
        uncertainty = occupancy.groupby("site_id", as_index=False).agg(
            mean_uncertainty=("pred_uncertainty", "mean"),
            mean_pred_occupancy=("pred_occupancy", "mean"),
        )
    if trends.empty:
        trend_scores = pd.DataFrame(
            columns=[
                "site_id",
                "trend_count",
                "genuine_loss_count",
                "ghost_population_count",
                "apparent_increase_count",
                "mean_abs_trend_discrepancy",
            ]
        )
    else:
        trends = trends.copy()
        trends["abs_trend_discrepancy"] = (
            trends["raw_trend"] - trends["corrected_trend"]
        ).abs()
        trend_scores = trends.groupby("site_id", as_index=False).agg(
            trend_count=("species_id", "count"),
            genuine_loss_count=(
                "trend_classification",
                lambda values: values.eq("Genuine Local Loss").sum(),
            ),
            ghost_population_count=(
                "trend_classification",
                lambda values: values.eq("Ghost Population (Sampling Bias)").sum(),
            ),
            apparent_increase_count=(
                "trend_classification",
                lambda values: values.eq("Apparent Increase (Effort Bias)").sum(),
            ),
            mean_abs_trend_discrepancy=("abs_trend_discrepancy", "mean"),
        )

    site_scores = site_scores.merge(uncertainty, on="site_id", how="left")
    site_scores = site_scores.merge(trend_scores, on="site_id", how="left")
    count_columns = [
        "trend_count",
        "genuine_loss_count",
        "ghost_population_count",
        "apparent_increase_count",
    ]
    for column in count_columns:
        site_scores[column] = site_scores[column].fillna(0)
    site_scores["mean_uncertainty"] = site_scores["mean_uncertainty"].fillna(1.0)
    site_scores["mean_pred_occupancy"] = site_scores["mean_pred_occupancy"].fillna(0.5)
    site_scores["mean_abs_trend_discrepancy"] = (
        site_scores["mean_abs_trend_discrepancy"].fillna(0).clip(0, 1)
    )
    denominator = site_scores["trend_count"].replace(0, np.nan)
    site_scores["genuine_loss_rate"] = (
        site_scores["genuine_loss_count"] / denominator
    ).fillna(0)
    site_scores["ghost_population_rate"] = (
        site_scores["ghost_population_count"] / denominator
    ).fillna(0)
    site_scores["ghost_discrepancy_score"] = (
        0.5 * site_scores["ghost_population_rate"]
        + 0.5 * site_scores["mean_abs_trend_discrepancy"]
    ).clip(0, 1)
    site_scores["investigation_priority"] = (
        100
        * (
            0.4 * site_scores["mean_uncertainty"].clip(0, 1)
            + 0.35 * site_scores["genuine_loss_rate"].clip(0, 1)
            + 0.25 * site_scores["ghost_discrepancy_score"]
        )
    ).round(3)

    valid_cost = _numeric(site_scores["audit_cost"], lower=0)
    fallback_cost = float(valid_cost.median()) if valid_cost.notna().any() else 1.0
    site_scores["audit_cost"] = valid_cost.fillna(fallback_cost)
    return site_scores


def _greedy_fallback(site_scores, budget, regions):
    chosen = []
    for region in regions:
        candidates = site_scores[site_scores["region"].eq(region)].sort_values(
            ["audit_cost", "investigation_priority"],
            ascending=[True, False],
        )
        chosen.extend(candidates.head(2).index.tolist())

    if len(chosen) != 2 * len(regions):
        return []
    current_cost = float(site_scores.loc[chosen, "audit_cost"].sum())
    if current_cost > budget:
        return []

    remaining = site_scores.drop(index=chosen).copy()
    remaining["priority_per_cost"] = remaining["investigation_priority"] / (
        remaining["audit_cost"].replace(0, np.nan)
    )
    remaining = remaining.sort_values(
        ["priority_per_cost", "investigation_priority"],
        ascending=False,
    )
    for index, row in remaining.iterrows():
        if current_cost + float(row["audit_cost"]) <= budget:
            chosen.append(index)
            current_cost += float(row["audit_cost"])
    return chosen


@st.cache_data(max_entries=8, show_spinner=False)
def _optimize_sites(site_scores, budget=30.0, min_per_region=2):
    from scipy.optimize import Bounds, LinearConstraint, milp

    sites_per_region = {
        str(region): 0 for region in sorted(site_scores["region"].dropna().unique())
    }
    stats = {
        "total_cost": 0.0,
        "sites_per_region": sites_per_region,
        "resource_budget": float(budget),
        "minimum_sites_per_region": int(min_per_region),
        "selected_site_count": 0,
        "total_priority": 0.0,
        "solver": "scipy.optimize.milp",
        "solver_status": "not_run",
        "optimal": False,
        "constraints_satisfied": False,
        "used_fallback": False,
        "data_warnings": [],
    }
    if site_scores.empty:
        stats["solver_status"] = "no_sites"
        return site_scores.copy(), stats

    sites = site_scores.reset_index(drop=True).copy()
    regions = sorted(sites["region"].fillna("UNKNOWN").astype(str).unique())
    sites["region"] = sites["region"].fillna("UNKNOWN").astype(str)
    n_sites = len(sites)
    region_matrix = np.zeros((len(regions), n_sites), dtype=float)
    for region_index, region in enumerate(regions):
        region_matrix[region_index] = sites["region"].eq(region).astype(float)

    constraint_matrix = np.vstack(
        [sites["audit_cost"].to_numpy(dtype=float), region_matrix]
    )
    lower_bounds = np.asarray(
        [-np.inf] + [float(min_per_region)] * len(regions), dtype=float
    )
    upper_bounds = np.asarray([float(budget)] + [np.inf] * len(regions), dtype=float)
    selected_indices = None
    try:
        result = milp(
            c=-sites["investigation_priority"].to_numpy(dtype=float),
            integrality=np.ones(n_sites, dtype=int),
            bounds=Bounds(np.zeros(n_sites), np.ones(n_sites)),
            constraints=LinearConstraint(
                constraint_matrix,
                lower_bounds,
                upper_bounds,
            ),
            options={"disp": False},
        )
        stats["solver_status"] = str(result.message)
        stats["optimal"] = bool(result.success and result.status == 0)
        if result.success and result.x is not None:
            selected_indices = np.flatnonzero(result.x > 0.5).tolist()
    except Exception as error:
        logger.warning("SciPy MILP optimization failed: %s", error)
        stats["solver_status"] = f"MILP failed ({type(error).__name__})"

    if selected_indices is None:
        stats["used_fallback"] = True
        stats["solver"] = "greedy feasibility fallback"
        selected_indices = _greedy_fallback(sites, budget, regions)

    selected = sites.iloc[selected_indices].copy()
    total_cost = float(selected["audit_cost"].sum()) if not selected.empty else 0.0
    counts = selected["region"].value_counts().to_dict()
    sites_per_region = {region: int(counts.get(region, 0)) for region in regions}
    feasible = (
        total_cost <= budget + 1e-8
        and all(count >= min_per_region for count in sites_per_region.values())
    )
    stats.update(
        {
            "total_cost": round(total_cost, 3),
            "sites_per_region": sites_per_region,
            "selected_site_count": int(len(selected)),
            "total_priority": round(
                float(selected["investigation_priority"].sum()), 3
            ),
            "constraints_satisfied": bool(feasible),
        }
    )
    if not feasible:
        stats["solver_status"] = (
            f"{stats['solver_status']}; no feasible selection satisfies all constraints"
        )
        selected = selected.iloc[0:0]
        stats["total_cost"] = 0.0
        stats["selected_site_count"] = 0
        stats["total_priority"] = 0.0
        stats["sites_per_region"] = {region: 0 for region in regions}
    else:
        selected = selected.sort_values(
            ["investigation_priority", "site_id"],
            ascending=[False, True],
        ).reset_index(drop=True)
    return selected, stats


def _empty_result(warnings):
    return {
        "occupancy_df": pd.DataFrame(columns=_EMPTY_OCCUPANCY_COLUMNS),
        "trends_df": pd.DataFrame(columns=_EMPTY_TREND_COLUMNS),
        "region_summary_df": pd.DataFrame(
            columns=[
                "region",
                "site_count",
                "cal_site_count",
                "blind_site_count",
                "mean_investigation_priority",
                "selected_site_count",
                "selected_cost",
            ]
        ),
        "selected_sites_df": pd.DataFrame(
            columns=[
                "site_id",
                "region",
                "audit_cost",
                "investigation_priority",
            ]
        ),
        "optimizer_stats": {
            "total_cost": 0.0,
            "sites_per_region": {},
            "resource_budget": 30.0,
            "minimum_sites_per_region": 2,
            "selected_site_count": 0,
            "total_priority": 0.0,
            "solver": "scipy.optimize.milp",
            "solver_status": "no sites available",
            "optimal": False,
            "constraints_satisfied": False,
            "used_fallback": False,
            "data_warnings": warnings,
        },
        "cal_validation_metrics": {
            "roc_auc": None,
            "brier_score": None,
            "calibration_sites": 0,
            "calibration_rows": 0,
            "validation_sites": 0,
            "validation_rows": 0,
            "model": "RandomForestClassifier",
            "note": "No sites were available for occupancy modeling.",
        },
    }


def run_ghost_analysis(data_dir="ghost_data"):
    """Run the offline Ghost Population analysis and constrained site selection."""
    resolved_dir, tables, warnings = _load_tables(data_dir)

    detector = tables["detector_outputs.csv"].copy()
    detector["species_id"] = detector["species_id"].map(_normalize_species_id)
    detector_keys = pd.DataFrame(
        {
            "survey_key": detector["survey_id"].map(
                lambda value: _parse_survey_id(value)[0]
            ),
            "species_id": detector["species_id"],
        }
    )
    duplicate_detector_rows = int(
        detector_keys.duplicated(["survey_key", "species_id"]).sum()
    )
    if duplicate_detector_rows:
        warnings.append(
            f"Collapsed {duplicate_detector_rows} duplicate detector survey/species rows."
        )

    habitat_raw = tables["habitat_by_wave.csv"].copy()
    habitat_raw["site_id"] = habitat_raw["site_id"].map(_normalize_site_id)
    habitat_raw["wave"] = habitat_raw["wave"].map(_normalize_wave)
    duplicate_habitat_rows = int(
        habitat_raw.duplicated(["site_id", "wave"]).sum()
    )
    if duplicate_habitat_rows:
        warnings.append(
            f"Aggregated {duplicate_habitat_rows} duplicate site/wave habitat rows."
        )

    reference_raw = tables["reference_occupancy.csv"].copy()
    reference = _clean_reference(reference_raw)
    surveys_raw = tables["surveys.csv"].copy()
    surveys_raw["site_id"] = surveys_raw["site_id"].map(_normalize_site_id)
    normalized_survey_keys = surveys_raw["survey_id"].map(
        lambda value: _parse_survey_id(value)[0]
    )
    duplicate_survey_rows = int(
        normalized_survey_keys[
            normalized_survey_keys.ne("")
        ].duplicated().sum()
    )
    if duplicate_survey_rows:
        warnings.append(
            f"Collapsed {duplicate_survey_rows} duplicate survey ID rows."
        )

    reference_for_site_inference = reference[["site_id"]].drop_duplicates()

    sites, cal_site_ids, split_column = _clean_sites(
        tables["sites.csv"],
        surveys_raw,
        habitat_raw,
        reference_for_site_inference,
    )
    if split_column is None:
        warnings.append(
            "No site split/type column exists; CAL sites were inferred from "
            "reference_occupancy.csv site coverage, with all other sites BLIND."
        )

    if sites.empty:
        return _empty_result(warnings)

    if cal_site_ids:
        reference = reference[reference["site_id"].isin(cal_site_ids)].copy()
    else:
        reference = reference.iloc[0:0].copy()

    detector["species_id"] = detector["species_id"].map(_normalize_species_id)
    species = _clean_species(
        tables["species.csv"],
        detector,
        reference,
    )
    surveys = _clean_surveys(surveys_raw)
    survey_features = _aggregate_surveys(surveys)
    detector_features = _aggregate_detectors(tables["detector_outputs.csv"])
    habitat_features = _clean_habitat(habitat_raw)

    observed_waves = set(surveys["wave"]) if not surveys.empty else set()
    observed_waves.update(habitat_features["wave"].tolist())
    observed_waves.update(reference["wave"].tolist())
    if not detector_features.empty:
        observed_waves.update(detector_features["wave"].tolist())
    observed_waves.discard("")
    waves = sorted(
        observed_waves,
        key=lambda value: int(value[1:]) if value.startswith("W") and value[1:].isdigit() else 0,
    )
    if not waves:
        waves = ["W0", "W1", "W2", "W3"]

    site_ids = sites["site_id"].drop_duplicates().tolist()
    species_ids = species["species_id"].drop_duplicates().tolist()
    if not site_ids or not species_ids:
        return _empty_result(warnings)

    grid = pd.DataFrame(
        product(site_ids, species_ids, waves),
        columns=["site_id", "species_id", "wave"],
    )
    site_columns = [
        column
        for column in (
            "site_id",
            "region",
            "elevation_m",
            "initial_canopy",
            "initial_isolation",
            "audit_cost",
            "site_split",
        )
        if column in sites.columns
    ]
    occupancy = grid.merge(sites[site_columns], on="site_id", how="left")
    species_columns = [
        "species_id",
        "guild",
        "audio_suitability",
        "camera_suitability",
        "conservation_weight",
    ]
    occupancy = occupancy.merge(
        species[species_columns],
        on="species_id",
        how="left",
    )
    occupancy = occupancy.merge(
        survey_features,
        on=["site_id", "wave"],
        how="left",
    )
    occupancy = occupancy.merge(
        habitat_features,
        on=["site_id", "wave"],
        how="left",
    )
    occupancy = occupancy.merge(
        detector_features,
        on=["site_id", "species_id", "wave"],
        how="left",
    )
    occupancy = occupancy.merge(
        reference.rename(columns={"occupied": "reference_occupied"}),
        on=["site_id", "species_id", "wave"],
        how="left",
    )
    occupancy["site_split"] = occupancy["site_split"].fillna("BLIND")
    occupancy["wave_index"] = occupancy["wave"].str.extract(r"(\d+)")[0]
    occupancy["wave_index"] = pd.to_numeric(
        occupancy["wave_index"], errors="coerce"
    )
    for column in (
        "survey_count",
        "scheduled_minutes",
        "active_minutes",
        "active_survey_count",
        "audio_survey_count",
        "camera_survey_count",
        "dawn_survey_count",
        "night_survey_count",
        "new_firmware_count",
        "detector_survey_count",
        "raw_detection_count",
        "detected_event_count",
        "detector_duplicate_rows",
    ):
        if column not in occupancy:
            occupancy[column] = 0.0
        occupancy[column] = occupancy[column].fillna(0)

    occupancy["effort_ratio"] = occupancy["effort_ratio"].fillna(0).clip(0, 1)
    occupancy["survey_coverage"] = occupancy["survey_coverage"].fillna(0).clip(0, 1)
    occupancy["survey_quality"] = occupancy["survey_quality"].fillna(0).clip(0, 1)
    for column in (
        "audio_survey_fraction",
        "camera_survey_fraction",
        "dawn_survey_fraction",
        "night_survey_fraction",
        "new_firmware_fraction",
    ):
        occupancy[column] = occupancy[column].fillna(0).clip(0, 1)
    occupancy["detector_coverage"] = np.where(
        occupancy["survey_count"].gt(0),
        occupancy["detector_survey_count"] / occupancy["survey_count"],
        0.0,
    ).clip(0, 1)
    occupancy["raw_detection_rate"] = occupancy["raw_detection_rate"].clip(0, 1)
    occupancy["mean_detector_confidence"] = occupancy[
        "mean_detector_confidence"
    ].clip(0, 1)
    missing_model_values = int(
        occupancy[_MODEL_NUMERIC_FEATURES].isna().sum().sum()
    )
    if missing_model_values:
        warnings.append(
            f"Imputed {missing_model_values} missing CAL/model covariate values "
            "using training-fold medians."
        )

    occupancy["reference_occupied"] = np.where(
        occupancy["site_split"].eq("CAL"),
        occupancy["reference_occupied"],
        np.nan,
    )
    probabilities, validation_metrics = _fit_occupancy_model(
        occupancy,
        cal_site_ids,
        warnings,
    )
    occupancy["pred_occupancy"] = probabilities
    occupancy["pred_uncertainty"] = 1 - np.abs(2 * probabilities - 1)
    occupancy["pred_uncertainty"] = occupancy["pred_uncertainty"].clip(0, 1)

    trends, early_wave, late_wave = _build_trends(occupancy, waves)
    site_scores = _site_priorities(sites, occupancy, trends)
    occupancy = occupancy.merge(
        site_scores[["site_id", "investigation_priority"]],
        on="site_id",
        how="left",
    )
    if not trends.empty:
        trends = trends.merge(
            site_scores[["site_id", "investigation_priority"]],
            on="site_id",
            how="left",
        )
    selected_sites, optimizer_stats = _optimize_sites(site_scores)
    optimizer_stats["data_warnings"] = warnings
    optimizer_stats["resolved_data_dir"] = str(resolved_dir)
    optimizer_stats["cal_site_count"] = int(
        sites["site_split"].eq("CAL").sum()
    )
    optimizer_stats["blind_site_count"] = int(
        sites["site_split"].eq("BLIND").sum()
    )
    optimizer_stats["early_wave"] = early_wave
    optimizer_stats["late_wave"] = late_wave

    regions = []
    selected_by_region = (
        selected_sites.groupby("region").agg(
            selected_site_count=("site_id", "count"),
            selected_cost=("audit_cost", "sum"),
        )
        if not selected_sites.empty
        else pd.DataFrame(columns=["selected_site_count", "selected_cost"])
    )
    for region, region_sites in site_scores.groupby("region", dropna=False):
        region_name = str(region)
        region_trends = trends[trends["region"].eq(region)] if not trends.empty else trends
        selected_values = (
            selected_by_region.loc[region_name]
            if region_name in selected_by_region.index
            else {"selected_site_count": 0, "selected_cost": 0.0}
        )
        regions.append(
            {
                "region": region_name,
                "site_count": int(len(region_sites)),
                "cal_site_count": int(region_sites["site_split"].eq("CAL").sum()),
                "blind_site_count": int(region_sites["site_split"].eq("BLIND").sum()),
                "mean_pred_occupancy": float(
                    region_sites["mean_pred_occupancy"].mean()
                ),
                "mean_uncertainty": float(region_sites["mean_uncertainty"].mean()),
                "mean_investigation_priority": float(
                    region_sites["investigation_priority"].mean()
                ),
                "genuine_local_loss_pairs": int(
                    region_trends["trend_classification"]
                    .eq("Genuine Local Loss")
                    .sum()
                )
                if not region_trends.empty
                else 0,
                "ghost_population_pairs": int(
                    region_trends["trend_classification"]
                    .eq("Ghost Population (Sampling Bias)")
                    .sum()
                )
                if not region_trends.empty
                else 0,
                "apparent_increase_pairs": int(
                    region_trends["trend_classification"]
                    .eq("Apparent Increase (Effort Bias)")
                    .sum()
                )
                if not region_trends.empty
                else 0,
                "selected_site_count": int(selected_values["selected_site_count"]),
                "selected_cost": float(selected_values["selected_cost"]),
            }
        )
    region_summary = pd.DataFrame(regions).sort_values("region").reset_index(drop=True)

    return {
        "occupancy_df": occupancy,
        "trends_df": trends,
        "region_summary_df": region_summary,
        "selected_sites_df": selected_sites,
        "optimizer_stats": optimizer_stats,
        "cal_validation_metrics": validation_metrics,
    }
