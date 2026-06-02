# Pipeline Architecture

## Design goals

1. **PCC-correct** — honor Data Relay view rules and replication latency
2. **Incremental** — minimize load on standby replica during log apply windows
3. **Chart-centric** — output bundles aligned to provider episode review (admission, recert, discharge)
4. **Auditable** — trace every field back to source view + primary key
5. **PHI-safe** — no raw dumps to object storage without encryption

---

## Component diagram

```mermaid
flowchart TB
    subgraph pcc [PCC Cloud]
        TXN[(Transactional DB)]
        SFTP[SFTP Log Backups]
        TXN --> SFTP
    end

    subgraph customer [Customer Environment]
        RESTORE[Log Shipping Restorer]
        REPLICA[(Data Relay SQL Server)]
        SFTP --> RESTORE --> REPLICA
    end

    subgraph pipeline [This Repo — pcc-data-relay-processor]
        SCHED[Scheduler]
        EXT[SQL Extractor]
        NORM[Normalizer]
        CHART[Chart Bundle Builder]
        STORE[(Encrypted Staging)]
        SCHED --> EXT
        EXT --> REPLICA
        EXT --> NORM --> CHART --> STORE
    end

    subgraph downstream [Downstream — e.g. coding/QA platform]
        REVIEW[Human + AI Review]
        EHR[EHR Write-back]
        STORE --> REVIEW --> EHR
    end
```

---

## Processing stages

### Stage 0 — Replica health gate

Before any extract:

- Confirm last log apply succeeded
- Confirm DB is readable (not mid-restore)
- Record `max(RevisionDate)` probe queries per core view

### Stage 1 — Facility scoping

Resolve target facilities using `view_ods_facility`:

```sql
SELECT FacilityID, FacilityCode, FacilityName, LineOfBusiness, FacilityState
FROM view_ods_facility
WHERE FacilityID > 0  -- exclude smart keys
  AND FacilityID <> 9001;
```

Apply corporate-scoped joins carefully when pulling payers, codes, or configuration.

### Stage 2 — Episode identification

Anchor on **`view_ods_episode_of_care`** + **`view_ods_patient_stay`** + census views:

- Identify open episodes and recent admissions/discharges
- Link `PatientID`, `FacilityID`, stay dates, payer context

### Stage 3 — Clinical bundle assembly

For each episode, parallel-fetch:

| Bundle slice | Source views |
|--------------|--------------|
| Demographics | `view_ods_facility_patient`, `view_ods_master_patient` |
| Diagnoses | `view_ods_patient_diagnosis` (+ PDPM category view) |
| Orders / meds | `view_ods_physician_order_list_v2`, `_med` |
| Notes | `view_ods_progress_note` |
| Assessments | `view_ods_locked_assessment_v2`, `_responses` |
| Referral context | `view_ods_IRM_referral`, `view_ods_IRM_inquiry` |
| Documents metadata | `view_ods_dcm_document`, `view_ods_dcm_document_client` |
| Vitals | `view_ods_patient_weights_vitals` |

### Stage 4 — Normalization

Map to a canonical JSON schema (`src/pcc_relay/models.py`):

- Preserve source keys: `{ "source": "pcc_data_relay", "view": "...", "pk": "..." }`
- Normalize dates to ISO-8601 UTC
- Map ICD fields using `ICDVersion` + code columns
- Flag struck-out / deleted records explicitly (don't silently drop)

### Stage 5 — Quality checks

Run `sql/validation/data_quality_checks.sql`:

- Orphan `PatientID` references across bundle slices
- Future-dated clinical events
- Duplicate active principal diagnoses
- Missing assessment responses for locked assessments

### Stage 6 — Handoff

Emit encrypted bundles to staging. Downstream consumers (coding AI + certified coders) should never query Data Relay directly — isolate PHI access layers.

---

## Scheduling recommendations

| Job | Frequency | Rationale |
|-----|-----------|-----------|
| Log apply | Hourly (PCC cadence) | Keep replica fresh |
| Incremental extract | Hourly, offset +15 min | Avoid restore window |
| Full episode reconcile | Nightly | Catch missed watermarks |
| Schema drift check | Weekly | Compare view columns to catalog |

---

## Failure modes & handling

| Failure | Detection | Response |
|---------|-----------|----------|
| SFTP log missing | Expected file not present | Alert ops; continue on last good replica |
| Restore in progress | DB read timeout | Retry with backoff |
| New view column | Schema probe mismatch | Non-breaking — ignored until explicitly mapped |
| View deprecation | PCC release notes | Migrate to replacement view (e.g. `physician_order_list` → `_v2`) |

---

## Performance tips on standby replicas

- Use **narrow column lists** and **indexed ID filters** (`PatientID`, `FacilityID`)
- Batch by facility + date windows
- Avoid cross-view cartesian joins — extract slices independently, assemble in application layer
- Never run heavy aggregations during known restore schedule

---

## Security architecture

```
┌─────────────────────────────────────────┐
│  Tier 1: SFTP + backup password         │
│  Tier 2: SQL login (read-only, scoped)   │
│  Tier 3: Extract service account         │
│  Tier 4: Encrypted staging (KMS)        │
│  Tier 5: Downstream app (RBAC + audit)  │
└─────────────────────────────────────────┘
```

Log all queries with parameterized SQL hashes — not raw PHI in logs.
