from app.llm import chat_completion
from app.rerank import rerank
from app.vector_store import hybrid_search

def hybrid_rag_chain(question: str, role: str) -> tuple[str, list[dict]]:
    candidates = hybrid_search(question=question, role=role, top_k_initial=10)
    top = rerank(question, candidates, top_k=3)
    if not top:
        return "I could not find relevant information in the document collections allowed for your role.", []
    context_blocks = []
    for idx, c in enumerate(top, start=1):
        context_blocks.append(
            f"[Source {idx}] document={c['source_document']} | section={c['section_title']} | collection={c['collection']}\n{c['text']}"
        )
    context = "\n\n".join(context_blocks)
    system = (
        "You are MediBot, an internal healthcare assistant. Answer only from the provided context. "
        "If the answer is unavailable, say so. Always cite sources as [Source 1], [Source 2]."
    )
    user = f"Role: {role}\nQuestion: {question}\n\nContext:\n{context}"
    answer = chat_completion(system, user, temperature=0.1)
    if answer.startswith("LLM_API_KEY"):
        answer = "LLM_API_KEY is not configured, so here are the top retrieved passages allowed for your role:\n\n" + context
    return answer, top
