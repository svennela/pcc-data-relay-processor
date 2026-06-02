# PCC Data Relay — Technical Overview

> Based on **PointClickCare Data Relay User Manual & Data Dictionary** (PCC Release 4.4.9, Document Version 1.0, January 16, 2022).

## What Data Relay is

Data Relay is a **customer-controlled SQL Server replica** of a subset of the PCC transactional database. PCC publishes:

- A **full backup** at initialization (or on request)
- **Hourly transaction log backups** via secure FTP

Customers restore and apply logs to keep a local read-only copy for reporting and analytics. The replica exposes hundreds of **`view_ods_*`** views that abstract the underlying replicated schema.

### System flow (PCC documented)

```
PCC transactional DB (data center)
        │
        │ SQL Server replication + hourly txn log generation
        ▼
Secure FTP (customer-specific folder)
  ftpus.pointclickcare.com/Dbreplication
    ├── fullbackup/
    └── logs/
        │
        │ Customer downloads & restores (Red-Gate .SQB)
        ▼
Customer SQL Server — Data Relay replica (read-only / standby)
        │
        │ SELECT from view_ods_* only
        ▼
Reports, ETL, coding pipelines, BI
```

---

## Operational setup

### Software requirements (PCC spec)

| Component | Version |
|-----------|---------|
| Microsoft SQL Server | 2016 or 2019 |
| Red-Gate SQL Backup | 7.0+ |
| SFTP client | Any secure client |

### Backup file conventions

| Type | Schedule | Filename pattern | Typical size |
|------|----------|------------------|--------------|
| Full | Init / on request | `FULL_DBNAME_YYYYMMDD.SQB` | ~11% of DB size |
| Log | Hourly on the hour (FTP ~20–30 min later) | `LOG_DBNAME_YYYYMMDDHH.SQB` | ~0.1% of DB size |

Example: 15 GB database → ~1.6 GB full backup, 1 KB–16 MB hourly log (activity dependent).

### Initialization checklist

1. Download `FULL_*.SQB` from SFTP
2. Decrypt with PCC-provided password (**case sensitive**)
3. Restore database as **`read-only / restore with standby`**
4. Download log backups on schedule
5. Apply logs in **ascending datetime order**, same standby mode
6. Request PCC DBA to create login + grant permissions on restored DB

### Critical operational constraint

During log restore, the database may be **briefly unavailable for reads**. Design pipelines with retry logic and avoid long-running transactions during restore windows.

---

## Data model conventions

### View naming — the most important rule

| Prefix | Meaning | Use in production? |
|--------|---------|-------------------|
| `view_ods_*` | Data Relay reporting views | **YES — always** |
| Other views | Replicated from transactional PCC | **NO — internal to PCC** |

### Column patterns

| Pattern | Meaning | Example |
|---------|---------|---------|
| `*ID` suffix | Primary/foreign key (internal PCC key) | `FacilityID`, `PatientID` |
| `CreatedDate` / `RevisionDate` | Audit timestamps | Incremental extract watermarks |
| `Is*` / `*Flag` prefix/suffix | Y/N boolean flags | `IsDeleted`, `IsMDS` |
| `Deleted` | Soft delete | `'Y'` = logically deleted |

### Smart keys (PCC-specific semantics)

| View | Column | Value | Meaning |
|------|--------|-------|---------|
| Any | `FacilityID` | `-1` | Corporate-scoped entity |
| Any | `FacilityID` | `9001` | Head Office (not a real facility) |
| Any | `provider_id` | `-1` | Corporate provider |
| `view_ods_ar_transaction` | `invoice_id` | `-999` | Transaction has been billed |

Always filter or interpret these when building cross-facility reports.

### Data scoping (multi-facility orgs)

Entities like payers and pick lists can be scoped at:

1. Corporate (`FacilityID = -1`)
2. Line of Business
3. State
4. LOB within State
5. Individual facility

When joining scoped entities to patient data, use `FacilityID`, `LineOfBusinessID`, and `StateCode` together — not `FacilityID` alone.

---

## Domain categories in Data Relay

PCC groups `view_ods_*` views into these domains:

- Facility & configuration
- Location (bed, room, floor, unit)
- Codes & pick lists
- Patient / resident
- Assessments (MDS, PDPM, HIPPS, RAPs)
- Lab results
- Risk management / incidents
- Insurance & payers
- Census & daily census
- Stay & episode of care
- Billing / AR
- Intake Referral Management (IRM)
- Document Manager (DCM)
- Orders Management (OM)
- Therapy minutes
- Security / users

---

## Best practices (PCC official, Section 8.1)

1. Extract **only** from `view_ods_*` views
2. Map view columns explicitly to your target schema
3. Join related views via `*ID` fields — understand relationships first
4. **Never** `SELECT *` — enumerate columns
5. **Thoroughly test** after Data Relay upgrades (new columns/views are common)

---

## Incremental extraction strategy

Recommended watermark fields (view-dependent):

| View | Suggested watermark |
|------|---------------------|
| `view_ods_patient_diagnosis` | `RevisionDate`, `CreatedDate` |
| `view_ods_physician_order_list_v2` | `OrderRevisionDate`, `OrderCreatedDate` |
| `view_ods_progress_note` | `RevisionDate`, `EffectiveDate` |
| `view_ods_locked_assessment_v2` | `RevisionDate`, assessment lock date fields |
| `view_ods_episode_of_care` | `RevisionDate` |

Always combine incremental filters with soft-delete flags.

---

## Data Relay vs PCC API — when to use which

| Requirement | Data Relay | PCC FHIR / Marketplace API |
|-------------|------------|----------------------------|
| Full chart-like structured extracts | Strong | Limited by endpoint coverage |
| Hourly batch analytics | Strong | Overkill |
| Real-time ADT webhooks | No | Yes |
| Patient-facing SMART apps | No | Yes |
| Customer's own data for internal BI | Primary path | Historically limited for internal use |

For a healthcare provider ingesting episode documentation at scale, Data Relay (when the source org uses PCC) provides the richest joinable clinical dataset — supplemented by API/webhooks where real-time triggers are needed.

---

## Version awareness

This overview references **PCC Release 4.4.9 / Doc v1.0 (Jan 2022)**. The revision history in the manual shows continuous view additions (PDPM, IRM, DCM, lab results, etc.). Always reconcile against the customer's current Data Relay release notes before production deploys.
