# CostIntel AI — CSV Data Entry Templates

Every template contains header columns and `EXAMPLE_ROW` placeholder rows.
**`EXAMPLE_ROW` rows are automatically rejected on import** (`csv_import.py` and `company_csv_import.py`) so template examples can never enter production tables.

| File | Purpose |
|---|---|
| `companies.csv` | Public company profiles with `source_url`, `retrieved_at`, `provenance_status` |
| `company_services.csv` | Company service offerings linked by `company_name` |
| `company_portfolio.csv` | Public portfolio / case studies linked by `company_name` |
| `historical_project_actuals.csv` | Completed project actual hours, cost, city, year, `anonymized_flag`, `consent_flag` |
| `vendor_quotations_dataset.csv` | Consented, anonymized vendor quote line items for benchmarking |
| `salary_benchmarks.csv` | Country/city employee annual salary benchmarks |
| `agency_rates.csv` | Agency/consulting/enterprise hourly rate benchmarks |
| `india_pricing_rates.csv` | India-first multi-type rate template |
| `vendor_quote_rates.csv` | Quote-to-rates staging import template |
