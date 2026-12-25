from pathlib import Path
import sys
from datetime import timedelta

from prefect import flow, task

# ROOT = Path(__file__).resolve().parents[1]
# sys.path.append(str(ROOT))

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from recomart_pipeline.src.ingest import run_ingestion
from recomart_pipeline.src.validate import run_validation
from recomart_pipeline.src.prepare import run_preparation
from recomart_pipeline.src.feature_engineering import run_feature_engineering
from recomart_pipeline.src.train import run_training

@task(name="ingestion-task", retries=3, retry_delay_seconds=10)
def ingest_task():
    run_ingestion()
    print("✅ Ingestion complete")

@task(name="validation-task", retries=2, retry_delay_seconds=5)
def validate_task():
    run_validation()
    print("✅ Validation complete")

@task(name="preparation-task", retries=2, retry_delay_seconds=5)
def prepare_task():
    run_preparation()
    print("✅ Preparation complete")

@task(name="feature-engineering-task", retries=2, retry_delay_seconds=5)
def features_task():
    run_feature_engineering()
    print("✅ Feature engineering complete")

@task(name="training-task", retries=2, retry_delay_seconds=5)
def train_task():
    run_training()
    print("✅ Training complete")

@flow(name="recomart-retailrocket-flow", log_prints=True)
def recommender_pipeline_flow():
    i = ingest_task()
    v = validate_task(wait_for=[i])
    p = prepare_task(wait_for=[v])
    f = features_task(wait_for=[p])
    t = train_task(wait_for=[f])
    return t

if __name__ == "__main__":
    print("🚀 Starting full pipeline...")
    recommender_pipeline_flow.serve(
        name="recomart-daily-deployment",
        interval=9000
    )
    print("🎉 FULL PIPELINE COMPLETE ✅")
