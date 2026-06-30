from openai import OpenAI
from app.config import settings

_client = None

def client():
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.llm_api_key or "EMPTY", base_url=settings.llm_base_url)
    return _client

def chat_completion(system: str, user: str, temperature: float = 0.1) -> str:
    if not settings.llm_api_key or settings.llm_api_key == "replace_me":
        return "LLM_API_KEY is not configured. Set it in backend/.env to enable generated answers."
    response = client().chat.completions.create(
        model=settings.llm_model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=temperature,
    )
    return response.choices[0].message.content or ""
