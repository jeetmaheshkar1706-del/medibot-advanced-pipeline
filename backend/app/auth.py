import base64, hashlib, hmac, json, time
from app.config import settings

USERS = {
    "dr.mehta": {"password": "doctor", "role": "doctor"},
    "nurse.priya": {"password": "nurse", "role": "nurse"},
    "billing.ravi": {"password": "billing_executive", "role": "billing_executive"},
    "tech.anand": {"password": "technician", "role": "technician"},
    "admin.sys": {"password": "admin", "role": "admin"},
}

def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")

def _unb64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))

def create_token(username: str, role: str) -> str:
    payload = {"sub": username, "role": role, "iat": int(time.time())}
    body = _b64(json.dumps(payload).encode())
    sig = hmac.new(settings.app_secret.encode(), body.encode(), hashlib.sha256).digest()
    return f"{body}.{_b64(sig)}"

def verify_token(token: str) -> dict:
    try:
        body, sig = token.split(".")
        expected = _b64(hmac.new(settings.app_secret.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            raise ValueError("bad signature")
        return json.loads(_unb64(body))
    except Exception as exc:
        raise ValueError("Invalid token") from exc

def login(username: str, password: str) -> dict | None:
    user = USERS.get(username)
    if not user or user["password"] != password:
        return None
    return {"token": create_token(username, user["role"]), "role": user["role"], "username": username}
