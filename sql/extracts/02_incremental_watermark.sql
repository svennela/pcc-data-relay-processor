-- Incremental extract watermark query pattern
-- Store results in pipeline_state(watermark_view, facility_id, last_revision_date)

DECLARE @Since DATETIME = '2026-01-01T00:00:00';
DECLARE @FacilityID INT = 17;

-- Diagnoses changed since watermark
SELECT
    d.ClientDiagnosisID,
    d.PatientID,
    d.DiagnosisCode,
    d.Rank,
    d.RevisionDate,
    d.Deleted,
    d.StruckOut
FROM view_ods_patient_diagnosis d
WHERE d.FacilityID = @FacilityID
  AND d.RevisionDate >= @Since
ORDER BY d.RevisionDate;

-- Orders changed since watermark
SELECT
    o.phys_order_id,
    o.PatientID,
    o.OrderDescription,
    o.OrderRevisionDate
FROM view_ods_physician_order_list_v2 o
WHERE o.FacilityID = @FacilityID
  AND o.OrderRevisionDate >= @Since
ORDER BY o.OrderRevisionDate;

-- Progress notes changed since watermark
SELECT
    pn.ProgressNoteID,
    pn.PatientID,
    pn.EffectiveDate,
    pn.RevisionDate
FROM view_ods_progress_note pn
WHERE pn.FacilityID = @FacilityID
  AND pn.RevisionDate >= @Since
ORDER BY pn.RevisionDate;
