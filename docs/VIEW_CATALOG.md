# PCC Data Relay — Clinical View Catalog

Curated `view_ods_*` views for episode-level chart extraction. Full dictionary: PCC Data Relay User Manual (700+ view definitions).

---

## Tier 1 — Required for chart bundles

| View | Purpose | Key fields | Join keys |
|------|---------|------------|-----------|
| `view_ods_facility` | Org/facility metadata | `FacilityID`, `FacilityName`, `LineOfBusiness` | `FacilityID` |
| `view_ods_facility_patient` | Patient at facility | `PatientID`, `PatientMRN`, admission dates | `PatientID`, `FacilityID` |
| `view_ods_master_patient` | MPI demographics | Name, DOB, gender | `PatientID` |
| `view_ods_episode_of_care` | Episode boundaries | Episode start/end | `PatientID`, `FacilityID` |
| `view_ods_patient_stay` | Stay details | Stay dates, discharge status | `PatientID` |
| `view_ods_patient_diagnosis` | ICD diagnoses | `DiagnosisCode`, `Rank`, `OnSetDate`, `ICDVersion`, PDPM categories | `PatientID`, `ClientDiagnosisID` |
| `view_ods_physician_order_list_v2` | Orders/meds (current) | `OrderDescription`, `Strength`, `Directions`, dates | `PatientID`, `phys_order_id` |
| `view_ods_progress_note` | Clinical notes | `NoteText`, `ProgressNoteType`, `EffectiveDate` | `PatientID`, `ProgressNoteID` |
| `view_ods_locked_assessment_v2` | Completed assessments | MDS flags, lock dates | `PatientID`, assessment IDs |
| `view_ods_locked_assessment_responses` | Assessment answers | Question/response pairs | Assessment ID |

---

## Tier 2 — Referral & documents

| View | Purpose |
|------|---------|
| `view_ods_IRM_referral` | Referral records |
| `view_ods_IRM_inquiry` | Intake inquiries |
| `view_ods_IRM_inquiry_client_need` | Client needs at inquiry |
| `view_ods_dcm_document` | Document manager files |
| `view_ods_dcm_document_client` | Document ↔ patient link |
| `view_ods_scrm_lead` | CRM lead tracking |
| `view_ods_scrm_lead_referral_diagnosis` | Referral diagnoses on leads |

---

## Tier 3 — Supporting clinical context

| View | Purpose |
|------|---------|
| `view_ods_patient_weights_vitals` | Vitals/weights |
| `view_ods_physician_order_list_med` | Med GPI classification |
| `view_ods_care_plan` | Care plan header |
| `view_ods_cp_rev_goal` | Care plan goals |
| `view_ods_cp_rev_intervention` | Interventions |
| `view_ods_patient_contact` | Patient contacts |
| `view_ods_result_lab_report` | Lab reports |
| `view_ods_result_lab_report_detail` | Lab result details |
| `view_ods_th_minutes` | Therapy minutes |

---

## Tier 4 — Census / billing analytics (QA metrics)

| View | Purpose |
|------|---------|
| `view_ods_patient_census` | Census events |
| `view_ods_daily_census` | Daily census snapshot |
| `view_ods_patient_census_rate_actual` | Rate actuals |
| `view_ods_hospital_transfers_30_day_readmission` | Readmission analytics |
| `view_ods_assessment_HIPPS` | HIPPS scores |
| `view_ods_assessment_pdpm` | PDPM assessment data |

---

## Deprecated / avoid

| View | Replacement | Notes |
|------|-------------|-------|
| `view_ods_physician_order_list` | `view_ods_physician_order_list_v2` | PCC: "will be decommissioned" |
| `view_ods_locked_assessment` | `view_ods_locked_assessment_v2` | Use v2 for new development |

---

## Standard filters (apply everywhere)

```sql
-- Soft delete pattern (column name varies by view)
AND Deleted = 'N'           -- or IsDeleted = 'N'

-- Exclude struck-out diagnoses
AND StruckOut = 'N'

-- Exclude struck progress notes
AND (FieldStrike IS NULL OR FieldStrike <> 'Y')

-- Facility scoping (when querying single site)
AND FacilityID = @FacilityID
AND FacilityID NOT IN (-1, 9001)  -- when listing real facilities only
```

---

## PDPM / diagnosis enrichment join

```sql
FROM view_ods_patient_diagnosis d
LEFT JOIN view_ods_diagnosis_codes_clinical_category c
  ON d.DiagnosisCode = c.Icd10_Code
 AND c.Is_Current = 1
WHERE d.Deleted = 'N'
  AND d.StruckOut = 'N';
```

---

## Incremental watermark columns by view

| View | Primary watermark | Secondary |
|------|-------------------|-----------|
| `view_ods_patient_diagnosis` | `RevisionDate` | `CreatedDate` |
| `view_ods_physician_order_list_v2` | `OrderRevisionDate` | `OrderCreatedDate` |
| `view_ods_progress_note` | `RevisionDate` | `EffectiveDate` |
| `view_ods_locked_assessment_v2` | `RevisionDate` | lock timestamp cols |
| `view_ods_IRM_referral` | `RevisionDate` | `CreatedDate` |

Store watermarks per `(FacilityID, view_name)` in a pipeline state table.
