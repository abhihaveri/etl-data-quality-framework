# ETL Data Quality Validation Framework

A Python framework that validates data quality across a multi-table data
warehouse — the kind of validation work involved in ensuring ETL/DWH data
is accurate before it reaches business reporting.

This project simulates a retail data warehouse (star schema: customers,
products, orders) with realistic data quality issues deliberately injected
into the raw data, then runs an automated validation suite against it.

## What it checks

| Check type              | Example                                              |
|--------------------------|-------------------------------------------------------|
| Completeness (nulls)      | Missing emails, missing order dates                   |
| Uniqueness (duplicates)   | Duplicate customer IDs, duplicate order IDs            |
| Referential integrity     | Orders referencing customers/products that don't exist |
| Business rules            | Negative prices, negative order quantities              |
| Date range validity       | Orders dated outside the expected reporting period      |
| Format consistency        | Inconsistent casing/whitespace in categorical fields     |

## How it works

1. `src/generate_data.py` generates a synthetic retail data warehouse
   (`dim_customers`, `dim_products`, `dim_date`, `fact_orders`) and
   deliberately injects realistic data quality issues — duplicates, nulls,
   orphaned foreign keys, invalid values, bad dates — simulating what a
   real source-to-DWH extract looks like before validation.

2. `src/validate.py` loads that raw data and runs a suite of automated
   checks against it, then produces:
   - A console report with pass/fail status per check
   - `reports/validation_report.json` — structured results
   - `reports/validation_report.csv` — tabular results
   - An overall **Data Accuracy %** score across all checks

## Example output

```
Checks run: 12  |  Passed: 1  |  Failed: 11
Overall Data Accuracy: 99.72%

❌ [dim_customers ] null_check[email]                          issues=15
❌ [dim_customers ] duplicate_check[customer_id]                issues=8
❌ [fact_orders   ] referential_integrity[customer_id->...]     issues=25
...
```

## Run it yourself

```bash
pip install pandas numpy faker
python src/generate_data.py   # generates raw data with injected issues
python src/validate.py        # runs validation, prints + saves report
```

## Structure

```
etl-quality-framework/
├── data/raw/           synthetic "dirty" source data
├── data/clean/         (planned) cleaned/validated output
├── src/
│   ├── generate_data.py   generates the raw dataset
│   └── validate.py        runs the validation suite
├── reports/             validation_report.json / .csv output
└── README.md
```

## Why this project

Built to demonstrate the same type of data quality validation work
performed professionally across 120+ ETL/DWH tables — schema checks,
referential integrity, and business rule validation — sustaining
~98% data accuracy for enterprise reporting.
