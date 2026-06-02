# Alignment with Healthcare Provider Use Cases

This document maps a typical **healthcare provider** clinical documentation and coding workflow to PCC Data Relay extraction points — showing how a PCC-aware pipeline supports standard **clinical inputs** even when the source record originates in a PCC post-acute environment (SNF/LTC/referral partners) rather than the provider's primary EHR.

---

## Typical provider workflow (4 steps)

| Step | Provider need | PCC Data Relay implementation |
|------|---------------|-------------------------------|
| 1. Organization configuration | Coding/QA preferences, workflows | Store config outside PCC; filter extracts by `FacilityID` / provider mapping table |
| 2. Automated documentation ingestion | Fax, handwritten, digital — minimal manual upload | Pull structured data via `view_ods_*`; supplement with `view_ods_dcm_document` metadata for document manager files |
| 3. Clinical review & coding | Full chart analysis, ICD/OASIS/POC recommendations | Feed normalized chart bundles; link evidence to `ProgressNoteID`, `ClientDiagnosisID`, `AssessmentID` |
| 4. Review in EHR | Lock codes in existing workflow | Write-back via target provider EHR API (outside Data Relay — relay is read-only) |

---

## Common clinical inputs → PCC views

Most provider coding and quality workflows require three documentation categories:

### Referral documents

| PCC source | Views |
|------------|-------|
| Intake / referral CRM | `view_ods_IRM_referral`, `view_ods_IRM_inquiry`, `view_ods_IRM_inquiry_client_need` |
| CRM leads | `view_ods_scrm_lead`, `view_ods_scrm_lead_referral_diagnosis` |
| Managed documents | `view_ods_dcm_document`, `view_ods_dcm_document_client`, `view_ods_dcm_document_status` |

### Medication lists

| PCC source | Views |
|------------|-------|
| Active orders | `view_ods_physician_order_list_v2` (preferred over deprecated v1) |
| Med classification | `view_ods_physician_order_list_med` (GPI class/subclass) |
| Order management | `view_ods_om_physician_order`, `view_ods_om_pho_schedule` |

Key fields for coding relevance: `OrderDescription`, `Strength`, `RouteDescription`, `Directions`, `DrugCode`, `DiscontinuedDate`, `OrderCategory`.

### Therapy & functional assessments

| PCC source | Views |
|------------|-------|
| Therapy minutes | `view_ods_th_minutes`, `view_ods_therapy_type_mapping` |
| Functional assessments | `view_ods_locked_assessment_v2`, `view_ods_locked_assessment_responses` |
| Care plan | `view_ods_care_plan`, `view_ods_cp_rev_goal`, `view_ods_cp_rev_intervention` |

---

## Outcome metrics → PCC-derived signals

Providers track case mix, episode timing, functional level, and coding accuracy. PCC Data Relay supports **measurement baselines** for these analytics:

| Metric theme | PCC views / logic |
|--------------|-------------------|
| Diagnosis / case mix | `view_ods_patient_diagnosis` + PDPM category views |
| Assessment completeness | `view_ods_locked_assessment_v2`, `view_ods_in_progress_assessment` |
| Census / episode timing | `view_ods_patient_census`, `view_ods_daily_census`, `view_ods_episode_of_care` |
| Hospital transfer / readmit | `view_ods_hospital_transfers_*` views |
| Clinician audit trail | `view_ods_security_user_info`, revision fields on clinical views |

---

## Why PCC familiarity matters for healthcare providers

1. **Referral-heavy workflows** — Many providers receive patients from SNFs/LTC facilities running PCC; structured referral and diagnosis data lives in IRM + diagnosis views.
2. **Medication reconciliation** — Orders views provide machine-readable med lists vs. OCR from fax.
3. **Assessment linkage** — Locked assessment views provide MDS/OASIS-like structured responses for QA.
4. **Evidence traceability** — Data Relay primary keys (`*ID` fields) enable precise links to supporting documentation in audit trails.
5. **Operational realism** — Knowing log-shipping latency (~hourly) sets correct SLAs for batch coding pipelines.

---

## Integration pattern recommendation

```
PCC Data Relay (read)  ──►  Chart normalization  ──►  Coding/QA engine
                                │
PCC FHIR/API (optional) ◄───────┘  real-time ADT triggers for new episodes
                                │
Provider EHR ◄──────────────────  approved codes / assessment recommendations
```

Data Relay is the **bulk structured path**; PCC's FHIR/Marketplace APIs complement with event-driven triggers. A mature integration uses both.

---

## Compliance alignment

Any PCC pipeline handling provider data must meet standard healthcare compliance requirements:

- BAA with data controller
- Minimum necessary column selection (never `SELECT *`)
- Encrypted transit/rest for all extracts
- Audit trail linking reviewer actions to source PCC record IDs
- Retention/deletion policies aligned with customer DPA
- SOC 2 / HIPAA controls as required by the provider organization

---

## Talking points for interviews / README

Use these to demonstrate PCC depth:

- "I only extract from `view_ods_*` and treat `-1` / `9001` facility smart keys explicitly."
- "Incremental loads watermark on `RevisionDate` with soft-delete filters."
- "Physician orders should come from `view_ods_physician_order_list_v2` — v1 is deprecated."
- "Data Relay freshness is bounded by hourly log shipping from `ftpus.pointclickcare.com`."
- "PDPM-related coding context is available via diagnosis clinical category views added in recent releases."
