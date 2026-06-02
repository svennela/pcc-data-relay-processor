"""Canonical chart bundle models (Pydantic-ready stubs)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class SourceRef:
    view: str
    primary_key: str
    primary_key_value: Any


@dataclass
class DiagnosisRecord:
    code: str
    description: str | None
    rank: str | None
    icd_version: str | None
    onset_date: datetime | None
    revision_date: datetime | None
    source: SourceRef


@dataclass
class ChartBundle:
    facility_id: int
    patient_id: int
    extracted_at: datetime
    diagnoses: list[DiagnosisRecord] = field(default_factory=list)
    orders: list[dict] = field(default_factory=list)
    progress_notes: list[dict] = field(default_factory=list)
