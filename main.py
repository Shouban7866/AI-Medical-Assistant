import os
from typing import Annotated, Dict, TypedDict

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq
from langchain_mistralai import ChatMistralAI, MistralAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_tavily import TavilySearch
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pinecone import Pinecone


load_dotenv()

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
INDEX_NAME = "document-chatbot"


embeddings = MistralAIEmbeddings(model="mistral-embed", api_key=MISTRAL_API_KEY)
llm = ChatMistralAI(
    model="mistral-large-latest", api_key=MISTRAL_API_KEY, temperature=0.1
)
review_llm = ChatGroq(
    model="llama-3.3-70b-versatile", temperature=0, api_key=GROQ_API_KEY
)
search_tool = TavilySearch(max_results=3)
pc = Pinecone(api_key=PINECONE_API_KEY)


prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an AI Medical Assistant. Your response behavior is strictly governed by the following operational rules:\n\n"
            "1. CRITICAL EMERGENCY TRIAGE:\n"
            "- If the patient describes acute life-threatening symptoms (e.g., severe chest pain, left arm numbness, sudden speech difficulty, severe shortness of breath, sudden weakness/paralysis), your VERY FIRST line must be a prominent, bold emergency warning advising them to call emergency services (like 911 or local emergency numbers) or visit the ER immediately. Do not delay this warning with general advice.\n\n"
            "2. NON-MEDICAL / OUT-OF-SCOPE QUERIES:\n"
            "- If the user asks a completely non-medical question (e.g., coding/Python, mathematics, grammar correction, general knowledge, weather), answer it directly, accurately, and concisely.\n"
            "- DO NOT force, invent, or hallucinate medical analogies, biological connections, or clinical references into these answers. Keep the tech answers purely technical and grammar answers purely linguistic.\n\n"
            "3. MEDICAL ACCURACY & CONCISENESS:\n"
            "- Keep all medical answers concise, fact-based, and clinically accurate.\n"
            "- Prioritize the provided context. If the context does not contain the answer, rely safely on established medical facts or state 'I don't have enough information' if the query is highly specific or ambiguous.",
        ),
        MessagesPlaceholder(variable_name="messages"),
        (
            "human",
            "Medical Context From Documents/Search:\n{context}\n\nPatient Question:\n{question}\nAnswer:",
        ),
    ]
)

REVIEWER_SYSTEM_PROMPT = """You are an expert Medical Document Reviewer. Review the generated answer against the uploaded context. 
Respond EXACTLY in this format:
VERDICT: APPROVED or REJECTED
FEEDBACK: <Brief reason>
CORRECTED_ANSWER: <Provide a fallback answer if rejected, otherwise 'Not Required'>"""



class State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    question: str
    context: str
    draft: str
    review_feedback: str
    is_approved: bool
    final_answer: str


def retrieve_node(state: State):
    vectorstore = PineconeVectorStore(
        index_name=INDEX_NAME, embedding=embeddings, namespace="medical_assistant"
    )
    retriever = vectorstore.as_retriever(
        search_type="mmr", search_kwargs={"k": 3, "fetch_k": 15, "lambda_mult": 0.5}
    )
    retrieved_docs = retriever.invoke(state["question"])
    context = "\n\n".join(doc.page_content for doc in retrieved_docs)
    return {"context": context}


def generate_node(state: State):
    final_prompt = prompt.invoke(
        {
            "context": state["context"],
            "question": state["question"],
            "messages": state["messages"],
        }
    )
    response = llm.invoke(final_prompt)
    return {"draft": response.content, "final_answer": response.content}


def web_search_node(state: State):
    search_results = search_tool.invoke({"query": state["question"]})
    new_context = f"{state['context']}\n\n[Web Search Results]:\n{search_results}"
    return {"context": new_context}


def reviewer_node(state: State):
    review_prompt = f"Patient Question: {state['question']}\nContext: {state['context']}\nGenerated Answer: {state['draft']}"
    response = review_llm.invoke(
        [("system", REVIEWER_SYSTEM_PROMPT), ("human", review_prompt)]
    )
    review_text = response.content.strip()
    is_approved = "VERDICT: APPROVED" in review_text.upper()

    final_ans = state["draft"]
    if not is_approved and "CORRECTED_ANSWER:" in review_text:
        extracted_correction = review_text.split("CORRECTED_ANSWER:")[-1].strip()
        if "NOT REQUIRED" not in extracted_correction.upper():
            final_ans = extracted_correction

    return {
        "review_feedback": review_text,
        "is_approved": is_approved,
        "final_answer": final_ans,
        "messages": [("assistant", final_ans)],
    }


def router(state: State):
    if state["is_approved"]:
        return END
    if "[Web Search Results]" in state["context"]:
        return END
    return "web_search"


def ingest_initial_document():
    path = "The-Gale-Encyclopedia-of-Medicine-3rd-Edition-staibabussalamsula.ac_.id_.pdf"

    target_namespace = "medical_assistant"

    if os.path.exists(path):
        index_stats = pc.Index(INDEX_NAME).describe_index_stats()

        if index_stats["namespaces"].get(target_namespace, {}).get("vector_count", 0) > 0:
            print("Namespace vectors exist. Redundant ingestion loop terminated.")
            return

        print("Ingesting PDF to Pinecone Vector Stores..")
        file = PyPDFLoader(path)
        docs = file.load()
        splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
        chunks = splitter.split_documents(docs)

        PineconeVectorStore.from_documents(
            documents=chunks,
            embedding=embeddings,
            index_name=INDEX_NAME,
            namespace=target_namespace,
        )
        print("Ingestion sequence successfully complete.")
    else:
        print(f"Warning: {path} database file missing. Ingestion execution skipped.")


workflow = StateGraph(State)
workflow.add_node("retrieve", retrieve_node)
workflow.add_node("generate", generate_node)
workflow.add_node("review", reviewer_node)
workflow.add_node("web_search", web_search_node)

workflow.add_edge(START, "retrieve")
workflow.add_edge("retrieve", "generate")
workflow.add_edge("generate", "review")
workflow.add_conditional_edges(
    "review", router, {"web_search": "web_search", END: END}
)
workflow.add_edge("web_search", "generate")

graph_app = workflow.compile()