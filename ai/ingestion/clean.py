import re


NICE_HEADER = "Hypertension in adults: diagnosis and management (NG136)"

WHO_HEADER = (
    "GUIDELINE FOR THE PHARMACOLOGICAL TREATMENT "
    "OF HYPERTENSION IN ADULTS"
)


def normalize_line_breaks(text: str) -> str:
    """Normalize line endings and remove trailing spaces."""

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    lines = [line.rstrip() for line in text.split("\n")]

    return "\n".join(lines)


def fix_known_extraction_artifacts(text: str) -> str:
    """Fix only artifacts that we actually observed in the PDFs."""

    replacements = {
        "RECOMMENDA TION": "RECOMMENDATION",
        "inter nal": "internal",
        "Exter nal": "External",
        "tr eatment": "treatment",
        "Gr oup": "Group",
    }

    for bad, good in replacements.items():
        text = text.replace(bad, good)

    return text


def normalize_bullets(text: str) -> str:
    """Convert extracted '[ item' bullets to '- item'."""

    return re.sub(
        r"(?m)^\s*\[\s+",
        "- ",
        text,
    )


def collapse_blank_lines(text: str) -> str:
    """Collapse excessive empty lines."""

    return re.sub(r"\n{3,}", "\n\n", text)


def remove_nice_footer(text: str) -> str:
    """
    NICE pages contain a repeated footer at the end:

    Hypertension in adults: diagnosis and management (NG136)
    © NICE ...
    Page X of
    52

    Remove everything starting from the last occurrence
    of the repeated NICE title.
    """

    index = text.rfind(NICE_HEADER)

    if index != -1:
        text = text[:index]

    return text


def remove_who_header(text: str) -> str:
    """Remove the repeated WHO header from the page."""

    lines = text.splitlines()

    cleaned_lines = [
        line
        for line in lines
        if line.strip() != WHO_HEADER
    ]

    return "\n".join(cleaned_lines)


def remove_who_page_number(text: str) -> str:
    """
    Remove a standalone page number at the end of a WHO page.

    Examples observed:
        v
        vii
        4
        36
    """

    lines = text.splitlines()

    # Remove empty lines from the end first.
    while lines and not lines[-1].strip():
        lines.pop()

    if not lines:
        return ""

    last_line = lines[-1].strip()

    # Roman page number or numeric page number.
    is_roman = bool(
        re.fullmatch(r"[ivxlcdm]+", last_line, re.IGNORECASE)
    )

    is_numeric = last_line.isdigit()

    if is_roman or is_numeric:
        lines.pop()

    return "\n".join(lines)


def clean_nice_page(text: str) -> str:
    """Apply cleaning rules specific to NICE."""

    text = normalize_line_breaks(text)
    text = fix_known_extraction_artifacts(text)
    text = normalize_bullets(text)
    text = remove_nice_footer(text)

    # Navigation artifact appearing in some NICE pages.
    lines = [
        line
        for line in text.splitlines()
        if line.strip() != "Return to recommendation"
    ]

    text = "\n".join(lines)

    text = collapse_blank_lines(text)

    return text.strip()


def clean_who_page(text: str) -> str:
    """Apply cleaning rules specific to WHO."""

    text = normalize_line_breaks(text)
    text = fix_known_extraction_artifacts(text)
    text = normalize_bullets(text)
    text = remove_who_header(text)
    text = remove_who_page_number(text)
    text = remove_repeated_trailing_heading(text)
    text = collapse_blank_lines(text)

    return text.strip()


def clean_text(text: str, document_id: str) -> str:
    """
    Main cleaning entry point.

    The document_id tells us which document-specific
    rules should be applied.
    """

    if document_id == "nice_ng136":
        return clean_nice_page(text)

    if document_id == "who_hypertension":
        return clean_who_page(text)

    raise ValueError(
        f"Unknown document_id: {document_id}"
    )

def remove_repeated_trailing_heading(text: str) -> str:
    """
    Remove a repeated section heading appearing at the end
    of a WHO page.

    Examples:
        Executive summary
        ...
        EXECUTIVE SUMMARY

        2 Method for developing the guideline
        ...
        METHOD FOR DEVELOPING THE GUIDELINE
    """

    lines = text.splitlines()

    if len(lines) < 2:
        return text

    first = lines[0].strip().casefold()
    last = lines[-1].strip().casefold()

    # Remove a leading section number such as:
    # "2 Method for developing the guideline"
    normalized_first = re.sub(
        r"^\d+(?:\.\d+)*\s+",
        "",
        first,
    )

    if normalized_first and normalized_first == last:
        lines.pop()

    return "\n".join(lines)