"""
Pure-Python Typed Data Models for Multi-Tenant SaaS Persistence.
Compatible across all Python versions with zero dependency conflicts.
"""

from __future__ import annotations

import datetime
from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class OrganizationRecord:
    id: str
    name: str
    tier: str = "clinical_pro"
    daily_quota: int = 1000
    created_at: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())


@dataclass
class UserRecord:
    id: str
    organization_id: str
    email: str
    hashed_password: str
    full_name: str
    role: str = "clinician"
    is_active: bool = True
    created_at: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())


@dataclass
class ApiKeyRecord:
    id: str
    organization_id: str
    key_hash: str
    key_prefix: str
    name: str
    tier: str = "clinical_pro"
    daily_quota: int = 1000
    queries_used_today: int = 0
    total_queries: int = 0
    total_latency_ms: float = 0.0
    last_used_at: Optional[str] = None
    last_reset_day: str = ""
    is_active: bool = True
    created_at: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())


@dataclass
class ConversationRecord:
    id: str
    organization_id: str
    user_id: Optional[str]
    title: str = "Clinical Consultation"
    domain: str = "hypertension"
    created_at: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())


@dataclass
class MessageRecord:
    id: str
    conversation_id: str
    role: str
    content: str
    status: str = "answered"
    confidence_level: Optional[str] = None
    confidence_reason: Optional[str] = None
    claims_json: Optional[str] = None
    citations_json: Optional[str] = None
    latency_ms: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())


@dataclass
class QueryAuditRecord:
    id: str
    organization_id: str
    api_key_id: Optional[str]
    query_text: str
    status: str
    confidence_level: Optional[str] = None
    citations_count: int = 0
    latency_ms: float = 0.0
    client_ip: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())


@dataclass
class CustomCorpusRecord:
    id: str
    organization_id: str
    name: str
    description: Optional[str] = None
    domain: str = "clinical_protocols"
    document_count: int = 0
    chunk_count: int = 0
    status: str = "ready"
    created_at: str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())
