"""PCC Data Relay extraction pipeline (reference implementation)."""

from __future__ import annotations

import argparse
import json
from datetime import datetime

from .config import Settings
from .extractor import DataRelayExtractor


def run(facility_id: int, patient_id: int | None, since: datetime) -> dict:
    settings = Settings.from_env()
    extractor = DataRelayExtractor(settings)

    if patient_id:
        bundle = extractor.extract_episode_bundle(facility_id, patient_id, since)
    else:
        patients = extractor.list_patients_with_changes(facility_id, since)
        bundle = {"facility_id": facility_id, "patients": patients}

    return bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="PCC Data Relay chart extract")
    parser.add_argument("--facility-id", type=int, required=True)
    parser.add_argument("--patient-id", type=int, default=None)
    parser.add_argument("--since", type=str, default="2026-01-01")
    args = parser.parse_args()

    since = datetime.fromisoformat(args.since)
    result = run(args.facility_id, args.patient_id, since)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
