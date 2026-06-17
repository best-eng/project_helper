"""Security primitives: HS256 JWT and PBKDF2 password hashing.

Implemented on the Python standard library (`hmac`, `hashlib`) on purpose:
HS256 needs only HMAC-SHA256, so we avoid a dependency on `cryptography` and the
issues that come with it. This service is injected wherever tokens/passwords are
needed (auth use cases, the auth dependency).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets

from .clock import Clock
from .errors import UnauthorizedError


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


class Security:
    def __init__(
        self,
        secret: str,
        clock: Clock,
        *,
        expires_minutes: int = 60 * 24 * 7,
        pbkdf2_iterations: int = 200_000,
    ) -> None:
        self._secret = secret.encode("utf-8")
        self._clock = clock
        self._expires_seconds = expires_minutes * 60
        self._iterations = pbkdf2_iterations

    # ------------------------------------------------------------------ JWT
    def create_access_token(self, subject: str, extra: dict | None = None) -> str:
        issued_at = int(self._clock.now().timestamp())
        payload: dict = {
            "sub": subject,
            "iat": issued_at,
            "exp": issued_at + self._expires_seconds,
        }
        if extra:
            payload.update(extra)
        header = {"alg": "HS256", "typ": "JWT"}
        segments = [
            _b64u_encode(json.dumps(header, separators=(",", ":")).encode("utf-8")),
            _b64u_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")),
        ]
        signing_input = ".".join(segments).encode("ascii")
        signature = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
        segments.append(_b64u_encode(signature))
        return ".".join(segments)

    def decode_access_token(self, token: str) -> dict:
        try:
            header_b64, payload_b64, signature_b64 = token.split(".")
        except ValueError as exc:
            raise UnauthorizedError("Malformed token") from exc

        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
        try:
            actual = _b64u_decode(signature_b64)
        except Exception as exc:  # noqa: BLE001
            raise UnauthorizedError("Malformed token signature") from exc
        if not hmac.compare_digest(expected, actual):
            raise UnauthorizedError("Invalid token signature")

        try:
            payload = json.loads(_b64u_decode(payload_b64))
        except Exception as exc:  # noqa: BLE001
            raise UnauthorizedError("Malformed token payload") from exc

        exp = payload.get("exp")
        if exp is None or int(self._clock.now().timestamp()) >= int(exp):
            raise UnauthorizedError("Token expired")
        return payload

    # ------------------------------------------------------------ passwords
    def hash_password(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, self._iterations)
        return f"pbkdf2_sha256${self._iterations}${_b64u_encode(salt)}${_b64u_encode(derived)}"

    def verify_password(self, password: str, stored: str) -> bool:
        try:
            algorithm, iterations, salt_b64, hash_b64 = stored.split("$")
            if algorithm != "pbkdf2_sha256":
                return False
            salt = _b64u_decode(salt_b64)
            expected = _b64u_decode(hash_b64)
            derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
            return hmac.compare_digest(derived, expected)
        except Exception:  # noqa: BLE001
            return False
