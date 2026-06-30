from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.auth import login as do_login, verify_token
from app.rbac import allowed_collections, restricted_collection_hint, rbac_refusal, is_sql_allowed, COLLECTION_DESCRIPTION
from app.schemas import LoginRequest, LoginResponse, ChatRequest, ChatResponse, Source
from app.sql_rag import looks_analytical, sql_rag_chain
from app.rag import hybrid_rag_chain

app = FastAPI(title="MediBot Advanced RAG API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    result = do_login(req.username, req.password)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return result

@app.get("/collections/{role}")
def collections(role: str):
    allowed = allowed_collections(role)
    return {"role": role, "collections": [{"name": c, "description": COLLECTION_DESCRIPTION[c]} for c in allowed]}

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        token_payload = verify_token(req.token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token")
    role = token_payload["role"]
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question is required")

    if looks_analytical(question):
        # SQL RAG is only available to billing_executive/admin.
        if not is_sql_allowed(role):
            return ChatResponse(answer=rbac_refusal(role, "analytical SQL data"), sources=[], retrieval_type="sql_rag", role=role)
        answer = sql_rag_chain(question)
        return ChatResponse(answer=answer, sources=[], retrieval_type="sql_rag", role=role)

    blocked = restricted_collection_hint(question, role)
    if blocked:
        # Explicit server-side refusal for obvious attempts; Qdrant filter still protects retrieval physically.
        return ChatResponse(answer=rbac_refusal(role, blocked), sources=[], retrieval_type="hybrid_rag", role=role)

    answer, chunks = hybrid_rag_chain(question, role)
    sources = [Source(source_document=c["source_document"], section_title=c["section_title"], collection=c["collection"]) for c in chunks]
    return ChatResponse(answer=answer, sources=sources, retrieval_type="hybrid_rag", role=role)
