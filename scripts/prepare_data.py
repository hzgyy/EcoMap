"""Run after installation: python scripts/prepare_data.py --help."""

import argparse
import json
import sys

from ecomap.config import DEFAULT_CONFIG, DEFAULT_PROCESSED, DEFAULT_RAW
from ecomap.preprocessing import prepare_dataset


def main():
    parser = argparse.ArgumentParser(description="Prepare local iNaturalist CSVs without modifying the originals.")
    parser.add_argument("--raw-dir", default=DEFAULT_RAW)
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", default=DEFAULT_PROCESSED)
    args = parser.parse_args()
    try:
        report = prepare_dataset(args.raw_dir, args.config, args.output_dir)
    except (OSError, ValueError) as exc:
        print(f"Preparation failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["missing_sources"]:
        print("Some configured CSVs are missing. See missing_sources above; no synthetic data was substituted.", file=sys.stderr)
    if not report["read_rows"]:
        print("No real observation data. Put original CSVs in data/raw and update the source file paths.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
