-- Episode chart bundle extract (PCC Data Relay)
-- Rules: view_ods_* only, explicit columns, soft-delete filters
-- Params: @FacilityID int, @PatientID int

-- 1) Patient context
SELECT
    fp.FacilityID,
    fp.PatientID,
    fp.PatientMRN,
    mp.FirstName,
    mp.LastName,
    mp.DateOfBirth,
    fp.AdmissionDate,
    fp.DischargeDate
FROM view_ods_facility_patient fp
JOIN view_ods_master_patient mp
  ON fp.PatientID = mp.PatientID
WHERE fp.FacilityID = @FacilityID
  AND fp.PatientID = @PatientID
  AND fp.Deleted = 'N';

-- 2) Active diagnoses (ICD)
SELECT
    d.ClientDiagnosisID,
    d.DiagnosisCode,
    d.DiagnosisDesc,
    d.Rank,
    d.Classification,
    d.OnSetDate,
    d.ResolvedDate,
    d.ICDVersion,
    d.ClinicalCategory,
    d.RevisionDate
FROM view_ods_patient_diagnosis d
WHERE d.FacilityID = @FacilityID
  AND d.PatientID = @PatientID
  AND d.Deleted = 'N'
  AND d.StruckOut = 'N'
ORDER BY d.Rank, d.OnSetDate;

-- 3) Active physician orders (use v2)
SELECT
    o.phys_order_id,
    o.OrderCategory,
    o.OrderTypeDescription,
    o.OrderDescription,
    o.Strength,
    o.RouteDescription,
    o.Directions,
    o.DrugCode,
    o.OrderStartDate,
    o.OrderEndDate,
    o.DiscontinuedDate,
    o.OrderRevisionDate
FROM view_ods_physician_order_list_v2 o
WHERE o.FacilityID = @FacilityID
  AND o.PatientID = @PatientID
  AND (o.DiscontinuedDate IS NULL OR o.DiscontinuedDate > GETDATE())
ORDER BY o.OrderStartDate DESC;

-- 4) Recent progress notes
SELECT
    pn.ProgressNoteID,
    pn.ProgressNoteType,
    pn.EffectiveDate,
    pn.Department,
    pn.NoteText,
    pn.Comments,
    pn.RevisionDate
FROM view_ods_progress_note pn
WHERE pn.FacilityID = @FacilityID
  AND pn.PatientID = @PatientID
  AND (pn.FieldStrike IS NULL OR pn.FieldStrike <> 'Y')
  AND pn.EffectiveDate >= DATEADD(day, -90, GETDATE())
ORDER BY pn.EffectiveDate DESC;

-- 5) Locked assessments
SELECT
    la.AssessmentID,
    la.AssessmentType,
    la.AssessmentDate,
    la.IsMDS,
    la.RevisionDate
FROM view_ods_locked_assessment_v2 la
WHERE la.FacilityID = @FacilityID
  AND la.PatientID = @PatientID
ORDER BY la.AssessmentDate DESC;
