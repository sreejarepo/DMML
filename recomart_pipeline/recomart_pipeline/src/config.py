from pathlib import Path
from datetime import datetime
import yaml

TEST_MODE = True  # Set False for full data
MAX_EVENTS = 50000 if TEST_MODE else 0

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "config.yaml"

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    CFG = yaml.safe_load(f)

class Settings:
    base_data_dir = Path(CFG["base_data_dir"])
    project_root = ROOT
    run_date = datetime.now().strftime("%Y-%m-%d")

    TEST_MODE: bool = True
    MAX_EVENTS: int = 500

    @property
    def project_dir(self):
        return self.project_root

    raw_retailrocket_dir = project_root / "data" / "raw" / "retailrocket" / run_date
    raw_external_dir = project_root / "data" / "raw" / "external" / run_date
    validated_dir = project_root / "data" / "validated"
    processed_dir = project_root / "data" / "processed"
    features_dir = project_root / "data" / "features"
    models_dir = project_root / "data" / "models"
    metadata_dir = project_root / "metadata"
    logs_dir = project_root / "logs"

    source_events = base_data_dir / "events.csv"
    source_category_tree = base_data_dir / "category_tree.csv"
    source_item_properties_part1 = base_data_dir / "item_properties_part1.csv"
    source_item_properties_part2 = base_data_dir / "item_properties_part2.csv"

    event_weight_map = CFG["event_weight_map"]
    top_k = int(CFG["evaluation"]["top_k"])
    holdout_days = int(CFG["evaluation"]["holdout_days"])

settings = Settings()
