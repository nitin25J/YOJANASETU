"""Build the canonical YOJANASETU LGD state-to-district JSON dataset.

Usage:
    python backend/scripts/build_lgd_geography.py \
        --states-parquet <path/to/states.parquet> \
        --districts-parquet <path/to/districts.parquet> \
        --states-meta <path/to/states.json> \
        --districts-meta <path/to/districts.json>

Output:
    data/geography/india_lgd_districts.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

# Exact mapping from official LGD numeric state codes -> canonical 2-letter codes used by YOJANASETU V4.1
LGD_TO_ISO2: dict[str, tuple[str, str]] = {
    "35": ("AN", "Andaman and Nicobar Islands"),
    "28": ("AP", "Andhra Pradesh"),
    "12": ("AR", "Arunachal Pradesh"),
    "18": ("AS", "Assam"),
    "10": ("BR", "Bihar"),
    "4": ("CH", "Chandigarh"),
    "22": ("CG", "Chhattisgarh"),
    "38": ("DN", "Dadra and Nagar Haveli and Daman and Diu"),
    "7": ("DL", "Delhi"),
    "30": ("GA", "Goa"),
    "24": ("GJ", "Gujarat"),
    "6": ("HR", "Haryana"),
    "2": ("HP", "Himachal Pradesh"),
    "1": ("JK", "Jammu and Kashmir"),
    "20": ("JH", "Jharkhand"),
    "29": ("KA", "Karnataka"),
    "32": ("KL", "Kerala"),
    "37": ("LA", "Ladakh"),
    "31": ("LD", "Lakshadweep"),
    "23": ("MP", "Madhya Pradesh"),
    "27": ("MH", "Maharashtra"),
    "14": ("MN", "Manipur"),
    "17": ("ML", "Meghalaya"),
    "15": ("MZ", "Mizoram"),
    "13": ("NL", "Nagaland"),
    "21": ("OD", "Odisha"),
    "34": ("PY", "Puducherry"),
    "3": ("PB", "Punjab"),
    "8": ("RJ", "Rajasthan"),
    "11": ("SK", "Sikkim"),
    "33": ("TN", "Tamil Nadu"),
    "36": ("TS", "Telangana"),
    "16": ("TR", "Tripura"),
    "9": ("UP", "Uttar Pradesh"),
    "5": ("UK", "Uttarakhand"),
    "19": ("WB", "West Bengal"),
}

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = REPO_ROOT / "data" / "geography" / "india_lgd_districts.json"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_dataset(
    states_parquet: Path,
    districts_parquet: Path,
    states_meta_path: Path | None = None,
    districts_meta_path: Path | None = None,
    output_path: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    states_df = pd.read_parquet(states_parquet)
    districts_df = pd.read_parquet(districts_parquet)

    states_meta = json.loads(states_meta_path.read_text(encoding="utf-8")) if states_meta_path and states_meta_path.exists() else {}
    districts_meta = json.loads(districts_meta_path.read_text(encoding="utf-8")) if districts_meta_path and districts_meta_path.exists() else {}

    lgd_state_codes = {str(v).strip() for v in states_df["state_code"].tolist()}
    expected_codes = set(LGD_TO_ISO2.keys())
    if lgd_state_codes != expected_codes:
        missing = sorted(expected_codes - lgd_state_codes)
        extra = sorted(lgd_state_codes - expected_codes)
        raise ValueError(f"LGD state code mismatch: missing={missing}, extra={extra}")

    # Collect districts grouped by canonical 2-letter code
    grouped: dict[str, list[dict[str, str]]] = {iso: [] for iso, _ in LGD_TO_ISO2.values()}
    seen_lgd_district_codes: set[str] = set()

    for _, row in districts_df.iterrows():
        lgd_state_code = str(row["state_code"]).strip()
        if lgd_state_code not in LGD_TO_ISO2:
            raise ValueError(f"Unexpected district state_code: {lgd_state_code!r}")
        iso_code, _ = LGD_TO_ISO2[lgd_state_code]
        lgd_district_code = str(row["district_code"]).strip()
        district_name = " ".join(str(row["district_name"]).strip().split())
        if not lgd_district_code or not district_name:
            raise ValueError(f"Blank district entry encountered: {row.to_dict()}")
        if lgd_district_code in seen_lgd_district_codes:
            raise ValueError(f"Duplicate LGD district_code: {lgd_district_code}")
        seen_lgd_district_codes.add(lgd_district_code)
        grouped[iso_code].append(
            {
                "code": lgd_district_code,
                "name": district_name,
            }
        )

    states_output: list[dict[str, Any]] = []
    for _, row in states_df.iterrows():
        lgd_state_code = str(row["state_code"]).strip()
        iso_code, canonical_name = LGD_TO_ISO2[lgd_state_code]
        state_or_ut = "STATE" if str(row["state_or_ut"]).strip().upper() == "S" else "UT"
        districts_sorted = sorted(grouped[iso_code], key=lambda d: (d["name"].lower(), d["code"]))
        if not districts_sorted:
            raise ValueError(f"No districts found for {iso_code} ({canonical_name})")
        states_output.append(
            {
                "code": iso_code,
                "lgd_code": lgd_state_code,
                "name": canonical_name,
                "lgd_name": str(row["state_name"]).strip(),
                "type": state_or_ut,
                "district_count": len(districts_sorted),
                "districts": districts_sorted,
            }
        )

    states_output.sort(key=lambda s: s["name"].lower())
    total_districts = sum(s["district_count"] for s in states_output)

    observed_on = (
        districts_meta.get("daily", {}).get("observed_on")
        or states_meta.get("daily", {}).get("observed_on")
        or date.today().isoformat()
    )

    dataset: dict[str, Any] = {
        "schema_version": "1.0",
        "dataset_version": f"LGD-{observed_on}",
        "primary_source": "Government of India — Local Government Directory (LGD), Ministry of Panchayati Raj",
        "primary_source_url": "https://lgdirectory.gov.in/",
        "mirror_source": "ramSeraph/opendata (lgd-parquet-latest daily snapshot from LGD)",
        "mirror_source_url": "https://github.com/ramSeraph/opendata/releases/tag/lgd-parquet-latest",
        "snapshot_date": observed_on,
        "downloaded_at": date.today().isoformat(),
        "source_assets": {
            "states_url": states_meta.get("daily", {}).get("file", {}).get("url"),
            "states_sha256": states_meta.get("daily", {}).get("file", {}).get("sha256") or _sha256_file(states_parquet),
            "districts_url": districts_meta.get("daily", {}).get("file", {}).get("url"),
            "districts_sha256": districts_meta.get("daily", {}).get("file", {}).get("sha256") or _sha256_file(districts_parquet),
        },
        "total_states_and_uts": len(states_output),
        "total_states": sum(1 for s in states_output if s["type"] == "STATE"),
        "total_uts": sum(1 for s in states_output if s["type"] == "UT"),
        "total_districts": total_districts,
        "states": states_output,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(dataset, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Build canonical LGD districts JSON for YOJANASETU.")
    parser.add_argument("--states-parquet", type=Path, required=True)
    parser.add_argument("--districts-parquet", type=Path, required=True)
    parser.add_argument("--states-meta", type=Path, default=None)
    parser.add_argument("--districts-meta", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    result = build_dataset(
        args.states_parquet,
        args.districts_parquet,
        args.states_meta,
        args.districts_meta,
        args.output,
    )
    print(
        f"Wrote {args.output}: "
        f"{result['total_states_and_uts']} states/UTs "
        f"({result['total_states']} states, {result['total_uts']} UTs), "
        f"{result['total_districts']} districts "
        f"(snapshot={result['snapshot_date']})"
    )


if __name__ == "__main__":
    main()
