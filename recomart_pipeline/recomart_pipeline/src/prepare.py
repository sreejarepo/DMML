from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import MinMaxScaler

from recomart_pipeline.src.config import settings
from recomart_pipeline.src.utils import ensure_dirs, get_logger

EVENT_WEIGHTS = {"view": 1.0, "addtocart": 3.0, "transaction": 5.0}


def _safe_read_csv(path: Path, logger, **kwargs) -> pd.DataFrame:
    if not Path(path).exists():
        raise FileNotFoundError(f"Missing required file: {path}")
    logger.info(f"Reading file: {path}")
    return pd.read_csv(path, **kwargs)


def _save_plot(fig, path: Path, logger):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Saved plot: {path}")


def _latest_category_mapping(props_df: pd.DataFrame) -> pd.DataFrame:
    props_df = props_df.copy()
    props_df = props_df[props_df["property"] == "categoryid"].copy()
    props_df["timestamp"] = pd.to_datetime(props_df["timestamp"], unit="ms", errors="coerce")
    props_df = props_df.dropna(subset=["itemid", "timestamp"])
    props_df = props_df.sort_values(["itemid", "timestamp"])
    latest = props_df.groupby("itemid", as_index=False).last()
    latest = latest[["itemid", "value"]].rename(columns={"value": "categoryid"})
    latest["categoryid"] = pd.to_numeric(latest["categoryid"], errors="coerce")
    return latest.dropna(subset=["categoryid"])


def _build_sparse_matrix_sample(interactions: pd.DataFrame, max_users=50, max_items=50) -> pd.DataFrame:
    top_users = interactions["visitorid"].value_counts().head(max_users).index
    top_items = interactions["itemid"].value_counts().head(max_items).index
    sample_df = interactions[
        interactions["visitorid"].isin(top_users) & interactions["itemid"].isin(top_items)
        ].copy()
    if sample_df.empty:
        return pd.DataFrame()
    pivot = sample_df.pivot_table(
        index="visitorid",
        columns="itemid",
        values="interaction_score",
        aggfunc="sum",
        fill_value=0
    )
    return pivot


def run_preparation():
    plots_dir = settings.processed_dir / "plots"
    ensure_dirs([settings.processed_dir, settings.logs_dir, plots_dir])

    logger = get_logger("preparation", settings.logs_dir / "preparation.log")
    logger.info("Starting preparation job")

    events_path = settings.validated_dir / "events_validated.csv"
    props1_path = settings.validated_dir / "item_properties_part1_validated.csv"
    props2_path = settings.validated_dir / "item_properties_part2_validated.csv"
    external_path = settings.validated_dir / "external_products_validated.csv"
    # ADDED: External popularity/sentiment file
    popularity_path = settings.validated_dir / "item_popularity_validated.csv"

    events = _safe_read_csv(events_path, logger)
    props1 = _safe_read_csv(props1_path, logger)
    props2 = _safe_read_csv(props2_path, logger)

    external = pd.DataFrame()
    if external_path.exists():
        external = _safe_read_csv(external_path, logger)
    else:
        logger.warning(f"Optional external data not found: {external_path}")

    # ADDED: Load popularity/sentiment data
    popularity_data = pd.DataFrame()
    if popularity_path.exists():
        popularity_data = _safe_read_csv(popularity_path, logger)
        logger.info(f"Loaded popularity data: {len(popularity_data)} rows")
    else:
        logger.warning(f"Popularity data not found: {popularity_path}")

    logger.info(f"Initial events rows: {len(events)}")
    events = events.drop_duplicates().copy()
    logger.info(f"Events after duplicate removal: {len(events)}")

    events["timestamp"] = pd.to_datetime(events["timestamp"], unit="ms", errors="coerce")
    events = events.dropna(subset=["visitorid", "itemid", "event", "timestamp"])
    events["event_weight"] = events["event"].map(EVENT_WEIGHTS).fillna(0.0)

    events["visitorid"] = pd.to_numeric(events["visitorid"], errors="coerce")
    events["itemid"] = pd.to_numeric(events["itemid"], errors="coerce")
    events = events.dropna(subset=["visitorid", "itemid"])
    events["visitorid"] = events["visitorid"].astype("int64")
    events["itemid"] = events["itemid"].astype("int64")

    events["event_code"] = events["event"].astype("category").cat.codes
    events["event_hour"] = events["timestamp"].dt.hour
    events["event_dayofweek"] = events["timestamp"].dt.dayofweek
    events["event_month"] = events["timestamp"].dt.month

    min_ts = events["timestamp"].min()
    events["timestamp_unix"] = events["timestamp"].astype("int64") // 10 ** 9
    scaler = MinMaxScaler()
    events["timestamp_scaled"] = scaler.fit_transform(events[["timestamp_unix"]])

    all_props = pd.concat([props1, props2], ignore_index=True)
    category_map = _latest_category_mapping(all_props)

    processed_items = category_map.copy()
    processed_items["categoryid"] = processed_items["categoryid"].astype("int64")

    category_dummies = pd.get_dummies(processed_items["categoryid"], prefix="cat")
    processed_items = pd.concat([processed_items, category_dummies], axis=1)

    # ADDED: Merge popularity/sentiment features FIRST (for feature_engineering.py)
    if not popularity_data.empty:
        # Ensure itemid column exists and is numeric
        if "itemid" not in popularity_data.columns and "id" in popularity_data.columns:
            popularity_data = popularity_data.rename(columns={"id": "itemid"})

        if "itemid" in popularity_data.columns:
            popularity_data["itemid"] = pd.to_numeric(popularity_data["itemid"], errors="coerce")
            popularity_data = popularity_data.dropna(subset=["itemid"])
            popularity_data["itemid"] = popularity_data["itemid"].astype("int64")

            # Safely select popularity/sentiment columns
            pop_cols = ["itemid"]
            for col in ["popularity_score", "sentiment_score"]:
                if col in popularity_data.columns:
                    pop_cols.append(col)
                    logger.info(f"Adding popularity column: {col}")

            if len(pop_cols) > 1:  # Only merge if we have extra columns
                processed_items = processed_items.merge(
                    popularity_data[pop_cols].drop_duplicates(subset=["itemid"]),
                    on="itemid",
                    how="left"
                )
                logger.info(f"Merged popularity features: {len(pop_cols) - 1} columns added")
        else:
            logger.warning("No itemid column found in popularity data")

    # Your existing external merge (unchanged)
    if not external.empty and "id" in external.columns:
        external = external.rename(columns={"id": "itemid"})
        external["itemid"] = pd.to_numeric(external["itemid"], errors="coerce")
        external = external.dropna(subset=["itemid"])
        external["itemid"] = external["itemid"].astype("int64")

        numeric_cols = []
        for col in ["price", "rating", "stock"]:
            if col in external.columns:
                external[col] = pd.to_numeric(external[col], errors="coerce")
                numeric_cols.append(col)

        if numeric_cols:
            scaler_ext = MinMaxScaler()
            scaled_vals = scaler_ext.fit_transform(external[numeric_cols].fillna(0))
            for i, col in enumerate(numeric_cols):
                external[f"{col}_scaled"] = scaled_vals[:, i]

        keep_cols = [c for c in external.columns if
                     c in ["itemid", "price", "rating", "stock", "price_scaled", "rating_scaled", "stock_scaled"]]
        processed_items = processed_items.merge(external[keep_cols].drop_duplicates(subset=["itemid"]), on="itemid",
                                                how="left")

    interactions = (
        events.groupby(["visitorid", "itemid"], as_index=False)
        .agg(
            interaction_score=("event_weight", "sum"),
            event_count=("event", "count"),
            last_event_time=("timestamp", "max")
        )
    )

    full_pairs = pd.MultiIndex.from_product(
        [interactions["visitorid"].unique(), interactions["itemid"].unique()],
        names=["visitorid", "itemid"]
    )
    interaction_matrix_full = (
        interactions.set_index(["visitorid", "itemid"])
        .reindex(full_pairs, fill_value=0)
        .reset_index()
    )

    interaction_matrix_full["has_interaction"] = (interaction_matrix_full["interaction_score"] > 0).astype(int)

    total_possible = len(interaction_matrix_full)
    observed = int((interaction_matrix_full["has_interaction"] == 1).sum())
    sparsity = 1 - (observed / total_possible) if total_possible > 0 else 1.0
    logger.info(f"User-item matrix sparsity: {sparsity:.4f}")

    summary_path = settings.processed_dir / "preparation_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"Events rows after cleaning: {len(events)}\n")
        f.write(f"Items rows: {len(processed_items)}\n")
        f.write(f"Observed interactions: {len(interactions)}\n")
        f.write(f"Full user-item pairs: {len(interaction_matrix_full)}\n")
        f.write(f"Sparsity: {sparsity:.6f}\n")
        f.write(f"Unique users: {events['visitorid'].nunique()}\n")
        f.write(f"Unique items: {events['itemid'].nunique()}\n")

    fig1 = plt.figure(figsize=(8, 5))
    sns.countplot(data=events, x="event", order=events["event"].value_counts().index)
    plt.title("Interaction Distribution by Event Type")
    plt.xlabel("Event Type")
    plt.ylabel("Count")
    _save_plot(fig1, plots_dir / "interaction_distribution_histogram.png", logger)

    item_popularity = interactions.groupby("itemid", as_index=False)["interaction_score"].sum()
    top_items = item_popularity.sort_values("interaction_score", ascending=False).head(20)
    fig2 = plt.figure(figsize=(10, 6))
    sns.barplot(data=top_items, x="interaction_score", y="itemid", orient="h")
    plt.title("Top 20 Item Popularity by Interaction Score")
    plt.xlabel("Interaction Score")
    plt.ylabel("Item ID")
    _save_plot(fig2, plots_dir / "item_popularity_barplot.png", logger)

    sparse_sample = _build_sparse_matrix_sample(interactions)
    if not sparse_sample.empty:
        fig3 = plt.figure(figsize=(10, 8))
        sns.heatmap(sparse_sample, cmap="YlGnBu", cbar=True)
        plt.title("User-Item Interaction Heatmap (Top Users/Items Sample)")
        plt.xlabel("Item ID")
        plt.ylabel("Visitor ID")
        _save_plot(fig3, plots_dir / "sparsity_heatmap.png", logger)
    else:
        logger.warning("Skipped sparsity heatmap because sparse sample was empty")

    fig4 = plt.figure(figsize=(8, 5))
    sns.histplot(interactions["interaction_score"], bins=30, kde=True)
    plt.title("Interaction Score Distribution")
    plt.xlabel("Interaction Score")
    plt.ylabel("Frequency")
    _save_plot(fig4, plots_dir / "interaction_score_histogram.png", logger)

    events.to_csv(settings.processed_dir / "events_prepared.csv", index=False)
    processed_items.to_csv(settings.processed_dir / "items_prepared.csv", index=False)
    interactions.to_csv(settings.processed_dir / "interactions_prepared.csv", index=False)
    interaction_matrix_full.to_csv(settings.processed_dir / "user_item_matrix_full.csv", index=False)

    logger.info(f"Saved events_prepared.csv with {len(events)} rows")
    logger.info(f"Saved items_prepared.csv with {len(processed_items)} rows - columns: {list(processed_items.columns)}")
    logger.info(f"Saved interactions_prepared.csv with {len(interactions)} rows")
    logger.info(f"Saved user_item_matrix_full.csv with {len(interaction_matrix_full)} rows")
    logger.info(f"Saved preparation summary to {summary_path}")
    logger.info("Preparation job completed successfully")


if __name__ == "__main__":
    run_preparation()