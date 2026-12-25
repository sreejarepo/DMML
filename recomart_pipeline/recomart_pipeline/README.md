# RecoMart Pipeline

End-to-end data management pipeline for a recommendation system using the Kaggle Retailrocket ecommerce dataset.

## Dataset files expected
Place these CSV files in:

`C:\\Users\\Sreeja\\PycharmProjects\\DMML`

- `category_tree.csv`
- `events.csv`
- `item_properties_part1.csv`
- `item_properties_part2.csv`

## Project goals
- Batch ingestion from local CSV files
- Simulated external API ingestion for popularity/sentiment scores
- Raw data lake style storage partitioned by source and timestamp
- Validation and quality reporting
- Data preparation and EDA outputs
- Feature engineering and feature registry
- DVC-ready versioning files
- MLflow model tracking
- Prefect orchestration flow

## Run locally

```bash
pip install -r requirements.txt
python src/main.py or python pipeline/orchestration.py
```

## Run Prefect flow

```bash
python pipeline/prefect_flow.py
```

## Assignment mapping
This repository covers ingestion, storage, validation, preparation, transformation, feature store, versioning metadata, model training, evaluation, and orchestration.


## STEPS FOR dvc
```bash
cd "C:\Users\Sreeja\PycharmProjects\DMML\recomart_pipeline\recomart_pipeline"
dvc init --no-scm -f
dvc add data\raw
dvc add data\validated
dvc add data\processed
dvc add data\features
dvc repro
dvc status
dvc dag
```


#from recomart_pipeline.src.train import recommend_for_user
#print(recommend_for_user(visitorid=12345, top_k=5))
#http://127.0.0.1:8000/recommend?visitorid=50734&top_k=5