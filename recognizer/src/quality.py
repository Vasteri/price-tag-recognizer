"""Compare recognition CSV exports without loading the recognition models."""

import csv
from collections import Counter, defaultdict
from pathlib import Path


def _read_by_barcode(path: str | Path) -> tuple[list[str], dict[str, list[dict]]]:
    groups = defaultdict(list)
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames or []
        if "barcode" not in fields:
            raise ValueError(f"{path}: expected a barcode column")

        for row in reader:
            barcode = "".join((row["barcode"] or "").split())
            if barcode.casefold() not in {"", "нет", "none"}:
                groups[barcode].append(row)
    return fields, groups


def _compare_csv(first_path: str | Path, second_path: str | Path) -> dict:
    first_fields, first = _read_by_barcode(first_path)
    second_fields, second = _read_by_barcode(second_path)
    common_barcodes = first.keys() & second.keys()
    common_fields = set(second_fields) - {"barcode"}
    field_totals = {field: 0.0 for field in first_fields if field in common_fields}

    for barcode in common_barcodes:
        first_rows = first[barcode]
        second_rows = second[barcode]
        group_size = max(len(first_rows), len(second_rows))
        for field in field_totals:
            first_counts = Counter(row[field] for row in first_rows)
            second_counts = Counter(row[field] for row in second_rows)
            matches = sum((first_counts & second_counts).values())
            field_totals[field] += matches / group_size

    common_count = len(common_barcodes)
    return {
        "common_barcodes": common_count,
        "first_only_barcodes": len(first) - common_count,
        "second_only_barcodes": len(second) - common_count,
        "first_repeated_barcodes": sum(len(rows) > 1 for rows in first.values()),
        "second_repeated_barcodes": sum(len(rows) > 1 for rows in second.values()),
        "field_agreement": {
            field: total / common_count if common_count else None
            for field, total in field_totals.items()
        },
    }


def compare_with_reference(reference_path: str | Path, prediction_path: str | Path) -> dict:
    """Compare with a reference and count missed and extra barcodes."""
    report = _compare_csv(reference_path, prediction_path)
    report["missed_barcodes"] = report.pop("first_only_barcodes")
    report["extra_barcodes"] = report.pop("second_only_barcodes")
    report["reference_repeated_barcodes"] = report.pop("first_repeated_barcodes")
    report["prediction_repeated_barcodes"] = report.pop("second_repeated_barcodes")
    return report


def compare_predictions(first_path: str | Path, second_path: str | Path) -> dict:
    """Compare two prediction CSVs in the order they were passed."""
    return _compare_csv(first_path, second_path)
