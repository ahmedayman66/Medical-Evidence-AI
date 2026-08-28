from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Iterable


# ============================================================
# DATA MODELS
# ============================================================


@dataclass
class Recommendation:
    recommendation_id: str
    title: str
    page_number: int
    start_line: int


@dataclass
class SectionContext:
    section_number: str | None
    section_title: str


@dataclass
class SectionSegment:
    """
    A page-level portion belonging to one logical section.

    A logical section may span multiple pages.
    """

    document_id: str
    page_number: int

    section_number: str | None
    section_title: str

    start_line: int
    end_line: int

    text: str

    recommendations: list[Recommendation] = field(
        default_factory=list
    )


# ============================================================
# GENERAL HELPERS
# ============================================================


TOC_DOTTED_LINE_RE = re.compile(
    r"\.{3,}\s*\d+\s*$"
)

PAGE_NUMBER_ONLY_RE = re.compile(
    r"^\s*(?:\d+|[ivxlcdm]+)\s*$",
    re.IGNORECASE,
)

RECOMMENDATION_NUMBER_RE = re.compile(
    r"^\s*\d+(?:\.\d+)*[\.\)]\s+"
)


def normalize_heading_title(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        text,
    ).strip()


def looks_like_toc_line(line: str) -> bool:
    return bool(
        TOC_DOTTED_LINE_RE.search(
            line.strip()
        )
    )


def looks_like_page_number(line: str) -> bool:
    return bool(
        PAGE_NUMBER_ONLY_RE.fullmatch(
            line.strip()
        )
    )


# ============================================================
# NICE
# ============================================================


NICE_SECTION_RE = re.compile(
    r"^\s*(1\.[1-5])\s+(.+?)\s*$"
)

NICE_RECOMMENDATION_RE = re.compile(
    r"^\s*(1\.[1-5]\.\d+)\s+(.+?)\s*$"
)

NICE_SPECIAL_HEADINGS = {
    "Terms used in this guideline",
    "Recommendations for research",
    "Rationale and impact",
    "Context",
}


# ============================================================
# WHO
# ============================================================


WHO_SECTION_RE = re.compile(
    r"^\s*([1-6](?:\.\d)?)\s+([A-Z][A-Za-z0-9].*?)\s*$"
)

WHO_RECOMMENDATION_RE = re.compile(
    r"^\s*(\d+)\.\s+RECOMMENDATION(?:S)?\b\s*(.*)$",
    re.IGNORECASE,
)

WHO_SPECIAL_HEADINGS = {
    "Executive summary",
    "Implementation tools",
}


# ============================================================
# SECTION DETECTION
# ============================================================


def detect_nice_section(
    line: str,
) -> tuple[str, str] | None:

    stripped = line.strip()

    if not stripped or looks_like_toc_line(
        stripped
    ):
        return None

    match = NICE_SECTION_RE.match(
        stripped
    )

    if not match:
        return None

    return (
        match.group(1),
        normalize_heading_title(
            match.group(2)
        ),
    )


def detect_nice_recommendation(
    line: str,
) -> tuple[str, str] | None:

    stripped = line.strip()

    match = NICE_RECOMMENDATION_RE.match(
        stripped
    )

    if not match:
        return None

    return (
        match.group(1),
        normalize_heading_title(
            match.group(2)
        ),
    )


def detect_who_section(
    line: str,
) -> tuple[str, str] | None:

    stripped = line.strip()

    if not stripped or looks_like_toc_line(
        stripped
    ):
        return None

    # "1. RECOMMENDATION ..."
    # is not a section heading.
    if WHO_RECOMMENDATION_RE.match(
        stripped
    ):
        return None

    match = WHO_SECTION_RE.match(
        stripped
    )

    if not match:
        return None

    return (
        match.group(1),
        normalize_heading_title(
            match.group(2)
        ),
    )


def detect_special_heading(
    document_id: str,
    line: str,
    line_number: int,
) -> tuple[None, str] | None:
    """
    Detect non-numbered section headings only when they
    occur near the beginning of a page.

    This prevents repeated footer headings such as
    "IMPLEMENTATION TOOLS" from being detected as
    a new section at the bottom of a page.
    """

    stripped = line.strip()

    # Real special headings in our inspected PDFs occur
    # at or very near the beginning of a page.
    if line_number > 3:
        return None

    headings = (
        NICE_SPECIAL_HEADINGS
        if document_id == "nice_ng136"
        else WHO_SPECIAL_HEADINGS
    )

    for heading in headings:

        if stripped.casefold() == (
            heading.casefold()
        ):
            return None, heading

    return None


def detect_section_start(
    document_id: str,
    line: str,
    line_number: int,
) -> tuple[str | None, str] | None:

    stripped = line.strip()

    if not stripped:
        return None

    if document_id == "nice_ng136":

        result = detect_nice_section(
            stripped
        )

        if result:
            return result

        return detect_special_heading(
            document_id,
            stripped,
            line_number,
        )

    if document_id == "who_hypertension":

        result = detect_who_section(
            stripped
        )

        if result:
            return result

        return detect_special_heading(
            document_id,
            stripped,
            line_number,
        )

    raise ValueError(
        f"Unknown document_id: {document_id}"
    )


# ============================================================
# RECOMMENDATION DETECTION
# ============================================================


def detect_recommendation_start(
    document_id: str,
    line: str,
) -> tuple[str, str] | None:

    stripped = line.strip()

    if not stripped:
        return None

    if document_id == "nice_ng136":

        return detect_nice_recommendation(
            stripped
        )

    if document_id == "who_hypertension":

        match = WHO_RECOMMENDATION_RE.match(
            stripped
        )

        if not match:
            return None

        recommendation_id = (
            match.group(1)
        )

        title = normalize_heading_title(
            match.group(2)
        )

        return (
            recommendation_id,
            title,
        )

    raise ValueError(
        f"Unknown document_id: {document_id}"
    )


def detect_recommendations_on_lines(
    document_id: str,
    page_number: int,
    lines: list[str],
    line_offset: int = 0,
) -> list[Recommendation]:

    recommendations = []

    for index, line in enumerate(
        lines
    ):

        result = detect_recommendation_start(
            document_id,
            line,
        )

        if not result:
            continue

        recommendation_id, title = result

        recommendations.append(
            Recommendation(
                recommendation_id=(
                    recommendation_id
                ),
                title=title,
                page_number=page_number,
                start_line=(
                    line_offset + index + 1
                ),
            )
        )

    return recommendations


# ============================================================
# CONSERVATIVE MULTI-LINE HEADING SUPPORT
# ============================================================


def is_lowercase_continuation(
    line: str,
) -> bool:

    stripped = line.strip()

    if not stripped:
        return False

    # Do not merge bullets.
    if stripped.startswith(
        ("•", "-", "[")
    ):
        return False

    # Do not merge another numbered item.
    if re.match(
        r"^\d+(?:\.\d+)*[\.\)]?\s+",
        stripped,
    ):
        return False

    # Do not merge WHO recommendation headings.
    if re.match(
        r"^\d+\.\s+RECOMMENDATION",
        stripped,
        re.IGNORECASE,
    ):
        return False

    # The important conservative rule:
    # wrapped PDF heading text commonly continues
    # with lowercase text.
    first_char = stripped[0]

    return first_char.islower()


def consume_heading_continuation(
    lines: list[str],
    heading_index: int,
    title: str,
) -> tuple[str, int]:

    parts = [title.strip()]

    current_index = (
        heading_index + 1
    )

    # At most ONE continuation line.
    #
    # This is deliberate. We don't want to accidentally
    # absorb a paragraph.
    if current_index < len(lines):

        next_line = lines[
            current_index
        ].strip()

        if is_lowercase_continuation(
            next_line
        ):
            parts.append(next_line)
            current_index += 1

    return (
        normalize_heading_title(
            " ".join(parts)
        ),
        current_index - 1,
    )


# ============================================================
# PAGE PROCESSING
# ============================================================


def find_section_starts(
    document_id: str,
    lines: list[str],
) -> list[tuple[int, str | None, str]]:

    starts = []

    index = 0

    while index < len(lines):

        line = lines[index]

        result = detect_section_start(
            document_id,
            line,
            index + 1,
        )

        if not result:

            index += 1
            continue

        section_number, title = result

        title, end_index = (
            consume_heading_continuation(
                lines,
                index,
                title,
            )
        )

        starts.append(
            (
                index,
                section_number,
                title,
            )
        )

        index = end_index + 1

    return starts


# ============================================================
# DOCUMENT-LEVEL SECTION SEGMENTS
# ============================================================


def build_section_segments(
    pages: Iterable[dict],
) -> list[SectionSegment]:

    ordered_pages = sorted(
        pages,
        key=lambda page: page[
            "page_number"
        ],
    )

    if not ordered_pages:
        return []

    document_id = ordered_pages[0][
        "document_id"
    ]

    segments = []

    current_section = None

    for page in ordered_pages:

        page_number = page[
            "page_number"
        ]

        text = (
            page.get("clean_text")
            or ""
        )

        lines = text.splitlines()

        if not lines:
            continue

        section_starts = (
            find_section_starts(
                document_id,
                lines,
            )
        )

        # ----------------------------------------------------
        # No new section on this page:
        # inherit previous section.
        # ----------------------------------------------------

        if not section_starts:

            if current_section is None:
                continue

            recommendations = (
                detect_recommendations_on_lines(
                    document_id,
                    page_number,
                    lines,
                )
            )

            segments.append(
                SectionSegment(
                    document_id=document_id,
                    page_number=page_number,
                    section_number=(
                        current_section.section_number
                    ),
                    section_title=(
                        current_section.section_title
                    ),
                    start_line=1,
                    end_line=len(lines),
                    text=text.strip(),
                    recommendations=(
                        recommendations
                    ),
                )
            )

            continue

        # ----------------------------------------------------
        # One or more new sections on this page.
        # ----------------------------------------------------

        for position, (
            start_index,
            section_number,
            section_title,
        ) in enumerate(
            section_starts
        ):

            if (
                position + 1
                < len(section_starts)
            ):

                end_index = (
                    section_starts[
                        position + 1
                    ][0]
                    - 1
                )

            else:

                end_index = (
                    len(lines) - 1
                )

            section_lines = lines[
                start_index:
                end_index + 1
            ]

            section_text = (
                "\n".join(
                    section_lines
                ).strip()
            )

            current_section = (
                SectionContext(
                    section_number=(
                        section_number
                    ),
                    section_title=(
                        section_title
                    ),
                )
            )

            recommendations = (
                detect_recommendations_on_lines(
                    document_id,
                    page_number,
                    section_lines,
                    line_offset=start_index,
                )
            )

            segments.append(
                SectionSegment(
                    document_id=document_id,
                    page_number=page_number,
                    section_number=(
                        section_number
                    ),
                    section_title=(
                        section_title
                    ),
                    start_line=(
                        start_index + 1
                    ),
                    end_line=(
                        end_index + 1
                    ),
                    text=section_text,
                    recommendations=(
                        recommendations
                    ),
                )
            )

    return segments