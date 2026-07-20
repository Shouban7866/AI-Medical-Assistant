import requests
import streamlit as st

# Backend Server URL
BACKEND_URL = "http://127.0.0.1:8000/chat"

# Page Configuration
st.set_page_config(
    page_title="AI Medical Assistant", page_icon="🩺", layout="centered"
)

st.title("🩺 AI Medical Assistant")
st.markdown(
    "Welcome to the AI Medical Assistant. Please ask your health-related questions below."
)
st.markdown("---")

# Session State Initialize karna chat history aur review ke liye
if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_review" not in st.session_state:
    st.session_state.last_review = None
    st.session_state.is_approved = True

# Purani Chat History ko Screen par Display karna
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input Box
user_query = st.chat_input("Type your question here...")

if user_query:
    # 1. User ka message turant screen par dikhana
    with st.chat_message("user"):
        st.markdown(user_query)

    # 2. Backend ke liye payload taiyar karna (pehle ki history ke saath)
    payload = {"question": user_query, "history": st.session_state.messages.copy()}

    # 3. User message ko state mein save karna
    st.session_state.messages.append({"role": "user", "content": user_query})

    # 4. Spinner chalana jab tak backend se response aaye
    with st.spinner("Thinking..."):
        try:
            response = requests.post(BACKEND_URL, json=payload, timeout=None)

            if response.status_code == 200:
                data = response.json()
                answer = data.get("answer", "")
                review = data.get("review", "")
                approved = data.get("approved", True)

                # Assistant ka answer screen par dikhana
                with st.chat_message("assistant"):
                    st.markdown(answer)

                # Assistant ka answer history mein save karna
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )

                # Review state ko update karna (taaki expander sahi se handle ho)
                st.session_state.is_approved = approved
                st.session_state.last_review = review

                # Screen ko rerun karna taaki UI up-to-date rahe
                st.rerun()

            else:
                st.error(
                    f"Server error! Status Code: {response.status_code}. Backend par koi issue hai."
                )

        except requests.exceptions.ConnectionError:
            st.error(
                "Backend server se connect nahi ho pa rha. Pehle terminal mein Uvicorn run karein."
            )

# --- Reviewer Feedback Section ---
# Agar pichle response ko reviewer ne reject/correct kiya ho toh uska feedback niche expander mein dikhana
if not st.session_state.is_approved and st.session_state.last_review:
    st.markdown("---")
    st.warning(
        "⚠️ **System Note:** Initial draft was rejected/corrected by reviewer node."
    )
    with st.expander("See Reviewer Feedback Transcript", expanded=True):
        st.code(st.session_state.last_review, language="text")