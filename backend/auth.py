"""
SaaS Multi-Tenant Authentication, Rate Limiting & Usage Tracking Module.

Provides:
1. API Key verification (Header: X-API-Key or Bearer token)
2. Tiered Rate Limiting & Quotas (Starter, Clinical Pro, Hospital Enterprise)
3. Usage Analytics (Query counts, total tokens, latency averages)
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from fastapi import Depends, Header, HTTPException, Request, status

logger = logging.getLogger(__name__)


class SubscriptionTier(str, Enum):
    DEMO = "demo"
    STARTER = "starter"
    CLINICAL_PRO = "clinical_pro"
    ENTERPRISE = "enterprise"


@dataclass
class ApiKeyInfo:
    key: str
    owner_name: str
    organization: str
    tier: SubscriptionTier
    daily_quota: int
    created_at: str
    queries_used_today: int = 0
    total_queries: int = 0
    total_latency_ms: float = 0.0
    last_reset_day: str = ""

    def check_and_increment_quota(self) -> bool:
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self.last_reset_day != today_str:
            self.last_reset_day = today_str
            self.queries_used_today = 0

        if self.daily_quota > 0 and self.queries_used_today >= self.daily_quota:
            return False

        self.queries_used_today += 1
        self.total_queries += 1
        return True

    def record_latency(self, latency_ms: float) -> None:
        self.total_latency_ms += latency_ms

    @property
    def remaining_quota(self) -> int:
        if self.daily_quota < 0:
            return 999999  # Unlimited
        return max(0, self.daily_quota - self.queries_used_today)

    def to_dict(self) -> dict[str, Any]:
        avg_latency = (
            round(self.total_latency_ms / self.total_queries, 1)
            if self.total_queries > 0
            else 0.0
        )
        return {
            "key": self.key[:8] + "..." + self.key[-4:],
            "owner_name": self.owner_name,
            "organization": self.organization,
            "tier": self.tier.value,
            "daily_quota": self.daily_quota,
            "queries_used_today": self.queries_used_today,
            "remaining_quota": self.remaining_quota,
            "total_queries": self.total_queries,
            "avg_latency_ms": avg_latency,
            "created_at": self.created_at,
        }


# Pre-seeded global API Keys Registry (Thread-safe in-memory store)
API_KEYS_STORE: dict[str, ApiKeyInfo] = {
    "med_demo_live_2026": ApiKeyInfo(
        key="med_demo_live_2026",
        owner_name="Clinical Demo User",
        organization="Public Healthcare Evaluation",
        tier=SubscriptionTier.CLINICAL_PRO,
        daily_quota=1000,
        created_at=datetime.now(timezone.utc).isoformat(),
        last_reset_day=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    ),
    "med_starter_sample": ApiKeyInfo(
        key="med_starter_sample",
        owner_name="Dr. Sample Physician",
        organization="Community Health Clinic",
        tier=SubscriptionTier.STARTER,
        daily_quota=50,
        created_at=datetime.now(timezone.utc).isoformat(),
        last_reset_day=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    ),
    "med_enterprise_hospital": ApiKeyInfo(
        key="med_enterprise_hospital",
        owner_name="University Hospital NHS Trust",
        organization="Cardiology & Primary Care",
        tier=SubscriptionTier.ENTERPRISE,
        daily_quota=-1,  # Unlimited
        created_at=datetime.now(timezone.utc).isoformat(),
        last_reset_day=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    ),
}


def generate_new_api_key(
    owner_name: str,
    organization: str,
    tier: SubscriptionTier = SubscriptionTier.CLINICAL_PRO,
) -> ApiKeyInfo:
    """Generate and register a new tenant API Key."""
    raw_token = "med_" + secrets.token_urlsafe(18).replace("-", "").replace("_", "")
    quota_map = {
        SubscriptionTier.DEMO: 20,
        SubscriptionTier.STARTER: 50,
        SubscriptionTier.CLINICAL_PRO: 1000,
        SubscriptionTier.ENTERPRISE: -1,
    }
    info = ApiKeyInfo(
        key=raw_token,
        owner_name=owner_name,
        organization=organization,
        tier=tier,
        daily_quota=quota_map.get(tier, 1000),
        created_at=datetime.now(timezone.utc).isoformat(),
        last_reset_day=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    )
    API_KEYS_STORE[raw_token] = info
    return info


JWT_SECRET = os.environ.get("JWT_SECRET", "med_jwt_super_secret_clinical_ai_2026")


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _base64url_decode(data: str) -> bytes:
    padding = 4 - (len(data) % 4)
    if padding != 4:
        data += "=" * padding
    return base64.urlsafe_b64decode(data.encode("utf-8"))


def create_jwt_token(payload: dict[str, Any], expires_in_seconds: int = 86400 * 14) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload_copy = dict(payload)
    payload_copy["exp"] = int(time.time()) + expires_in_seconds
    payload_copy["iat"] = int(time.time())

    header_encoded = _base64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_encoded = _base64url_encode(json.dumps(payload_copy, separators=(",", ":")).encode("utf-8"))

    signing_input = f"{header_encoded}.{payload_encoded}"
    signature = hmac.new(JWT_SECRET.encode("utf-8"), signing_input.encode("utf-8"), hashlib.sha256).digest()
    signature_encoded = _base64url_encode(signature)

    return f"{signing_input}.{signature_encoded}"


def decode_jwt_token(token: str) -> dict[str, Any]:
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            raise ValueError("Malformed token format")

        header_encoded, payload_encoded, signature_encoded = parts
        signing_input = f"{header_encoded}.{payload_encoded}"
        expected_sig = hmac.new(JWT_SECRET.encode("utf-8"), signing_input.encode("utf-8"), hashlib.sha256).digest()

        if not hmac.compare_digest(_base64url_encode(expected_sig), signature_encoded):
            raise ValueError("Signature mismatch")

        payload = json.loads(_base64url_decode(payload_encoded).decode("utf-8"))
        if payload.get("exp") and payload["exp"] < int(time.time()):
            raise ValueError("Token has expired")

        return payload
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_TOKEN", "message": f"Authentication token is invalid: {e}"},
        )


def get_current_user(
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    """Retrieve logged-in user profile from Bearer JWT token."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_AUTH", "message": "Authentication token required."},
        )
    token = authorization[7:].strip() if authorization.lower().startswith("bearer ") else authorization.strip()
    payload = decode_jwt_token(token)
    user_id = payload.get("sub") or payload.get("user_id")

    from backend.database import DatabaseRepository

    user = DatabaseRepository.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "USER_NOT_FOUND", "message": "User account associated with token not found."},
        )
    return user


def get_current_user_optional(
    authorization: str | None = Header(default=None),
) -> dict[str, Any] | None:
    """Retrieve logged-in user profile from Bearer JWT token if present."""
    if not authorization:
        return None
    try:
        token = authorization[7:].strip() if authorization.lower().startswith("bearer ") else authorization.strip()
        payload = decode_jwt_token(token)
        user_id = payload.get("sub") or payload.get("user_id")
        from backend.database import DatabaseRepository
        return DatabaseRepository.get_user_by_id(user_id)
    except Exception:
        return None


def get_current_admin(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Ensure user has admin privileges."""
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Admin privileges required to access this resource."},
        )
    return current_user


def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
) -> ApiKeyInfo:
    """
    Validate API Key from Header (X-API-Key or Bearer token).
    Supports API keys, JWT bearer tokens, and seamless demo key fallback.
    """
    token = x_api_key
    if not token and authorization:
        if authorization.lower().startswith("bearer "):
            token = authorization[7:].strip()
        else:
            token = authorization.strip()

    if not token:
        token = "med_demo_live_2026"

    key_info = API_KEYS_STORE.get(token)
    if key_info:
        allowed = key_info.check_and_increment_quota()
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "code": "RATE_LIMIT_EXCEEDED",
                    "message": f"Daily query quota ({key_info.daily_quota}/day) exceeded for tier '{key_info.tier.value}'. Upgrade to Enterprise for unlimited access.",
                    "tier": key_info.tier.value,
                    "quota": key_info.daily_quota,
                },
            )
        return key_info

    # Check if token is a valid JWT token
    if token and (token.startswith("eyJ") or "." in token):
        try:
            payload = decode_jwt_token(token)
            user_id = payload.get("sub") or payload.get("user_id")
            jwt_key_id = f"jwt_user_{user_id}"
            
            if jwt_key_id not in API_KEYS_STORE:
                from backend.database import DatabaseRepository
                db_user = DatabaseRepository.get_user_by_id(user_id) if user_id else None
                owner = db_user.get("full_name") if db_user else "Authenticated Clinician"
                org = db_user.get("organization_name") if db_user else "Clinical Health Center"
                
                API_KEYS_STORE[jwt_key_id] = ApiKeyInfo(
                    key=token,
                    owner_name=owner,
                    organization=org,
                    tier=SubscriptionTier.CLINICAL_PRO,
                    daily_quota=1000,
                    created_at=datetime.now(timezone.utc).isoformat(),
                    last_reset_day=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                )
            
            user_key_info = API_KEYS_STORE[jwt_key_id]
            user_key_info.check_and_increment_quota()
            return user_key_info
        except Exception:
            pass

    # Seamless fallback to live demo key if token was not recognized
    demo_key = API_KEYS_STORE.get("med_demo_live_2026")
    if demo_key:
        demo_key.check_and_increment_quota()
        return demo_key

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={
            "code": "INVALID_API_KEY",
            "message": f"The provided API key '{token[:10]}...' is invalid or expired. Obtain a valid key from /api/v1/auth/keys.",
        },
    )

