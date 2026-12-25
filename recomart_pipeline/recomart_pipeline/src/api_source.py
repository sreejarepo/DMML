# import pandas as pd
# import numpy as np
#
#
# def generate_external_item_popularity(item_ids, seed=42):
#     rng = np.random.default_rng(seed)
#     return pd.DataFrame({
#         "itemid": list(item_ids),
#         "popularity_score": rng.uniform(0.2, 1.0, size=len(item_ids)),
#         "sentiment_score": rng.uniform(-1.0, 1.0, size=len(item_ids))
#     })
import time
from pathlib import Path
from datetime import datetime
import requests
import pandas as pd

BASE_URL = "https://dummyjson.com/products"
TIMEOUT = 30
MAX_RETRIES = 4
BACKOFF_FACTOR = 2

def fetch_with_retry(url, logger, params=None, max_retries=MAX_RETRIES, timeout=TIMEOUT):
    attempt = 0
    while attempt < max_retries:
        try:
            response = requests.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            logger.info(f"API call succeeded: {response.url}")
            return response.json()
        except requests.exceptions.RequestException as e:
            attempt += 1
            wait_time = BACKOFF_FACTOR ** attempt
            logger.warning(f"API call failed on attempt {attempt}/{max_retries}: {e}")
            if attempt >= max_retries:
                logger.error(f"API call failed permanently after {max_retries} attempts: {url}")
                raise
            logger.info(f"Retrying after {wait_time} seconds...")
            time.sleep(wait_time)

def fetch_external_products(raw_external_dir, logger, limit=100):
    raw_external_dir = Path(raw_external_dir)
    raw_external_dir.mkdir(parents=True, exist_ok=True)

    fetched_at = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = raw_external_dir / f"products_api_raw_{fetched_at}.json"
    csv_path = raw_external_dir / f"products_api_{fetched_at}.csv"

    data = fetch_with_retry(
        url=BASE_URL,
        logger=logger,
        params={"limit": limit}
    )

    products = data.get("products", [])

    pd.DataFrame(products).to_json(json_path, orient="records", indent=2)
    logger.info(f"Saved raw API JSON to {json_path}")

    records = []
    for p in products:
        records.append({
            "external_product_id": p.get("id"),
            "title": p.get("title"),
            "category": p.get("category"),
            "brand": p.get("brand"),
            "price": p.get("price"),
            "rating": p.get("rating"),
            "stock": p.get("stock"),
            "popularity_score": p.get("rating"),
            "sentiment_score": p.get("rating"),
            "source_api": "dummyjson",
            "fetched_at": fetched_at
        })

    df = pd.DataFrame(records)
    df.to_csv(csv_path, index=False)
    logger.info(f"Saved flattened API CSV to {csv_path}")

    return df, json_path, csv_path