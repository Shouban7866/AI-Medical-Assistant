from contextlib import asynccontextmanager
from fastapi import Body, FastAPI
from typing import Dict
from main import graph_app, ingest_initial_document

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Server starting up... Running initial document ingestion.")
    ingest_initial_document()
    yield
    print("Server shutting down...")

app = FastAPI(lifespan=lifespan)

@app.post("/chat")
def chat(payload: Dict = Body(...)):
    question = payload.get("question", "")
    history = payload.get("history", [])
    formatted_messages = [(msg["role"], msg["content"]) for msg in history]

    result = graph_app.invoke(
        {
            "messages": formatted_messages,
            "question": question,
            "context": "",
            "draft": "",
            "review_feedback": "",
            "is_approved": False,
            "final_answer": "",
        }
    )
    return {
        "answer": result["final_answer"],
        "review": result["review_feedback"],
        "approved": result["is_approved"],
    }