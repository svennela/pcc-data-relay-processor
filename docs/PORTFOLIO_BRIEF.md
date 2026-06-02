# PCC Data Relay — Portfolio Brief

**One-page summary demonstrating PointClickCare Data Relay expertise**, aligned with healthcare provider workflows for clinical coding, quality review, and episode analytics.

---

## Executive summary

PointClickCare **Data Relay** is a customer-hosted SQL Server replica fed by **hourly SFTP log shipping** from `ftpus.pointclickcare.com`. It exposes 700+ reporting views (`view_ods_*`) covering patients, diagnoses, orders, assessments, census, billing, referrals, and documents. I designed this repo to extract **episode-level chart bundles** incrementally and hand them to downstream coding/QA workflows — structured clinical inputs (referrals, meds, therapy/assessments) sourced from PCC's replica instead of manual fax/upload.

---

## What I know about PCC Data Relay (specific, not generic)

| Topic | Detail |
|-------|--------|
| **Replication** | Full backup `FULL_DBNAME_YYYYMMDD.SQB` + hourly logs `LOG_DBNAME_YYYYMMDDHH.SQB` |
| **Restore** | Red-Gate SQL Backup 7.0+, encrypted, **read-only/standby** mode |
| **FTP** | `ftpus.pointclickcare.com/Dbreplication/{fullbackup,logs}` |
| **Query rule** | **Only `view_ods_*`** — never base replicated tables |
| **Upgrade safety** | No `SELECT *`; explicit columns; test after each Data Relay release |
| **Soft deletes** | `Deleted = 'N'`, `StruckOut = 'N'`, `FieldStrike` on notes |
| **Smart keys** | `FacilityID = -1` corporate, `9001` head office |
| **Deprecation** | `physician_order_list` → **`physician_order_list_v2`** |
| **Latency** | ~hourly bounded by log shipping (not real-time) |
| **vs API** | Data Relay = bulk internal analytics; FHIR/Marketplace = real-time vendor apps |

---

## Clinical views I would extract for coding / quality prep

1. **Diagnoses / ICD-10 / PDPM** — `view_ods_patient_diagnosis`, `view_ods_diagnosis_codes_clinical_category`
2. **Medications** — `view_ods_physician_order_list_v2`, `view_ods_physician_order_list_med`
3. **Assessments** — `view_ods_locked_assessment_v2`, `view_ods_locked_assessment_responses`
4. **Notes** — `view_ods_progress_note`
5. **Referrals** — `view_ods_IRM_referral`, `view_ods_IRM_inquiry`
6. **Documents** — `view_ods_dcm_document`, `view_ods_dcm_document_client`
7. **Episode context** — `view_ods_episode_of_care`, `view_ods_patient_stay`, `view_ods_patient_census`

---

## Pipeline I built (this repo)

```
SFTP logs → SQL restore → view_ods_* SQL extracts → chart JSON bundles → coding/QA
                ↑                              ↑
         hourly PCC cadence          RevisionDate watermarks + PHI controls
```

**Deliverables in repo:**

- `docs/PCC_DATA_RELAY_OVERVIEW.md` — operational PCC knowledge
- `docs/VIEW_CATALOG.md` — curated view reference
- `docs/PROVIDER_USE_CASE_ALIGNMENT.md` — maps to provider clinical workflows
- `sql/extracts/` — production-style SQL (explicit columns, filters)
- `src/pcc_relay/` — Python extractor skeleton

---

## Why this matters for healthcare providers

Providers integrating with post-acute facilities on PCC benefit from Data Relay because it delivers:

- Structured med lists without OCR
- Referral/diagnosis data from IRM views
- Assessment responses for QA evidence linking
- Traceable source IDs for audit-ready documentation links

---

## Create the GitHub repo

```bash
cd /Users/sridharvennela/workspace/healthcare/pcc-data-relay-processor
git init
git add .
git commit -m "Add PCC Data Relay processor reference implementation"
gh repo create pcc-data-relay-processor --public --source=. --push
```

---

## Suggested repo description (GitHub)

> Reference ETL pipeline for PointClickCare Data Relay — hourly log-shipping replica, view_ods_* extracts, episode chart bundles for healthcare provider coding and quality workflows.

## Suggested topics/tags

`pointclickcare` `healthcare` `data-relay` `sql-server` `clinical-coding` `oasis` `icd-10` `etl` `hipaa`
