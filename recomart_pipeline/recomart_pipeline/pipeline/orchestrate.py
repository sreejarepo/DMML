# import sys
# import os
# sys.path.append(os.path.dirname(os.path.abspath(__file__)))
#
# from recomart_pipeline.src.ingest import run_ingestion
# from recomart_pipeline.src.validate import run_validation
# from recomart_pipeline.src.prepare import run_preparation
# from recomart_pipeline.src.feature_engineering import run_feature_engineering
# from recomart_pipeline.src.train import run_training
#
# def main():
#     print("🚀 Starting full pipeline...")
#     run_ingestion()
#     print("✅ Ingestion complete")
#     run_validation()
#     print("✅ Validation complete")
#     run_preparation()
#     print("✅ Preparation complete")
#     run_feature_engineering()
#     print("✅ Feature engineering complete")
#     run_training()
#     print("🎉 FULL PIPELINE COMPLETE ✅")
#
# if __name__ == "__main__":
#     main()

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.append(ROOT)

from recomart_pipeline.src.ingest import run_ingestion
from recomart_pipeline.src.validate import run_validation
from recomart_pipeline.src.prepare import run_preparation
from recomart_pipeline.src.feature_engineering import run_feature_engineering
from recomart_pipeline.src.train import run_training

def main():
    print("Starting full pipeline...")
    run_ingestion()
    print("Ingestion complete")
    run_validation()
    print("Validation complete")
    run_preparation()
    print("Preparation complete")
    run_feature_engineering()
    print("Feature engineering complete")
    run_training()
    print("Full pipeline complete")

if __name__ == "__main__":
    main()