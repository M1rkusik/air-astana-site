import hashlib
import hmac
import base64
import json
import time
from fastapi import Header, HTTPException
from app import config

def hash_password(password: str, salt: str = "kc_salt_2026") -> str:
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000
    )
    return base64.b64encode(hashed).decode("utf-8")

def verify_password(plain_password: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_password(plain_password), stored_hash)


def create_access_token(user_id: int, username: str, role: str, expires_in: int = 28800) -> str:
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "exp": int(time.time()) + expires_in
    }
    payload_bytes = json.dumps(payload).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("utf-8")
    signature = hmac.new(
        config.SECRET_KEY.encode("utf-8"),
        payload_b64.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()
    return payload_b64 + "." + signature


def decode_access_token(token: str) -> dict:
    try:
        parts = token.split(".")
        if len(parts) != 2:
            raise ValueError("Неверный формат токена")
        payload_b64, signature = parts[0], parts[1]
        expected_sig = hmac.new(
            config.SECRET_KEY.encode("utf-8"),
            payload_b64.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(signature, expected_sig):
            raise ValueError("Подпись токена недействительна")
        payload_json = base64.urlsafe_b64decode(payload_b64.encode("utf-8")).decode("utf-8")
        payload = json.loads(payload_json)
        if payload.get("exp", 0) < int(time.time()):
            raise ValueError("Срок действия токена истёк")
        return payload
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Ошибка авторизации: " + str(exc))


def get_current_user(authorization: str = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Требуется авторизация (отсутствует токен)")
    token = authorization.replace("Bearer ", "", 1).strip()
    return decode_access_token(token)


def require_admin(authorization: str = Header(None)) -> dict:
    user_data = get_current_user(authorization)
    if user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещён: требуются права администратора")
    return user_data