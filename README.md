# PCC Data Relay Processor

A reference implementation for extracting, normalizing, and serving **PointClickCare (PCC) Data Relay** clinical data — designed for downstream use cases such as clinical coding, OASIS review, and episode-level quality analytics for **healthcare providers**.

> **Purpose:** This repo demonstrates hands-on familiarity with PCC Data Relay mechanics, the `view_ods_*` data model, log-shipping replication, and production-grade ETL patterns for PHI-safe clinical pipelines.

---

## Why this exists

PCC Data Relay is the **bulk, read-only SQL Server replica** that many post-acute organizations use for reporting and analytics. It is **not** the same as PCC's Marketplace FHIR/API platform:

| Channel | Best for | Latency | Access model |
|---------|----------|---------|--------------|
| **Data Relay** | Internal analytics, coding prep, census/AR, custom extracts | ~hourly (log shipping) | Customer-hosted SQL Server + SFTP |
| **PCC FHIR / Marketplace API** | Real-time vendor integrations, SMART apps | Near real-time | OAuth + REST/FHIR |

For high-volume chart review (referrals, meds, diagnoses, assessments, progress notes), Data Relay remains the most complete structured export path when you control the customer's replica.

---

## Architecture (high level)

```
PCC Data Center
  │  hourly transaction log backups (.SQB)
  ▼
ftpus.pointclickcare.com/Dbreplication/{fullbackup,logs}
  │  SFTP download + Red-Gate restore (standby/read-only)
  ▼
Customer SQL Server (Data Relay replica)
  │  query ONLY view_ods_* views
  ▼
Extract → Transform → Canonical Chart Model → Downstream (coding/QA API)
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for component detail and [`docs/PCC_DATA_RELAY_OVERVIEW.md`](docs/PCC_DATA_RELAY_OVERVIEW.md) for PCC-specific operational knowledge.

---

## Repo layout

```
pcc-data-relay-processor/
├── README.md
├── docs/
│   ├── ARCHITECTURE.md
│   ├── PCC_DATA_RELAY_OVERVIEW.md
│   ├── PROVIDER_USE_CASE_ALIGNMENT.md
│   └── VIEW_CATALOG.md
├── sql/
│   ├── extracts/
│   │   ├── 01_episode_chart_bundle.sql
│   │   └── 02_incremental_watermark.sql
│   └── validation/
│       └── data_quality_checks.sql
├── src/
│   └── pcc_relay/
│       ├── __init__.py
│       ├── config.py
│       ├── extractor.py
│       ├── models.py
│       └── pipeline.py
├── config/
│   └── example.env
└── .gitignore
```

---

## Quick start (local dev against a Data Relay replica)

### Prerequisites

Per PCC Data Relay User Manual (Release 4.4.9):

- Microsoft SQL Server **2016/2019**
- Red-Gate SQL Backup **7.0+** (for `.SQB` restore)
- Secure FTP client
- Python 3.11+ (for the sample pipeline)

### 1. Initialize the replica (one-time)

1. Download full backup from `ftpus.pointclickcare.com/Dbreplication/fullbackup`
   - Naming: `FULL_DBNAME_YYYYMMDD.SQB`
2. Restore with encryption password (case-sensitive) as **read-only / standby**
3. Schedule hourly log apply from `.../logs`
   - Naming: `LOG_DBNAME_YYYYMMDDHH.SQB`
   - Apply in ascending datetime order

### 2. Configure connection

```bash
cp config/example.env .env
# Edit SQL Server host, database, credentials
```

### 3. Run sample extract

```bash
python -m venv .venv && source .venv/bin/activate
pip install pyodbc pydantic python-dotenv
python -m pcc_relay.pipeline --facility-id 17 --since 2026-01-01
```

---

## PCC rules I follow (from the official manual)

1. **Only query `view_ods_*` views** — never base replicated tables directly
2. **Never `SELECT *`** — reference explicit columns for upgrade safety
3. **Join views on `*ID` fields** — understand scoping (`FacilityID = -1` = corporate)
4. **Respect soft deletes** — filter `Deleted = 'N'` / `IsDeleted = 'N'`
5. **Understand smart keys** — e.g. `FacilityID 9001` = Head Office, `invoice_id = -999` = billed AR txn
6. **Test extracts after every Data Relay upgrade** — PCC adds columns/views regularly

---

## Clinical domains mapped for coding / QA

| Provider clinical input | Primary PCC Data Relay views |
|------------------|------------------------------|
| Referral / intake docs | `view_ods_IRM_referral`, `view_ods_IRM_inquiry`, `view_ods_dcm_document` |
| Medication lists | `view_ods_physician_order_list_v2`, `view_ods_physician_order_list_med` |
| Diagnoses / ICD-10 | `view_ods_patient_diagnosis`, `view_ods_diagnosis_codes_clinical_category` |
| Assessments / MDS | `view_ods_locked_assessment_v2`, `view_ods_locked_assessment_responses` |
| Progress notes | `view_ods_progress_note` |
| Episode context | `view_ods_episode_of_care`, `view_ods_patient_stay`, `view_ods_patient_census` |
| Vitals | `view_ods_patient_weights_vitals` |

Full catalog: [`docs/VIEW_CATALOG.md`](docs/VIEW_CATALOG.md)

---

## Security & compliance notes

- Data Relay contains **PHI** — treat SFTP credentials, backup passwords, and SQL access as tier-1 secrets
- Run extracts in a HIPAA-aligned environment (encryption at rest/transit, audit logging, least-privilege DB roles)
- Do **not** commit `.env`, backup files, or sample patient rows

---

## References

- PointClickCare Data Relay User Manual & Data Dictionary (PCC Release 4.4.9, Jan 2022)
- [PointClickCare FHIR API](https://fhir.pointclickcare.com/) — for real-time SMART/FHIR integrations (complementary to Data Relay)

---

## Author note

This repository is a **technical portfolio artifact** showing end-to-end understanding of PCC Data Relay setup, incremental extraction, and clinical data modeling for healthcare provider analytics.
