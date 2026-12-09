#!/usr/bin/env python3
"""Validate data/performances.csv and verify all linked images exist on disk."""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from src.data_pipeline.date_utils import is_valid_iso_date
from src.data_pipeline.xlsx_to_csv import CSV_COLUMNS


def validate_dataset(csv_path: Path, images_dir: Path, project_root: Path) -> int:
    """Run integrity checks on the CSV catalog and image directory. Returns exit code."""
    errors: list[str] = []

    if not csv_path.exists():
        print(f"ERROR: CSV file not found: {csv_path}", file=sys.stderr)
        return 1

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != CSV_COLUMNS:
            errors.append(
                f"Header mismatch: expected {CSV_COLUMNS}, got {reader.fieldnames}"
            )
        rows = list(reader)

    seen_ids: set[str] = set()
    referenced_images: set[Path] = set()
    category_counts: Counter[str] = Counter()
    category_images: Counter[str] = Counter()

    for idx, row in enumerate(rows, start=2):
        rec_id = row.get("id", "").strip()
        if not rec_id:
            errors.append(f"Row {idx}: missing id")
        elif rec_id in seen_ids:
            errors.append(f"Row {idx}: duplicate id '{rec_id}'")
        seen_ids.add(rec_id)

        category = row.get("category", "").strip()
        category_counts[category] += 1

        date_start = row.get("date_start", "").strip()
        date_end = row.get("date_end", "").strip()
        year = row.get("year", "").strip()

        if date_start and not is_valid_iso_date(date_start):
            errors.append(f"Row {idx} ({rec_id}): invalid ISO date_start '{date_start}'")
        if date_end and not is_valid_iso_date(date_end):
            errors.append(f"Row {idx} ({rec_id}): invalid ISO date_end '{date_end}'")
        if date_start and date_end and date_start > date_end:
            errors.append(
                f"Row {idx} ({rec_id}): date_start '{date_start}' > date_end '{date_end}'"
            )
        if date_start and year != date_start[:4]:
            errors.append(
                f"Row {idx} ({rec_id}): year '{year}' does not match date_start '{date_start}'"
            )

        img_field = row.get("image_path", "").strip()
        if img_field:
            for rel_str in [p.strip() for p in img_field.split(";") if p.strip()]:
                img_file = (project_root / rel_str).resolve()
                if not img_file.exists():
                    errors.append(f"Row {idx} ({rec_id}): missing image '{rel_str}'")
                elif img_file.stat().st_size == 0:
                    errors.append(f"Row {idx} ({rec_id}): empty image '{rel_str}'")
                else:
                    referenced_images.add(img_file)
                    category_images[category] += 1

    # Check for unreferenced files inside images_dir.
    if images_dir.exists():
        disk_images = {
            p.resolve()
            for p in images_dir.rglob("*")
            if p.is_file() and not p.name.startswith(".")
        }
        orphans = sorted(disk_images - referenced_images)
        for orphan in orphans:
            errors.append(
                f"Orphaned image not referenced in CSV: {orphan.relative_to(project_root)}"
            )

    print(f"Dataset summary ({csv_path.relative_to(project_root)}):")
    print(f"  Total performances: {len(rows)}")
    for cat, count in sorted(category_counts.items()):
        print(f"  - {cat}: {count} rows ({category_images[cat]} with local image)")
    print(f"  Total linked images verified on disk: {len(referenced_images)}")

    if errors:
        print("\nValidation FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("\nValidation PASSED: 0 errors.")
    return 0


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Validate generated performances CSV and images.")
    parser.add_argument(
        "--csv",
        type=Path,
        default=project_root / "data" / "performances.csv",
        help="Path to performances CSV.",
    )
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=project_root / "data" / "images",
        help="Path to images directory.",
    )
    args = parser.parse_args()
    sys.exit(
        validate_dataset(
            csv_path=args.csv.resolve(),
            images_dir=args.images_dir.resolve(),
            project_root=project_root,
        )
    )


if __name__ == "__main__":
    main()
