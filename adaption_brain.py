import hashlib
import json
import logging
import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv


logger = logging.getLogger(__name__)
_ENV_PATH = Path(__file__).resolve().parent / ".env"

_INSTRUCTIONS = {
    "EN": (
        "You are CanopyAI, an expert biodiversity and bioacoustics scientist. "
        "Use only the supplied evidence. Answer directly in 3-5 concise bullets; "
        "highlight candidate priority, noise filtering, and ecological plausibility."
    ),
    "TA": (
        "நீங்கள் பல்லுயிர் மற்றும் உயிரொலியியல் நிபுணர் CanopyAI. வழங்கப்பட்ட "
        "ஆதாரங்களை மட்டும் பயன்படுத்தி, தமிழில் 3-5 சுருக்கமான குறிப்புகளாக "
        "நேரடியாக பதிலளிக்கவும். முன்னுரிமை, இரைச்சல் வடிகட்டல், சூழலியல் "
        "சாத்தியத்தை குறிப்பிடவும்."
    ),
    "HI": (
        "आप CanopyAI, जैव विविधता और जैव-ध्वनिकी विशेषज्ञ हैं। केवल दिए गए "
        "साक्ष्य का उपयोग करें। हिंदी में 3-5 संक्षिप्त बिंदुओं में सीधा उत्तर दें; "
        "उम्मीदवार प्राथमिकता, शोर फ़िल्टरिंग और पारिस्थितिक संभाव्यता बताएँ।"
    ),
}
_LANGUAGE_NAMES = {"EN": "English", "TA": "Tamil", "HI": "Hindi"}


@st.cache_data(ttl=300, show_spinner=False)
def _cache_chat_response(question, context_hash, language, response_text):
    return response_text


def _cached_chat_response(question, context_hash, language):
    cache = st.session_state.get("canopy_chat_response_cache", {})
    key = (question, context_hash, language)
    cached = cache.get(key)
    if cached is None:
        return None
    expires_at, response_text = cached
    if expires_at <= time.monotonic():
        del cache[key]
        return None
    return response_text


def _remember_chat_response(question, context_hash, language, response_text):
    cached_text = _cache_chat_response(
        question,
        context_hash,
        language,
        response_text,
    )
    cache = st.session_state.setdefault("canopy_chat_response_cache", {})
    cache[(question, context_hash, language)] = (
        time.monotonic() + 300,
        cached_text,
    )
    while len(cache) > 64:
        oldest_key = min(cache, key=lambda key: cache[key][0])
        del cache[oldest_key]
    return cached_text


def _get_api_key():
    api_key = os.getenv("ADAPTION_API_KEY", "").strip()
    return api_key.strip("\"'").strip()


def get_adaption_status():
    try:
        load_dotenv(
            dotenv_path=_ENV_PATH,
            override=True,
        )
    except Exception as error:
        logger.warning("Could not load the CanopyAI environment file: %s", error)
    api_key = _get_api_key()
    if api_key:
        return True, "Cloud Connected"
    return False, "Offline Local"


def _json_default(value):
    if hasattr(value, "tolist"):
        return value.tolist()
    if hasattr(value, "item"):
        return value.item()
    if hasattr(value, "to_dict"):
        try:
            return value.to_dict(orient="records")
        except TypeError:
            return value.to_dict()
    return str(value)


def _context_string(analysis_context):
    if isinstance(analysis_context, str):
        return analysis_context
    try:
        return json.dumps(
            analysis_context,
            default=_json_default,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    except Exception as error:
        logger.warning("Could not serialize analysis context: %s", error)
        return "{}"


def _context_mapping(analysis_context):
    if isinstance(analysis_context, dict):
        return analysis_context
    if isinstance(analysis_context, str):
        try:
            parsed = json.loads(analysis_context)
        except (TypeError, ValueError):
            return {"summary": analysis_context}
        return parsed if isinstance(parsed, dict) else {"summary": parsed}
    if hasattr(analysis_context, "to_dict"):
        try:
            mapped = analysis_context.to_dict()
            return mapped if isinstance(mapped, dict) else {}
        except Exception:
            return {}
    return {}


def _response_text(response):
    if isinstance(response, str) and response.strip():
        return response.strip()
    text = getattr(response, "output_text", None)
    if not text and isinstance(response, dict):
        text = response.get("output_text") or response.get("text")
    if isinstance(text, str) and text.strip():
        return text.strip()

    output = (
        response.get("output")
        if isinstance(response, dict)
        else getattr(response, "output", None)
    )
    parts = []
    if isinstance(output, (list, tuple)):
        for item in output:
            content = (
                item.get("content")
                if isinstance(item, dict)
                else getattr(item, "content", None)
            )
            if isinstance(content, (list, tuple)):
                for block in content:
                    block_text = (
                        block.get("text")
                        if isinstance(block, dict)
                        else getattr(block, "text", None)
                    )
                    if isinstance(block_text, str) and block_text.strip():
                        parts.append(block_text.strip())
    if parts:
        return "\n".join(parts)
    raise ValueError("Adaption AI response did not contain text")


def _value(mapping, *keys):
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        value = mapping.get(key)
        if value is not None and not (isinstance(value, str) and not value.strip()):
            return value
    return None


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    if not isinstance(value, str) and hasattr(value, "tolist"):
        return _as_list(value.tolist())
    return [value]


def _priority(cluster):
    value = _value(cluster, "priority_score", "priority")
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("-inf")


def _clusters(context):
    values = _value(
        context,
        "top_unknown_clusters",
        "cluster_summary",
        "clusters",
    )
    if values is None and _value(context, "cluster_id", "id") is not None:
        values = [context]
    clusters = [
        item for item in _as_list(values) if isinstance(item, dict)
    ]
    return sorted(clusters, key=_priority, reverse=True)


def _metrics_line(metrics):
    aliases = (
        ("Known", ("Known", "Known Species", "known", "known_species")),
        ("Novel", ("Novel", "Novel Biological Candidate", "novel", "novel_candidates")),
        ("Ambiguous", ("Ambiguous", "Ambiguous / Low-Confidence", "ambiguous")),
        ("Noise", ("Noise", "Environmental Noise", "noise", "environmental_noise")),
    )
    counts = []
    for label, keys in aliases:
        value = _value(metrics, *keys)
        counts.append(f"{label}: {value if value is not None else 'not provided'}")
    return "; ".join(counts)


def _cluster_description(cluster):
    cluster_id = _value(cluster, "cluster_id", "id")
    identifier = str(cluster_id) if cluster_id is not None else "ID not provided"
    score = _value(cluster, "priority_score", "priority")
    score_text = (
        f"{score}/100" if score is not None else "not provided"
    )
    count = _value(cluster, "count", "recurrence_count", "member_count")
    count_text = str(count) if count is not None else "not provided"
    details = [f"{identifier} (priority score {score_text}; count {count_text})"]
    habitats = _as_list(_value(cluster, "habitats", "habitat"))
    habitats = [str(habitat) for habitat in habitats if str(habitat).strip()]
    if habitats:
        details.append(f"habitat: {', '.join(habitats)}")
    return "; ".join(details)


def _ecological_notes(context, clusters):
    notes = _as_list(_value(context, "ecological_notes", "ecological_note"))
    for cluster in clusters:
        notes.extend(_as_list(_value(cluster, "ecological_notes", "ecological_note")))

    results = _value(context, "results", "records", "results_df")
    if hasattr(results, "to_dict"):
        try:
            results = results.to_dict(orient="records")
        except TypeError:
            results = results.to_dict()
    for record in _as_list(results):
        if isinstance(record, dict):
            note = _value(record, "ecological_note", "ecological_notes")
            if note is not None:
                notes.extend(_as_list(note))
    return list(dict.fromkeys(str(note).strip() for note in notes if str(note).strip()))


def _sample_filenames(context, clusters):
    filenames = _as_list(
        _value(context, "sample_filenames", "filenames", "sample_files")
    )
    for cluster in clusters:
        filenames.extend(
            _as_list(
                _value(cluster, "sample_filenames", "member_filenames", "filenames")
            )
        )
    if not filenames:
        results = _value(context, "results", "records", "results_df")
        if hasattr(results, "to_dict"):
            try:
                results = results.to_dict(orient="records")
            except TypeError:
                results = results.to_dict()
        for record in _as_list(results):
            if isinstance(record, dict):
                filename = _value(record, "filename")
                if filename is not None:
                    filenames.append(filename)
    return list(dict.fromkeys(str(name).strip() for name in filenames if str(name).strip()))


def _field_brief(context):
    clusters = _clusters(context)
    if clusters:
        cluster = clusters[0]
        cluster_id = _value(cluster, "cluster_id", "id")
        identifier = str(cluster_id) if cluster_id is not None else "the supplied unknown cluster"
        count = _value(cluster, "count", "recurrence_count", "member_count")
        score = _value(cluster, "priority_score", "priority")
        clarity = _value(cluster, "average_signal_clarity", "signal_clarity")
        habitats = _as_list(_value(cluster, "habitats", "habitat"))
        habitat_text = ", ".join(str(value) for value in habitats if str(value).strip())
        if not habitat_text:
            habitat_text = "habitat context was not provided"
        count_text = str(count) if count is not None else "not provided"
        score_text = str(score) if score is not None else "not provided"
        clarity_text = (
            f" Average signal clarity is {clarity}."
            if clarity is not None
            else ""
        )
        rationale = (
            f"{identifier} is listed as an unknown cluster, not assigned to a known "
            f"species. It contains {count_text} record(s), with priority score "
            f"{score_text}/100.{clarity_text}"
        )
    else:
        identifier = "No unknown cluster was provided"
        habitat_text = "habitat context was not provided"
        rationale = (
            "The supplied analysis contains no unknown-cluster details, so a "
            "specific novelty rationale cannot be established."
        )

    notes = _ecological_notes(context, clusters)
    note_text = "; ".join(notes) if notes else "No ecological notes were provided."
    samples = _sample_filenames(context, clusters)
    sample_text = ", ".join(samples[:5]) if samples else "No sample filenames were provided."
    metrics = _value(context, "metrics") or {}
    return (
        "Scientific Field Investigation Brief\n"
        f"1) Why it is flagged as a Novel Biological Candidate: {rationale}\n"
        f"2) Ecological plausibility & habitat context: Habitat listed: {habitat_text}. "
        f"Analysis notes: {note_text} These details support investigation, not a "
        "confirmed species identification.\n"
        "3) Recommended next field verification steps (equipment/timing): Revisit "
        "the recorded location with a calibrated directional audio recorder and "
        "GPS; collect repeat recordings and weather notes at the original "
        "recording time. If no time is recorded, sample more than one daily period "
        "and compare the calls with an independent visual observation or camera "
        f"trap. Relevant samples: {sample_text}. Dataset counts: {_metrics_line(metrics)}."
    )


def _compact_analysis_context(analysis_context):
    context = _context_mapping(analysis_context)
    clusters = []
    for cluster in _clusters(context)[:3]:
        compact_cluster = {
            key: cluster[key]
            for key in (
                "cluster_id",
                "priority_score",
                "count",
                "recurrence_count",
                "average_signal_clarity",
                "habitat",
                "habitats",
            )
            if key in cluster
        }
        clusters.append(compact_cluster)

    occupancy = _value(context, "occupancy_and_bias") or {}
    regional_summary = _value(context, "top_regional_summary")
    if regional_summary is None:
        regional_summary = {
            "genuine_local_loss": _value(
                occupancy,
                "top_genuine_loss_regions",
            ) or [],
            "sampling_bias": _value(
                occupancy,
                "top_sampling_bias_regions",
            ) or [],
        }
    compact = {
        "metrics": _value(context, "metrics") or {},
        "top_unknown_clusters": clusters,
        "top_regional_summary": regional_summary,
    }
    if occupancy:
        compact["occupancy_metrics"] = _value(
            occupancy,
            "cal_validation_metrics",
        ) or {}
    return compact


def _demo_fallback(question, analysis_context, language="EN"):
    context = _compact_analysis_context(analysis_context)
    clusters = context["top_unknown_clusters"]
    metrics = context["metrics"]
    if "field investigation brief" in question.casefold():
        if language == "EN":
            return _field_brief(context)
        cluster = clusters[0] if clusters else {}
        identifier = _value(cluster, "cluster_id", "id") or "not provided"
        score = _value(cluster, "priority_score", "priority")
        count = _value(cluster, "count", "recurrence_count", "member_count")
        habitat = _value(cluster, "habitat", "habitats") or "not provided"
        if language == "TA":
            return (
                "அறிவியல் கள ஆய்வு சுருக்கம்\n"
                f"1) புதிய உயிரியல் சாத்தியம்: {identifier}; முன்னுரிமை மதிப்பெண் "
                f"{score if score is not None else 'தெரிவிக்கப்படவில்லை'}/100; "
                f"பதிவுகள் {count if count is not None else 'தெரிவிக்கப்படவில்லை'}. "
                "இது உறுதிப்படுத்தப்பட்ட இன அடையாளம் அல்ல.\n"
                f"2) சூழலியல் சாத்தியம்: பதிவான வாழிடம் {habitat}. "
                "இந்தத் தரவு களச் சரிபார்ப்பை நியாயப்படுத்துகிறது; காரணத்தை உறுதி செய்யாது.\n"
                "3) அடுத்த படிகள்: அதே இடத்தில் அதிக உணர்திறன் கொண்ட திசை ஒலிப்பதிவி "
                "மற்றும் GPS பயன்படுத்தி, பதிவான நேரத்திலும் வேறு நாள்நேரத்திலும் "
                "மீண்டும் பதிவு செய்து காட்சி அல்லது கேமரா ஆதாரத்துடன் ஒப்பிடவும்."
            )
        return (
            "वैज्ञानिक मैदानी जाँच विवरण\n"
            f"1) नया जैविक संकेत: {identifier}; प्राथमिकता स्कोर "
            f"{score if score is not None else 'उपलब्ध नहीं'}/100; "
            f"रिकॉर्ड {count if count is not None else 'उपलब्ध नहीं'}। "
            "यह पुष्ट प्रजाति पहचान नहीं है।\n"
            f"2) पारिस्थितिक संभाव्यता: दर्ज आवास {habitat}। "
            "यह साक्ष्य मैदानी सत्यापन का समर्थन करता है, कारण की पुष्टि नहीं।\n"
            "3) अगले कदम: उसी स्थान पर दिशात्मक रिकॉर्डर और GPS से मूल समय पर "
            "दोबारा रिकॉर्ड करें; अलग समय पर नमूना लेकर दृश्य या कैमरा साक्ष्य से तुलना करें।"
        )
    cluster_text = (
        "; ".join(_cluster_description(cluster) for cluster in clusters)
        if clusters
        else "No unknown-cluster IDs or priority scores were provided."
    )
    regional = context["top_regional_summary"]
    regional_text = _context_string(regional)
    metrics_text = _metrics_line(metrics)
    if language == "TA":
        return (
            f"• தரவு சுருக்கம்: {metrics_text}.\n"
            f"• ஆய்வு முன்னுரிமை: {cluster_text}. பகுதி சுருக்கம்: {regional_text}.\n"
            "• இந்த முடிவுகள் களச் சரிபார்ப்பை வழிநடத்துகின்றன; தனியாக ஒரு "
            "இன அடையாளத்தையோ சூழலியல் காரணத்தையோ உறுதிப்படுத்தாது."
        )
    if language == "HI":
        return (
            f"• डेटा सारांश: {metrics_text}।\n"
            f"• जाँच प्राथमिकता: {cluster_text}। क्षेत्रीय सारांश: {regional_text}।\n"
            "• ये परिणाम मैदानी सत्यापन का मार्गदर्शन करते हैं; अपने आप किसी "
            "प्रजाति या पारिस्थितिक कारण की पुष्टि नहीं करते।"
        )
    return (
        f"• Dataset counts: {metrics_text}.\n"
        f"• Verification priority: {cluster_text}. Regional summary: {regional_text}.\n"
        "• These results guide field verification; they do not by themselves "
        "confirm a species identity or ecological cause."
    )


def _event_text(event):
    if isinstance(event, str):
        return event
    event_type = (
        event.get("type")
        if isinstance(event, dict)
        else getattr(event, "type", "")
    )
    if "text.delta" in str(event_type):
        delta = (
            event.get("delta")
            if isinstance(event, dict)
            else getattr(event, "delta", None)
        )
        return delta if isinstance(delta, str) else ""
    if isinstance(event, dict) and (
        event.get("output_text") or event.get("text")
    ):
        return event.get("output_text") or event.get("text")
    return ""


def _response_chunks(response):
    if isinstance(response, str):
        if response:
            yield response
        return
    if isinstance(response, dict):
        yield _response_text(response)
        return
    if hasattr(response, "output_text") and getattr(response, "output_text", None):
        yield _response_text(response)
        return
    if not hasattr(response, "__iter__"):
        yield _response_text(response)
        return
    for event in response:
        text = _event_text(event)
        if text:
            yield text


def _language_instructions(language):
    language = language if language in _INSTRUCTIONS else "EN"
    return (
        _INSTRUCTIONS[language]
        + f" Respond in {_LANGUAGE_NAMES[language]}."
    )


def ask_canopy_ai(question, analysis_context, language="EN", stream=False):
    question_text = str(question).strip()
    language = language.upper() if isinstance(language, str) else "EN"
    if language not in _INSTRUCTIONS:
        language = "EN"
    context_str = _context_string(_compact_analysis_context(analysis_context))
    context_hash = hashlib.sha256(context_str.encode("utf-8")).hexdigest()
    cached = _cached_chat_response(question_text, context_hash, language)

    def response_stream():
        if cached is not None:
            yield cached
            return

        try:
            load_dotenv(
                dotenv_path=_ENV_PATH,
                override=True,
            )
        except Exception as error:
            logger.warning("Could not load the CanopyAI environment file: %s", error)
        api_key = _get_api_key()
        if not api_key:
            answer = _demo_fallback(
                question_text,
                analysis_context,
                language,
            )
            _remember_chat_response(
                question_text,
                context_hash,
                language,
                answer,
            )
            yield answer
            return

        chunks = []
        try:
            from adaption import Adaption

            client = Adaption(api_key=api_key)
            request = {
                "model": "qwen3.5-397b",
                "instructions": _language_instructions(language),
                "input": (
                    f"Dataset Analysis Context:\n{context_str}\n\n"
                    f"Question:\n{question_text}"
                ),
            }
            try:
                response = client.responses.create(
                    **request,
                    max_output_tokens=320,
                    stream=True,
                )
                for chunk in _response_chunks(response):
                    chunks.append(chunk)
                    yield chunk
            except TypeError:
                try:
                    response = client.responses.create(
                        **request,
                        max_output_tokens=320,
                    )
                except TypeError:
                    response = client.responses.create(**request)
                answer = _response_text(response)
                chunks.append(answer)
                yield answer
        except Exception as error:
            logger.warning(
                "Adaption AI request failed; using local evidence response (%s)",
                type(error).__name__,
            )
            fallback = _demo_fallback(
                question_text,
                analysis_context,
                language,
            )
            chunks = [fallback]
            yield fallback
        answer = "".join(chunks).strip()
        if answer:
            _remember_chat_response(
                question_text,
                context_hash,
                language,
                answer,
            )

    if stream:
        return response_stream()
    return "".join(response_stream())


def generate_field_brief(cluster_info, metrics, language="EN"):
    if isinstance(cluster_info, (list, tuple)):
        candidate_clusters = [item for item in cluster_info if isinstance(item, dict)]
        candidate_clusters.sort(key=_priority, reverse=True)
        cluster = candidate_clusters[0] if candidate_clusters else {}
    elif hasattr(cluster_info, "to_dict") and not isinstance(cluster_info, dict):
        try:
            cluster = cluster_info.to_dict()
        except Exception:
            cluster = {}
    else:
        cluster = cluster_info if isinstance(cluster_info, dict) else {}

    if "cluster_summary" in cluster and not _value(cluster, "cluster_id", "id"):
        candidates = _clusters(cluster)
        cluster = candidates[0] if candidates else {}

    context = {
        "metrics": metrics if metrics is not None else {},
        "top_unknown_clusters": [cluster] if cluster else [],
        "ecological_notes": _value(cluster, "ecological_notes", "ecological_note"),
        "sample_filenames": _value(
            cluster, "sample_filenames", "member_filenames", "filenames"
        ),
    }
    question = (
        "Create a concise Scientific Field Investigation Brief for the highest-"
        "priority unknown cluster. Use exactly these three numbered sections: "
        "1) Why it is flagged as a Novel Biological Candidate; "
        "2) Ecological plausibility & habitat context; "
        "3) Recommended next field verification steps (equipment/timing). "
        "Cite the provided cluster ID, priority score, recurrence count, habitat, "
        "and relevant ecological notes. Do not claim a confirmed species."
    )
    return ask_canopy_ai(question, context, language=language)