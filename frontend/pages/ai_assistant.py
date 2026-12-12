from uuid import uuid4

import streamlit as st

from frontend.lib.api_client import APIError, api_post


def initialize_chat():
    if "bizbuddy_thread_id" not in st.session_state:
        st.session_state.bizbuddy_thread_id = str(uuid4())

    if "bizbuddy_messages" not in st.session_state:
        st.session_state.bizbuddy_messages = []


def start_new_conversation():
    st.session_state.bizbuddy_thread_id = str(uuid4())
    st.session_state.bizbuddy_messages = []


def render_message(message):
    with st.chat_message(message["role"]):
        if message.get("is_error"):
            st.error(message["content"])
        else:
            st.markdown(message["content"])


def main():
    initialize_chat()

    st.title("🤖 BizBuddy AI Assistant")
    st.caption(
        "Your AI-powered business intelligence assistant. "
        "Ask questions about sales, inventory, products and customers."
    )

    col1, col2 = st.columns([5, 1])

    with col2:
        if st.button(
            "New Chat",
            use_container_width=True,
            key="new_bizbuddy_chat",
        ):
            start_new_conversation()
            st.rerun()

    st.divider()

    if not st.session_state.bizbuddy_messages:
        st.markdown("### Welcome to BizBuddy AI!")
        st.write("You can ask questions such as:")

        st.markdown("""
        - What is my total net revenue and gross profit?
        - Which products are at critical inventory risk?
        - What are my top-performing products?
        - Analyze my customer sentiment.
        - What business insights can you find from my data?
        """)

    # Display conversation history.
    for message in st.session_state.bizbuddy_messages:
        render_message(message)

    prompt = st.chat_input(
        "Ask BizBuddy about your business..."
    )

    if prompt:
        user_message = {
            "role": "user",
            "content": prompt,
        }

        st.session_state.bizbuddy_messages.append(user_message)
        render_message(user_message)

        with st.chat_message("assistant"):
            try:
                with st.spinner(
                    "BizBuddy is analyzing your business data..."
                ):
                    response = api_post(
                        "/api/v1/agent/chat",
                        payload={
                            "question": prompt,
                            "thread_id": (
                                st.session_state.bizbuddy_thread_id
                            ),
                        },
                        timeout=120,
                    )

                if not isinstance(response, dict):
                    raise ValueError(
                        "Backend returned an unexpected response."
                    )

                answer = response.get("answer")
                thread_id = response.get("thread_id")

                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError(
                        "AI Agent returned an empty response."
                    )

                if thread_id:
                    st.session_state.bizbuddy_thread_id = thread_id

                assistant_message = {
                    "role": "assistant",
                    "content": answer,
                }

                st.session_state.bizbuddy_messages.append(
                    assistant_message
                )

                st.markdown(answer)

            except (APIError, ValueError) as exc:
                error_message = (
                    f"Could not get an AI response: {exc}"
                )

                st.session_state.bizbuddy_messages.append({
                    "role": "assistant",
                    "content": error_message,
                    "is_error": True,
                })

                st.error(error_message)


main()
