"""Command-Line Interface (CLI) runner for BitePulse Data Quality Audits.

Usage:
    python -m src.validation.run_quality_checks
    python -m src.validation.run_quality_checks --layer raw
    python -m src.validation.run_quality_checks --layer processed
    python -m src.validation.run_quality_checks --layer all --fail-on-warn
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config.settings import settings
from src.validation.engine import DataQualityEngine
from src.validation.models import CheckStatus, QualityReport


def _print_report_table(report: QualityReport) -> None:
    """Render a clean terminal table displaying data quality results."""
    layer_title = report.layer.upper()
    print(f"\n{'='*95}")
    print(f" BITEPULSE DATA QUALITY AUDIT REPORT — {layer_title} LAYER")
    print(f" Directory: {report.data_dir}")
    print(f" Timestamp: {report.timestamp} | Duration: {report.duration_seconds:.2f}s")
    print(f"{'='*95}")
    print(f"{'Check ID':<30} | {'Table':<15} | {'Category':<16} | {'Status':<6} | {'Failures / Records'}")
    print(f"{'-'*95}")

    for c in report.checks:
        stat_display = c.status
        if c.status == CheckStatus.PASS.value:
            stat_str = "[PASS]"
        elif c.status == CheckStatus.WARN.value:
            stat_str = "[WARN]"
        else:
            stat_str = "[FAIL]"

        record_str = f"{c.failure_count:,} / {c.records_checked:,}"
        print(f"{c.check_id:<30} | {c.table:<15} | {c.category:<16} | {stat_str:<6} | {record_str}")

    print(f"{'-'*95}")
    print(
        f" SUMMARY: Total: {report.total_checks} | "
        f"Passed: {report.passed_checks} | "
        f"Warnings: {report.warning_checks} | "
        f"Failed: {report.failed_checks}"
    )
    print(f"{'='*95}")

    # Print top failure details if any
    failures = [c for c in report.checks if c.status == CheckStatus.FAIL.value]
    if failures:
        print("\n [!] ACTIONABLE FAILURE DETAILS:")
        for f in failures:
            print(f"   -> {f.check_id} ({f.check_name}): {f.failure_count} failures")
            for detail in f.details[:5]:
                print(f"      - {detail}")
            if len(f.details) > 5:
                print(f"      ... and {len(f.details) - 5} more")

    # Print warnings if any
    warnings = [c for c in report.checks if c.status == CheckStatus.WARN.value]
    if warnings:
        print("\n [*] WARNING DETAILS:")
        for w in warnings:
            print(f"   -> {w.check_id} ({w.check_name}): {w.failure_count} warnings")
            for detail in w.details[:3]:
                print(f"      - {detail}")


def save_report_json(report: QualityReport, output_path: Path) -> None:
    """Save machine-readable JSON quality report."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, indent=2)
    print(f"Report saved: {output_path}")


def run_checks_cli(
    layer: str = "all",
    raw_dir: Optional[Path] = None,
    processed_dir: Optional[Path] = None,
    output_dir: Optional[Path] = None,
    use_parquet: bool = False,
    fail_on_warn: bool = False,
) -> int:
    """Run data quality validation on requested layers and write JSON reports."""
    raw_path = Path(raw_dir or settings.DATA_RAW_DIR)
    processed_path = Path(processed_dir or settings.DATA_PROCESSED_DIR)
    reports_path = Path(output_dir or (_PROJECT_ROOT / "reports" / "data_quality"))
    reports_path.mkdir(parents=True, exist_ok=True)

    layers_to_run = []
    if layer in ("raw", "all"):
        layers_to_run.append(("raw", raw_path, False))
    if layer in ("processed", "all"):
        layers_to_run.append(("processed", processed_path, use_parquet))

    overall_failures = 0
    overall_warnings = 0
    summary_data: Dict[str, Any] = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reports": {},
    }

    for lyr_name, path, parquet_mode in layers_to_run:
        engine = DataQualityEngine(
            data_dir=path,
            layer=lyr_name,
            raw_dir=raw_path if lyr_name == "processed" else None,
            use_parquet=parquet_mode,
        )
        report = engine.run_all_checks()
        _print_report_table(report)

        report_file = reports_path / f"quality_report_{lyr_name}.json"
        save_report_json(report, report_file)

        overall_failures += report.failed_checks
        overall_warnings += report.warning_checks
        summary_data["reports"][lyr_name] = {
            "total_checks": report.total_checks,
            "passed": report.passed_checks,
            "warnings": report.warning_checks,
            "failed": report.failed_checks,
            "duration_seconds": round(report.duration_seconds, 2),
            "report_file": str(report_file),
        }

    summary_file = reports_path / "quality_summary.json"
    summary_data["overall_success"] = (overall_failures == 0) and (not fail_on_warn or overall_warnings == 0)
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)
    print(f"\nConsolidated quality summary saved to: {summary_file}")

    if overall_failures > 0:
        print(f"\n[X] AUDIT FAILED with {overall_failures} hard check failures.")
        return 1
    if fail_on_warn and overall_warnings > 0:
        print(f"\n[!] AUDIT FAILED due to --fail-on-warn with {overall_warnings} warnings.")
        return 1

    print("\n[OK] ALL DATA QUALITY AND INTEGRITY CHECKS PASSED.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="BitePulse Data Quality Validation CLI")
    parser.add_argument(
        "--layer",
        type=str,
        choices=["raw", "processed", "all"],
        default="all",
        help="Dataset layer to audit (raw, processed, or all)",
    )
    parser.add_argument("--raw-dir", type=str, default=None, help="Path to raw CSV directory")
    parser.add_argument("--processed-dir", type=str, default=None, help="Path to processed data directory")
    parser.add_argument("--output-dir", type=str, default=None, help="Directory to save JSON reports")
    parser.add_argument("--use-parquet", action="store_true", help="Read Parquet files for processed layer")
    parser.add_argument("--fail-on-warn", action="store_true", help="Exit with code 1 if warnings are found")

    args = parser.parse_args()

    exit_code = run_checks_cli(
        layer=args.layer,
        raw_dir=Path(args.raw_dir) if args.raw_dir else None,
        processed_dir=Path(args.processed_dir) if args.processed_dir else None,
        output_dir=Path(args.output_dir) if args.output_dir else None,
        use_parquet=args.use_parquet,
        fail_on_warn=args.fail_on_warn,
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
