import logging

import streamlit as st

from adaption_brain import ask_canopy_ai
from i18n import t
from ui_components import render_page_banner
from views.common import analysis_context, ensure_acoustic_analysis


logger = logging.getLogger(__name__)


def _submit(question):
    question = str(question).strip()
    if not question:
        return
    language = st.session_state.get("lang", "EN")
    with st.chat_message("user"):
        st.markdown(question)
    st.session_state.canopy_chat_history.append(
        {"role": "user", "content": question}
    )
    try:
        with st.chat_message("assistant"):
            answer = st.write_stream(
                ask_canopy_ai(
                    question,
                    analysis_context(),
                    language=language,
                    stream=True,
                )
            )
        if not isinstance(answer, str):
            answer = str(answer)
        st.session_state.canopy_chat_history.append(
            {"role": "assistant", "content": answer}
        )
    except Exception as error:
        logger.exception("Could not stream the research response")
        st.session_state.canopy_chat_history.append(
            {
                "role": "assistant",
                "content": f"{t('assistant_error')}: {error}",
            }
        )


def render():
    render_page_banner(t("page_assistant"), t("inner_assistant"))
    ensure_acoustic_analysis()
    prompts = [
        t("prompt_clusters"),
        t("prompt_noise"),
        t("prompt_declines"),
        t("prompt_sites"),
    ]
    prompt_columns = st.columns(4)
    selected_prompt = None
    for column, prompt in zip(prompt_columns, prompts):
        if column.button(prompt, width="stretch"):
            selected_prompt = prompt

    history = st.session_state.canopy_chat_history
    with st.container(height=560, border=True):
        if not history:
            st.markdown(f"### {t('assistant_ready')}")
            st.write(t("assistant_empty"))
        for message in history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    question = selected_prompt or st.chat_input(t("assistant_placeholder"))
    if question:
        _submit(question)
        st.rerun()


render()
