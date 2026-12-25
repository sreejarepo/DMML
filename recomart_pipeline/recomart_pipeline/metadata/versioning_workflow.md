# DVC and Lineage Workflow

1. Run ingestion and create timestamped raw partitions.
2. Track raw and transformed folders with DVC.
3. Commit code and DVC metafiles to Git.
4. Store lineage metadata in JSON files under `metadata/`.
5. Use MLflow for experiment tracking and model metadata.
