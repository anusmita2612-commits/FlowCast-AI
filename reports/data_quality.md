# Data quality report

- Raw inputs were not present in the workspace at scaffold time; the project includes the required quality logging and quarantine structure for the real dataset when it is provided.
- Baseline checks in the scaffold are built around synthetic validation and no silent drops are allowed by design.
- Planned checks: nulls, duplicates, time-grid reindexing, outlier quarantine, weather label harmonization, and date normalization.
