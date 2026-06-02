"""SQL Server extractor — queries view_ods_* only."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .config import Settings

try:
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None


class DataRelayExtractor:
    """Read-only extractor for PCC Data Relay replica."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def _connect(self):
        if pyodbc is None:
            raise RuntimeError("pyodbc required: pip install pyodbc")
        return pyodbc.connect(self.settings.odbc_connection_string)

    def _fetch(self, sql: str, params: tuple[Any, ...]) -> list[dict]:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def list_patients_with_changes(self, facility_id: int, since: datetime) -> list[dict]:
        sql = """
            SELECT DISTINCT PatientID
            FROM view_ods_patient_diagnosis
            WHERE FacilityID = ?
              AND RevisionDate >= ?
              AND Deleted = 'N'
        """
        return self._fetch(sql, (facility_id, since))

    def extract_episode_bundle(
        self, facility_id: int, patient_id: int, since: datetime
    ) -> dict:
        diagnoses_sql = """
            SELECT ClientDiagnosisID, DiagnosisCode, DiagnosisDesc, Rank,
                   OnSetDate, ResolvedDate, ICDVersion, ClinicalCategory, RevisionDate
            FROM view_ods_patient_diagnosis
            WHERE FacilityID = ? AND PatientID = ?
              AND Deleted = 'N' AND StruckOut = 'N'
              AND RevisionDate >= ?
        """
        orders_sql = """
            SELECT phys_order_id, OrderCategory, OrderDescription, Strength,
                   Directions, OrderStartDate, OrderEndDate, OrderRevisionDate
            FROM view_ods_physician_order_list_v2
            WHERE FacilityID = ? AND PatientID = ?
              AND OrderRevisionDate >= ?
        """
        notes_sql = """
            SELECT ProgressNoteID, ProgressNoteType, EffectiveDate, NoteText, RevisionDate
            FROM view_ods_progress_note
            WHERE FacilityID = ? AND PatientID = ?
              AND (FieldStrike IS NULL OR FieldStrike <> 'Y')
              AND RevisionDate >= ?
        """
        return {
            "source": "pcc_data_relay",
            "facility_id": facility_id,
            "patient_id": patient_id,
            "since": since.isoformat(),
            "diagnoses": self._fetch(diagnoses_sql, (facility_id, patient_id, since)),
            "orders": self._fetch(orders_sql, (facility_id, patient_id, since)),
            "progress_notes": self._fetch(notes_sql, (facility_id, patient_id, since)),
        }
