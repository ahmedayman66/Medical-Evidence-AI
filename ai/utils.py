"""
Unified utility functions for medical-evidence-rag:
- File I/O (JSON, JSONL, YAML, NPZ) with automatic directory creation and UTF-8 encoding
- Clinical text normalization and token estimation
- Structured console logging with UTF-8 support
"""

from __future__ import annotations

import io
import json
import logging
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any
import numpy as np
import yaml

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
elif sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True
    )

TOKEN_PATTERN = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)
ARABIC_DIACRITICS_PATTERN = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")


# ============================================================
# LOGGING
# ============================================================

def setup_logger(
    name: str = "medical_evidence_rag",
    level: str = "INFO",
    log_format: str = "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
) -> logging.Logger:
    """Configure and return a structured logger."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(log_format))
        logger.addHandler(handler)

    return logger


# ============================================================
# I/O UTILITIES
# ============================================================

def ensure_dir(path: Path) -> Path:
    """Ensure parent directory exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def load_json(path: Path | str) -> Any:
    """Load JSON file with UTF-8 encoding."""
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data: Any, path: Path | str, indent: int = 2) -> None:
    """Save data to JSON file with UTF-8 encoding and auto directory creation."""
    p = ensure_dir(Path(path))
    with p.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def load_jsonl(path: Path | str) -> list[dict[str, Any]]:
    """Load JSONL file with UTF-8 encoding, ignoring empty lines."""
    p = Path(path)
    records = []
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    return records


def save_jsonl(records: list[dict[str, Any]], path: Path | str) -> None:
    """Save records to JSONL file with UTF-8 encoding and auto directory creation."""
    p = ensure_dir(Path(path))
    with p.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_yaml(path: Path | str) -> dict[str, Any]:
    """Load YAML file with UTF-8 encoding."""
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_yaml(data: dict[str, Any], path: Path | str) -> None:
    """Save dictionary to YAML file with UTF-8 encoding and auto directory creation."""
    p = ensure_dir(Path(path))
    with p.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, default_flow_style=False, allow_unicode=True)


def load_npz_embeddings(path: Path | str) -> tuple[np.ndarray, list[str]]:
    """
    Load compressed NPZ embeddings and chunk IDs.
    Returns (embeddings_2d_array, chunk_ids_list).
    """
    p = Path(path)
    data = np.load(p)
    embeddings = np.asarray(data["embeddings"], dtype=np.float32)
    chunk_ids = [str(x) for x in data["chunk_ids"]]
    return embeddings, chunk_ids


def save_npz_embeddings(
    embeddings: np.ndarray,
    chunk_ids: list[str],
    path: Path | str,
) -> None:
    """Save compressed NPZ embeddings and chunk IDs with auto directory creation."""
    p = ensure_dir(Path(path))
    np.savez_compressed(
        p,
        embeddings=np.asarray(embeddings, dtype=np.float32),
        chunk_ids=np.asarray(chunk_ids, dtype=str),
    )


# ============================================================
# TEXT UTILITIES
# ============================================================

def normalize_whitespace(text: str) -> str:
    """Collapse multiple spaces and trim."""
    return re.sub(r"\s+", " ", text).strip()


def normalize_arabic_text(text: str) -> str:
    """
    Conservative Arabic normalization:
    - Normalizes Unicode (NFKC)
    - Removes diacritics / tashkeel
    - Normalizes Alef variants (أ, إ, آ -> ا)
    - Normalizes Alef Maqsura (ى -> ي)
    - Preserves Taa Marbuta (ة)
    """
    text = unicodedata.normalize("NFKC", text)
    text = ARABIC_DIACRITICS_PATTERN.sub("", text)
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    text = text.replace("ى", "ي")
    return text


def estimate_tokens(text: str) -> int:
    """
    Fast rule-based token count estimate for clinical English/Arabic text.
    """
    if not text:
        return 0
    words = TOKEN_PATTERN.findall(text)
    return max(1, int(len(words) * 1.15))
