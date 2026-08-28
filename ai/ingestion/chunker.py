from __future__ import annotations

from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class ChunkingConfig:
    """
    Controls section-aware chunk construction.

    overlap_tokens is applied at logical ContentUnit boundaries.
    We never split a recommendation just to create overlap.
    """

    min_tokens: int = 400
    target_tokens: int = 600
    max_tokens: int = 800
    overlap_tokens: int = 0

    def __post_init__(self) -> None:
        if self.min_tokens <= 0:
            raise ValueError(
                "min_tokens must be > 0"
            )

        if self.target_tokens < self.min_tokens:
            raise ValueError(
                "target_tokens must be >= min_tokens"
            )

        if self.max_tokens < self.target_tokens:
            raise ValueError(
                "max_tokens must be >= target_tokens"
            )

        if self.overlap_tokens < 0:
            raise ValueError(
                "overlap_tokens must be >= 0"
            )

        if self.overlap_tokens >= self.max_tokens:
            raise ValueError(
                "overlap_tokens must be < max_tokens"
            )


DEFAULT_CHUNKING_CONFIG = ChunkingConfig(
    min_tokens=400,
    target_tokens=700,
    max_tokens=800,
    overlap_tokens=75,
)


MIN_TOKENS = DEFAULT_CHUNKING_CONFIG.min_tokens
TARGET_TOKENS = DEFAULT_CHUNKING_CONFIG.target_tokens
MAX_TOKENS = DEFAULT_CHUNKING_CONFIG.max_tokens

@dataclass
class ContentUnit:
    """
    Smallest logical unit used during chunk construction.

    Usually:
    - one full recommendation
    - or section-level supporting/preamble content
    """

    text: str

    section_number: str | None
    section_title: str

    page_numbers: list[int]

    recommendation_ids: list[str] = field(
        default_factory=list
    )

    kind: str = "section_content"

    @property
    def token_count(self) -> int:
        return estimate_tokens(self.text)

@dataclass
class Chunk:

    document_id: str

    section_number: str | None
    section_title: str

    text: str

    page_numbers: list[int]

    recommendation_ids: list[str]

    token_count: int

    chunk_index: int

    split_recommendation: bool = False

    content_type: str = "supporting"


def estimate_tokens(text: str) -> int:
    """
    Lightweight token-count estimate.

    For Day 1 we deliberately avoid coupling the chunker
    to a specific tokenizer.

    Day 2 will evaluate chunk sizes against the actual
    retrieval/embedding stack.
    """

    return len(
        re.findall(
            r"\S+",
            text,
        )
    )


def normalize_text(text: str) -> str:
    """
    Normalize whitespace while preserving paragraphs.
    """

    lines = [
        line.rstrip()
        for line in text.splitlines()
    ]

    text = "\n".join(lines)

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    return text.strip()


def merge_unique(
    first: list[int],
    second: list[int],
) -> list[int]:
    """
    Merge values while preserving order.
    """

    result = list(first)

    for value in second:
        if value not in result:
            result.append(value)

    return result


# ============================================================
# OVERSIZED UNIT SPLITTING
# ============================================================


def split_text_by_lines(
    text: str,
    max_tokens: int,
) -> list[str]:
    """
    Split an oversized logical unit by lines.

    Used only when a single recommendation/content unit
    itself exceeds MAX_TOKENS.

    We preserve order and never cross section boundaries.
    """

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    pieces: list[str] = []

    current_lines: list[str] = []
    current_tokens = 0

    for line in lines:

        line_tokens = estimate_tokens(line)

        # A single line can itself exceed the limit.
        if (
            line_tokens > max_tokens
            and not current_lines
        ):
            pieces.append(line)
            continue

        # Adding this line would exceed the limit.
        if (
            current_lines
            and current_tokens + line_tokens > max_tokens
        ):
            pieces.append(
                "\n".join(current_lines)
            )

            current_lines = []
            current_tokens = 0

        current_lines.append(line)
        current_tokens += line_tokens

    if current_lines:
        pieces.append(
            "\n".join(current_lines)
        )

    return pieces


# ============================================================
# CHUNK CREATION
# ============================================================


def make_chunk(
    units: list[ContentUnit],
    document_id: str,
    chunk_index: int,
    split_recommendation: bool = False,
) -> Chunk:

    if not units:
        raise ValueError(
            "Cannot create chunk from empty units."
        )

    text_parts = [
        normalize_text(unit.text)
        for unit in units
        if unit.text.strip()
    ]

    text = "\n\n".join(text_parts)

    page_numbers: list[int] = []
    recommendation_ids: list[str] = []

    for unit in units:

        page_numbers = merge_unique(
            page_numbers,
            unit.page_numbers,
        )

        recommendation_ids = merge_unique(
            recommendation_ids,
            unit.recommendation_ids,
        )

    first_unit = units[0]

    has_recommendation = any(
        unit.kind == "recommendation"
        for unit in units
    )

    return Chunk(
        document_id=document_id,
        section_number=first_unit.section_number,
        section_title=first_unit.section_title,
        text=text,
        page_numbers=page_numbers,
        recommendation_ids=recommendation_ids,
        token_count=estimate_tokens(text),
        chunk_index=chunk_index,
        split_recommendation=split_recommendation,
        content_type=(
            "recommendation"
            if has_recommendation
            else "supporting"
        ),
    )


# ============================================================
# SECTION SEGMENT → CONTENT UNITS
# ============================================================


def build_content_units(
    segments: list[dict],
) -> list[ContentUnit]:
    """
    Convert section segments into logical content units.

    A recommendation starts a new logical unit.

    Text before the first recommendation remains section content.

    A recommendation is allowed to continue across pages until
    the next recommendation or section begins.
    """

    units: list[ContentUnit] = []

    current_unit_lines: list[str] = []

    current_recommendation_id: str | None = None

    current_pages: list[int] = []

    current_section_number: str | None = None
    current_section_title = ""

    def flush_current_unit() -> None:
        nonlocal current_unit_lines
        nonlocal current_recommendation_id
        nonlocal current_pages

        if not current_unit_lines:
            return

        text = normalize_text(
            "\n".join(
                current_unit_lines
            )
        )

        if text:
            units.append(
                ContentUnit(
                    text=text,
                    section_number=current_section_number,
                    section_title=current_section_title,
                    page_numbers=current_pages.copy(),
                    recommendation_ids=(
                        [current_recommendation_id]
                        if current_recommendation_id
                        else []
                    ),
                    kind=(
                        "recommendation"
                        if current_recommendation_id
                        else "section_content"
                    ),
                )
            )

        current_unit_lines = []
        current_recommendation_id = None
        current_pages = []

    for segment in segments:

        section_number = segment.get(
            "section_number"
        )

        section_title = segment[
            "section_title"
        ]

        # ----------------------------------------------------
        # Section boundary
        # ----------------------------------------------------

        if (
            current_section_number != section_number
            or current_section_title != section_title
        ):
            flush_current_unit()

            current_section_number = section_number
            current_section_title = section_title

        lines = segment["text"].splitlines()

        page_number = segment["page_number"]

        # ----------------------------------------------------
        # Recommendation starts on this page
        # ----------------------------------------------------

        recommendation_starts = {
            recommendation["start_line"]: recommendation
            for recommendation in segment.get(
                "recommendations",
                [],
            )
        }

        for line_number, line in enumerate(
            lines,
            start=segment["start_line"],
        ):

            recommendation = recommendation_starts.get(
                line_number
            )

            if recommendation:

                # Finish previous logical unit.
                flush_current_unit()

                current_recommendation_id = (
                    recommendation[
                        "recommendation_id"
                    ]
                )

                current_unit_lines = [line]

                current_pages = [page_number]

                continue

            if line.strip():

                current_unit_lines.append(line)

                if page_number not in current_pages:
                    current_pages.append(page_number)

    # Final unit.
    flush_current_unit()

    return units


def remove_heading_only_units(
    units: list[ContentUnit],
) -> list[ContentUnit]:
    """
    Remove tiny units that contain only structural headings.

    Examples:
        "3 Recommendations"
        "6 Implementation tools"

    These are useful as hierarchy metadata, but should not
    become standalone retrieval chunks.
    """

    filtered: list[ContentUnit] = []

    for unit in units:

        if unit.recommendation_ids:
            filtered.append(unit)
            continue

        if unit.token_count >= 20:
            filtered.append(unit)

    return filtered


# ============================================================
# SECTION GROUPING
# ============================================================


def group_segments_by_section(
    segments: list[dict],
) -> dict[
    tuple[str | None, str],
    list[dict],
]:
    """
    Group page-level section segments by logical section.
    """

    grouped: dict[
        tuple[str | None, str],
        list[dict],
    ] = {}

    for segment in segments:

        key = (
            segment.get("section_number"),
            segment["section_title"],
        )

        grouped.setdefault(
            key,
            [],
        ).append(segment)

    for key in grouped:

        grouped[key].sort(
            key=lambda item: (
                item["page_number"],
                item["start_line"],
            )
        )

    return grouped


def select_overlap_units(
    units: list[ContentUnit],
    overlap_tokens: int,
) -> list[ContentUnit]:
    """
    Select trailing logical units from a completed chunk
    to seed the next chunk.

    We overlap complete logical units only.
    This avoids cutting recommendation text arbitrarily.
    """

    if overlap_tokens <= 0:
        return []

    selected: list[ContentUnit] = []
    total = 0

    for unit in reversed(units):

        unit_tokens = unit.token_count

        if (
            selected
            and total + unit_tokens > overlap_tokens
        ):
            break

        if not selected and unit_tokens > overlap_tokens:
            # Cannot split a logical unit just to create overlap.
            return []

        selected.insert(
            0,
            unit,
        )

        total += unit_tokens

        if total >= overlap_tokens:
            break

    return selected


def pack_units_into_chunks(
    units: list[ContentUnit],
    document_id: str,
    config: ChunkingConfig = DEFAULT_CHUNKING_CONFIG,
    starting_index: int = 1,
) -> list[Chunk]:
    """
    Pack logical units into section-aware chunks.

    Rules:
    - never cross section boundaries
    - keep recommendations intact whenever possible
    - target approximately config.target_tokens
    - hard maximum config.max_tokens
    - split only oversized logical units
    - overlap only at complete ContentUnit boundaries
    """

    chunks: list[Chunk] = []

    chunk_index = starting_index

    current_units: list[ContentUnit] = []
    current_tokens = 0

    pending_overlap: list[ContentUnit] = []

    i = 0

    while i < len(units):

        unit = units[i]
        unit_tokens = unit.token_count

        # ----------------------------------------------------
        # Seed next chunk with overlap when requested.
        # ----------------------------------------------------

        if not current_units and pending_overlap:

            current_units = [
                ContentUnit(
                    text=u.text,
                    section_number=u.section_number,
                    section_title=u.section_title,
                    page_numbers=u.page_numbers.copy(),
                    recommendation_ids=u.recommendation_ids.copy(),
                    kind=u.kind,
                )
                for u in pending_overlap
            ]

            current_tokens = sum(
                u.token_count
                for u in current_units
            )

            pending_overlap = []

        # ----------------------------------------------------
        # Oversized logical unit
        # ----------------------------------------------------

        if unit_tokens > config.max_tokens:

            preamble_units: list[ContentUnit] = []

            accumulated_tokens = sum(
                u.token_count
                for u in current_units
            )

            has_recommendations = any(
                u.recommendation_ids
                for u in current_units
            )

            same_section = all(
                u.section_number == unit.section_number
                and u.section_title == unit.section_title
                for u in current_units
            )

            if (
                current_units
                and accumulated_tokens < config.min_tokens
                and not has_recommendations
                and same_section
            ):
                preamble_units = current_units
                current_units = []
                current_tokens = 0

            elif current_units:

                chunks.append(
                    make_chunk(
                        current_units,
                        document_id,
                        chunk_index,
                    )
                )

                pending_overlap = (
                    select_overlap_units(
                        current_units,
                        config.overlap_tokens,
                    )
                )

                chunk_index += 1

                current_units = []
                current_tokens = 0

            # ------------------------------------------------
            # Split oversized unit
            # ------------------------------------------------

            prefix_text = ""

            if preamble_units:

                prefix_text = "\n\n".join(
                    normalize_text(u.text)
                    for u in preamble_units
                    if u.text.strip()
                )

            split_source = (
                f"{prefix_text}\n\n{unit.text}"
                if prefix_text
                else unit.text
            )

            split_parts = split_text_by_lines(
                split_source,
                config.max_tokens,
            )

            for part_index, part in enumerate(
                split_parts
            ):

                split_unit = ContentUnit(
                    text=part,
                    section_number=unit.section_number,
                    section_title=unit.section_title,
                    page_numbers=merge_unique(
                        [
                            page
                            for u in preamble_units
                            for page in u.page_numbers
                        ],
                        unit.page_numbers,
                    ),
                    recommendation_ids=(
                        unit.recommendation_ids.copy()
                    ),
                    kind=unit.kind,
                )

                chunks.append(
                    make_chunk(
                        units=[split_unit],
                        document_id=document_id,
                        chunk_index=chunk_index,
                        split_recommendation=(
                            bool(
                                unit.recommendation_ids
                            )
                            and len(split_parts) > 1
                        ),
                    )
                )

                chunk_index += 1

            # The oversized unit is fully consumed.
            i += 1

            # We intentionally do not duplicate overlap inside a
            # split recommendation because splitting already preserves
            # logical continuity and arbitrary overlap could duplicate
            # clinical recommendation content excessively.

            pending_overlap = []

            continue

        # ----------------------------------------------------
        # Start chunk
        # ----------------------------------------------------

        if not current_units:

            current_units = [unit]
            current_tokens = unit_tokens

            i += 1

            continue

        # ----------------------------------------------------
        # Try adding current unit.
        #
        # IMPORTANT: target_tokens is a real soft boundary.
        # Once the current chunk reaches min_tokens, we close it
        # before adding a unit that would push the chunk past the
        # target. max_tokens remains the hard ceiling.
        # ----------------------------------------------------

        proposed_tokens = current_tokens + unit_tokens

        # 1) Hard ceiling: never cross max_tokens.
        if proposed_tokens > config.max_tokens:
            pass

        # 2) Soft target: after reaching min_tokens, prefer closing
        #    before the next logical unit would exceed target_tokens.
        elif (
            current_tokens >= config.min_tokens
            and proposed_tokens > config.target_tokens
        ):
            pass

        else:
            current_units.append(unit)
            current_tokens = proposed_tokens
            i += 1
            continue

        # ----------------------------------------------------
        # Current unit doesn't fit the target/max policy.
        # Flush current chunk and retry the same unit in the next
        # chunk.
        # ----------------------------------------------------

        chunks.append(
            make_chunk(
                current_units,
                document_id,
                chunk_index,
            )
        )

        pending_overlap = (
            select_overlap_units(
                current_units,
                config.overlap_tokens,
            )
        )

        chunk_index += 1

        current_units = []
        current_tokens = 0

    # Do NOT increment i.
    # The current unit must be processed again
    # in the newly started chunk.

    if current_units:

        chunks.append(
            make_chunk(
                current_units,
                document_id,
                chunk_index,
            )
        )

    return chunks