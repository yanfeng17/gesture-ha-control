import base64
import hashlib
import hmac
import json
import os
import secrets

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTH_FILE = os.path.join(ROOT_DIR, "data", "auth.json")
PBKDF2_ITERATIONS = 120000
SALT_BYTES = 16


def _hash_password(password, salt_bytes):
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        PBKDF2_ITERATIONS,
    )
    return base64.b64encode(digest).decode("ascii")


def load_auth():
    if not os.path.exists(AUTH_FILE):
        return None
    try:
        with open(AUTH_FILE, "r", encoding="utf-8") as file_handle:
            data = json.load(file_handle)
    except Exception:
        return None

    if not isinstance(data, dict):
        return None
    if not data.get("username"):
        return None
    if data.get("password_hash") and data.get("salt"):
        return data
    return None


def save_auth(username, password):
    os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)
    salt = secrets.token_bytes(SALT_BYTES)
    data = {
        "username": username,
        "salt": base64.b64encode(salt).decode("ascii"),
        "password_hash": _hash_password(password, salt),
    }
    with open(AUTH_FILE, "w", encoding="utf-8") as file_handle:
        json.dump(data, file_handle)
    return data


def verify_credentials(auth_data, username, password):
    if not auth_data or not username or not password:
        return False
    if username != auth_data.get("username"):
        return False
    try:
        salt = base64.b64decode(auth_data["salt"])
    except Exception:
        return False
    expected = auth_data.get("password_hash", "")
    actual = _hash_password(password, salt)
    return hmac.compare_digest(actual, expected)
