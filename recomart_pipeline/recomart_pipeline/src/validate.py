from datetime import datetime
from pathlib import Path
import pandas as pd

from recomart_pipeline.src import generate_data_quality_report_pdf
from recomart_pipeline.src.config import settings
from recomart_pipeline.src.utils import ensure_dirs, get_logger, write_json


EXPECTED_EVENT_TYPES = {"view", "addtocart", "transaction"}
EXPECTED_SCHEMAS = {
    "events": ["timestamp", "visitorid", "event", "itemid", "transactionid"],
    "category_tree": ["categoryid", "parentid"],
    "item_properties_part1": ["timestamp", "itemid", "property", "value"],
    "item_properties_part2": ["timestamp", "itemid", "property", "value"],
}


def _get_project_base() -> Path:
    if hasattr(settings, "project_root"):
        return Path(settings.project_root)
    if hasattr(settings, "project_dir"):
        return Path(settings.project_dir)
    raise AttributeError("Settings must define either 'project_root' or 'project_dir'.")


def _build_raw_partition(base_dir: Path, source_name: str, file_type: str, run_date: str) -> Path:
    return base_dir / "data" / "raw" / source_name / file_type / run_date


def validate_schema(df: pd.DataFrame, dataset_name: str) -> dict:
    expected_cols = EXPECTED_SCHEMAS.get(dataset_name, [])
    actual_cols = list(df.columns)
    missing_cols = [c for c in expected_cols if c not in actual_cols]
    extra_cols = [c for c in actual_cols if c not in expected_cols]
    return {
        "expected_columns": expected_cols,
        "actual_columns": actual_cols,
        "missing_columns": missing_cols,
        "extra_columns": extra_cols,
        "schema_match": len(missing_cols) == 0,
    }


def profile_dataframe(df: pd.DataFrame, dataset_name: str) -> dict:
    return {
        "dataset": dataset_name,
        "rows": int(len(df)),
        "columns": list(df.columns),
        "missing_values": df.isna().sum().to_dict(),
        "duplicate_rows": int(df.duplicated().sum()),
    }


def validate_events_rules(events_df: pd.DataFrame) -> dict:
    rules = {}

    if "event" in events_df.columns:
        invalid_event_mask = ~events_df["event"].isin(EXPECTED_EVENT_TYPES)
        rules["invalid_event_type_count"] = int(invalid_event_mask.sum())
        rules["invalid_event_types"] = events_df.loc[invalid_event_mask, "event"].dropna().astype(str).unique().tolist()
    else:
        rules["invalid_event_type_count"] = -1
        rules["invalid_event_types"] = []

    if "timestamp" in events_df.columns:
        timestamp_numeric = pd.to_numeric(events_df["timestamp"], errors="coerce")
        rules["invalid_timestamp_count"] = int(timestamp_numeric.isna().sum())
        rules["negative_timestamp_count"] = int((timestamp_numeric.dropna() < 0).sum())
    else:
        rules["invalid_timestamp_count"] = -1
        rules["negative_timestamp_count"] = -1

    for col in ["visitorid", "itemid"]:
        if col in events_df.columns:
            numeric_col = pd.to_numeric(events_df[col], errors="coerce")
            rules[f"invalid_{col}_count"] = int(numeric_col.isna().sum())
        else:
            rules[f"invalid_{col}_count"] = -1

    return rules


def validate_external_rules(df: pd.DataFrame) -> dict:
    rules = {}

    if "price" in df.columns:
        price_num = pd.to_numeric(df["price"], errors="coerce")
        rules["invalid_price_count"] = int(price_num.isna().sum())
        rules["negative_price_count"] = int((price_num.dropna() < 0).sum())

    if "rating" in df.columns:
        rating_num = pd.to_numeric(df["rating"], errors="coerce")
        rules["invalid_rating_count"] = int(rating_num.isna().sum())
        rules["rating_out_of_range_count"] = int(((rating_num.dropna() < 1) | (rating_num.dropna() > 5)).sum())

    return rules


def build_dataset_report(df: pd.DataFrame, dataset_name: str) -> dict:
    report = {
        "dataset": dataset_name,
        "profile": profile_dataframe(df, dataset_name),
        "schema_validation": validate_schema(df, dataset_name),
    }

    if dataset_name == "events":
        report["business_rules"] = validate_events_rules(df)
    elif dataset_name == "external_products":
        report["business_rules"] = validate_external_rules(df)
    else:
        report["business_rules"] = {}

    return report


def run_validation():
    run_date = datetime.now().strftime("%Y-%m-%d")
    project_base = _get_project_base()

    raw_retailrocket_csv_dir = _build_raw_partition(project_base, "retailrocket", "csv", run_date)
    raw_external_csv_dir = _build_raw_partition(project_base, "external", "csv", run_date)

    ensure_dirs([settings.validated_dir, settings.logs_dir, settings.metadata_dir])

    logger = get_logger("validation", settings.logs_dir / "validation.log")
    logger.info("Starting validation")
    logger.info(f"Reading retailrocket raw files from: {raw_retailrocket_csv_dir}")
    logger.info(f"Reading external raw files from: {raw_external_csv_dir}")

    events = pd.read_csv(raw_retailrocket_csv_dir / "events.csv")
    category_tree = pd.read_csv(raw_retailrocket_csv_dir / "category_tree.csv")
    props1 = pd.read_csv(raw_retailrocket_csv_dir / "item_properties_part1.csv")
    props2 = pd.read_csv(raw_retailrocket_csv_dir / "item_properties_part2.csv")

    external_csv_files = sorted(raw_external_csv_dir.glob("*.csv"))
    if not external_csv_files:
        raise FileNotFoundError(f"No external CSV found in {raw_external_csv_dir}")
    external = pd.read_csv(external_csv_files[-1])

    reports = [
        build_dataset_report(events, "events"),
        build_dataset_report(category_tree, "category_tree"),
        build_dataset_report(props1, "item_properties_part1"),
        build_dataset_report(props2, "item_properties_part2"),
        build_dataset_report(external, "external_products"),
    ]

    validation_summary = {
        "run_date": run_date,
        "input_storage_layout": "data/raw/{source}/{file_type}/{YYYY-MM-DD}/",
        "validated_output_path": str(settings.validated_dir),
        "datasets_validated": [r["dataset"] for r in reports],
        "reports": reports,
    }

    write_json(validation_summary, settings.metadata_dir / "data_quality_report.json")

    events.to_csv(settings.validated_dir / "events_validated.csv", index=False)
    category_tree.to_csv(settings.validated_dir / "category_tree_validated.csv", index=False)
    props1.to_csv(settings.validated_dir / "item_properties_part1_validated.csv", index=False)
    props2.to_csv(settings.validated_dir / "item_properties_part2_validated.csv", index=False)
    external.to_csv(settings.validated_dir / "external_products_validated.csv", index=False)

    logger.info("Validation complete")
    logger.info(f"Data quality report saved to: {settings.metadata_dir / 'data_quality_report.json'}")


if __name__ == "__main__":
    run_validation()
    generate_data_quality_report_pdf.main()

