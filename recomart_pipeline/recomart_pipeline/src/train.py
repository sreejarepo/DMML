# import sqlite3
# import logging
# import numpy as np
# import pandas as pd
# from sklearn.metrics.pairwise import cosine_similarity
# from scipy.sparse import csr_matrix
#
# from recomart_pipeline.src.config import settings
# from recomart_pipeline.src.utils import ensure_dirs, get_logger, write_json
#
#
# DEFAULT_FEATURE_VERSION = "v1"
#
#
# def safe_cosine_similarity(X):
#     if X.shape[0] == 0 or X.shape[1] == 0:
#         logger = logging.getLogger("training")
#         logger.warning(f"Empty matrix shape {X.shape}, using identity similarity")
#         return np.eye(max(1, X.shape[0]))
#     return cosine_similarity(X)
#
#
# def load_training_data(logger, feature_version=DEFAULT_FEATURE_VERSION):
#     db_path = settings.project_dir / "data" / "warehouse" / "recommendation_features.db"
#
#     if db_path.exists():
#         logger.info(f"Loading training data from feature store: {db_path}")
#         conn = sqlite3.connect(db_path)
#
#         try:
#             query = """
#             SELECT visitorid,
#                    itemid,
#                    interaction_score,
#                    event_count,
#                    last_event_time,
#                    recency_days,
#                    user_activity_level,
#                    item_popularity,
#                    item_avg_score,
#                    feature_version,
#                    snapshot_timestamp
#             FROM interactions
#             WHERE feature_version = ?
#             """
#             df = pd.read_sql_query(query, conn, params=[feature_version])
#
#             if not df.empty:
#                 df = df.rename(columns={
#                     "interaction_score": "event_weight",
#                     "last_event_time": "timestamp"
#                 })
#                 df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
#                 logger.info(f"Loaded {len(df)} rows from feature store for version={feature_version}")
#                 conn.close()
#                 return df, "sqlite_feature_store"
#
#             logger.warning(f"No rows found in feature store for version={feature_version}")
#             conn.close()
#
#         except Exception as e:
#             logger.warning(f"Feature store read failed, fallback to CSV. Error: {e}")
#             conn.close()
#
#     events_path = settings.processed_dir / "events_prepared.csv"
#     if not events_path.exists():
#         raise FileNotFoundError(
#             f"Neither feature store nor prepared events file is available: {events_path}"
#         )
#
#     logger.warning("Falling back to processed events CSV")
#     df = pd.read_csv(events_path)
#     df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
#     return df, "prepared_events_csv"
#
#
# def train_test_split_by_time(events_df, test_days=1):
#     events_df = events_df.copy()
#     events_df["timestamp"] = pd.to_datetime(events_df["timestamp"], errors="coerce")
#     events_df = events_df.dropna(subset=["timestamp"])
#
#     if events_df.empty:
#         raise ValueError("No valid timestamp values found for train/test split")
#
#     cutoff = events_df["timestamp"].max() - pd.Timedelta(days=test_days)
#
#     train_df = events_df[events_df["timestamp"] <= cutoff].copy()
#     test_df = events_df[events_df["timestamp"] > cutoff].copy()
#
#     logger = logging.getLogger("training")
#     logger.info(f"Train rows: {len(train_df)}, Test rows: {len(test_df)}")
#     return train_df, test_df
#
#
# def build_interaction_matrix(df, min_interactions=1, max_items=100):
#     logger = logging.getLogger("training")
#
#     item_stats = df.groupby("itemid").size().reset_index(name="count")
#     active_items = item_stats[item_stats["count"] >= min_interactions]["itemid"].tolist()
#
#     if len(active_items) == 0:
#         logger.warning("No items meet minimum interaction threshold")
#         active_items = df["itemid"].dropna().unique()[:max_items]
#
#     logger.info(f"Using {len(active_items)} active items")
#
#     df_filtered = df[df["itemid"].isin(active_items)].copy()
#
#     user_ids = df_filtered["visitorid"].dropna().unique()
#     item_ids = df_filtered["itemid"].dropna().unique()
#
#     if len(user_ids) == 0 or len(item_ids) == 0:
#         raise ValueError("Insufficient data for interaction matrix")
#
#     user_map = {u: i for i, u in enumerate(user_ids)}
#     item_map = {it: j for j, it in enumerate(item_ids)}
#
#     rows = df_filtered["visitorid"].map(user_map).fillna(-1).astype(int)
#     cols = df_filtered["itemid"].map(item_map).fillna(-1).astype(int)
#     vals = df_filtered["event_weight"].fillna(0).astype(float)
#
#     valid = (rows >= 0) & (cols >= 0)
#     rows, cols, vals = rows[valid], cols[valid], vals[valid]
#
#     matrix = csr_matrix((vals, (rows, cols)), shape=(len(user_ids), len(item_ids)))
#
#     logger.info(f"Matrix shape: users={matrix.shape[0]}, items={matrix.shape[1]}")
#     return matrix, user_map, item_map
#
#
# def precision_at_k(recommended, relevant, k=10):
#     if len(recommended) == 0 or len(relevant) == 0:
#         return 0.0
#     hits = len(set(recommended[:k]) & set(relevant))
#     return hits / min(k, len(recommended))
#
#
# def run_training(feature_version=DEFAULT_FEATURE_VERSION):
#     ensure_dirs([settings.models_dir, settings.logs_dir, settings.metadata_dir])
#
#     logger = get_logger("training", settings.logs_dir / "training.log")
#     logger.info("Starting training with feature store integration")
#
#     events, data_source = load_training_data(logger, feature_version=feature_version)
#     logger.info(f"Training data source: {data_source}")
#
#     if len(events) == 0:
#         raise ValueError("No events data available for training")
#
#     required_cols = ["visitorid", "itemid", "event_weight", "timestamp"]
#     missing_cols = [col for col in required_cols if col not in events.columns]
#     if missing_cols:
#         raise ValueError(f"Missing required columns: {missing_cols}")
#
#     train_events, test_events = train_test_split_by_time(events, test_days=1)
#
#     if len(train_events) == 0:
#         logger.warning("No training data after split, using all available rows")
#         train_events = events.copy()
#         test_events = events.sample(frac=min(0.1, 1.0), random_state=42) if len(events) > 1 else events.copy()
#
#     matrix, user_map, item_map = build_interaction_matrix(
#         train_events,
#         min_interactions=1,
#         max_items=50
#     )
#
#     if matrix.shape[1] > 0:
#         sim_matrix = safe_cosine_similarity(matrix.T)
#         item_ids = list(item_map.keys())
#         item_similarity_df = pd.DataFrame(sim_matrix, index=item_ids, columns=item_ids)
#         item_similarity_df.to_csv(settings.models_dir / "item_similarity_matrix.csv")
#     else:
#         logger.warning("No items available for similarity computation")
#         item_similarity_df = pd.DataFrame()
#
#     test_users = test_events["visitorid"].dropna().unique()[:10]
#     precisions = []
#
#     for user_id in test_users:
#         user_history = train_events[train_events["visitorid"] == user_id]["itemid"].dropna().unique()
#         test_items = test_events[test_events["visitorid"] == user_id]["itemid"].dropna().unique()
#
#         if len(user_history) > 0 and len(test_items) > 0:
#             popular_items = train_events["itemid"].value_counts().head(10).index.tolist()
#             recs = [item for item in popular_items if item not in user_history][:10]
#             precisions.append(precision_at_k(recs, test_items, k=10))
#
#     metrics = {
#         "Precision@10": float(np.mean(precisions)) if precisions else 0.0,
#         "n_test_users": int(len(test_users)),
#         "n_train_events": int(len(train_events)),
#         "n_test_events": int(len(test_events)),
#         "matrix_shape": list(matrix.shape),
#         "data_source": data_source,
#         "feature_version": feature_version,
#         "status": "completed_with_fallback" if len(precisions) == 0 else "success"
#     }
#
#     write_json(metrics, settings.models_dir / "metrics.json")
#
#     model_metadata = {
#         "model_name": "item_item_cosine_recommender",
#         "input_events": int(len(events)),
#         "train_events": int(len(train_events)),
#         "test_events": int(len(test_events)),
#         "metrics": metrics,
#         "matrix_shape": list(matrix.shape),
#         "data_source": data_source,
#         "feature_version": feature_version
#     }
#
#     write_json(model_metadata, settings.metadata_dir / "model_metadata.json")
#
#     logger.info(f"Training complete: {metrics}")
#     return metrics
#
#
# if __name__ == "__main__":
#     run_training(feature_version="v1")

import sqlite3
import logging
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from scipy.sparse import csr_matrix

from recomart_pipeline.src.config import settings
from recomart_pipeline.src.utils import ensure_dirs, get_logger, write_json

DEFAULT_FEATURE_VERSION = "v1"
TOP_K_RECOMMENDATIONS = 10


def safe_cosine_similarity(X):
    if X.shape[0] == 0 or X.shape[1] == 0:
        logger = logging.getLogger("training")
        logger.warning(f"Empty matrix shape {X.shape}, using identity similarity")
        return np.eye(max(1, X.shape[0]))
    return cosine_similarity(X)


def load_training_data(logger, feature_version=DEFAULT_FEATURE_VERSION):
    db_path = settings.project_dir / "data" / "warehouse" / "recommendation_features.db"

    if db_path.exists():
        logger.info(f"Loading training data from feature store: {db_path}")
        conn = sqlite3.connect(db_path)

        try:
            query = """
            SELECT visitorid,
                   itemid,
                   interaction_score,
                   event_count,
                   last_event_time,
                   recency_days,
                   user_activity_level,
                   item_popularity,
                   item_avg_score,
                   feature_version,
                   snapshot_timestamp
            FROM interactions
            WHERE feature_version = ?
            """
            df = pd.read_sql_query(query, conn, params=[feature_version])

            if not df.empty:
                df = df.rename(columns={
                    "interaction_score": "event_weight",
                    "last_event_time": "timestamp"
                })
                df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
                logger.info(
                    f"Loaded {len(df)} rows from feature store for version={feature_version}"
                )
                conn.close()
                return df, "sqlite_feature_store"

            logger.warning(f"No rows found in feature store for version={feature_version}")
            conn.close()

        except Exception as e:
            logger.warning(f"Feature store read failed, fallback to CSV. Error: {e}")
            conn.close()

    events_path = settings.processed_dir / "events_prepared.csv"
    if not events_path.exists():
        raise FileNotFoundError(
            f"Neither feature store nor prepared events file is available: {events_path}"
        )

    logger.warning("Falling back to processed events CSV")
    df = pd.read_csv(events_path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df, "prepared_events_csv"


def train_test_split_by_time(events_df, test_days=1):
    events_df = events_df.copy()
    events_df["timestamp"] = pd.to_datetime(events_df["timestamp"], errors="coerce")
    events_df = events_df.dropna(subset=["timestamp"])

    if events_df.empty:
        raise ValueError("No valid timestamp values found for train/test split")

    cutoff = events_df["timestamp"].max() - pd.Timedelta(days=test_days)

    train_df = events_df[events_df["timestamp"] <= cutoff].copy()
    test_df = events_df[events_df["timestamp"] > cutoff].copy()

    logger = logging.getLogger("training")
    logger.info(f"Train rows: {len(train_df)}, Test rows: {len(test_df)}")
    return train_df, test_df


def build_interaction_matrix(df, min_interactions=1, max_items=100):
    logger = logging.getLogger("training")

    item_stats = df.groupby("itemid").size().reset_index(name="count")
    active_items = item_stats[item_stats["count"] >= min_interactions]["itemid"].tolist()

    if len(active_items) == 0:
        logger.warning("No items meet minimum interaction threshold")
        active_items = df["itemid"].dropna().unique().tolist()

    if max_items is not None:
        active_items = active_items[:max_items]

    logger.info(f"Using {len(active_items)} active items")

    df_filtered = df[df["itemid"].isin(active_items)].copy()

    user_ids = df_filtered["visitorid"].dropna().unique()
    item_ids = df_filtered["itemid"].dropna().unique()

    if len(user_ids) == 0 or len(item_ids) == 0:
        raise ValueError("Insufficient data for interaction matrix")

    user_map = {u: i for i, u in enumerate(user_ids)}
    item_map = {it: j for j, it in enumerate(item_ids)}

    rows = df_filtered["visitorid"].map(user_map).fillna(-1).astype(int)
    cols = df_filtered["itemid"].map(item_map).fillna(-1).astype(int)
    vals = df_filtered["event_weight"].fillna(0).astype(float)

    valid = (rows >= 0) & (cols >= 0)
    rows, cols, vals = rows[valid], cols[valid], vals[valid]

    matrix = csr_matrix((vals, (rows, cols)), shape=(len(user_ids), len(item_ids)))

    logger.info(f"Matrix shape: users={matrix.shape[0]}, items={matrix.shape[1]}")
    return matrix, user_map, item_map, df_filtered


def precision_at_k(recommended, relevant, k=10):
    if len(recommended) == 0 or len(relevant) == 0:
        return 0.0
    hits = len(set(recommended[:k]) & set(relevant))
    return hits / min(k, len(recommended))


def recall_at_k(recommended, relevant, k=10):
    if len(recommended) == 0 or len(relevant) == 0:
        return 0.0
    hits = len(set(recommended[:k]) & set(relevant))
    return hits / len(set(relevant))


def hit_rate_at_k(recommended, relevant, k=10):
    if len(recommended) == 0 or len(relevant) == 0:
        return 0.0
    return 1.0 if len(set(recommended[:k]) & set(relevant)) > 0 else 0.0


def generate_user_recommendations(train_events, item_similarity_df, top_k=TOP_K_RECOMMENDATIONS):
    logger = logging.getLogger("training")

    if item_similarity_df.empty:
        logger.warning("Item similarity matrix is empty. No recommendations generated.")
        return pd.DataFrame(columns=["visitorid", "recommended_itemid", "score", "rank"])

    user_item_scores = (
        train_events.groupby(["visitorid", "itemid"], as_index=False)["event_weight"].sum()
    )

    user_histories = (
        user_item_scores.groupby("visitorid")["itemid"].apply(set).to_dict()
    )

    recommendations = []

    for user_id, seen_items in user_histories.items():
        candidate_scores = {}
        user_rows = user_item_scores[user_item_scores["visitorid"] == user_id]

        for _, row in user_rows.iterrows():
            item_id = row["itemid"]
            interaction_weight = row["event_weight"]

            if item_id not in item_similarity_df.index:
                continue

            similar_items = item_similarity_df.loc[item_id]

            for candidate_item, sim_score in similar_items.items():
                if candidate_item == item_id:
                    continue
                if candidate_item in seen_items:
                    continue

                weighted_score = float(sim_score) * float(interaction_weight)
                candidate_scores[candidate_item] = (
                    candidate_scores.get(candidate_item, 0.0) + weighted_score
                )

        ranked_items = sorted(
            candidate_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]

        for rank, (recommended_itemid, score) in enumerate(ranked_items, start=1):
            recommendations.append({
                "visitorid": user_id,
                "recommended_itemid": recommended_itemid,
                "score": round(float(score), 6),
                "rank": rank
            })

    recs_df = pd.DataFrame(recommendations)
    logger.info(f"Generated {len(recs_df)} personalized recommendations")
    return recs_df


def recommend_for_user(visitorid, recommendations_path=None, top_k=10):
    if recommendations_path is None:
        recommendations_path = settings.models_dir / "user_recommendations.csv"

    recs_df = pd.read_csv(recommendations_path)

    user_recs = (
        recs_df[recs_df["visitorid"] == visitorid]
        .sort_values("rank")
        .head(top_k)
        .copy()
    )

    return user_recs


def run_training(feature_version=DEFAULT_FEATURE_VERSION):
    ensure_dirs([settings.models_dir, settings.logs_dir, settings.metadata_dir])

    logger = get_logger("training", settings.logs_dir / "training.log")
    logger.info("Starting training with feature store integration")

    events, data_source = load_training_data(logger, feature_version=feature_version)
    logger.info(f"Training data source: {data_source}")

    if len(events) == 0:
        raise ValueError("No events data available for training")

    required_cols = ["visitorid", "itemid", "event_weight", "timestamp"]
    missing_cols = [col for col in required_cols if col not in events.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    train_events, test_events = train_test_split_by_time(events, test_days=1)

    if len(train_events) == 0:
        logger.warning("No training data after split, using all available rows")
        train_events = events.copy()
        test_events = (
            events.sample(frac=min(0.1, 1.0), random_state=42)
            if len(events) > 1
            else events.copy()
        )

    matrix, user_map, item_map, filtered_train_events = build_interaction_matrix(
        train_events,
        min_interactions=1,
        max_items=50
    )

    if matrix.shape[1] > 0:
        sim_matrix = safe_cosine_similarity(matrix.T)
        item_ids = list(item_map.keys())
        item_similarity_df = pd.DataFrame(sim_matrix, index=item_ids, columns=item_ids)
        item_similarity_df.to_csv(
            settings.models_dir / "item_similarity_matrix.csv",
            index=True
        )
    else:
        logger.warning("No items available for similarity computation")
        item_similarity_df = pd.DataFrame()

    recommendations_df = generate_user_recommendations(
        filtered_train_events,
        item_similarity_df,
        top_k=TOP_K_RECOMMENDATIONS
    )
    recommendations_df.to_csv(
        settings.models_dir / "user_recommendations.csv",
        index=False
    )

    test_users = test_events["visitorid"].dropna().unique()[:10]
    precisions = []
    recalls = []
    hit_rates = []

    for user_id in test_users:
        user_test_items = (
            test_events[test_events["visitorid"] == user_id]["itemid"]
            .dropna()
            .unique()
        )

        user_recs = (
            recommendations_df[recommendations_df["visitorid"] == user_id]
            .sort_values("rank")["recommended_itemid"]
            .tolist()
        )

        if len(user_recs) > 0 and len(user_test_items) > 0:
            precisions.append(precision_at_k(user_recs, user_test_items, k=10))
            recalls.append(recall_at_k(user_recs, user_test_items, k=10))
            hit_rates.append(hit_rate_at_k(user_recs, user_test_items, k=10))

    metrics = {
        "Precision@10": float(np.mean(precisions)) if precisions else 0.0,
        "Recall@10": float(np.mean(recalls)) if recalls else 0.0,
        "HitRate@10": float(np.mean(hit_rates)) if hit_rates else 0.0,
        "n_test_users": int(len(test_users)),
        "n_train_events": int(len(train_events)),
        "n_test_events": int(len(test_events)),
        "matrix_shape": list(matrix.shape),
        "data_source": data_source,
        "feature_version": feature_version,
        "n_recommendations": int(len(recommendations_df)),
        "n_users_with_recommendations": int(
            recommendations_df["visitorid"].nunique()
        ) if not recommendations_df.empty else 0,
        "status": "completed_with_fallback" if len(precisions) == 0 else "success"
    }

    write_json(metrics, settings.models_dir / "metrics.json")

    model_metadata = {
        "model_name": "item_item_cosine_recommender",
        "input_events": int(len(events)),
        "train_events": int(len(train_events)),
        "test_events": int(len(test_events)),
        "metrics": metrics,
        "matrix_shape": list(matrix.shape),
        "data_source": data_source,
        "feature_version": feature_version,
        "artifacts": {
            "item_similarity_matrix": str(settings.models_dir / "item_similarity_matrix.csv"),
            "user_recommendations": str(settings.models_dir / "user_recommendations.csv"),
            "metrics": str(settings.models_dir / "metrics.json")
        }
    }

    write_json(model_metadata, settings.metadata_dir / "model_metadata.json")

    logger.info(f"Training complete: {metrics}")
    return metrics


if __name__ == "__main__":
    run_training(feature_version="v1")
