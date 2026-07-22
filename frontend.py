import requests
import streamlit as st

BACKEND_URL = "http://127.0.0.1:8000/chat"

st.set_page_config(
    page_title="AI Medical Assistant", page_icon="🩺", layout="centered"
)

st.title("🩺 AI Medical Assistant")
st.markdown(
    "Welcome to the AI Medical Assistant. Please ask your health-related questions below."
)
st.markdown("---")

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_review" not in st.session_state:
    st.session_state.last_review = None
    st.session_state.is_approved = True

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

user_query = st.chat_input("Type your question here...")

if user_query:
    with st.chat_message("user"):
        st.markdown(user_query)

    payload = {"question": user_query, "history": st.session_state.messages.copy()}

    st.session_state.messages.append({"role": "user", "content": user_query})

    with st.spinner("Thinking..."):
        try:
            response = requests.post(BACKEND_URL, json=payload, timeout=None)

            if response.status_code == 200:
                data = response.json()
                answer = data.get("answer", "")
                review = data.get("review", "")
                approved = data.get("approved", True)

                with st.chat_message("assistant"):
                    st.markdown(answer)

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )

                st.session_state.is_approved = approved
                st.session_state.last_review = review

                st.rerun()

            else:
                st.error(
                    f"Server error! Status Code: {response.status_code}. Backend par koi issue hai."
                )

        except requests.exceptions.ConnectionError:
            st.error(
                "Unable to connect to the backend server. Please start the Uvicorn server in the terminal first."
            )

if not st.session_state.is_approved and st.session_state.last_review:
    st.markdown("---")
    st.warning(
        "⚠️ **System Note:** Initial draft was rejected/corrected by reviewer node."
    )
    with st.expander("See Reviewer Feedback Transcript", expanded=True):
        st.code(st.session_state.last_review, language="text")
