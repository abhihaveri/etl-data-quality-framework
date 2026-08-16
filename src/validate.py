"""
validate.py
------------
ETL Data Quality Validation Framework

Simulates the kind of validation work done before ETL data is trusted for
business reporting: schema checks, completeness checks, uniqueness checks,
referential integrity checks, and business-rule checks.

Produces a structured report per table plus an overall data accuracy score,
mirroring how "data accuracy %" is reported to stakeholders in a real
DWH validation workflow.

Run:
    python src/validate.py
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path

RAW_DIR = Path("data/raw")
REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(exist_ok=True)


class ValidationResult:
    """Holds the outcome of a single check."""
    def __init__(self, check_name, table, passed, issue_count, total_rows, details=""):
        self.check_name = check_name
        self.table = table
        self.passed = passed
        self.issue_count = issue_count
        self.total_rows = total_rows
        self.details = details

    def to_dict(self):
        return {
            "table": self.table,
            "check": self.check_name,
            "status": "PASS" if self.passed else "FAIL",
            "issues_found": self.issue_count,
            "total_rows": self.total_rows,
            "issue_rate_pct": round(100 * self.issue_count / self.total_rows, 2) if self.total_rows else 0,
            "details": self.details,
        }


class DataQualityValidator:
    """Runs a suite of data quality checks against loaded DataFrames."""

    def __init__(self):
        self.results = []

    # -----------------------------------------------------------------
    # Generic checks — reusable across any table
    # -----------------------------------------------------------------
    def check_nulls(self, df, table, columns):
        for col in columns:
            null_count = df[col].isna().sum()
            self.results.append(ValidationResult(
                check_name=f"null_check[{col}]",
                table=table,
                passed=null_count == 0,
                issue_count=int(null_count),
                total_rows=len(df),
                details=f"{null_count} missing values in '{col}'"
            ))

    def check_duplicates(self, df, table, key_column):
        dupe_count = df.duplicated(subset=[key_column]).sum()
        self.results.append(ValidationResult(
            check_name=f"duplicate_check[{key_column}]",
            table=table,
            passed=dupe_count == 0,
            issue_count=int(dupe_count),
            total_rows=len(df),
            details=f"{dupe_count} duplicate '{key_column}' values found"
        ))

    def check_referential_integrity(self, child_df, child_table, fk_column,
                                     parent_df, parent_table, pk_column):
        valid_keys = set(parent_df[pk_column].unique())
        orphan_mask = ~child_df[fk_column].isin(valid_keys)
        orphan_count = orphan_mask.sum()
        self.results.append(ValidationResult(
            check_name=f"referential_integrity[{fk_column}->{parent_table}.{pk_column}]",
            table=child_table,
            passed=orphan_count == 0,
            issue_count=int(orphan_count),
            total_rows=len(child_df),
            details=f"{orphan_count} '{child_table}' rows reference a non-existent '{parent_table}' record"
        ))

    def check_positive_value(self, df, table, column):
        bad_count = (df[column] <= 0).sum()
        self.results.append(ValidationResult(
            check_name=f"business_rule[{column}_must_be_positive]",
            table=table,
            passed=bad_count == 0,
            issue_count=int(bad_count),
            total_rows=len(df),
            details=f"{bad_count} rows have non-positive '{column}'"
        ))

    def check_date_range(self, df, table, column, min_date, max_date):
        dates = pd.to_datetime(df[column], errors="coerce")
        out_of_range = ((dates < min_date) | (dates > max_date)).sum()
        self.results.append(ValidationResult(
            check_name=f"date_range_check[{column}]",
            table=table,
            passed=out_of_range == 0,
            issue_count=int(out_of_range),
            total_rows=len(df),
            details=f"{out_of_range} '{column}' values fall outside expected range ({min_date.date()} - {max_date.date()})"
        ))

    def check_format_consistency(self, df, table, column, allowed_values):
        cleaned = df[column].astype(str).str.strip()
        bad_count = (~cleaned.isin(allowed_values)).sum()
        self.results.append(ValidationResult(
            check_name=f"format_consistency[{column}]",
            table=table,
            passed=bad_count == 0,
            issue_count=int(bad_count),
            total_rows=len(df),
            details=f"{bad_count} '{column}' values don't match expected formatting/casing"
        ))

    # -----------------------------------------------------------------
    # Reporting
    # -----------------------------------------------------------------
    def summary(self):
        total_checks = len(self.results)
        passed_checks = sum(1 for r in self.results if r.passed)
        total_rows_checked = sum(r.total_rows for r in self.results)
        total_issues = sum(r.issue_count for r in self.results)
        overall_accuracy = round(100 * (1 - total_issues / total_rows_checked), 2) if total_rows_checked else 100

        return {
            "run_timestamp": datetime.now().isoformat(timespec="seconds"),
            "total_checks_run": total_checks,
            "checks_passed": passed_checks,
            "checks_failed": total_checks - passed_checks,
            "overall_data_accuracy_pct": overall_accuracy,
            "checks": [r.to_dict() for r in self.results],
        }

    def print_report(self):
        summary = self.summary()
        print("=" * 70)
        print("ETL DATA QUALITY VALIDATION REPORT")
        print("=" * 70)
        print(f"Run at: {summary['run_timestamp']}")
        print(f"Checks run: {summary['total_checks_run']}  |  "
              f"Passed: {summary['checks_passed']}  |  "
              f"Failed: {summary['checks_failed']}")
        print(f"Overall Data Accuracy: {summary['overall_data_accuracy_pct']}%")
        print("-" * 70)
        for c in summary["checks"]:
            status_icon = "✅" if c["status"] == "PASS" else "❌"
            print(f"{status_icon} [{c['table']:<14}] {c['check']:<45} "
                  f"issues={c['issues_found']:<5} ({c['issue_rate_pct']}%)")
        print("=" * 70)
        return summary


if __name__ == "__main__":
    # --- Load raw data ---
    customers = pd.read_csv(RAW_DIR / "dim_customers.csv")
    products = pd.read_csv(RAW_DIR / "dim_products.csv")
    orders = pd.read_csv(RAW_DIR / "fact_orders.csv")

    v = DataQualityValidator()

    # --- dim_customers checks ---
    v.check_nulls(customers, "dim_customers", ["email", "region"])
    v.check_duplicates(customers, "dim_customers", "customer_id")
    v.check_format_consistency(customers, "dim_customers", "region",
                                allowed_values=["Bavaria", "North Rhine-Westphalia",
                                                 "Baden-Württemberg", "Berlin", "Hesse", "Saxony"])

    # --- dim_products checks ---
    v.check_nulls(products, "dim_products", ["category"])
    v.check_positive_value(products, "dim_products", "unit_price")

    # --- fact_orders checks ---
    v.check_nulls(orders, "fact_orders", ["order_date"])
    v.check_duplicates(orders, "fact_orders", "order_id")
    v.check_positive_value(orders, "fact_orders", "quantity")
    v.check_referential_integrity(orders, "fact_orders", "customer_id",
                                   customers, "dim_customers", "customer_id")
    v.check_referential_integrity(orders, "fact_orders", "product_id",
                                   products, "dim_products", "product_id")
    v.check_date_range(orders, "fact_orders", "order_date",
                        min_date=pd.Timestamp("2023-01-01"),
                        max_date=pd.Timestamp("2024-12-31"))

    # --- Report ---
    summary = v.print_report()

    with open(REPORT_DIR / "validation_report.json", "w") as f:
        json.dump(summary, f, indent=2)

    report_df = pd.DataFrame(summary["checks"])
    report_df.to_csv(REPORT_DIR / "validation_report.csv", index=False)

    print(f"\nReports saved to: {REPORT_DIR}/validation_report.json and .csv")
