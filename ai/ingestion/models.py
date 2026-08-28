from dataclasses import dataclass


@dataclass
class PageDocument:
    """
    One extracted PDF page.

    raw_text:
        Original text returned by the PDF extractor.

    clean_text:
        Cleaned version used by downstream processing.

    content_type:
        High-level classification of the page content.

    scope_status:
        Whether the page belongs to the clinical scope
        we want to index for this hackathon.
    """

    document_id: str
    page_number: int
    raw_text: str
    clean_text: str | None = None
    content_type: str | None = None
    scope_status: str | None = None