import shutil
from datetime import datetime
from pathlib import Path
import pandas as pd

from recomart_pipeline.src.config import settings
from recomart_pipeline.src.utils import ensure_dirs, get_logger, write_json
from recomart_pipeline.src.api_source import fetch_external_products


def _build_raw_partition(base_dir: Path, source_name: str, file_type: str, run_date: str) -> Path:
    """
    Structured raw storage:
    data/raw/{source}/{file_type}/{run_date}/
    """
    return base_dir / "data" / "raw" / source_name / file_type / run_date


def run_ingestion():
    run_date = datetime.now().strftime("%Y-%m-%d")

    # raw_retailrocket_csv_dir = _build_raw_partition(settings.project_dir, "retailrocket", "csv", run_date)
    # raw_external_json_dir = _build_raw_partition(settings.project_dir, "external", "json", run_date)
    # raw_external_csv_dir = _build_raw_partition(settings.project_dir, "external", "csv", run_date)

    raw_retailrocket_csv_dir = _build_raw_partition(settings.project_root, "retailrocket", "csv", run_date)
    raw_external_json_dir = _build_raw_partition(settings.project_root, "external", "json", run_date)
    raw_external_csv_dir = _build_raw_partition(settings.project_root, "external", "csv", run_date)

    ensure_dirs([
        raw_retailrocket_csv_dir,
        raw_external_json_dir,
        raw_external_csv_dir,
        settings.logs_dir,
        settings.metadata_dir,
    ])

    logger = get_logger("ingestion", settings.logs_dir / "ingestion.log")
    logger.info("Starting ingestion pipeline")
    logger.info(f"Raw retailrocket path: {raw_retailrocket_csv_dir}")
    logger.info(f"Raw external json path: {raw_external_json_dir}")
    logger.info(f"Raw external csv path: {raw_external_csv_dir}")

    files_to_copy = {
        settings.source_events: raw_retailrocket_csv_dir / "events.csv",
        settings.source_category_tree: raw_retailrocket_csv_dir / "category_tree.csv",
        settings.source_item_properties_part1: raw_retailrocket_csv_dir / "item_properties_part1.csv",
        settings.source_item_properties_part2: raw_retailrocket_csv_dir / "item_properties_part2.csv",
    }

    for src, dst in files_to_copy.items():
        try:
            if not src.exists():
                logger.error(f"Missing source file: {src}")
                raise FileNotFoundError(f"Missing source file: {src}")
            shutil.copy2(src, dst)
            logger.info(f"Copied {src} -> {dst}")
        except Exception as e:
            logger.exception(f"Failed to ingest file {src}: {e}")
            raise

    events_path = raw_retailrocket_csv_dir / "events.csv"
    events = pd.read_csv(events_path)

    if getattr(settings, "TEST_MODE", False) and len(events) > getattr(settings, "MAX_EVENTS", len(events)):
        events = events.sample(n=settings.MAX_EVENTS, random_state=42).reset_index(drop=True)
        events.to_csv(events_path, index=False)
        logger.info(f"Sampled events for TEST_MODE: {len(events)} rows")

    try:
        api_df, api_json_path, api_csv_path = fetch_external_products(
            raw_external_dir=raw_external_json_dir,
            logger=logger,
            limit=100
        )

        if Path(api_csv_path).parent != raw_external_csv_dir:
            target_csv_path = raw_external_csv_dir / Path(api_csv_path).name
            shutil.copy2(api_csv_path, target_csv_path)
            api_csv_path = target_csv_path

        if Path(api_json_path).parent != raw_external_json_dir:
            target_json_path = raw_external_json_dir / Path(api_json_path).name
            shutil.copy2(api_json_path, target_json_path)
            api_json_path = target_json_path

        logger.info(f"Fetched {len(api_df)} product records from REST API")
    except Exception as e:
        logger.exception(f"REST API ingestion failed: {e}")
        raise

    storage_structure = {
        "layer": "raw",
        "storage_type": "local filesystem",
        "partitioning_strategy": ["source", "file_type", "run_date"],
        "layout": "data/raw/{source}/{file_type}/{YYYY-MM-DD}/",
        "sources": {
            "retailrocket": str(raw_retailrocket_csv_dir),
            "external_json": str(raw_external_json_dir),
            "external_csv": str(raw_external_csv_dir),
        }
    }

    lineage = {
        "stage": "ingestion",
        "run_date": run_date,
        "sources": [str(k) for k in files_to_copy.keys()] + ["https://dummyjson.com/products"],
        "outputs": [str(v) for v in files_to_copy.values()] + [str(api_json_path), str(api_csv_path)],
    }

    write_json(storage_structure, settings.metadata_dir / "storage_structure_raw.json")
    write_json(lineage, settings.metadata_dir / "lineage_ingestion.json")

    logger.info("Ingestion pipeline completed successfully")


if __name__ == "__main__":
    run_ingestion()
