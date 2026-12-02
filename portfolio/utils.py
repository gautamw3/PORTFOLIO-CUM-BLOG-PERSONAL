import base64
import hashlib

import requests
from django.conf import settings
from cryptography.fernet import Fernet, InvalidToken


def _legacy_skill_reference_key():
    key_material = getattr(settings, "SKILL_ID_FERNET_KEY", None) or settings.SECRET_KEY
    digest = hashlib.sha256(str(key_material).encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def decrypt_legacy_skill_id(encrypted_skill_id):
    try:
        plain_value = Fernet(_legacy_skill_reference_key()).decrypt(
            encrypted_skill_id.encode("ascii")
        )
        return int(plain_value.decode("utf-8"))
    except (InvalidToken, ValueError, UnicodeError, AttributeError):
        raise ValueError("Invalid technology reference")


def validate_turnstile(token, secret, remoteip=None):
    url = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

    data = {"secret": secret, "response": token}

    if remoteip:
        data["remoteip"] = remoteip

    try:
        response = requests.post(url, data=data, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Turnstile validation error: {e}")
        return {"success": False, "error-codes": ["internal-error"]}
