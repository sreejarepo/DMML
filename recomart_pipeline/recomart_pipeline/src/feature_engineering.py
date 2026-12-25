# import sqlite3
# from pathlib import Path
# import numpy as np
# import pandas as pd
#
# from recomart_pipeline.src.config import settings
# from recomart_pipeline.src.utils import ensure_dirs, get_logger, write_json
#
#
# FEATURE_VERSION = "v1"
#
#
# def create_feature_store_schema(db_path: Path):
#     conn = sqlite3.connect(db_path)
#     cur = conn.cursor()
#
#     cur.execute("""
#     CREATE TABLE IF NOT EXISTS users (
#         visitorid INTEGER,
#         total_events INTEGER,
#         unique_items INTEGER,
#         avg_event_weight REAL,
#         avg_rating REAL,
#         activity_frequency REAL,
#         snapshot_timestamp TEXT,
#         feature_version TEXT,
#         PRIMARY KEY (visitorid, feature_version)
#     )
#     """)
#
#     cur.execute("""
#     CREATE TABLE IF NOT EXISTS items (
#         itemid INTEGER,
#         interaction_count INTEGER,
#         total_score REAL,
#         avg_score REAL,
#         categoryid REAL,
#         popularity_score REAL,
#         sentiment_score REAL,
#         avg_user_rating REAL,
#         snapshot_timestamp TEXT,
#         feature_version TEXT,
#         PRIMARY KEY (itemid, feature_version)
#     )
#     """)
#
#     cur.execute("""
#     CREATE TABLE IF NOT EXISTS interactions (
#         visitorid INTEGER,
#         itemid INTEGER,
#         interaction_score REAL,
#         event_count INTEGER,
#         last_event_time TEXT,
#         recency_days INTEGER,
#         user_activity_level REAL,
#         item_popularity REAL,
#         item_avg_score REAL,
#         snapshot_timestamp TEXT,
#         feature_version TEXT,
#         PRIMARY KEY (visitorid, itemid, feature_version)
#     )
#     """)
#
#     cur.execute("""
#     CREATE TABLE IF NOT EXISTS item_cooccurrences (
#         itemid_1 INTEGER,
#         itemid_2 INTEGER,
#         cooccurrence_count INTEGER,
#         cooccurrence_strength REAL,
#         snapshot_timestamp TEXT,
#         feature_version TEXT,
#         PRIMARY KEY (itemid_1, itemid_2, feature_version)
#     )
#     """)
#
#     cur.execute("""
#     CREATE TABLE IF NOT EXISTS feature_metadata (
#         table_name TEXT,
#         feature_name TEXT,
#         entity_key TEXT,
#         source_table TEXT,
#         source_column TEXT,
#         transformation_logic TEXT,
#         feature_version TEXT,
#         snapshot_timestamp TEXT,
#         PRIMARY KEY (table_name, feature_name, feature_version)
#     )
#     """)
#
#     conn.commit()
#     conn.close()
#
#
# def calculate_cooccurrence(events: pd.DataFrame) -> pd.DataFrame:
#     pairs = (
#         events[["visitorid", "itemid"]]
#         .drop_duplicates()
#         .merge(
#             events[["visitorid", "itemid"]].drop_duplicates(),
#             on="visitorid",
#             suffixes=("_1", "_2")
#         )
#     )
#
#     pairs = pairs[pairs["itemid_1"] < pairs["itemid_2"]]
#
#     if pairs.empty:
#         return pd.DataFrame(columns=[
#             "itemid_1", "itemid_2", "cooccurrence_count", "cooccurrence_strength"
#         ])
#
#     coocc = (
#         pairs.groupby(["itemid_1", "itemid_2"], as_index=False)
#         .agg(cooccurrence_count=("visitorid", "count"))
#     )
#
#     n_users = max(events["visitorid"].nunique(), 1)
#     coocc["cooccurrence_strength"] = coocc["cooccurrence_count"] / n_users
#     return coocc
#
#
# def build_feature_metadata(snapshot_ts: str):
#     metadata_rows = [
#         {
#             "table_name": "users",
#             "feature_name": "total_events",
#             "entity_key": "visitorid",
#             "source_table": "events_prepared.csv",
#             "source_column": "event",
#             "transformation_logic": "count of events grouped by visitorid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "users",
#             "feature_name": "unique_items",
#             "entity_key": "visitorid",
#             "source_table": "events_prepared.csv",
#             "source_column": "itemid",
#             "transformation_logic": "nunique of itemid grouped by visitorid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "users",
#             "feature_name": "avg_event_weight",
#             "entity_key": "visitorid",
#             "source_table": "events_prepared.csv",
#             "source_column": "event_weight",
#             "transformation_logic": "mean event_weight grouped by visitorid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "users",
#             "feature_name": "avg_rating",
#             "entity_key": "visitorid",
#             "source_table": "interactions_prepared.csv",
#             "source_column": "interaction_score",
#             "transformation_logic": "mean interaction_score grouped by visitorid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "users",
#             "feature_name": "activity_frequency",
#             "entity_key": "visitorid",
#             "source_table": "derived",
#             "source_column": "total_events, unique_items",
#             "transformation_logic": "total_events / unique_items",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "items",
#             "feature_name": "interaction_count",
#             "entity_key": "itemid",
#             "source_table": "interactions_prepared.csv",
#             "source_column": "interaction_score",
#             "transformation_logic": "count of interaction_score grouped by itemid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "items",
#             "feature_name": "total_score",
#             "entity_key": "itemid",
#             "source_table": "interactions_prepared.csv",
#             "source_column": "interaction_score",
#             "transformation_logic": "sum of interaction_score grouped by itemid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "items",
#             "feature_name": "avg_score",
#             "entity_key": "itemid",
#             "source_table": "interactions_prepared.csv",
#             "source_column": "interaction_score",
#             "transformation_logic": "mean interaction_score grouped by itemid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "items",
#             "feature_name": "categoryid",
#             "entity_key": "itemid",
#             "source_table": "items_prepared.csv",
#             "source_column": "categoryid",
#             "transformation_logic": "copied from prepared item features",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "items",
#             "feature_name": "popularity_score",
#             "entity_key": "itemid",
#             "source_table": "items_prepared.csv",
#             "source_column": "popularity_score",
#             "transformation_logic": "external popularity feature merged on itemid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "items",
#             "feature_name": "sentiment_score",
#             "entity_key": "itemid",
#             "source_table": "items_prepared.csv",
#             "source_column": "sentiment_score",
#             "transformation_logic": "external sentiment feature merged on itemid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "interactions",
#             "feature_name": "recency_days",
#             "entity_key": "visitorid,itemid",
#             "source_table": "interactions_prepared.csv",
#             "source_column": "last_event_time",
#             "transformation_logic": "current_timestamp - last_event_time in days",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "interactions",
#             "feature_name": "user_activity_level",
#             "entity_key": "visitorid,itemid",
#             "source_table": "users feature table",
#             "source_column": "activity_frequency",
#             "transformation_logic": "joined from users table by visitorid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "interactions",
#             "feature_name": "item_popularity",
#             "entity_key": "visitorid,itemid",
#             "source_table": "items feature table",
#             "source_column": "popularity_score",
#             "transformation_logic": "joined from items table by itemid",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         },
#         {
#             "table_name": "item_cooccurrences",
#             "feature_name": "cooccurrence_strength",
#             "entity_key": "itemid_1,itemid_2",
#             "source_table": "events_prepared.csv",
#             "source_column": "visitorid,itemid",
#             "transformation_logic": "pairwise co-occurrence count divided by unique users",
#             "feature_version": FEATURE_VERSION,
#             "snapshot_timestamp": snapshot_ts
#         }
#     ]
#     return pd.DataFrame(metadata_rows)
#
#
# def run_feature_engineering():
#     ensure_dirs([settings.features_dir, settings.logs_dir, settings.metadata_dir])
#
#     db_dir = settings.project_dir / "data" / "warehouse"
#     ensure_dirs([db_dir])
#     db_path = db_dir / "recommendation_features.db"
#
#     logger = get_logger("feature_engineering", settings.logs_dir / "feature_engineering.log")
#     logger.info("Starting feature engineering with custom feature store")
#
#     events = pd.read_csv(settings.processed_dir / "events_prepared.csv")
#     interactions = pd.read_csv(settings.processed_dir / "interactions_prepared.csv")
#     items = pd.read_csv(settings.processed_dir / "items_prepared.csv")
#
#     events["timestamp"] = pd.to_datetime(events["timestamp"], errors="coerce")
#     interactions["last_event_time"] = pd.to_datetime(interactions["last_event_time"], errors="coerce")
#
#     snapshot_ts = pd.Timestamp.utcnow().isoformat()
#
#     user_features = (
#         events.groupby("visitorid", as_index=False)
#         .agg(
#             total_events=("event", "count"),
#             unique_items=("itemid", "nunique"),
#             avg_event_weight=("event_weight", "mean")
#         )
#     )
#
#     user_avg_rating = (
#         interactions.groupby("visitorid", as_index=False)
#         .agg(avg_rating=("interaction_score", "mean"))
#     )
#
#     user_features = user_features.merge(user_avg_rating, on="visitorid", how="left")
#     user_features["activity_frequency"] = (
#         user_features["total_events"] / user_features["unique_items"].replace(0, np.nan)
#     ).fillna(0)
#     user_features["snapshot_timestamp"] = snapshot_ts
#     user_features["feature_version"] = FEATURE_VERSION
#
#     item_features = (
#         interactions.groupby("itemid", as_index=False)
#         .agg(
#             interaction_count=("interaction_score", "count"),
#             total_score=("interaction_score", "sum"),
#             avg_score=("interaction_score", "mean")
#         )
#     )
#
#     item_extra_cols = ["itemid"]
#     for col in ["categoryid", "popularity_score", "sentiment_score"]:
#         if col in items.columns:
#             item_extra_cols.append(col)
#
#     item_features = item_features.merge(
#         items[item_extra_cols].drop_duplicates(),
#         on="itemid",
#         how="left"
#     )
#     item_features["avg_user_rating"] = item_features["avg_score"]
#     item_features["snapshot_timestamp"] = snapshot_ts
#     item_features["feature_version"] = FEATURE_VERSION
#
#     training_features = interactions.merge(
#         user_features[["visitorid", "activity_frequency"]],
#         on="visitorid",
#         how="left"
#     )
#
#     merge_cols = ["itemid", "avg_score"]
#     if "popularity_score" in item_features.columns:
#         merge_cols.append("popularity_score")
#
#     training_features = training_features.merge(
#         item_features[merge_cols],
#         on="itemid",
#         how="left"
#     )
#
#     training_features["recency_days"] = (
#         pd.Timestamp.now() - training_features["last_event_time"]
#     ).dt.days.clip(lower=0)
#
#     training_features.rename(
#         columns={
#             "activity_frequency": "user_activity_level",
#             "popularity_score": "item_popularity",
#             "avg_score": "item_avg_score"
#         },
#         inplace=True
#     )
#     training_features["snapshot_timestamp"] = snapshot_ts
#     training_features["feature_version"] = FEATURE_VERSION
#
#     coocc_features = calculate_cooccurrence(events)
#     coocc_features["snapshot_timestamp"] = snapshot_ts
#     coocc_features["feature_version"] = FEATURE_VERSION
#
#     user_features.to_csv(settings.features_dir / f"user_features_{FEATURE_VERSION}.csv", index=False)
#     item_features.to_csv(settings.features_dir / f"item_features_{FEATURE_VERSION}.csv", index=False)
#     training_features.to_csv(settings.features_dir / f"training_features_{FEATURE_VERSION}.csv", index=False)
#     coocc_features.to_csv(settings.features_dir / f"item_cooccurrences_{FEATURE_VERSION}.csv", index=False)
#
#     create_feature_store_schema(db_path)
#     conn = sqlite3.connect(db_path)
#
#     user_features.to_sql("users", conn, if_exists="append", index=False)
#     item_features.to_sql("items", conn, if_exists="append", index=False)
#     training_features.to_sql("interactions", conn, if_exists="append", index=False)
#     coocc_features.to_sql("item_cooccurrences", conn, if_exists="append", index=False)
#
#     feature_metadata = build_feature_metadata(snapshot_ts)
#     feature_metadata.to_sql("feature_metadata", conn, if_exists="append", index=False)
#
#     conn.close()
#
#     registry = {
#         "store_type": "custom_metadata_registry",
#         "backend": "sqlite",
#         "database_path": str(db_path),
#         "current_feature_version": FEATURE_VERSION,
#         "snapshot_timestamp": snapshot_ts,
#         "tables": {
#             "users": list(user_features.columns),
#             "items": list(item_features.columns),
#             "interactions": list(training_features.columns),
#             "item_cooccurrences": list(coocc_features.columns)
#         }
#     }
#
#     write_json(registry, settings.metadata_dir / "feature_registry.json")
#     feature_metadata.to_csv(settings.metadata_dir / "feature_metadata_documentation.csv", index=False)
#
#     logger.info(f"Feature store updated at: {db_path}")
#     logger.info(f"Feature version: {FEATURE_VERSION}")
#     logger.info("Feature engineering completed successfully")
#
#
# if __name__ == "__main__":
#     run_feature_engineering()

import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

from recomart_pipeline.src.config import settings
from recomart_pipeline.src.utils import ensure_dirs, get_logger, write_json


FEATURE_VERSION = "v1"


def create_feature_store_schema(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS users")
    cur.execute("DROP TABLE IF EXISTS items")
    cur.execute("DROP TABLE IF EXISTS interactions")
    cur.execute("DROP TABLE IF EXISTS item_cooccurrences")
    cur.execute("DROP TABLE IF EXISTS feature_metadata")

    cur.execute("""
    CREATE TABLE users (
        visitorid INTEGER,
        total_events INTEGER,
        unique_items INTEGER,
        avg_event_weight REAL,
        avg_rating REAL,
        activity_frequency REAL,
        snapshot_timestamp TEXT,
        feature_version TEXT,
        PRIMARY KEY (visitorid, feature_version)
    )
    """)

    cur.execute("""
    CREATE TABLE items (
        itemid INTEGER,
        interaction_count INTEGER,
        total_score REAL,
        avg_score REAL,
        categoryid REAL,
        popularity_score REAL,
        sentiment_score REAL,
        avg_user_rating REAL,
        snapshot_timestamp TEXT,
        feature_version TEXT,
        PRIMARY KEY (itemid, feature_version)
    )
    """)

    cur.execute("""
    CREATE TABLE interactions (
        visitorid INTEGER,
        itemid INTEGER,
        interaction_score REAL,
        event_count INTEGER,
        last_event_time TEXT,
        recency_days INTEGER,
        user_activity_level REAL,
        item_popularity REAL,
        item_avg_score REAL,
        snapshot_timestamp TEXT,
        feature_version TEXT,
        PRIMARY KEY (visitorid, itemid, feature_version)
    )
    """)

    cur.execute("""
    CREATE TABLE item_cooccurrences (
        itemid_1 INTEGER,
        itemid_2 INTEGER,
        cooccurrence_count INTEGER,
        cooccurrence_strength REAL,
        snapshot_timestamp TEXT,
        feature_version TEXT,
        PRIMARY KEY (itemid_1, itemid_2, feature_version)
    )
    """)

    cur.execute("""
    CREATE TABLE feature_metadata (
        table_name TEXT,
        feature_name TEXT,
        entity_key TEXT,
        source_table TEXT,
        source_column TEXT,
        transformation_logic TEXT,
        feature_version TEXT,
        snapshot_timestamp TEXT,
        PRIMARY KEY (table_name, feature_name, feature_version)
    )
    """)

    conn.commit()
    conn.close()


def calculate_cooccurrence(events: pd.DataFrame) -> pd.DataFrame:
    pairs = (
        events[["visitorid", "itemid"]]
        .drop_duplicates()
        .merge(
            events[["visitorid", "itemid"]].drop_duplicates(),
            on="visitorid",
            suffixes=("_1", "_2")
        )
    )

    pairs = pairs[pairs["itemid_1"] < pairs["itemid_2"]]

    if pairs.empty:
        return pd.DataFrame(columns=[
            "itemid_1", "itemid_2", "cooccurrence_count", "cooccurrence_strength"
        ])

    coocc = (
        pairs.groupby(["itemid_1", "itemid_2"], as_index=False)
        .agg(cooccurrence_count=("visitorid", "count"))
    )

    n_users = max(events["visitorid"].nunique(), 1)
    coocc["cooccurrence_strength"] = coocc["cooccurrence_count"] / n_users
    return coocc


def build_feature_metadata(snapshot_ts: str) -> pd.DataFrame:
    metadata_rows = [
        {
            "table_name": "users",
            "feature_name": "total_events",
            "entity_key": "visitorid",
            "source_table": "events_prepared.csv",
            "source_column": "event",
            "transformation_logic": "count of events grouped by visitorid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "users",
            "feature_name": "unique_items",
            "entity_key": "visitorid",
            "source_table": "events_prepared.csv",
            "source_column": "itemid",
            "transformation_logic": "nunique of itemid grouped by visitorid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "users",
            "feature_name": "avg_event_weight",
            "entity_key": "visitorid",
            "source_table": "events_prepared.csv",
            "source_column": "event_weight",
            "transformation_logic": "mean event_weight grouped by visitorid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "users",
            "feature_name": "avg_rating",
            "entity_key": "visitorid",
            "source_table": "interactions_prepared.csv",
            "source_column": "interaction_score",
            "transformation_logic": "mean interaction_score grouped by visitorid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "users",
            "feature_name": "activity_frequency",
            "entity_key": "visitorid",
            "source_table": "derived",
            "source_column": "total_events, unique_items",
            "transformation_logic": "total_events / unique_items",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "items",
            "feature_name": "interaction_count",
            "entity_key": "itemid",
            "source_table": "interactions_prepared.csv",
            "source_column": "interaction_score",
            "transformation_logic": "count of interaction_score grouped by itemid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "items",
            "feature_name": "total_score",
            "entity_key": "itemid",
            "source_table": "interactions_prepared.csv",
            "source_column": "interaction_score",
            "transformation_logic": "sum of interaction_score grouped by itemid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "items",
            "feature_name": "avg_score",
            "entity_key": "itemid",
            "source_table": "interactions_prepared.csv",
            "source_column": "interaction_score",
            "transformation_logic": "mean interaction_score grouped by itemid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "items",
            "feature_name": "categoryid",
            "entity_key": "itemid",
            "source_table": "items_prepared.csv",
            "source_column": "categoryid",
            "transformation_logic": "copied from prepared item features",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "items",
            "feature_name": "popularity_score",
            "entity_key": "itemid",
            "source_table": "items_prepared.csv",
            "source_column": "popularity_score",
            "transformation_logic": "external popularity feature merged on itemid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "items",
            "feature_name": "sentiment_score",
            "entity_key": "itemid",
            "source_table": "items_prepared.csv",
            "source_column": "sentiment_score",
            "transformation_logic": "external sentiment feature merged on itemid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "interactions",
            "feature_name": "interaction_score",
            "entity_key": "visitorid,itemid",
            "source_table": "interactions_prepared.csv",
            "source_column": "interaction_score",
            "transformation_logic": "copied from prepared interactions",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "interactions",
            "feature_name": "event_count",
            "entity_key": "visitorid,itemid",
            "source_table": "interactions_prepared.csv",
            "source_column": "event_count",
            "transformation_logic": "copied from prepared interactions",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "interactions",
            "feature_name": "last_event_time",
            "entity_key": "visitorid,itemid",
            "source_table": "interactions_prepared.csv",
            "source_column": "last_event_time",
            "transformation_logic": "latest event timestamp per user-item pair",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "interactions",
            "feature_name": "recency_days",
            "entity_key": "visitorid,itemid",
            "source_table": "interactions_prepared.csv",
            "source_column": "last_event_time",
            "transformation_logic": "current_timestamp - last_event_time in days",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "interactions",
            "feature_name": "user_activity_level",
            "entity_key": "visitorid,itemid",
            "source_table": "users feature table",
            "source_column": "activity_frequency",
            "transformation_logic": "joined from users table by visitorid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "interactions",
            "feature_name": "item_popularity",
            "entity_key": "visitorid,itemid",
            "source_table": "items feature table",
            "source_column": "popularity_score",
            "transformation_logic": "joined from items table by itemid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "interactions",
            "feature_name": "item_avg_score",
            "entity_key": "visitorid,itemid",
            "source_table": "items feature table",
            "source_column": "avg_score",
            "transformation_logic": "joined from items table by itemid",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "item_cooccurrences",
            "feature_name": "cooccurrence_count",
            "entity_key": "itemid_1,itemid_2",
            "source_table": "events_prepared.csv",
            "source_column": "visitorid,itemid",
            "transformation_logic": "count of user-level item pair co-occurrences",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        },
        {
            "table_name": "item_cooccurrences",
            "feature_name": "cooccurrence_strength",
            "entity_key": "itemid_1,itemid_2",
            "source_table": "events_prepared.csv",
            "source_column": "visitorid,itemid",
            "transformation_logic": "pairwise co-occurrence count divided by unique users",
            "feature_version": FEATURE_VERSION,
            "snapshot_timestamp": snapshot_ts
        }
    ]

    return pd.DataFrame(metadata_rows)


def run_feature_engineering():
    ensure_dirs([settings.features_dir, settings.logs_dir, settings.metadata_dir])

    db_dir = settings.project_dir / "data" / "warehouse"
    ensure_dirs([db_dir])
    db_path = db_dir / "recommendation_features.db"

    logger = get_logger("feature_engineering", settings.logs_dir / "feature_engineering.log")
    logger.info("Starting feature engineering with custom feature store")

    events = pd.read_csv(settings.processed_dir / "events_prepared.csv")
    interactions = pd.read_csv(settings.processed_dir / "interactions_prepared.csv")
    items = pd.read_csv(settings.processed_dir / "items_prepared.csv")

    events["timestamp"] = pd.to_datetime(events["timestamp"], errors="coerce")
    interactions["last_event_time"] = pd.to_datetime(interactions["last_event_time"], errors="coerce")

    snapshot_ts = pd.Timestamp.utcnow().isoformat()

    user_features = (
        events.groupby("visitorid", as_index=False)
        .agg(
            total_events=("event", "count"),
            unique_items=("itemid", "nunique"),
            avg_event_weight=("event_weight", "mean")
        )
    )

    user_avg_rating = (
        interactions.groupby("visitorid", as_index=False)
        .agg(avg_rating=("interaction_score", "mean"))
    )

    user_features = user_features.merge(user_avg_rating, on="visitorid", how="left")
    user_features["activity_frequency"] = (
        user_features["total_events"] / user_features["unique_items"].replace(0, np.nan)
    ).fillna(0)
    user_features["snapshot_timestamp"] = snapshot_ts
    user_features["feature_version"] = FEATURE_VERSION

    item_features = (
        interactions.groupby("itemid", as_index=False)
        .agg(
            interaction_count=("interaction_score", "count"),
            total_score=("interaction_score", "sum"),
            avg_score=("interaction_score", "mean")
        )
    )

    item_extra_cols = ["itemid"]
    for col in ["categoryid", "popularity_score", "sentiment_score"]:
        if col in items.columns:
            item_extra_cols.append(col)

    item_features = item_features.merge(
        items[item_extra_cols].drop_duplicates(),
        on="itemid",
        how="left"
    )
    item_features["avg_user_rating"] = item_features["avg_score"]
    item_features["snapshot_timestamp"] = snapshot_ts
    item_features["feature_version"] = FEATURE_VERSION

    training_features = interactions.copy()

    training_features = training_features.merge(
        user_features[["visitorid", "activity_frequency"]],
        on="visitorid",
        how="left"
    )

    merge_cols = ["itemid", "avg_score"]
    if "popularity_score" in item_features.columns:
        merge_cols.append("popularity_score")

    training_features = training_features.merge(
        item_features[merge_cols],
        on="itemid",
        how="left"
    )

    training_features["recency_days"] = (
        pd.Timestamp.now() - training_features["last_event_time"]
    ).dt.days.clip(lower=0)

    training_features.rename(
        columns={
            "activity_frequency": "user_activity_level",
            "popularity_score": "item_popularity",
            "avg_score": "item_avg_score"
        },
        inplace=True
    )

    if "item_popularity" not in training_features.columns:
        training_features["item_popularity"] = np.nan

    if "item_avg_score" not in training_features.columns:
        training_features["item_avg_score"] = np.nan

    training_features["snapshot_timestamp"] = snapshot_ts
    training_features["feature_version"] = FEATURE_VERSION

    coocc_features = calculate_cooccurrence(events)
    coocc_features["snapshot_timestamp"] = snapshot_ts
    coocc_features["feature_version"] = FEATURE_VERSION

    user_features.to_csv(settings.features_dir / f"user_features_{FEATURE_VERSION}.csv", index=False)
    item_features.to_csv(settings.features_dir / f"item_features_{FEATURE_VERSION}.csv", index=False)
    training_features.to_csv(settings.features_dir / f"training_features_{FEATURE_VERSION}.csv", index=False)
    coocc_features.to_csv(settings.features_dir / f"item_cooccurrences_{FEATURE_VERSION}.csv", index=False)

    create_feature_store_schema(db_path)
    conn = sqlite3.connect(db_path)

    user_features.to_sql("users", conn, if_exists="append", index=False)
    item_features.to_sql("items", conn, if_exists="append", index=False)
    training_features.to_sql("interactions", conn, if_exists="append", index=False)
    coocc_features.to_sql("item_cooccurrences", conn, if_exists="append", index=False)

    feature_metadata = build_feature_metadata(snapshot_ts)
    feature_metadata.to_sql("feature_metadata", conn, if_exists="append", index=False)

    conn.close()

    registry = {
        "store_type": "custom_metadata_registry",
        "backend": "sqlite",
        "database_path": str(db_path),
        "current_feature_version": FEATURE_VERSION,
        "snapshot_timestamp": snapshot_ts,
        "tables": {
            "users": list(user_features.columns),
            "items": list(item_features.columns),
            "interactions": list(training_features.columns),
            "item_cooccurrences": list(coocc_features.columns),
            "feature_metadata": list(feature_metadata.columns)
        }
    }

    write_json(registry, settings.metadata_dir / "feature_registry.json")
    feature_metadata.to_csv(settings.metadata_dir / "feature_metadata_documentation.csv", index=False)

    logger.info(f"user_features shape: {user_features.shape}")
    logger.info(f"item_features shape: {item_features.shape}")
    logger.info(f"training_features shape: {training_features.shape}")
    logger.info(f"coocc_features shape: {coocc_features.shape}")
    logger.info(f"Feature store updated at: {db_path}")
    logger.info(f"Feature version: {FEATURE_VERSION}")
    logger.info("Feature engineering completed successfully")


if __name__ == "__main__":
    run_feature_engineering()