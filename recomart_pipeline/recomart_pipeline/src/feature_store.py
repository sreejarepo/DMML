import sqlite3
import pandas as pd
from recomart_pipeline.src.config import settings


def get_db_path():
    return settings.project_dir / "data" / "warehouse" / "recommendation_features.db"


def get_training_features(feature_version="v1"):
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)

    query = """
    SELECT visitorid, itemid, interaction_score, event_count, last_event_time,
           recency_days, user_activity_level, item_popularity, item_avg_score,
           snapshot_timestamp, feature_version
    FROM interactions
    WHERE feature_version = ?
    """

    df = pd.read_sql_query(query, conn, params=[feature_version])
    conn.close()
    return df


def get_user_features(visitor_ids, feature_version="v1"):
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)

    placeholders = ",".join(["?"] * len(visitor_ids))
    query = f"""
    SELECT *
    FROM users
    WHERE visitorid IN ({placeholders})
      AND feature_version = ?
    """

    params = list(visitor_ids) + [feature_version]
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def get_item_features(item_ids, feature_version="v1"):
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)

    placeholders = ",".join(["?"] * len(item_ids))
    query = f"""
    SELECT *
    FROM items
    WHERE itemid IN ({placeholders})
      AND feature_version = ?
    """

    params = list(item_ids) + [feature_version]
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def get_inference_features(visitor_id, candidate_item_ids, feature_version="v1"):
    user_df = get_user_features([visitor_id], feature_version=feature_version)
    item_df = get_item_features(candidate_item_ids, feature_version=feature_version)

    if user_df.empty or item_df.empty:
        return pd.DataFrame()

    user_row = user_df.iloc[0].to_dict()

    item_df = item_df.copy()
    item_df["visitorid"] = visitor_id
    item_df["user_activity_level"] = user_row.get("activity_frequency", 0.0)
    item_df["feature_version"] = feature_version
    item_df["user_total_events"] = user_row.get("total_events", 0)
    item_df["user_avg_rating"] = user_row.get("avg_rating", 0.0)

    return item_df