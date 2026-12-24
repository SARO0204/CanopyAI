import logging
import math

import numpy as np
import pandas as pd
import streamlit as st


logger = logging.getLogger(__name__)

_NOISE_LABELS = {"noise", "wind", "rain", "wind/rain", "environmental noise"}
_TRIAGE_NOISE = "Environmental Noise"
_TRIAGE_KNOWN = "Known Species"
_TRIAGE_NOVEL = "Novel Biological Candidate"
_TRIAGE_AMBIGUOUS = "Ambiguous / Low-Confidence"
_BASE_COLUMNS = [
    "filename",
    "features",
    "signal_clarity",
    "is_likely_noise",
    "known_label",
    "habitat",
    "location",
    "timestamp",
    "temperature_c",
]
_RESULT_COLUMNS = _BASE_COLUMNS + [
    "triage_category",
    "predicted_species",
    "confidence",
    "cluster_id",
    "priority_score",
    "ecological_note",
    "x",
    "y",
]


def _clean_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip()


def _is_noise_label(label):
    normalized = _clean_text(label).casefold()
    return normalized in _NOISE_LABELS or "wind/rain" in normalized


def _as_bool(value):
    if isinstance(value, str):
        return value.strip().casefold() in {"true", "1", "yes", "y"}
    if value is None:
        return False
    try:
        return bool(value) if not pd.isna(value) else False
    except (TypeError, ValueError):
        return False


def _as_finite_float(value, default=0.0):
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return default
    return numeric_value if math.isfinite(numeric_value) else default


def _feature_vector(value):
    try:
        vector = np.asarray(value, dtype=float).reshape(-1)
    except (TypeError, ValueError):
        return np.empty(0, dtype=float)
    return np.nan_to_num(vector, nan=0.0, posinf=0.0, neginf=0.0)


def _ecological_note(
    record, triage_category, signal_clarity, signal_is_noise, known_label
):
    notes = []
    for field in ("habitat", "location", "timestamp", "temperature_c"):
        if not _clean_text(record.get(field)):
            notes.append(f"Missing {field.replace('_', ' ')}")

    temperature_text = _clean_text(record.get("temperature_c"))
    if temperature_text:
        try:
            temperature = float(temperature_text)
        except (TypeError, ValueError):
            notes.append("Invalid temperature")
        else:
            if not math.isfinite(temperature):
                notes.append("Invalid temperature")
            elif temperature < -20 or temperature > 60:
                notes.append("Extreme temperature")

    label_is_noise = _is_noise_label(known_label)
    if label_is_noise and not signal_is_noise:
        notes.append("Noise label conflicts with signal")
    elif signal_is_noise and known_label and not label_is_noise:
        notes.append("Noise signal conflicts with biological label")
    if triage_category == _TRIAGE_AMBIGUOUS:
        notes.append("Ambiguous/low-confidence signal")
    elif triage_category != _TRIAGE_NOISE and signal_clarity < 0.45:
        notes.append("Low signal clarity")
    return "; ".join(notes)


@st.cache_data(max_entries=32, show_spinner=False)
def _project_features(scaled_features):
    sample_count, feature_count = scaled_features.shape
    coordinates = np.zeros((sample_count, 2), dtype=float)
    if sample_count < 2 or feature_count == 0 or not np.any(scaled_features):
        return coordinates

    component_count = min(2, sample_count, feature_count)
    try:
        from sklearn.decomposition import PCA

        projected = PCA(n_components=component_count).fit_transform(scaled_features)
        coordinates[:, :component_count] = projected
    except (ValueError, np.linalg.LinAlgError) as error:
        logger.warning("Could not project dataset with PCA: %s", error)
    return np.nan_to_num(coordinates, nan=0.0, posinf=0.0, neginf=0.0)


@st.cache_data(max_entries=32, show_spinner=False)
def _cluster_unknowns(scaled_features, indices):
    if len(indices) <= 1:
        return np.zeros(len(indices), dtype=int)

    cluster_count = min(len(indices), max(1, int(np.sqrt(len(indices)))))
    try:
        from sklearn.cluster import KMeans

        return KMeans(
            n_clusters=cluster_count,
            random_state=0,
            n_init=10,
        ).fit_predict(scaled_features[indices])
    except (ValueError, np.linalg.LinAlgError) as error:
        logger.warning("Could not cluster novel records: %s", error)
        return np.zeros(len(indices), dtype=int)


def analyze_dataset(records):
    """Triage recordings, cluster novel candidates, and score discoveries."""
    from sklearn.metrics.pairwise import cosine_similarity
    from sklearn.preprocessing import StandardScaler

    if records is None:
        record_list = []
    elif isinstance(records, dict):
        record_list = [records]
    else:
        try:
            record_list = list(records)
        except TypeError:
            logger.warning("Dataset records must be an iterable")
            record_list = []

    normalized_records = [
        dict(record) if isinstance(record, dict) else {}
        for record in record_list
    ]
    sample_count = len(normalized_records)
    if sample_count == 0:
        return {
            "results_df": pd.DataFrame(columns=_RESULT_COLUMNS),
            "cluster_summary": [],
            "metrics": {"Known": 0, "Novel": 0, "Ambiguous": 0, "Noise": 0},
        }

    vectors = [_feature_vector(record.get("features")) for record in normalized_records]
    feature_count = max((vector.size for vector in vectors), default=0)
    if feature_count == 0:
        feature_count = 1
    feature_matrix = np.zeros((sample_count, feature_count), dtype=float)
    for index, vector in enumerate(vectors):
        copied_size = min(vector.size, feature_count)
        feature_matrix[index, :copied_size] = vector[:copied_size]

    scaled_features = StandardScaler().fit_transform(feature_matrix)
    coordinates = _project_features(scaled_features)

    labels = [_clean_text(record.get("known_label")) for record in normalized_records]
    known_labels = list(
        dict.fromkeys(
            label
            for label in labels
            if label and not _is_noise_label(label)
        )
    )
    centroids = []
    for label in known_labels:
        label_indices = [
            index for index, known_label in enumerate(labels) if known_label == label
        ]
        centroids.append(np.mean(scaled_features[label_indices], axis=0))

    if centroids:
        similarities = cosine_similarity(scaled_features, np.asarray(centroids))
        closest_indices = np.argmax(similarities, axis=1)
        max_similarities = similarities[
            np.arange(sample_count), closest_indices
        ]
    else:
        closest_indices = np.zeros(sample_count, dtype=int)
        max_similarities = np.zeros(sample_count, dtype=float)

    triage_categories = []
    predicted_species = []
    confidence_scores = []
    signal_clarities = []
    noise_flags = []
    for index, record in enumerate(normalized_records):
        label = labels[index]
        clarity = float(np.clip(_as_finite_float(record.get("signal_clarity")), 0, 1))
        signal_is_noise = _as_bool(record.get("is_likely_noise"))
        is_noise = signal_is_noise or _is_noise_label(label)
        similarity = float(max_similarities[index])

        if is_noise:
            category = _TRIAGE_NOISE
            prediction = ""
            confidence = 0.0
        elif known_labels and (
            similarity >= 0.75 or (label and not _is_noise_label(label))
        ):
            category = _TRIAGE_KNOWN
            prediction = known_labels[int(closest_indices[index])]
            confidence = float(np.clip(similarity, 0.0, 1.0))
        elif clarity >= 0.45:
            category = _TRIAGE_NOVEL
            prediction = ""
            confidence = 0.0
        else:
            category = _TRIAGE_AMBIGUOUS
            prediction = ""
            confidence = 0.0

        triage_categories.append(category)
        predicted_species.append(prediction)
        confidence_scores.append(confidence)
        signal_clarities.append(clarity)
        noise_flags.append(signal_is_noise)

    unknown_indices = [
        index
        for index, category in enumerate(triage_categories)
        if category == _TRIAGE_NOVEL
    ]
    raw_cluster_labels = _cluster_unknowns(scaled_features, unknown_indices)
    cluster_codes = sorted(
        set(raw_cluster_labels.tolist()),
        key=lambda code: min(
            index
            for index, cluster_code in zip(unknown_indices, raw_cluster_labels)
            if cluster_code == code
        ),
    )
    cluster_ids = {
        code: f"Unknown Cluster #{position + 1}"
        for position, code in enumerate(cluster_codes)
    }
    record_cluster_ids = [""] * sample_count
    for index, cluster_code in zip(unknown_indices, raw_cluster_labels):
        record_cluster_ids[index] = cluster_ids[cluster_code]

    habitat_counts = {}
    for record in normalized_records:
        habitat = _clean_text(record.get("habitat")).casefold()
        if habitat:
            habitat_counts[habitat] = habitat_counts.get(habitat, 0) + 1

    rows = []
    for index, record in enumerate(normalized_records):
        row = dict(record)
        row.setdefault("filename", "")
        row.setdefault("features", np.empty(0, dtype=float))
        row.setdefault("known_label", "")
        row.setdefault("habitat", "")
        row.setdefault("location", "")
        row.setdefault("timestamp", "")
        row.setdefault("temperature_c", None)
        row.update(
            {
                "signal_clarity": signal_clarities[index],
                "is_likely_noise": noise_flags[index],
                "triage_category": triage_categories[index],
                "predicted_species": predicted_species[index],
                "confidence": confidence_scores[index],
                "cluster_id": record_cluster_ids[index],
                "priority_score": 0.0,
                "ecological_note": _ecological_note(
                    record,
                    triage_categories[index],
                    signal_clarities[index],
                    noise_flags[index],
                    labels[index],
                ),
                "x": float(coordinates[index, 0]),
                "y": float(coordinates[index, 1]),
            }
        )
        rows.append(row)

    results_df = pd.DataFrame(rows)
    cluster_summary = []
    for cluster_id in dict.fromkeys(
        cluster_id for cluster_id in record_cluster_ids if cluster_id
    ):
        cluster_indices = [
            index for index, value in enumerate(record_cluster_ids)
            if value == cluster_id
        ]
        member_records = [normalized_records[index] for index in cluster_indices]
        average_clarity = float(
            np.mean([signal_clarities[index] for index in cluster_indices])
        )
        habitat_rarity_values = []
        habitats = set()
        for record in member_records:
            habitat = _clean_text(record.get("habitat")).casefold()
            if habitat:
                habitats.add(_clean_text(record.get("habitat")))
                habitat_rarity_values.append(
                    1.0 - habitat_counts[habitat] / sample_count
                )
        habitat_rarity = (
            float(np.mean(habitat_rarity_values)) if habitat_rarity_values else 0.0
        )
        recurrence_score = min(len(cluster_indices) / 5.0, 1.0)
        priority_score = round(
            100
            * (
                0.4 * recurrence_score
                + 0.4 * average_clarity
                + 0.2 * habitat_rarity
            ),
            2,
        )
        results_df.loc[cluster_indices, "priority_score"] = priority_score
        cluster_summary.append(
            {
                "cluster_id": cluster_id,
                "count": len(cluster_indices),
                "average_signal_clarity": round(average_clarity, 4),
                "habitat_rarity": round(habitat_rarity, 4),
                "priority_score": priority_score,
                "habitats": sorted(habitats),
            }
        )

    cluster_summary.sort(
        key=lambda summary: (-summary["priority_score"], summary["cluster_id"])
    )
    metrics = {
        "Known": triage_categories.count(_TRIAGE_KNOWN),
        "Novel": triage_categories.count(_TRIAGE_NOVEL),
        "Ambiguous": triage_categories.count(_TRIAGE_AMBIGUOUS),
        "Noise": triage_categories.count(_TRIAGE_NOISE),
    }
    return {
        "results_df": results_df,
        "cluster_summary": cluster_summary,
        "metrics": metrics,
    }