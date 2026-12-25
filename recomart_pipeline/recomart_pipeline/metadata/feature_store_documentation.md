# Feature Store Documentation

## Entities
- user: visitorid
- item: itemid
- interaction: visitorid + itemid

## Feature tables
- user_features.csv
- item_features.csv
- training_features.csv

## Versioning
Current version: v1

## Retrieval
Training-time retrieval reads `data/features/training_features.csv`.
Inference-time retrieval can join latest user and item features by primary keys.
