from ingest import run_ingestion
from validate import run_validation
from prepare import run_preparation
from feature_engineering import run_feature_engineering
from train import run_training


def main():
    print("injection.........")
    run_ingestion()
    print("validation.........")
    run_validation()
    print("preparation.........")
    run_preparation()
    print("feature engineering.........")
    run_feature_engineering()
    print("Training.........")
    run_training()

if __name__ == "__main__":

    print("Starting.........")
    main()
    print("Completed.........")