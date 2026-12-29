
from typing import Optional

from pydantic import BaseModel


class EvidenceSegmentDetailResponse(BaseModel):
    evidence_id: str

    workspace_id: int

    document_id: int
    document_name: str

    version_id: int
    version_number: int
    is_current_version: bool

    segment_id: int
    segment_index: int
    segment_type: str

    section_title: Optional[str] = None
    content: str

    page_number: Optional[int] = None
    slide_number: Optional[int] = None
    sheet_name: Optional[str] = None
    row_start: Optional[int] = None
    row_end: Optional[int] = None
