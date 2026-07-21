🩺 AI Medical Assistant

An intelligent AI-powered Medical Assistant built using Retrieval-Augmented Generation (RAG) and LangGraph to provide context-aware, reliable, and medically relevant responses. The system combines information retrieved from a medical knowledge base with the reasoning capabilities of Large Language Models (LLMs) to answer user queries while reducing hallucinations through an AI-powered review process.

The application follows a multi-stage workflow where user questions are first matched with relevant medical documents stored in a vector database. A response is then generated using Mistral AI, validated by a separate reviewer model, and, if necessary, enhanced with real-time web search before being returned to the user. This architecture improves both the quality and reliability of the generated answers.

✨ Features

🩺 AI-powered medical question answering
📚 Retrieval-Augmented Generation (RAG)
🔍 MMR-based document retrieval using Pinecone
🤖 Mistral Large Language Model for response generation
✅ AI Reviewer Node using Groq Llama 3.3 70B
🌐 Automatic Tavily web search fallback
🚑 Emergency symptom detection and prioritization
💬 Multi-turn conversational interface
⚡ FastAPI REST API backend
🎨 Interactive Streamlit frontend
🔄 LangGraph workflow orchestration
🏗️ System Workflow

System Workflow
                User Question
                      │
                      ▼
          Retrieve Relevant Context
            (Pinecone Vector Store)
                      │
                      ▼
             Generate Response
          (Mistral Large Language Model)
                      │
                      ▼
              AI Reviewer Node
          (Groq Llama 3.3 70B)
              │              │
         Approved        Rejected
              │              │
              ▼              ▼
       Return Response   Tavily Web Search
                               │
                               ▼
                    Generate Updated Answer
                               │
                               ▼
                         Final Response

🛠️ Technology Stack
Backend
Python
FastAPI
LangGraph
LangChain

AI & LLMs

Mistral Large Latest
Mistral Embeddings
Groq Llama 3.3 70B

Retrieval

Pinecone Vector Database
Recursive Character Text Splitter
PyPDFLoader

Search

Tavily Search API

Frontend

Streamlit

## 🌐 FastAPI Backend

Run the backend:

```bash
uvicorn Backend:app --reload
```

Server:

```
http://127.0.0.1:8000
```

---

## 💻 Streamlit Frontend

Run:

```bash
streamlit run frontend.py
```
