"""
Centralized, typed configuration system for medical-evidence-rag.

Resolves paths relative to the repository root. Loads default.yaml with
environment variable override support.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import yaml
from dotenv import load_dotenv

load_dotenv()

# Base repository root directory (two levels up from ai/configs/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


@dataclass
class ProjectConfig:
    name: str = "medical-evidence-rag"
    version: str = "1.0.0"
    domain: str = "Adult Primary Hypertension"


@dataclass
class PathsConfig:
    raw_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "raw")
    processed_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed")
    reports_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed" / "reports")
    eval_file: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "eval" / "retrieval_eval.json")
    pages_file: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed" / "pages.jsonl")
    page_inventory_file: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed" / "page_inventory.csv")
    section_segments_file: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed" / "section_segments.jsonl")
    chunks_file: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed" / "chunks.jsonl")
    embeddings_file: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed" / "final_embeddings.npz")
    embedding_metadata_file: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "processed" / "final_embedding_metadata.json")
    chroma_db_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "data" / "chroma_db")


@dataclass
class ChunkingSettings:
    config_name: str = "K_400_700_800_75"
    min_tokens: int = 400
    target_tokens: int = 700
    max_tokens: int = 800
    overlap_tokens: int = 75


@dataclass
class IngestionConfig:
    scope_config: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "configs" / "scope.yaml")
    page_scope_config: Path = field(default_factory=lambda: PROJECT_ROOT / "ai" / "configs" / "page_scope.yaml")
    chunking: ChunkingSettings = field(default_factory=ChunkingSettings)



@dataclass
class EmbeddingConfig:
    model_name: str = "BAAI/bge-m3"
    dimension: int = 1024
    normalize_embeddings: bool = True
    similarity_metric: str = "cosine"
    batch_size: int = 16


@dataclass
class DenseRetrievalConfig:
    top_k: int = 10


@dataclass
class BM25Config:
    version: int = 2
    k1: float = 1.5
    b: float = 0.75
    title_weight: float = 0.5
    top_k: int = 10


@dataclass
class RRFConfig:
    k: int = 60
    candidate_top_k: int = 20


@dataclass
class RerankerConfig:
    model_name: str = "BAAI/bge-reranker-v2-m3"
    metadata_aware: bool = True
    recommendation_boost: float = 0.08
    final_top_k: int = 5
    batch_size: int = 32


@dataclass
class RetrievalConfig:
    dense: DenseRetrievalConfig = field(default_factory=DenseRetrievalConfig)
    bm25: BM25Config = field(default_factory=BM25Config)
    rrf: RRFConfig = field(default_factory=RRFConfig)
    reranker: RerankerConfig = field(default_factory=RerankerConfig)


@dataclass
class EvaluationConfig:
    p3_weight: float = 0.60
    p5_weight: float = 0.40
    en_weight: float = 0.50
    ar_weight: float = 0.50


@dataclass
class LoggingConfig:
    level: str = "INFO"
    format: str = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

@dataclass(frozen=True)
class GenerationSettings:
    provider: str = os.getenv(
        "GENERATION_PROVIDER",
        "openai",
    )

    model_name: str = os.getenv(
        "GENERATION_MODEL",
        "gemini-3.5-flash-lite",
    )

    temperature: float = 0.0
    seed: int = int(os.getenv("GENERATION_SEED", "42"))

    max_output_tokens: int = int(os.getenv("MAX_OUTPUT_TOKENS", "4096"))
    llm_timeout: float = float(os.getenv("LLM_TIMEOUT", "30.0"))
    generation_timeout: float = float(os.getenv("GENERATION_TIMEOUT", "45.0"))

    enabled: bool = os.getenv(
        "GENERATION_ENABLED",
        "true",
    ).lower() == "true"


@dataclass
class ApiSettings:
    """FastAPI backend and network configuration."""
    host: str = os.getenv("API_HOST", "0.0.0.0")
    port: int = int(os.getenv("API_PORT", "8000"))
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    request_timeout: float = float(os.getenv("REQUEST_TIMEOUT", "60.0"))
    max_query_length: int = int(os.getenv("MAX_QUERY_LENGTH", "1000"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


@dataclass
class Settings:
    """Master application settings."""
    project: ProjectConfig = field(default_factory=ProjectConfig)
    paths: PathsConfig = field(default_factory=PathsConfig)
    ingestion: IngestionConfig = field(default_factory=IngestionConfig)
    embeddings: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    evaluation: EvaluationConfig = field(default_factory=EvaluationConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    generation: GenerationSettings = field(default_factory=GenerationSettings)
    api: ApiSettings = field(default_factory=ApiSettings)

def _resolve_path(raw_path: str | Path) -> Path:
    p = Path(raw_path)
    if not p.is_absolute():
        return (PROJECT_ROOT / p).resolve()
    return p.resolve()


def load_settings(config_path: Path | str | None = None) -> Settings:
    """
    Load settings from a YAML file, falling back to configs/default.yaml.
    """
    if config_path is None:
        env_path = os.environ.get("CONFIG_PATH")
        if env_path:
            config_path = _resolve_path(env_path)
        else:
            config_path = PROJECT_ROOT / "ai" / "configs" / "default.yaml"
    else:
        config_path = _resolve_path(config_path)


    settings = Settings()

    if not config_path.exists():
        return settings

    with open(config_path, "r", encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f) or {}

    # Project
    if "project" in data:
        p = data["project"]
        settings.project.name = p.get("name", settings.project.name)
        settings.project.version = p.get("version", settings.project.version)
        settings.project.domain = p.get("domain", settings.project.domain)

    # Paths
    if "paths" in data:
        pt = data["paths"]
        settings.paths.raw_dir = _resolve_path(pt.get("raw_dir", settings.paths.raw_dir))
        settings.paths.processed_dir = _resolve_path(pt.get("processed_dir", settings.paths.processed_dir))
        settings.paths.reports_dir = _resolve_path(pt.get("reports_dir", settings.paths.reports_dir))
        settings.paths.eval_file = _resolve_path(pt.get("eval_file", settings.paths.eval_file))
        settings.paths.pages_file = _resolve_path(pt.get("pages_file", settings.paths.pages_file))
        settings.paths.page_inventory_file = _resolve_path(pt.get("page_inventory_file", settings.paths.page_inventory_file))
        settings.paths.section_segments_file = _resolve_path(pt.get("section_segments_file", settings.paths.section_segments_file))
        settings.paths.chunks_file = _resolve_path(pt.get("chunks_file", settings.paths.chunks_file))
        settings.paths.embeddings_file = _resolve_path(pt.get("embeddings_file", settings.paths.embeddings_file))
        settings.paths.embedding_metadata_file = _resolve_path(pt.get("embedding_metadata_file", settings.paths.embedding_metadata_file))
        settings.paths.chroma_db_dir = _resolve_path(pt.get("chroma_db_dir", settings.paths.chroma_db_dir))

    # Ingestion
    if "ingestion" in data:
        ing = data["ingestion"]
        if "scope_config" in ing:
            settings.ingestion.scope_config = _resolve_path(ing["scope_config"])
        if "page_scope_config" in ing:
            settings.ingestion.page_scope_config = _resolve_path(ing["page_scope_config"])
        if "chunking" in ing:
            chk = ing["chunking"]
            settings.ingestion.chunking.config_name = chk.get("config_name", settings.ingestion.chunking.config_name)
            settings.ingestion.chunking.min_tokens = chk.get("min_tokens", settings.ingestion.chunking.min_tokens)
            settings.ingestion.chunking.target_tokens = chk.get("target_tokens", settings.ingestion.chunking.target_tokens)
            settings.ingestion.chunking.max_tokens = chk.get("max_tokens", settings.ingestion.chunking.max_tokens)
            settings.ingestion.chunking.overlap_tokens = chk.get("overlap_tokens", settings.ingestion.chunking.overlap_tokens)

    # Embeddings
    if "embeddings" in data:
        emb = data["embeddings"]
        settings.embeddings.model_name = emb.get("model_name", settings.embeddings.model_name)
        settings.embeddings.dimension = emb.get("dimension", settings.embeddings.dimension)
        settings.embeddings.normalize_embeddings = emb.get("normalize_embeddings", settings.embeddings.normalize_embeddings)
        settings.embeddings.similarity_metric = emb.get("similarity_metric", settings.embeddings.similarity_metric)
        settings.embeddings.batch_size = emb.get("batch_size", settings.embeddings.batch_size)

    # Retrieval
    if "retrieval" in data:
        ret = data["retrieval"]
        if "dense" in ret:
            settings.retrieval.dense.top_k = ret["dense"].get("top_k", settings.retrieval.dense.top_k)
        if "bm25" in ret:
            settings.retrieval.bm25.version = ret["bm25"].get("version", settings.retrieval.bm25.version)
            settings.retrieval.bm25.k1 = ret["bm25"].get("k1", settings.retrieval.bm25.k1)
            settings.retrieval.bm25.b = ret["bm25"].get("b", settings.retrieval.bm25.b)
            settings.retrieval.bm25.title_weight = ret["bm25"].get("title_weight", settings.retrieval.bm25.title_weight)
            settings.retrieval.bm25.top_k = ret["bm25"].get("top_k", settings.retrieval.bm25.top_k)
        if "rrf" in ret:
            settings.retrieval.rrf.k = ret["rrf"].get("k", settings.retrieval.rrf.k)
            settings.retrieval.rrf.candidate_top_k = ret["rrf"].get("candidate_top_k", settings.retrieval.rrf.candidate_top_k)
        if "reranker" in ret:
            settings.retrieval.reranker.model_name = ret["reranker"].get("model_name", settings.retrieval.reranker.model_name)
            settings.retrieval.reranker.metadata_aware = ret["reranker"].get("metadata_aware", settings.retrieval.reranker.metadata_aware)
            settings.retrieval.reranker.recommendation_boost = ret["reranker"].get("recommendation_boost", settings.retrieval.reranker.recommendation_boost)
            settings.retrieval.reranker.final_top_k = ret["reranker"].get("final_top_k", settings.retrieval.reranker.final_top_k)
            settings.retrieval.reranker.batch_size = ret["reranker"].get("batch_size", settings.retrieval.reranker.batch_size)

    # Logging
    if "logging" in data:
        lg = data["logging"]
        settings.logging.level = lg.get("level", settings.logging.level)
        settings.logging.format = lg.get("format", settings.logging.format)

    # Env override for log level
    env_log_level = os.environ.get("LOG_LEVEL")
    if env_log_level:
        settings.logging.level = env_log_level

    return settings


# Global settings singleton
_SETTINGS: Settings | None = None


def get_settings() -> Settings:
    """Return the global Settings instance (lazy loaded)."""
    global _SETTINGS
    if _SETTINGS is None:
        _SETTINGS = load_settings()
    return _SETTINGS
